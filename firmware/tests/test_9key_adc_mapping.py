#!/usr/bin/env python3
"""9キー試作ネットリストと専用ADCロガーの割当を照合する。"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
assignment_path = ROOT / "hardware" / "6key-prototype-key-mux-assignment.csv"
source_path = ROOT / "firmware" / "src" / "diagnostic_9key_main.c"

with assignment_path.open(newline="", encoding="utf-8") as stream:
    assignment = list(csv.DictReader(stream))
source = source_path.read_text(encoding="utf-8")

match = re.search(
    r"adc_key_index\[ADC_COUNT\]\[MUX_CHANNEL_COUNT\]\s*=\s*\{(.*?)\};",
    source,
    re.S,
)
assert match, "ADC/MUX -> key mapping table is missing"
rows = re.findall(r"\{([^{}]+)\}", match.group(1))
assert len(rows) == 3, f"expected 3 ADC mapping rows, got {len(rows)}"
mapping = []
for row in rows:
    values = [int(value.strip().rstrip("uU")) for value in row.split(",") if value.strip()]
    assert len(values) == 3, f"each ADC row must contain 3 channels: {row}"
    mapping.append(values)

assert len(assignment) == 9
assert {row["key_id"] for row in assignment} == {str(key) for key in range(1, 10)}
for row in assignment:
    key_index = int(row["key_id"]) - 1
    adc_index = int(row["adc_channel"].replace("ADC", ""))
    channel = int(row["mux_channel"])
    assert mapping[adc_index][channel] == key_index, (
        f"key{row['key_id']} mismatch: ADC{adc_index}, channel{channel}"
    )

for required in ("stdio_usb_connected()", "PIN_SENSOR_POWER_EN", "PIN_MUX_EN",
                 "timestamp_us,sequence,key1_raw", "adc_read()"):
    assert required in source, f"logger safety/output requirement missing: {required}"

print("9-key ADC logger mapping validation: PASS")
