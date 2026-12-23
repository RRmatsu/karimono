#!/usr/bin/env python3
"""Pico 40ピン物理番号と9キー論理GPIO割当の整合性を検証する。"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "hardware/schematic/9key-pico-physical-pin-map.csv"
with path.open(encoding="utf-8-sig", newline="") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 40, f"Pico物理ピン数不一致: {len(rows)}"
by_pin = {int(r["pico_physical_pin"]): r for r in rows}
assert set(by_pin) == set(range(1, 41)), "物理ピン番号が1〜40で揃っていません"

expected = {
    4: ("GP2", "MUX_S0"),
    5: ("GP3", "MUX_S1"),
    6: ("GP4", "MUX_S2"),
    7: ("GP5", "MUX_S3"),
    9: ("GP6", "MUX_EN"),
    11: ("GP8", "SENSOR_PWR_EN"),
    31: ("GP26 / ADC0", "ADC0_GPIO26"),
    32: ("GP27 / ADC1", "ADC1_GPIO27"),
    34: ("GP28 / ADC2", "ADC2_GPIO28"),
    36: ("3V3(OUT)", "3V3"),
}
for pin, (signal, net) in expected.items():
    row = by_pin[pin]
    assert row["pico_signal"] == signal, (pin, row)
    assert row["karimono_net"] == net, (pin, row)
for pin in (3, 8, 13, 18, 23, 28, 33, 38):
    assert by_pin[pin]["pico_signal"] == "GND", (pin, by_pin[pin])
assert by_pin[40]["pico_signal"] == "VBUS"
assert by_pin[39]["pico_signal"] == "VSYS"
assert by_pin[37]["pico_signal"] == "3V3_EN"
assert by_pin[35]["pico_signal"] == "ADC_VREF"
print("Pico 40ピン物理割当検証: PASS")
