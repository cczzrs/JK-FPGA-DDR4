"""Validate the WROOM-1U mapping before generating any ESP-IDF pin definitions."""
import argparse
import csv
from pathlib import Path

# WROOM-1/1U v0.5, Table 3-2. Order is module land number, starting at 1.
MODULE = [
    "GND", "3V3", "EN", 2, 3, 4, 5, 0, 1, 6, 7, 35, 33, 34, *range(20, 26),
    *range(36, 41), 60, 61, *range(42, 48), 54, 55, 59, 58, 56, 57,
    "GND", "GND", *range(8, 20), "DM", "DP", *range(48, 54), "GND", "ANT2", "GND",
]
FIXED = {
    "XTAL_32K_N": 0, "XTAL_32K_P": 1, "UART0_RX": 59, "UART0_TX": 58,
    "ESP_BOOT_N": 61, "STRAP_BOOT_H": 60, "STRAP_VDD_SPI": 36, "STRAP_JTAG": 37,
    "USB_SERIAL_DM": 33, "USB_SERIAL_DP": 34, "TF_CLK": 24, "TF_CMD": 25,
    **{f"TF_D{i}": 20 + i for i in range(4)},
}
SWITCHED = set("""
UART0_RX UART0_TX ESP_EN ESP_BOOT_N USB_DM USB_DP VBUS_VALID OTG_ID
HMI_KEY_R HMI_KEY_G HMI_KEY_B HMI_JOG_L HMI_JOG_R HMI_JOG_P HMI_LED_R HMI_LED_G HMI_LED_B
I2S_MCLK I2S_LRCK I2S_BCLK I2S_DIN I2S_DOUT AUD_SCL AUD_SDA OLED_SCL OLED_SDA
""".split())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check(rows):
    require(len(rows) == len(MODULE) == 64, "expected 64 module pads")
    pins, edge = {}, set()
    for n, (row, pad) in enumerate(zip(rows, MODULE), start=1):
        location = f"pad {n}"
        require(int(row["module_pin"]) == n, location)
        signal = row["signal"]
        if isinstance(pad, int):
            name = {58: "TX0", 59: "RX0"}.get(pad, f"IO{pad}")
            require(row["pad"] == name and row["gpio"] == str(pad), location)
            require(signal not in pins and signal.isidentifier(), signal)
            pins[signal] = pad
        else:
            require(row["gpio"] == "" and row["pad"] == pad, location)
            if pad in ("DP", "DM", "EN"):
                require(signal == ("ESP_EN" if pad == "EN" else f"USB_{pad}"), location)
        require(row["edge"] in ("none", "switched", "sense"), location)
        e = row["edge_signal"]
        require(bool(e) == (row["edge"] == "switched"), location)
        if e:
            require(e == signal.replace("ESP_LED_", "HMI_LED_") and e not in edge, e)
            edge.add(e)
    require(edge == SWITCHED, f"unexpected edge assignments {edge ^ SWITCHED}")
    require(len(pins) == len(set(pins.values())) == 54, "expected 54 unique GPIO")
    for name, gpio in FIXED.items():
        require(pins.get(name) == gpio, f"{name} must use GPIO{gpio}")
    require(pins["MAIN_OK_WAKE"] < 8, "wake requires an RTC GPIO")
    parlio = [f"PAR_D{i}" for i in range(8)] + ["PAR_CLK", "PAR_VALID"]
    require({k for k in pins if k.startswith("PAR_")} == set(parlio), "10 PARLIO signals")
    require([pins[k] for k in parlio] == list(range(8, 18)), "PARLIO GPIO8..17")
    return pins


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--header", type=Path)
    args = parser.parse_args()
    with Path(__file__).with_name("esp32s31-pins.csv").open(encoding="utf-8", newline="") as f:
        gpios = check(list(csv.DictReader(f)))
    if args.header:
        args.header.write_text("#pragma once\n" + "".join(
            f"#define JK_{k} {v}\n" for k, v in gpios.items()), encoding="utf-8")
    print(f"WROOM-1U: {len(MODULE)} pads, {len(gpios)} GPIO, {len(SWITCHED)} switched endpoints")
