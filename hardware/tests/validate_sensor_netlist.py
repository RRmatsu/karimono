#!/usr/bin/env python3
"""Validate the generated sensor/MUX connectivity draft against its source CSV."""
import csv
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
assignment = ROOT / "hardware" / "sensor-mux-assignment.csv"
netlist = ROOT / "hardware" / "karimono-sensor-netlist.xml"

with assignment.open(encoding="utf-8", newline="") as f:
    rows = list(csv.DictReader(f))

tree = ET.parse(netlist)
root = tree.getroot()
components = {c.attrib["ref"]: c for c in root.findall("./components/comp")}
nets = {n.attrib["name"]: n for n in root.findall("./nets/net")}

assert len(rows) == 47, f"Expected 47 sensor assignments, got {len(rows)}"
assert all(f"U{i}" in components for i in range(6, 53)), "Missing Hall sensor component"
assert all(ref in components for ref in ("U1", "U3", "U4", "U5"))

for row in rows:
    index = int(row["key_id"] == "")  # key_id must be present
    assert row["key_id"], f"Missing key_id at row {index}"
    sensor_ref = f"U{6 + rows.index(row)}"
    sense_net = f'{row["key_id"]}_SENSE'
    assert sense_net in nets, f"Missing net {sense_net}"
    nodes = {
        (node.attrib["ref"], node.attrib["pin"])
        for node in nets[sense_net].findall("node")
    }
    assert (sensor_ref, "2") in nodes, f"{sensor_ref}.2 not connected to {sense_net}"

    mux_ref = f'U{int(row["mux"][-1]) + 2}'
    channel = int(row["channel"])
    mux_pin = str(9 - channel) if channel <= 7 else str(31 - channel)
    assert (mux_ref, mux_pin) in nodes, (
        f"{sense_net} missing {mux_ref} channel {channel} pin {mux_pin}"
    )

for mux_ref, pin in (("U3", "4"), ("U3", "5"), ("U3", "6"), ("U3", "7"), ("U3", "8"),
                     ("U4", "4"), ("U5", "4")):
    assert any((node.attrib["ref"], node.attrib["pin"]) == (mux_ref, pin)
               for net in nets.values() for node in net.findall("node")), (
        f"Missing MUX address/enable pin {mux_ref}.{pin}"
    )

assert len(nets) >= 50, f"Unexpectedly few nets: {len(nets)}"
print(f"Sensor netlist validation: PASS ({len(rows)} keys, {len(nets)} nets)")
