import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

with (ROOT / "docs" / "key-layout-draft.csv").open(encoding="utf-8", newline="") as f:
    layout = [row["id"] for row in csv.DictReader(f) if row["kind"] == "key"]

with (ROOT / "hardware" / "sensor-mux-assignment.csv").open(encoding="utf-8", newline="") as f:
    scan = [row["key_id"] for row in csv.DictReader(f)]

source = (ROOT / "firmware" / "src" / "keymap.c").read_text(encoding="utf-8")
match = re.search(
    r"static const uint8_t default_usages\[KARIMONO_KEY_COUNT\] = \{([\s\S]*?)\};",
    source,
)
assert match, "keymap usage table not found"
usages = re.findall(r"0x[0-9a-fA-F]+", match.group(1))

assert len(layout) == 47, f"Expected 47 layout keys, got {len(layout)}"
assert scan == layout, "MUX scan order differs from layout CSV"
assert len(usages) == len(layout), (
    f"Keymap has {len(usages)} entries for {len(layout)} layout keys"
)
assert " [32] = HID_MOD_LSHIFT" in source
assert " [41] = HID_MOD_LCTRL" in source
assert " [42] = HID_MOD_LGUI" in source
assert " [43] = HID_MOD_LALT" in source

print("Keymap/layout tests: PASS (47/47)")
