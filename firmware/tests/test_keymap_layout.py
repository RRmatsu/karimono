import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

with (ROOT / "docs" / "key-layout-draft.csv").open(encoding="utf-8", newline="") as f:
    layout = [row for row in csv.DictReader(f) if row["kind"] == "key"]

with (ROOT / "hardware" / "sensor-mux-assignment.csv").open(encoding="utf-8", newline="") as f:
    scan = [row["key_id"] for row in csv.DictReader(f)]

source = (ROOT / "firmware" / "src" / "keymap.c").read_text(encoding="utf-8")
usage_match = re.search(
    r"static const uint8_t default_usages\[KARIMONO_KEY_COUNT\] = \{([\s\S]*?)\};",
    source,
)
assert usage_match, "default keymap usage table not found"
usages = [int(value, 16) for value in re.findall(r"0x[0-9a-fA-F]+", usage_match.group(1))]

modifier_match = re.search(
    r"static const uint8_t default_modifiers\[KARIMONO_KEY_COUNT\] = \{([\s\S]*?)\};",
    source,
)
assert modifier_match, "default keymap modifier table not found"
modifiers = [0] * len(layout)
for index, symbol in re.findall(r"\[(\d+)\]\s*=\s*(HID_MOD_[A-Z]+)", modifier_match.group(1)):
    modifier_values = {
        "HID_MOD_LCTRL": 0x01,
        "HID_MOD_LSHIFT": 0x02,
        "HID_MOD_LALT": 0x04,
        "HID_MOD_LGUI": 0x08,
    }
    modifiers[int(index)] = modifier_values[symbol]

expected_usage = {
    "ESC": 0x29, "TAB": 0x2B, "CAPS": 0x39, "ENTER": 0x28, "SPACE": 0x2C,
    "N1": 0x1E, "N2": 0x1F, "N3": 0x20, "N4": 0x21, "N5": 0x22,
    "N6": 0x23, "N7": 0x24, "N8": 0x25, "N9": 0x26, "N0": 0x27,
}
for letter, usage in zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", range(0x04, 0x1E)):
    expected_usage[letter] = usage

expected_modifier = {
    "LSHIFT": 0x02,
    "LCTRL": 0x01,
    "LWIN": 0x08,
    "LALT": 0x04,
}
for key_id in ("LSHIFT", "LCTRL", "LWIN", "LALT", "RIGHT1", "RIGHT2"):
    expected_usage[key_id] = 0

assert len(layout) == 47, f"Expected 47 layout keys, got {len(layout)}"
assert [row["id"] for row in layout] == scan, "MUX scan order differs from layout CSV"
assert len(usages) == len(layout), f"Keymap has {len(usages)} entries for {len(layout)} layout keys"
assert len(modifiers) == len(layout), f"Modifier table has {len(modifiers)} entries"

for index, row in enumerate(layout):
    key_id = row["id"]
    assert key_id in expected_usage, f"No expected HID usage defined for {key_id}"
    assert usages[index] == expected_usage[key_id], (
        f"{key_id} at key index {index}: expected usage 0x{expected_usage[key_id]:02X}, "
        f"got 0x{usages[index]:02X}"
    )
    assert modifiers[index] == expected_modifier.get(key_id, 0), (
        f"{key_id} at key index {index}: unexpected modifier 0x{modifiers[index]:02X}"
    )

print("Keymap/layout tests: PASS (47/47, HID usages and modifiers match)")
