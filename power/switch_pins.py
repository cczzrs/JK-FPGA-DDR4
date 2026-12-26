"""Map candidate switch pins to schematic labels. Not a routed netlist."""
import csv
import io


def pin_table(rows):
    f = io.StringIO()
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["ref", "pad", "pin", "net", "condition", "weak_pullup_to"])
    # TI TMUX1574 data sheet p. 4, UQFN column, (D, SxA, SxB).
    uqfn = [(2, 16, 1), (5, 3, 4), (7, 9, 8), (10, 12, 11)]
    for row in rows:
        ref, group = row["ref"], row["group"]
        vdd, en = row["oe_pullup"], row["enable_when"]
        sel = "BASE_ID" if row["select"] == "BASE_ID" else "GND"
        oe = ref + "_OE_N"
        if group == "usb_hs":
            # TI TS3USB30E p. 3 UQFN column. S=0 selects D1, S=1 selects D2.
            pins = {1: ("D1+", "LOCAL_USB_DP"), 2: ("D2+", "EDGE_USB_DP"),
                    3: ("D+", "USB_DP"), 4: ("GND", "GND"), 5: ("D-", "USB_DM"),
                    6: ("D2-", "EDGE_USB_DM"), 7: ("D1-", "LOCAL_USB_DM"),
                    8: ("OE#", oe), 9: ("VCC", vdd), 10: ("S", sel)}
        else:
            pins = {6: ("GND", "GND"), 13: ("EN#", oe), 14: ("VDD", vdd), 15: ("SEL", sel)}
            channels = row["channels"].split()
            for idx, (d, a, b) in enumerate(uqfn, 1):
                common = local = carrier = "GND"
                if idx <= len(channels):
                    sig = channels[idx - 1]
                    if sel == "BASE_ID":
                        common, local, carrier = sig, "LOCAL_" + sig, "EDGE_" + sig
                        if group == "jtag":
                            local = sig.replace("FPGA_", "ESP_JTAG_")
                    elif group == "parlio":
                        common, local = "ESP_" + sig, "FPGA_" + sig
                    elif group == "fpga_input":
                        common, local = "FPGA_" + sig, sig
                    elif group in ("esp_input", "tf"):
                        common, local = "ESP_" + sig, sig
                    else:
                        raise ValueError(group)
                pins[d] = (f"D{idx}", common)
                pins[a] = (f"S{idx}A", local)
                pins[b] = (f"S{idx}B", carrier)
        if sorted(pins) != list(range(1, 11 if group == "usb_hs" else 17)):
            raise ValueError("Invalid pin numbers: " + ref)
        for pad, (pin, net) in sorted(pins.items()):
            w.writerow([ref, pad, pin, net, en if net == oe else "", vdd if net == oe else ""])
    return f.getvalue()
