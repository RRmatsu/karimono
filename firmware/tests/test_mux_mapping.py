import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT / "hardware" / "sensor-mux-assignment.csv"
SOURCE_PATH = ROOT / "firmware" / "src" / "sensor_scan.c"

with CSV_PATH.open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))

source = SOURCE_PATH.read_text(encoding="utf-8")
routes = [
    (int(mux), int(channel), int(adc))
    for mux, channel, adc in re.findall(
        r"\{\s*([012])\s*,\s*(\d+)\s*,\s*([012])\s*\}", source
    )
]

expected = [
    (
        int(row["mux"].replace("MUX", "")) - 1,
        int(row["channel"]),
        int(row["adc"].replace("ADC", "")),
    )
    for row in rows
]

assert len(rows) == 47, f"Expected 47 key assignments, got {len(rows)}"
assert len(routes) == 47, f"Expected 47 firmware routes, got {len(routes)}"
assert routes == expected, "Firmware route order differs from the authoritative CSV"
assert len({row["key_id"] for row in rows}) == 47, "Duplicate key IDs"
assert len({(row["mux"], row["channel"]) for row in rows}) == 47, "Duplicate MUX channel"
print("MUX mapping tests: PASS (47/47)")
