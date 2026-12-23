#!/usr/bin/env python3
"""KiCadシンボルの端子番号・端子名の対応表を検証する。"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "hardware/9key-prototype-symbol-pin-map.csv"
with path.open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))

def pins(kind, mpn):
    return {r["端子番号"]: r["端子名"] for r in rows
            if r["部品種別"] == kind and r["メーカー型番"] == mpn}

hall = pins("Hall", "DRV5055A3QDBZR")
assert hall == {"1": "GND", "2": "VCC", "3": "OUT"}, hall

mux = pins("MUX", "CD74HC4067M96")
expected_mux = {
    "1": "COM", "2": "I7", "3": "I6", "4": "I5", "5": "I4", "6": "I3",
    "7": "I2", "8": "I1", "9": "I0", "10": "S0", "11": "S1", "12": "GND",
    "13": "S3", "14": "S2", "15": "EN", "16": "I15", "17": "I14",
    "18": "I13", "19": "I12", "20": "I11", "21": "I10", "22": "I9",
    "23": "I8", "24": "VCC",
}
assert mux == expected_mux, mux

load = pins("LoadSwitch", "TPS22919DCKR")
assert load == {"1": "IN", "2": "GND", "3": "ON", "4": "NC", "5": "QOD", "6": "OUT"}, load
rp2040 = pins("RP2040_Interface", "RP2040_IO")
assert rp2040 == {"1": "+3V3", "2": "GND", "3": "GPIO2", "4": "GPIO3", "5": "GPIO4", "6": "GPIO5", "7": "GPIO6", "8": "GPIO8", "9": "ADC0", "10": "ADC1", "11": "ADC2"}, rp2040
assert len([r for r in rows if r["部品種別"] == "MUX"]) == 24
print("9キー試作シンボル端子対応検証: PASS")
