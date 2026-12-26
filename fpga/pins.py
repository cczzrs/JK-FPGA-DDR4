#!/usr/bin/env python3
"""Generate the CABGA381 net assignment and independently verify physical I/O.

The checked-in CSV is sufficient to run all offline checks. For validation
against Lattice's pinout, use --lattice <path> or --refresh (see docs/ecp5.md).
"""

import argparse
import collections
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
CSV = ROOT / "pins.csv"
SOURCE = "https://www.latticesemi.com/api/document/download?id=50485"
DIGEST = "b7ed83dc233a8c340d1e65ed75edff375467a4255ad34b403114d0695287730c"
COLUMNS = "ball pio bank dual differential high_speed dqs role signal direction volts pair_ball priority".split()
SITE = re.compile(r"P([TBRL])(\d+)([A-D])$")
BOARD = {}


def check(ok, message):
    if not ok:
        raise ValueError(message)


def add(role, balls, nets, direction):
    balls, nets = balls.split(), nets.split()
    check(len(balls) == len(nets), (role, balls, nets))
    for ball, net in zip(balls, nets):
        check(ball not in BOARD, f"duplicate board pin {ball}")
        BOARD[ball] = role, net, direction


def bus(prefix, width):
    return " ".join(prefix + str(i) for i in range(width))


# All directions refer to the FPGA.  A1 at upper left, top view.
add("CLOCK", "A10", "CLK_50M", "IN")
add("HMI", "A6 B6 E6 D6 C6 C7",
    "HMI_KEY_R HMI_KEY_G HMI_KEY_B HMI_JOG_L HMI_JOG_R HMI_JOG_P", "IN")
add("HMI", "E7 D7 A11", "FPGA_LED_R FPGA_LED_G FPGA_LED_B", "OUT")
# Half-duplex candidates. The clock and valid owner may change at turnaround.
add("PARLIO", "A3 B3 B5 C5 C3 D3 E5 F5 F2 E2",
    bus("PAR_D", 8) + " PAR_CLK PAR_VALID", "BIDIR")
# North-east, grouped into two bytes. Clock and controls at the east edge.
add("SDRAM", "B20 A19 B19 A18 B18 A17 C17 B17 D16 C16 B16 A16 E15 D15 C15 B15",
    bus("SDRAM_DQ", 16), "BIDIR")
add("SDRAM", "E16 F16 E18 F18 G16 H16 J17 J16",
    "SDRAM_DQM0 SDRAM_DQM1 SDRAM_CKE SDRAM_CS_N SDRAM_WE_N SDRAM_CAS_N SDRAM_RAS_N SDRAM_CLK", "OUT")
add("SDRAM", "E19 D20 F20 G20 N18 P17 R16 R17 P19 P18 T20 U20 N16 M17 N17",
    bus("SDRAM_A", 13) + " SDRAM_BA0 SDRAM_BA1", "OUT")
add("ADC", "U18 U17 U19 T18", "ADC_SCLK ADC_CS_N ADC_DIN ADC_CNVST_N", "OUT")
add("ADC", "T19 R18", "ADC_DOUT ADC_EOC_N", "IN")
# Configuration port, not application GPIO. CCLK is dedicated.
add("QSPI", "U3 R2", "FLASH_CLK FLASH_CS_N", "OUT")
add("QSPI", "W2 V2 Y2 W1", bus("FLASH_IO", 4), "BIDIR")
add("CONFIG", "R4 T4 U4 W3", "FPGA_CFG2 FPGA_CFG1 FPGA_CFG0 FPGA_PROGRAM_N", "IN")
add("CONFIG", "V3 Y3", "FPGA_INIT_N FPGA_DONE", "BIDIR")
add("JTAG", "T5 U5 R5", "FPGA_TCK FPGA_TMS FPGA_TDI", "IN")
add("JTAG", "V4", "FPGA_TDO", "OUT")


def lattice(path):
    raw = path.read_bytes()
    check(hashlib.sha256(raw).hexdigest() == DIGEST,
          "Recheck ECP5U-25 pinout revision/content before replacing the pinned source.")
    lines = raw.decode("utf-8-sig").splitlines()
    source = csv.DictReader(lines[next(i for i,s in enumerate(lines) if s.startswith("PAD,")):])
    return [dict(zip(COLUMNS[:7], (r[k].strip("-") for k in (
        "CABGA381", "Pin/Ball Function", "Bank", "Dual Function",
        "Differential", "High Speed", "DQS")))) for r in source if r["CABGA381"] != "-"]


def assign(physical):
    check(len(physical) == len({r["ball"] for r in physical}) == 381, "CABGA381 count")
    check(set(BOARD).issubset({r["ball"] for r in physical}), "unknown board ball")
    rows = []
    for info in physical:
        r = {k: info[k] for k in COLUMNS[:7]}
        ball, pio = r["ball"], r["pio"]
        voltage = "3.3"
        if ball in BOARD:
            role, net, direction = BOARD[ball]
        elif SITE.fullmatch(pio):
            if r["bank"] == "8":
                role, net, direction = "RESERVE", "", "NC"
            else:
                role, net, direction = "EDGE", "FPGA_" + pio, "BIDIR"
        elif pio in ("NC", "RESERVED"):
            role, net, direction, voltage = "NC", "", "NC", ""
        elif pio.startswith("VCCIO"):
            role, net, direction = "POWER", "FPGA_3V3", "PWR"
        else:
            role, direction = "POWER", "PWR"
            net, voltage = {"VCC": ("FPGA_1V1", "1.1"), "VCCAUX": ("FPGA_2V5", "2.5"),
                            "GND": ("GND", "0")}[pio]
        r.update(role=role, signal=net, direction=direction, volts=voltage, pair_ball="", priority="")
        rows.append(r)
    edge = {r["pio"]: r for r in rows if r["role"] == "EDGE"}
    for pio, r in edge.items():
        mate = edge.get(r["differential"].partition("_OF_")[2])
        if mate:
            check(mate["differential"].endswith("_OF_" + pio), f"pair {pio}")
            r["pair_ball"] = mate["ball"]
            labels = r["dual"] + " " + mate["dual"]
            r["priority"] = ("1" if "PCLK" in labels or "GPLL" in labels else
                             "2" if r["high_speed"] or mate["high_speed"] else "3")
        else:
            r["priority"] = "4"
    unique = [r["signal"] for r in rows if r["signal"] and r["role"] != "POWER"]
    check(len(unique) == len(set(unique)), "net alias")
    fields = {r["signal"]:r for r in rows}
    check(fields["CLK_50M"]["dual"] == "PCLKT0_1" and fields["PAR_CLK"]["dual"] == "PCLKT7_0",
          "PCLK assignment")
    check("CSSPIN" in fields["FLASH_CS_N"]["dual"] and fields["FLASH_CLK"]["pio"] == "CCLK", "MSPI")
    for i in range(4):
        check(fields[f"FLASH_IO{i}"]["dual"].endswith(f"IO{i}"), f"MSPI IO{i}")
    groups = collections.Counter(r["role"] for r in rows)
    check(groups == dict(EDGE=119, SDRAM=39, QSPI=6, CONFIG=6, JTAG=4, ADC=6, HMI=9,
                         PARLIO=10, CLOCK=1, RESERVE=8, NC=32, POWER=141), str(groups))
    print("roles:", dict(sorted(groups.items())))
    print("edge priorities:", dict(sorted(collections.Counter(r["priority"] for r in edge.values()).items())))
    return sorted(rows, key=lambda r:(r["ball"][0], int(r["ball"][1:])))


def trellis_check(rows, db):
    doc = json.loads(db.read_text())
    device = doc["packages"]["CABGA381"]
    users = {r["ball"]: r for r in rows if SITE.fullmatch(r["pio"])}
    check(set(device) == set(users) and len(users) == 197, "Trellis user pins")
    metadata = {(m["row"],m["col"],m["pio"]):m for m in doc["pio_metadata"]}
    for ball, pin in device.items():
        row, col, lane = pin["row"], pin["col"], pin["pio"]
        label = "T" + str(col) if row == 0 else "B" + str(col) if row == 50 else (
            "L" + str(row) if col == 0 else "R" + str(row))
        m = metadata[(row, col, lane)]
        r = users[ball]
        check((r["pio"], r["bank"], r["dual"]) ==
              ("P"+label+lane, str(m["bank"]), m.get("function","")), (ball, r, m))
    print("Trellis: 197/197 user ball IDs, sites, banks and dual functions agree")


def main():
    parser = argparse.ArgumentParser()
    src = parser.add_mutually_exclusive_group()
    src.add_argument("--lattice", type=Path, help="Lattice document 50485 (CSV)")
    src.add_argument("--refresh", action="store_true", help="download and check Lattice original")
    parser.add_argument("--write", action="store_true", help="write regenerated pins.csv")
    parser.add_argument("--trellis", type=Path, help="LFE5U-25F/iodb.json")
    parser.add_argument("--lpf", type=Path, help="write a minimal example LPF")
    parser.add_argument("--demo", choices=("heartbeat", "parlio", "sdram", "adc"), default="heartbeat")
    args = parser.parse_args()
    if args.refresh:
        args.lattice = ROOT / "build/lattice.pins"
        args.lattice.parent.mkdir(exist_ok=True)
        subprocess.run(["curl","-fsSL","--max-time","45",SOURCE,"-o",str(args.lattice)], check=True)
    if args.lattice:
        raw = lattice(args.lattice)
    else:
        with CSV.open() as f:
            raw = list(csv.DictReader(f))
    rows = assign(raw)
    if not args.trellis and shutil.which("ecppack"):
        db = Path(shutil.which("ecppack")).resolve().parents[1] / "share/trellis/database/ECP5/LFE5U-25F/iodb.json"
        args.trellis = db if db.exists() else None
    if args.trellis:
        trellis_check(rows, args.trellis)
    else:
        print("Trellis cross-check NOT RUN; supply --trellis /path/to/LFE5U-25F/iodb.json")
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=COLUMNS, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    if args.write:
        CSV.write_text(output.getvalue())
    check(CSV.read_text() == output.getvalue(), "CSV differs; inspect assignments before --write")
    if args.lpf:
        ex = {"CLK_50M", "FPGA_LED_R", "FPGA_LED_G", "FPGA_LED_B"}
        if args.demo == "parlio":
            ex = {"CLK_50M", "PAR_CLK", "PAR_VALID"} | set(bus("PAR_D", 8).split())
        if args.demo == "sdram":
            ex.update(r["signal"] for r in rows if r["role"] == "SDRAM")
        if args.demo == "adc":
            ex.update(r["signal"] for r in rows if r["role"] in ("ADC", "HMI") and r["signal"] != "ADC_EOC_N")
        pins = [r for r in rows if r["signal"] in ex]
        check(len(pins) == len(ex), "demo pins")
        with args.lpf.open("w") as f:
            for p in pins:
                n, loc = p["signal"], p["ball"]
                n = re.sub(r"^(SDRAM_(?:A|BA|DQ|DQM))(\d+)$", r"\1[\2]", n)
                print(f'LOCATE COMP "{n}" SITE "{loc}";', file=f)
                print(f'IOBUF PORT "{n}" IO_TYPE=LVCMOS33 PULLMODE=NONE;', file=f)
            print('FREQUENCY PORT "CLK_50M" 50.0 MHz;', file=f)


if __name__ == "__main__":
    main()
