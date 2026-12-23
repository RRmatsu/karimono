#!/usr/bin/env python3
"""9キー試作の1U格子配置とセンサー参照の整合性を検証する。"""
import csv
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "hardware" / "9key-prototype-placement.csv"
with path.open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
assert len(rows) == 9
assert {r["key_id"] for r in rows} == {"7","8","9","4","5","6","1","2","3"}
for r in rows:
    col, row = int(r["column"]), int(r["row"])
    assert r["pitch_mm"] == "19.05"
    assert abs(float(r["switch_center_x_mm"]) - (9.525 + 19.05 * col)) < 1e-6
    assert abs(float(r["switch_center_y_mm"]) - (9.525 + 19.05 * row)) < 1e-6
    assert r["switch_ref"] == f"SW{1 + row*3 + col}"
    assert r["sensor_ref"] == f"U{1 + row*3 + col}"
assert next(r for r in rows if r["key_id"] == "5")["switch_center_x_mm"] == "28.575"
assert next(r for r in rows if r["key_id"] == "5")["switch_center_y_mm"] == "28.575"
print("9-key prototype placement validation: PASS")
