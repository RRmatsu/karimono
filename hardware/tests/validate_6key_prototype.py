#!/usr/bin/env python3
"""Validate the six-key prototype assignment against its connection table."""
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
    "Q": ("U18", "U3", "4", "5", "26", "ADC0", "1.5"),
    "W": ("U19", "U4", "4", "5", "27", "ADC1", "2.5"),
    "E": ("U20", "U5", "4", "5", "28", "ADC2", "3.5"),
    "R": ("U21", "U3", "5", "4", "26", "ADC0", "4.5"),
    "T": ("U22", "U4", "5", "4", "27", "ADC1", "5.5"),
    "Y": ("U23", "U5", "5", "4", "28", "ADC2", "6.5"),
}
assert len(assignment) == 6, f"expected 6 keys, got {len(assignment)}"
assert {row["key_id"] for row in assignment} == set(expected)

for row in assignment:
    key = row["key_id"]
    sensor, mux, channel, mux_pin, gpio, adc, x = expected[key]
    assert row["sensor_ref"] == sensor, key
    assert row["mux_ref"] == mux, key
    assert row["mux_channel"] == channel, key
    assert row["mux_input_pin"] == mux_pin, key
    assert row["adc_gpio"] == gpio and row["adc_channel"] == adc, key
    assert row["x_u"] == x and row["y_u"] == "2", key
    assert row["sensor_mpn"] == "DRV5055A3QDBZR", key

connections = {
    (r["source_ref"], r["source_pin"], r["net"], r["destination_ref"], r["destination_pin"])
    for r in netlist
}
for row in assignment:
    key = row["key_id"]
    sensor, mux, channel, mux_pin, gpio, adc, _ = expected[key]
    assert (sensor, "2 OUT", f"{key}_SENSE", mux, f"I{channel} pin {mux_pin}") in connections
    assert (sensor, "1 VCC", "+3V3_SENSOR", "POWER", "+3V3_SENSOR") in connections
    assert (sensor, "3 GND", "GND", "POWER", "GND") in connections

for mux, gpio in (("U3", "26"), ("U4", "27"), ("U5", "28")):
    assert (mux, "1 COMMON", f"MUX{mux[-1]}_SIG", "RP2040", f"GPIO{gpio} ADC{int(gpio)-26}") in connections

for signal, gpio in (("MUX_S0", "2"), ("MUX_S1", "3"), ("MUX_S2", "4"), ("MUX_S3", "5"), ("MUX_EN", "6")):
    row = next(r for r in mcu if r["signal"] == signal)
    assert row["rp2040_gpio"] == gpio, signal

for mux in ("U3", "U4", "U5"):
    for pin, net in (("10 S0", "MUX_S0"), ("11 S1", "MUX_S1"), ("14 S2", "MUX_S2"), ("13 S3", "MUX_S3"), ("15 EN", "MUX_EN")):
        assert any(r["source_ref"] == mux and r["source_pin"] == pin and r["net"] == net for r in netlist), (mux, pin, net)

print("6-key prototype mapping/netlist validation: PASS")
