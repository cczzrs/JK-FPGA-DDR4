#!/usr/bin/env python3
"""Prove the package sites fit, independently of the production application."""
import csv
import json
from pathlib import Path
import sys

from pins import CSV, ROOT, check

BUILD = ROOT / "build"


def generate():
    """Feed all 184 non-configuration sites to P&R; no hardware bitstream."""
    with CSV.open() as f:
        pins = [r for r in csv.DictReader(f) if r["role"] in
                {"CLOCK", "PARLIO", "EDGE", "ADC", "SDRAM", "HMI"}]
    check(len(pins) == 184, "expected every non-configuration GPIO")
    inputs = [r["signal"] for r in pins if r["signal"] not in ("CLK_50M", "FPGA_LED_R")]
    with (BUILD / "fit.v").open("w") as v:
        print("module fit(input wire CLK_50M, output reg FPGA_LED_R,", file=v)
        print(",\n".join("input wire " + n for n in inputs), file=v)
        print(");", file=v)
        print(f"reg [{len(inputs)-1}:0] sample;", file=v)
        print("always @(posedge CLK_50M) begin", file=v)
        print("sample <= {" + ", ".join(inputs) + "};", file=v)
        print("FPGA_LED_R <= ^sample;\nend\nendmodule", file=v)
    with (BUILD / "fit.lpf").open("w") as f:
        for r in pins:
            n = r["signal"]
            print(f'LOCATE COMP "{n}" SITE "{r["ball"]}";', file=f)
            print(f'IOBUF PORT "{n}" IO_TYPE=LVCMOS33 PULLMODE=NONE;', file=f)
        print('FREQUENCY PORT "CLK_50M" 50.0 MHz;', file=f)


def verify_tristates(target, top, prefix, count):
    # Yosys warns about limited internal tri-state support. Ensure each
    # external PAR pin really maps to a bidirectional pad with a T control.
    module = json.loads((BUILD / f"{target}.json").read_text())["modules"][top]
    tbuf = [cell["connections"] for cell in module["cells"].values()
            if cell["type"] == "$_TBUF_"]
    enables = {pin["E"][0] for pin in tbuf}
    pads = {bit for name,port in module["ports"].items() for bit in port["bits"]
            if name.startswith(prefix) and port["direction"] == "inout"}
    check(len(tbuf) == len(pads) == count and {pin["Y"][0] for pin in tbuf} == pads,
          "missing tri-state driver")
    check(len(enables) == 1 and all(isinstance(e, int) for e in enables), "shared TX enable")
    routed = json.loads((BUILD / f"{target}.packed.json").read_text())["modules"]["top"]
    bidir = [c for c in routed["cells"].values()
             if c["type"] == "TRELLIS_IO" and c["parameters"]["DIR"] == "BIDIR"]
    check(len(bidir) == count and all(c["connections"][key] for c in bidir for key in ("I","O","T")),
          "expected all bus ports in bidirectional I/O cells")
    print(f"{target}: {count}/{count} tri-state drivers and routed BIDIR pads")


def verify(name):
    config = (BUILD / f"{name}.config").read_text().splitlines()
    check(".device LFE5U-25F" in config and ".comment Part: LFE5U-25F-6CABGA381" in config,
          "device, speed or package mismatch")
    rpt = json.loads((BUILD / f"{name}.report.json").read_text())
    pin_count = {"heartbeat": 4, "fit": 184, "parlio": 11, "sdram": 43, "adc": 15}[name]
    io = rpt["utilization"]["TRELLIS_IO"]
    check(io["available"] == 197 and io["used"] == pin_count, io)
    check(rpt["utilization"]["DCCA"]["used"] >= 1, "no global clock buffer")
    check(len(rpt["fmax"]) == 1, "single clock expected")
    net, timing = next(iter(rpt["fmax"].items()))
    fmax = timing["achieved"]
    check("CLK_50M" in net and timing["constraint"] == 50 and fmax >= 50, timing)
    print(f"{name} PASS | LFE5U-25F-6CABGA381 | {pin_count}/197 I/O | "
          f"{net} 50 MHz | estimated Fmax {fmax:.2f} MHz")
    if name == "parlio":
        verify_tristates(name, "parlio_demo", "PAR_", 10)
    if name == "sdram":
        verify_tristates(name, "sdram_bist", "SDRAM_DQ", 16)
    if name in ("heartbeat", "parlio", "sdram", "adc"):
        length = (BUILD / f"{name}.bit").stat().st_size
        check(length > 0, "empty bitstream")
        print(f"{name}.bit {length} bytes")


if __name__ == "__main__":
    if sys.argv[1:] == ["generate"]:
        generate()
    elif len(sys.argv) == 3 and sys.argv[1] == "verify":
        verify(sys.argv[2])
    else:
        sys.exit("Usage: check_fit.py generate | verify {heartbeat|fit|parlio|sdram|adc}")
