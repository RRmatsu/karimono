#!/usr/bin/env python3
"""Validate TI Hall-sensor orderable part numbers used by the hardware baseline."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXPECTED_A3 = "DRV5055A3QDBZR"
EXPECTED_A4 = "DRV5055A4QDBZR"

with (ROOT / "hardware" / "bom-candidate.csv").open(encoding="utf-8", newline="") as f:
    bom = list(csv.DictReader(f))

sensor_rows = [row for row in bom if row["ref"] == "U6-U52"]
assert len(sensor_rows) == 1, "Expected exactly one U6-U52 Hall-sensor BOM row"
assert sensor_rows[0]["candidate_mpn"] == EXPECTED_A3, (
    f"Hall sensor BOM must use TI orderable part {EXPECTED_A3}, "
    f"got {sensor_rows[0]['candidate_mpn']}"
)

for filename in (
    "hardware/netlist-connection-plan.csv",
    "hardware/one-key-hall-sensor-evaluation-circuit.md",
    "hardware/ic-pinout-reference.md",
):
    content = (ROOT / filename).read_text(encoding="utf-8")
    assert EXPECTED_A3 in content, f"{filename} does not identify {EXPECTED_A3}"
    assert "DRV5055A3DBZR" not in content, (
        f"{filename} contains the incomplete/non-orderable string DRV5055A3DBZR"
    )

fitment = (ROOT / "hardware" / "ks20u-fitment-review.md").read_text(encoding="utf-8")
assert EXPECTED_A3 in fitment, "Fitment review missing exact A3 orderable part"
assert EXPECTED_A4 in fitment, "Fitment review missing exact A4 comparison part"

print("Hall-sensor orderable part-number validation: PASS")
