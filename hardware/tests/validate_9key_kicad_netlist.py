#!/usr/bin/env python3
"""KiCad CLIが生成したXMLネットリストの実配線接続を検証する。"""
import sys
import xml.etree.ElementTree as ET

root = ET.parse(sys.argv[1]).getroot()
nets = {}
for net in root.findall("./nets/net"):
    nets[net.attrib["name"]] = {
        (node.attrib["ref"], node.attrib["pin"])
        for node in net.findall("node")
    }

def require(net, *nodes):
    actual = nets.get(net, set())
    for node in nodes:
        assert node in actual, f"{net}: node {node} missing; got {sorted(actual)}"

key_map = {
    7: ("U1", "U10", "9"),
    8: ("U2", "U11", "9"),
    9: ("U3", "U12", "9"),
    4: ("U4", "U10", "8"),
    5: ("U5", "U11", "8"),
    6: ("U6", "U12", "8"),
    1: ("U7", "U10", "7"),
    2: ("U8", "U11", "7"),
    3: ("U9", "U12", "7"),
}
for key, (sensor, mux, mux_pin) in key_map.items():
    require(f"KEY{key}_SENSE", (sensor, "2"), (mux, mux_pin))

for mux, adc, pico_pin in (("U10", "ADC0_GPIO26", "31"), ("U11", "ADC1_GPIO27", "32"), ("U12", "ADC2_GPIO28", "34")):
    require(adc, ("MOD1", pico_pin))
    
    require(adc, (mux, "1"), ("J1", str({"ADC0_GPIO26":9,"ADC1_GPIO27":10,"ADC2_GPIO28":11}[adc])))
for pin, net, pico_pin in (("10", "MUX_S0", "4"), ("11", "MUX_S1", "5"), ("14", "MUX_S2", "6"), ("13", "MUX_S3", "7"), ("15", "MUX_EN", "9")):
    require(net, ("MOD1", pico_pin))
    
    require(net, ("U10", pin), ("U11", pin), ("U12", pin), ("J1", str({"10":"3","11":"4","14":"5","13":"6","15":"7"}[pin])))
require("MUX_EN", ("R1", "2"), ("J1", "7"))
require("SENSOR_PWR_EN", ("U13", "3"), ("J1", "8"), ("MOD1", "11"))
require("+3V3", ("MOD1", "36"))
for pin in ("3", "8", "13", "18", "23", "28", "33", "38"):
    require("GND", ("MOD1", pin))
require("+3V3_SENSOR", ("U13", "5"), ("U13", "6"), ("C14", "1"))
require("+3V3", ("U13", "1"), ("U10", "24"), ("U11", "24"), ("U12", "24"), ("R1", "1"), ("J1", "1"))
require("GND", ("U13", "2"), ("U10", "12"), ("U11", "12"), ("U12", "12"), ("J1", "2"))

for i in range(1, 10):
    require("+3V3_SENSOR", (f"U{i}", "1"), (f"C{i}", "1"))
    require("GND", (f"U{i}", "3"), (f"C{i}", "2"))
for i in range(10, 14):
    require("+3V3", (f"C{i}", "1"))
    require("GND", (f"C{i}", "2"))
require("+3V3_SENSOR", ("C14", "1"))
require("GND", ("C14", "2"))

print(f"KiCad XMLネットリスト接続検証: PASS（{len(nets)} nets）")
