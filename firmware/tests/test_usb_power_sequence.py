from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
main = (ROOT / "firmware" / "src" / "main.c").read_text(encoding="utf-8")
usb = (ROOT / "firmware" / "src" / "usb_descriptors.c").read_text(encoding="utf-8")
scan = (ROOT / "firmware" / "src" / "sensor_scan.c").read_text(encoding="utf-8")
cmake = (ROOT / "firmware" / "CMakeLists.txt").read_text(encoding="utf-8")
pins = (ROOT / "hardware" / "mcu-pin-assignment.csv").read_text(encoding="utf-8")
power_plan = (ROOT / "hardware" / "sensor-power-connection-plan.csv").read_text(encoding="utf-8")

assert "usb_hid_is_mounted()" in main
assert "sensor_power_set_enabled(true)" in main
assert "sensor_scan_enable(true)" in main
assert "sensor_power_set_enabled(false)" in main
assert "sensor_scan_enable(false)" in main
assert "        500\n    )" in usb, "USB configuration must request 500mA after enumeration"
assert "src/sensor_power.c" in cmake
assert "gpio_put(PIN_MUX_EN, 1);" in scan, "MUX must start disabled"
assert "SENSOR_PWR_EN,8,11" in pins, "GPIO8/QFN pin 11 must control the load switch"
assert "TPS22918DBVR" in power_plan

print("USB power sequencing tests: PASS")
