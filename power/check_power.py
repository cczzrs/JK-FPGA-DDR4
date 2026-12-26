#!/usr/bin/env python3
"""Static power policy and arithmetic screening, no hardware access. Python 3.9+."""
import argparse
import csv
import io
import json
from itertools import product
from math import sqrt
from pathlib import Path
if __package__:
    from .switch_pins import pin_table
else:
    from switch_pins import pin_table

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
LEVELS = (0, 1)
RAILS = {"FPGA_1V1": 1.1, "FPGA_2V5": 2.5, "FPGA_3V3": 3.3, "ESP_3V3": 3.3}


def require(ok, issue):
    if not ok:
        raise ValueError(issue)


def read_table(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def check_parts(cfg):
    part = {}
    for row in read_table(HERE / "parts.csv"):
        refs = row["ref"].split()
        require(len(refs) == int(row["qty"]), row["ref"])
        require(row["source"].startswith("https://"), row["ref"])
        for ref in refs:
            require(ref not in part, ref)
            part[ref] = row["mpn"]
    require(sum(p == "6TPE470M" for p in part.values()) == cfg["reserve"]["count"], "C_HOLD count")
    require(cfg["reserve"]["each_uF"] == 470, "C_HOLD type")
    esp = read_table(ROOT / "firmware/esp32s31-pins.csv")
    fpga = read_table(ROOT / "fpga/pins.csv")
    esp_io = {x["signal"] for x in esp}
    fpga_io = {x["signal"] for x in fpga}
    require(set(RAILS) <= esp_io | fpga_io, "power domain naming")
    require({"MAIN_OK_WAKE", "CHG_STAT_N", "BASE_ID_SENSE"} <= esp_io, "S31 controls")
    edge = {x["edge_signal"] for x in esp if x["edge"] == "switched"}
    edge |= {x["signal"] for x in fpga if x["role"] == "JTAG"}
    contacts = read_table(ROOT / "hardware/edge.csv")
    routed = [x["signal"] for x in contacts if x["group"] in ("S31_MUX", "HMI", "JTAG")]
    require(set(routed) == edge and len(routed) == len(edge), "connector routes")
    require([r["signal"] for r in contacts if r["group"] == "ID"] == ["BASE_ID_N"], "connector ID")
    require([r["signal"] for r in contacts if r["group"] == "PWR"] == ["EDGE_5V"] * 8, "power contacts")
    local = {
        "esp_input": {s for s in esp_io if s.startswith(("HMI_KEY_", "HMI_JOG_"))},
        "fpga_input": {s for s in fpga_io if s.startswith(("HMI_KEY_", "HMI_JOG_"))},
        "parlio": {s for s in esp_io & fpga_io if s.startswith("PAR_")},
        "tf": {s for s in esp_io if s.startswith("TF_")},
    }
    require(len(edge) == 30 and len(local["parlio"]) == 10 and len(local["tf"]) == 6, "signal count")
    require(local["esp_input"] == local["fpga_input"] and len(local["esp_input"]) == 6, "shared HMI")
    pending = {ref for ref, mpn in part.items() if mpn in ("TMUX1574RSVR", "TS3USB30ERSWR")}
    for row in read_table(HERE / "switches.csv"):
        ref = row["ref"]
        require(ref in pending and row["oe_pullup"] and row["enable_when"], ref)
        pending.remove(ref)
        signals = row["channels"].split()
        if part[ref] == "TS3USB30ERSWR":
            require(signals == ["USB_DM", "USB_DP"], ref)
        require(0 < len(signals) <= 4, ref)
        require(row["select"] in ("BASE_ID", "LOCAL"), ref)
        needs = edge if row["select"] == "BASE_ID" else local[row["group"]]
        for sig in signals:
            require(sig in needs, (ref, sig))
            needs.remove(sig)
    require(not pending and not edge and not any(local.values()), "switch allocation incomplete")
    return len(part)


def policy(dock, edge, dbg, cc, li, ready=True, thermal=True, spare=True):
    # Inputs reflect validity, including supply headroom, except for raw ID/CC state.
    # U101 and U103. All OTG bus power enters only downstream through U102.
    vin = "EDGE" if dock and edge else ("DBG" if dbg else None)
    sys = vin or ("LI" if li else None)
    sink = not dock and cc == "sink"
    source = "OTG" if sink and not vin else (sys or "OFF")
    run = ready and source != "OFF"
    port = "OFF"
    if run:
        if not dock:
            port = "LOCAL"
        elif edge:
            port = "BASE"
    return (source, int(sink), int(port == "LOCAL" and cc == "host"),
            int(bool(vin) and li and thermal and spare), port)


def state_report():
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["docked", "edge_5v_good", "debug_good", "local_cc", "li_good",
                "source", "local_sink_path", "local_5v_out", "charge_allowed", "io_route"])
    checked = 0
    for dock, edge, dbg, cc, li in product(LEVELS, LEVELS, LEVELS, ["none", "sink", "host"], LEVELS):
        inputs = (dock, edge, dbg, cc, li)
        w.writerow(inputs + policy(*inputs))
        for ready, base_io, thermal, spare in product(LEVELS, repeat=4):
            # Carrier enforces the power contract externally. There is no second ID pin.
            edge_valid = edge and base_io
            src, rx, tx, charge, path = policy(dock, edge_valid, dbg, cc, li, ready, thermal, spare)
            choices = [(dock and edge and base_io, "EDGE"), (dbg, "DBG"),
                       (not dock and cc == "sink", "OTG"), (li, "LI")]
            expected = next((name for ok, name in choices if ok), "OFF")
            require(expected == src and not (rx and tx), inputs)
            require(charge == (src in ("EDGE", "DBG") and li and thermal and spare), inputs)
            require(rx == (not dock and cc == "sink"), inputs)
            require(tx == (not dock and ready and cc == "host" and (dbg or li)), inputs)
            require((path == "LOCAL") == (not dock and ready and src != "OFF"), inputs)
            require((path == "BASE") == (dock and edge and ready and base_io), inputs)
            checked += 1
    return f.getvalue(), checked


def next_step(state, *, source=False, auto=True, button=False, quiet=False,
              hold=False, coin=False):
    """One supervision decision. Inputs have already passed analogue qualification.

    A primary cell alone cannot set the retention latch or start the processor.
    In HOLD the S31 must complete its shutdown even if a main source bounces.
    """
    if state == "HOLD":
        if quiet and (coin or source):
            return "SLEEP" if not source else "WAIT_KEEP"
        return "HOLD" if hold else "OFF"
    if source:
        if state == "RUN" or auto or button:
            return "RUN"
        return "WAIT_KEEP" if state in ("SLEEP", "WAIT_KEEP") else "WAIT"
    if state == "RUN":
        return "HOLD" if hold else "OFF"
    if state in ("SLEEP", "WAIT_KEEP") and coin:
        return "SLEEP"
    return "OFF"


def check_sequence():
    for auto, coin in product(LEVELS, repeat=2):
        require(next_step("OFF", coin=coin, button=True) == "OFF", "coin wake")
        state = next_step("OFF", source=True, auto=auto)
        require(state == ("RUN" if auto else "WAIT"), "DIP setting")
        require(next_step(state, source=True, auto=auto, button=True) == "RUN", "manual start")
        require(next_step("RUN", source=True, auto=not auto) == "RUN", "ordinary handoff")
        require(next_step("RUN", hold=True, coin=coin) == "HOLD", "loss warning")
        require(next_step("HOLD", coin=coin, quiet=False, hold=False) == "OFF", "hold timeout")
        require(next_step("HOLD", coin=coin, quiet=True) == ("SLEEP" if coin else "OFF"), "sleep")
        if coin:
            require(next_step("SLEEP", coin=True, button=True) == "SLEEP", "button on coin")
            require(next_step("SLEEP", source=True, auto=auto) == ("RUN" if auto else "WAIT_KEEP"), "restore")
            require(next_step("WAIT_KEEP", coin=True) == "SLEEP", "lost manual standby supply")
            require(next_step("WAIT", coin=True) == "OFF", "no cold standby from coin")
            require(next_step("HOLD", coin=True, source=True, hold=True) == "HOLD", "bouncing power")
            require(next_step("HOLD", source=True, quiet=True) == "WAIT_KEEP", "shutdown on recovery")


def budget(p, checked, parts):
    eff = p["efficiency"]
    require(all(0 < v <= 1 for v in eff.values()), "converter efficiency")
    header = [
        "# 电源筛查计算结果", "",
        "由 `python3 power/check_power.py` 按 model.json 生成。数据为假设工况的需求值，不能当作额定能力或实测结果。", "",
        f"已核对候选器件 {parts} 件、19 颗信号开关的分组与引脚清单。通过 {checked} 种离散组合的逻辑检查。", "",
        "## 从主源取电的需求", "",
        "主机一栏仅针对独立使用本地 OTG 口。行内三个输入电流对应不同供电情形。主机时 OTG 不能受电。", "",
        "| 假设工况 | 本地主机 | 系统母线 W | 调试口或金手指 A | 锂电池 A | OTG 受电 A |",
        "| --- | --- | ---: | ---: | ---: | ---: |"
    ]
    watts = {}
    for name, currents in p["load_A"].items():
        require(set(currents) == set(RAILS) and min(currents.values()) >= 0, name)
        fpga = sum(v * currents[k] / eff[k] for k, v in RAILS.items() if k != "ESP_3V3")
        esp = RAILS["ESP_3V3"] * currents["ESP_3V3"] / eff["ESP_3V3"]
        for host in LEVELS:
            buf = esp + host * p["host"]["source_V"] * p["host"]["A"]
            power = fpga + buf / eff["V5_BUF"] + p["other_W"]
            watts[name, host] = power
            amps = {k: power / v / eff[k] for k, v in p["input_V"].items()}
            otg = "禁用" if host else f'{amps["otg_sink"]:.3f}'
            header.append(f'| {name} | {"开" if host else "关"} | {power:.3f} | '
                          f'{amps["external"]:.3f} | {amps["lipo"]:.3f} | {otg} |')
    chg = p["charge"]
    ic = chg["battery_V"] * chg["illustrative_A"] / (p["input_V"]["external"] * eff["external"])
    ref_a = p["battery_path"]["J6_candidate_A"]
    bat_v = p["input_V"]["lipo"]
    bus_cap = ref_a * bat_v * eff["lipo"]
    host_load = p["host"]["source_V"] * p["host"]["A"] / eff["V5_BUF"]
    remaining = bus_cap - host_load
    header += ["", f'另按 {chg["battery_V"]} V、{chg["illustrative_A"]} A 估算，充电还需约 {ic:.3f} A 外部电流。未计入上表。', "",
               "## 单个 MX1.25 的载流筛查", "",
               f"以 {ref_a:.2f} A 触点和 {bat_v} V 带载电芯为算例，固定效率模型下母线可用 {bus_cap:.3f} W。"
               f'主机支路按升压端 {p["host"]["source_V"]} V、{p["host"]["A"]} A 和 {eff["V5_BUF"]:.0%} 效率需 {host_load:.3f} W。'
               f'其余负载可用 {remaining:.3f} W，基准需求为 {watts["base",0]:.3f} W。', "",
               "仅用于排查。实际板上需求、接口及整套线束均须[测量合格](J6.md)后才可定版。", "",
               "## 有效主源间切换", "", "以下按最重假设工况的恒功率负载计算储能下限。", "",
               "| 断流时长 µs | 所需有效电容 µF |", "| ---: | ---: |"]
    h = p["handoff"]
    pw = max(watts.values())
    # Account for I^2 R and a higher required capacitor voltage at end of discharge.
    upper_a = pw / h["min_V"]
    end = h["min_V"] + h["path_ohm"] * upper_a
    require(h["start_V"] > end > 0, "insufficient transient margin")
    for us in h["times_us"]:
        cap = 2 * us * (pw + upper_a**2 * h["path_ohm"]) / (h["start_V"]**2 - end**2)
        header.append(f"| {us} | {cap:.1f} |")
    cell = p["battery_path"]
    voltage = cell["cell_loaded_V"]
    resistance = cell["series_ohm"]
    require(voltage > 0 and resistance > 0, "battery path")
    header += ["", "## 电池路径压降复核", "",
               f"单独改用带载电芯 {voltage} V、串联电阻合计 {resistance} Ω 代替电池路径固定效率，二者不叠加。"
               f'J6 暂以 {cell["J6_candidate_A"]:.1f} A 作为筛查上限，VSYS 暂以 {h["min_V"]} V 为下限。', "",
               "| 工况 | 本地主机 | 电池 A | VSYS V | 路径损耗 W | 越界项 |",
               "| --- | --- | ---: | ---: | ---: | --- |"]
    for (name, host), power in watts.items():
        prefix = f'| {name} | {"开" if host else "关"} |'
        disc = voltage**2 - 4 * resistance * power
        if disc < 0:
            header.append(prefix + " — | — | — | 无稳态解 |")
            continue
        current = 2 * power / (voltage + sqrt(disc))
        bus = voltage - current * resistance
        flags = (["J6"] if current > cell["J6_candidate_A"] else []) + (["VSYS"] if bus < h["min_V"] else [])
        header.append(prefix + f' {current:.3f} | {bus:.3f} | {current**2*resistance:.3f} | {"、".join(flags) or "无"} |')
    thermal = p["thermal"]
    header += ["", "## 局部温升筛查", "",
               f'环境温度 {thermal["ambient_C"]} °C，主机带载。假设每级变换损耗全部在该芯片上。'
               '未叠加相邻热源，实际 PCB 须重算。', "",
               "| 工况 | 器件 | 损耗 W | 估算结温 °C |", "| --- | --- | ---: | ---: |"]
    for name, currents in p["load_A"].items():
        buf = RAILS["ESP_3V3"] * currents["ESP_3V3"] / eff["ESP_3V3"] + p["host"]["source_V"] * p["host"]["A"]
        for ref, rail, output in (("U109", "V5_BUF", buf),
                                  ("U113", "FPGA_1V1", RAILS["FPGA_1V1"] * currents["FPGA_1V1"]),
                                  ("U114", "FPGA_2V5", RAILS["FPGA_2V5"] * currents["FPGA_2V5"])):
            loss = output * (1 / eff[rail] - 1)
            tj = thermal["ambient_C"] + thermal["theta_JA_C_per_W"][ref] * loss
            header.append(f"| {name} | {ref} | {loss:.3f} | {tj:.1f} |")
    r = p["reserve"]
    joule = 0.5 * r["count"] * r["each_uF"] * r["fraction"] * 1e-6 * (r["start_V"]**2 - r["min_V"]**2) * r["efficiency"]
    radio = r["radio_mA"] * r["radio_ms"] * 1e-6 * RAILS["ESP_3V3"]
    cpu = r["cpu_mA"] * r["cpu_ms"] * 1e-6 * RAILS["ESP_3V3"]
    extra_ms = 1000 * (joule - radio) / (r["cpu_mA"] * 1e-3 * RAILS["ESP_3V3"])
    header += ["", "## 最后一路主源断开", "",
               f'按 {r["count"]} × {r["each_uF"]} µF、有效比例 {r["fraction"]:.0%}、{r["start_V"]} V 至 {r["min_V"]} V 估算，'
               f'可供 S31 的能量约 {joule * 1000:.2f} mJ。假设关机操作需要 {(radio + cpu) * 1000:.2f} mJ。', "",
               f'先以 {r["radio_mA"]} mA 运行 {r["radio_ms"]} ms 后，{r["cpu_mA"]} mA 阶段的理论时间为 {extra_ms:.2f} ms。'
               f'若无线电始终未关闭，按 {r["radio_mA"]} mA 仅可维持 {1000 * joule / (r["radio_mA"] * 0.001 * RAILS["ESP_3V3"]):.2f} ms。', "",
               "## CR1220 深睡保持", "",
               "| 假设工况 | 转换器输入 V | 电池电流 µA | 所需 mAh | 折减可用 mAh | 差额 mAh |",
               "| --- | ---: | ---: | ---: | ---: | ---: |"]
    b = p["backup"]
    for name, row in b["scenarios"].items():
        v = row["cell_V"] - row["series_drop_V"]
        require(v > 0 and 0 < row["efficiency"] <= 1, name)
        ua = 3.3 * (row["esp_uA"] + row["mux_and_board_uA"]) / v / row["efficiency"] + row["iq_uA"]
        used = ua * b["hours"] / 1000
        have = b["capacity_mAh"] * row["capacity_fraction"]
        header.append(f'| {name} | {v:.2f} | {ua:.2f} | {used:.2f} | {have:.2f} | {have-used:+.2f} |')
    header += ["", f'正差额只表示容量估算有余量。若转换器端电压低于工作下限，仍会提前丢失保持。测试时长为 {b["hours"]} 小时。']
    return "\n".join(header) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify tracked outputs without writing")
    args = parser.parse_args()
    cfg = json.loads((HERE / "model.json").read_text(encoding="utf-8"))
    parts = check_parts(cfg)
    check_sequence()
    matrix, count = state_report()
    reports = {"states.csv": matrix, "budget.md": budget(cfg, count, parts),
               "switch_pinmap.csv": pin_table(read_table(HERE / "switches.csv"))}
    pads = list(csv.DictReader(io.StringIO(reports["switch_pinmap.csv"])))
    require(len(pads) == len({(r["ref"], r["pad"]) for r in pads}) == 298, "duplicate or missing switch pad")
    enabled = [r for r in pads if r["weak_pullup_to"]]
    require(len(enabled) == len({r["ref"] for r in enabled}) == 19, "missing OE pull-up")
    connectors = {"EDGE_" + r["signal"] for r in read_table(ROOT / "hardware/edge.csv")
                  if r["group"] in ("HMI", "S31_MUX", "JTAG")}
    routed = [r["net"] for r in pads if r["net"].startswith("EDGE_")]
    require(len(routed) == 30 and set(routed) == connectors, "switch pad to contact assignment")
    for filename, content in reports.items():
        target = HERE / filename
        if args.check:
            require(target.read_text(encoding="utf-8") == content, f"out of date: {filename}")
        else:
            target.write_text(content, encoding="utf-8")
    print(f"power: {count} control combinations, {parts} candidate parts and 19 switch allocations checked (model only)")


if __name__ == "__main__":
    main()
