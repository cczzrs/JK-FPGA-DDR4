"""Check both stage-1 ESP-IDF builds offline. Never opens a serial device."""
import argparse
import csv
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent


def require(condition, why):
    if not condition:
        raise ValueError(why)


def read_partitions():
    entries = {}
    end = 0x9000  # First free sector after the S31 partition table
    with (ROOT / "partitions.csv").open(encoding="utf-8", newline="") as f:
        for fields in csv.reader(f, skipinitialspace=True):
            if not fields or fields[0].startswith("#"):
                continue
            name, kind, subtype, start, size, _ = fields
            offset, count = int(start, 0), int(size, 0)
            require(name not in entries and count > 0 and offset >= end, f"overlap: {name}")
            require(offset % (0x10000 if kind == "app" else 4096) == 0, f"alignment: {name}")
            end = offset + count
            require(end <= 16 * 1024 * 1024, f"outside module flash: {name}")
            entries[name] = (kind, subtype, offset, count)
    return entries


def check_build(role, parts, *, echo=False):
    build = ROOT / ("build-echo" if echo else f"build-{role}")
    settings = json.loads((build / "config/sdkconfig.json").read_text())
    require(settings["JK_PARLIO_ECHO"] == echo, f"unexpected echo setting in {build.name}")
    if echo:
        require(settings["FREERTOS_HZ"] == 1000, "echo requires a 1 ms tick")
    require(settings["BOOTLOADER_APP_TEST"] and settings["BOOTLOADER_APP_TEST_PIN_LOW"]
            and settings["BOOTLOADER_NUM_PIN_APP_TEST"] == 3, "expected GPIO3 test boot")
    require(settings["ESP_CONSOLE_UART_NUM"] == 0, "expected UART0")
    metadata = json.loads((build / "flasher_args.json").read_text())
    name = f"jk_s31_{role}.bin"
    kind, subtype, offset, capacity = parts[role]
    require((kind, subtype) == ("app", "factory" if role == "user" else "test"), role)
    require(metadata["extra_esptool_args"]["chip"] == "esp32s31", "unexpected target")
    require(metadata["flash_settings"]["flash_size"] == "16MB", "unexpected flash size")
    expected = {
        0x2000: "bootloader/bootloader.bin",
        0x8000: "partition_table/partition-table.bin",
        offset: name,
    }
    files = {int(k, 0): v for k, v in metadata["flash_files"].items()}
    require(files == expected, f"{role} flash map: {files}")
    for filename in ("flash_args", "app-flash_args"):
        lines = (build / filename).read_text().splitlines()
        actual = [(int(addr, 0), file) for addr, file in
                  (line.split() for line in lines if line.startswith("0x"))]
        wanted = [(offset, name)] if filename == "app-flash_args" else sorted(expected.items())
        require(sorted(actual) == wanted, f"unexpected {role}/{filename}: {actual}")
    require((build / files[0x2000]).stat().st_size <= 0x6000, "bootloader overlaps partition table")
    table = (build / files[0x8000]).read_bytes()
    for index, (label, (_, _, start, size)) in enumerate(parts.items()):
        magic, ptype, sub, addr, length, field = struct.unpack_from("<HBBII16s", table, 32 * index)
        require((magic, addr, length, field.rstrip(b"\0").decode()) ==
                (0x50AA, start, size, label), f"generated partition differs: {label}")
        if label == role:
            require((ptype, sub) == (0, 0 if role == "user" else 0x20), "wrong app subtype")
    image = (build / name).read_bytes()
    require(0 < len(image) <= capacity, f"{role} exceeds its partition")
    require(image[0] == 0xE9 and int.from_bytes(image[12:14], "little") == 32, "not ESP32-S31")
    # ESP-IDF app descriptor starts after the image and first segment headers.
    require(image[80:112].rstrip(b"\0") == name.removesuffix(".bin").encode(), "wrong image")
    print(f"{build.name}: ESP32-S31, {len(image)}/{capacity} bytes, offset {offset:#x}")
    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--echo", action="store_true", help="also verify the optional loopback")
    args = parser.parse_args()
    partitions = read_partitions()
    user = check_build("user", partitions)
    programmer = check_build("programmer", partitions)
    require(user == programmer, "partition tables differ")
    print("Two matching partition tables and distinct flash destinations verified.")
    if args.echo:
        require(user == check_build("user", partitions, echo=True), "echo table differs")
