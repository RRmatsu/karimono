#!/usr/bin/env python3
"""9キー3x3テンキー試作の配置・割当・ネットリスト整合性を検証する。"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def read_csv(path):
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))

assignment = read_csv(ROOT / "hardware/6key-prototype-key-mux-assignment.csv")
netlist = read_csv(ROOT / "hardware/6key-prototype-netlist.csv")
mcu = read_csv(ROOT / "hardware/mcu-pin-assignment.csv")

expected = {
    "7": ("U1", "U10", "0", "9", "26", "ADC0", "0", "0"),
    "8": ("U2", "U11", "0", "9", "27", "ADC1", "1", "0"),
    "9": ("U3", "U12", "0", "9", "28", "ADC2", "2", "0"),
    "4": ("U4", "U10", "1", "8", "26", "ADC0", "0", "1"),
    "5": ("U5", "U11", "1", "8", "27", "ADC1", "1", "1"),
    "6": ("U6", "U12", "1", "8", "28", "ADC2", "2", "1"),
    "1": ("U7", "U10", "2", "7", "26", "ADC0", "0", "2"),
    "2": ("U8", "U11", "2", "7", "27", "ADC1", "1", "2"),
    "3": ("U9", "U12", "2", "7", "28", "ADC2", "2", "2"),
}
assert len(assignment) == 9, f"expected 9 keys, got {len(assignment)}"
assert {row["key_id"] for row in assignment} == set(expected)
for row in assignment:
    key = row["key_id"]
    sensor, mux, channel, mux_pin, gpio, adc, x, y = expected[key]
    assert row["sensor_ref"] == sensor, key
    assert row["mux_ref"] == mux and row["mux_channel"] == channel, key
    assert row["mux_input_pin"] == mux_pin, key
    assert row["adc_gpio"] == gpio and row["adc_channel"] == adc, key
    assert row["x_u"] == x and row["y_u"] == y, key
    assert row["width_u"] == "1" and row["height_u"] == "1", key
    assert row["sensor_mpn"] == "DRV5055A3QDBZR", key

connections = {(r["source_ref"], r["source_pin"], r["net"], r["destination_ref"], r["destination_pin"]) for r in netlist}
for key, (sensor, mux, channel, pin, _, _, _, _) in expected.items():
    assert (sensor, "2 OUT", f"KEY{key}_SENSE", mux, f"I{channel} pin {pin}") in connections
    assert (sensor, "1 VCC", "+3V3_SENSOR", "POWER", "+3V3_SENSOR") in connections
    assert (sensor, "3 GND", "GND", "POWER", "GND") in connections

for mux, gpio, adc in (("U10", "26", "ADC0"), ("U11", "27", "ADC1"), ("U12", "28", "ADC2")):
    assert (mux, "1 COMMON", f"MUX{mux[1:]}_SIG", "RP2040", f"GPIO{gpio} {adc}") in connections
    for pin, net, g in (("10 S0", "MUX_S0", "2"), ("11 S1", "MUX_S1", "3"), ("14 S2", "MUX_S2", "4"), ("13 S3", "MUX_S3", "5"), ("15 EN", "MUX_EN", "6")):
        assert (mux, pin, net, "RP2040", f"GPIO{g}") in connections
    assert (mux, "24 VCC", "+3V3", "POWER", "+3V3") in connections
    assert (mux, "12 GND", "GND", "POWER", "GND") in connections

for signal, gpio in (("MUX_S0", "2"), ("MUX_S1", "3"), ("MUX_S2", "4"), ("MUX_S3", "5"), ("MUX_EN", "6"), ("SENSOR_PWR_EN", "8")):
    row = next(r for r in mcu if r["signal"] == signal)
    assert row["rp2040_gpio"] == gpio, signal

assert ("U13", "1 IN", "+3V3", "POWER", "+3V3") in connections
assert ("U13", "2 GND", "GND", "POWER", "GND") in connections
assert ("U13", "3 ON", "SENSOR_PWR_EN", "RP2040", "GPIO8") in connections
assert ("U13", "4 NC", "NC", "NC", "NC") in connections
assert ("U13", "5 QOD", "+3V3_SENSOR", "U13", "6 OUT") in connections
assert ("U13", "6 OUT", "+3V3_SENSOR", "POWER", "+3V3_SENSOR") in connections
print("9-key 3x3 keypad assignment/netlist validation: PASS")
