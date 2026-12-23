#!/usr/bin/env python3
"""9キー試作BOMと接続表の主要部品・受動部品数・正式注文型番を検証する。"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
def rows(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))

bom = rows(ROOT / "hardware/9key-prototype-bom.csv")
net = rows(ROOT / "hardware/6key-prototype-netlist.csv")
parts = {r["reference"]: r for r in bom}
required = {
    "SW1-SW9": ("9", "value_or_model", "磁気式スイッチ（磁気式採用方針確認済み）"),
    "U1-U9": ("9", "manufacturer_part_number", "DRV5055A3QDBZR"),
    "U10-U12": ("3", "manufacturer_part_number", "CD74HC4067M96"),
    "U13": ("1", "manufacturer_part_number", "TPS22919DCKR"),
    "C1-C9": ("9", "value_or_model", "100nF"),
    "C10-C12": ("3", "value_or_model", "100nF"),
    "C13": ("1", "value_or_model", "1uF"),
    "C14": ("1", "value_or_model", "4.7uF"),
    "R1": ("1", "value_or_model", "10kΩ"),
}
for ref, (qty, field, expected_value) in required.items():
    assert ref in parts, f"missing BOM reference {ref}"
    assert parts[ref]["quantity"] == qty, f"{ref} quantity mismatch"
    assert parts[ref][field] == expected_value, f"{ref} {field} mismatch"

connections = {(r["source_ref"], r["source_pin"], r["net"], r["destination_ref"], r["destination_pin"]) for r in net}
for i in range(1, 10):
    assert (f"C{i}", "1 ~", "+3V3_SENSOR", "POWER", "+3V3_SENSOR") in connections
    assert (f"C{i}", "2 ~", "GND", "POWER", "GND") in connections
for i in range(10, 13):
    assert (f"C{i}", "1 ~", "+3V3", "POWER", "+3V3") in connections
    assert (f"C{i}", "2 ~", "GND", "POWER", "GND") in connections
assert ("C13", "1 ~", "+3V3", "POWER", "+3V3") in connections
assert ("C13", "2 ~", "GND", "POWER", "GND") in connections
assert ("C14", "1 ~", "+3V3_SENSOR", "POWER", "+3V3_SENSOR") in connections
assert ("C14", "2 ~", "GND", "POWER", "GND") in connections
assert ("R1", "1 ~", "+3V3", "POWER", "+3V3") in connections
assert ("R1", "2 ~", "MUX_EN", "RP2040", "GPIO6") in connections
assert parts["C1-C9"]["manufacturer_part_number"] == "GRM188R72A104KA35D"
assert parts["C10-C12"]["manufacturer_part_number"] == "GRM188R72A104KA35D"
assert parts["C13"]["manufacturer_part_number"] == "C1608X7R1C105K080AC"
assert parts["C14"]["manufacturer_part_number"] == "GRM21BR71A475KE51L"
print("9-key prototype BOM validation: PASS")
