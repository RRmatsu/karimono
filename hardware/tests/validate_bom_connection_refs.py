#!/usr/bin/env python3
"""Check that every referenced physical component exists in the candidate BOM."""
import csv
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def read_csv(path):
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))

def expand_ref_token(token):
    token = token.strip()
    match = re.fullmatch(r"([A-Za-z]+)(\d+)-([A-Za-z]+)?(\d+)", token)
    if match and (match.group(3) is None or match.group(3) == match.group(1)):
        prefix, first, _, last = match.groups()
        return {f"{prefix}{n}" for n in range(int(first), int(last) + 1)}
    return {part.strip() for part in token.split("/") if part.strip()}

bom_rows = read_csv(ROOT / "hardware" / "bom-candidate.csv")
bom_refs = set()
for row in bom_rows:
    bom_refs |= {ref.upper() for ref in expand_ref_token(row["ref"])}

connection_files = [
    ROOT / "hardware" / "mcu-connection-plan.csv",
    ROOT / "hardware" / "sensor-power-connection-plan.csv",
    ROOT / "hardware" / "netlist-connection-plan.csv",
]
used_refs = set()
for path in connection_files:
    for row in read_csv(path):
        for column in ("source_ref", "destination_ref"):
            ref = row[column].strip()
            if ref in {"POWER", "RP2040"}:
                if ref == "RP2040":
                    used_refs.add("U1")
                continue
            used_refs.add(ref.upper())

missing = sorted(ref for ref in used_refs if ref not in bom_refs)
assert not missing, "Connection-plan components missing from BOM: " + ", ".join(missing)
print(f"BOM/reference validation: PASS ({len(used_refs)} referenced components)")
