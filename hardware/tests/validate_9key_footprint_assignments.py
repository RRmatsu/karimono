#!/usr/bin/env python3
"""メーカーのパッケージ図面とKiCadフットプリント割当の整合性を検査する。"""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
with (ROOT / "hardware/9key-prototype-footprint-assignment.csv").open(
    newline="", encoding="utf-8"
) as f:
    rows = {row["reference"]: row for row in csv.DictReader(f)}

expected = {
    "U1-U9": "Package_TO_SOT_SMD:SOT-23",
    "U10-U12": "Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm",
    "U13": "Package_TO_SOT_SMD:SOT-363_SC-70-6",
}
for ref, footprint in expected.items():
    assert rows[ref]["kicad_footprint_candidate"] == footprint, (ref, rows[ref])
    assert "対応確認済み" in rows[ref]["assignment_status"], (ref, rows[ref])

symbol_lib = (ROOT / "hardware/schematic/karimono_9key.kicad_sym").read_text(encoding="utf-8")
schematic = (ROOT / "hardware/schematic/karimono-9key-sensor-mux.kicad_sch").read_text(encoding="utf-8")

assert '(property "Footprint" "Package_TO_SOT_SMD:SOT-23"' in symbol_lib
assert '(property "Footprint" "Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm"' in symbol_lib
assert '(property "Footprint" "Package_TO_SOT_SMD:SOT-363_SC-70-6"' in symbol_lib

for ref in ("U10", "U11", "U12"):
    match = re.search(
        rf'\(property "Reference" "{ref}"[\s\S]*?\(property "Footprint" "([^"]+)"',
        schematic,
    )
    assert match and match.group(1) == expected["U10-U12"], (ref, match.group(1) if match else None)

match = re.search(
    r'\(property "Reference" "U13"[\s\S]*?\(property "Footprint" "([^"]+)"',
    schematic,
)
assert match and match.group(1) == expected["U13"], match.group(1) if match else None

print("9キー試作フットプリント割当検証: PASS")
