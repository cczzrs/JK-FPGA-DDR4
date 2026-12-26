"""ISSI IS42S16160J-6BLI. Top view, origin at body centre, +Y down.
Source: https://www.issi.com/WW/pdf/42-45S83200J-16160J.pdf#page=6
"""
import argparse
import csv
import io
from pins import check, ROOT, CSV

MATRIX = {
    "A": "VSS   DQ15  VSSQ  VDDQ DQ0  VDD",
    "B": "DQ14  DQ13  VDDQ  VSSQ DQ2  DQ1",
    "C": "DQ12  DQ11  VSSQ  VDDQ DQ4  DQ3",
    "D": "DQ10  DQ9   VDDQ  VSSQ DQ6  DQ5",
    "E": "DQ8   NC    VSS   VDD  DQML DQ7",
    "F": "DQMH  CLK   CKE   CAS  RAS  WE",
    "G": "A12   A11   A9    BA0  BA1  CS",
    "H": "A8    A7    A6    A0   A1   A10",
    "J": "VSS   A5    A4    A3   A2   VDD",
}


def render():
    out = io.StringIO()
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(["ball","pin","signal","x_mm","y_mm","role"])
    nets = []
    for row, (name, labels) in enumerate(MATRIX.items()):
        check(len(labels.split()) == 6, name)
        for col, pin in zip((1,2,3,7,8,9), labels.split()):
            if pin in ("VDD","VDDQ"):
                role, net = "POWER", "FPGA_3V3"
            elif pin in ("VSS","VSSQ"):
                role, net = "POWER", "GND"
            elif pin == "NC":
                role, net = "NC", ""
            else:
                fn = {"DQML":"DQM0","DQMH":"DQM1"}.get(pin, pin)
                role = "SDRAM"
                net = "SDRAM_" + fn + ("_N" if pin in ("WE","CAS","RAS","CS") else "")
                nets.append(net)
            writer.writerow([name+str(col),pin,net,f"{0.8*(col-5):.1f}",f"{0.8*(row-4):.1f}",role])
    with CSV.open() as f:
        fpga = [r["signal"] for r in csv.DictReader(f) if r["role"] == "SDRAM"]
    check(len(nets) == len(set(nets)) == 39 and sorted(fpga) == sorted(nets), "SDRAM signal mismatch")
    return out.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    path = ROOT / "sdram_pins.csv"
    table = render()
    if args.write:
        path.write_text(table)
    check(path.read_text() == table, "unexpected U3 mapping")
    print("U3: 54 sites, 39 SDRAM signals matched to U1")
