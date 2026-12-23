#!/usr/bin/env python3
"""KiCadローカルシンボルライブラリの存在・端子番号を検証する。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
text = (ROOT / "hardware/schematic/karimono_9key.kicad_sym").read_text(encoding="utf-8")

def symbol_block(name):
    match = re.search(r'\(symbol "' + re.escape(name) + r'"', text)
    assert match, f"symbol missing: {name}"
    start = match.start()
    depth = 0
    quoted = False
    escaped = False
    for i in range(start, len(text)):
        ch = text[i]
        if quoted:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = False
            continue
        if ch == '"':
            quoted = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
    raise AssertionError(f"unterminated symbol: {name}")

def pin_numbers(name):
    block = symbol_block(name)
    return set(re.findall(r'\(number "([0-9]+)"', block))

assert pin_numbers("DRV5055A3QDBZR") == {"1", "2", "3"}
assert pin_numbers("CD74HC4067M96") == {str(i) for i in range(1, 25)}
assert pin_numbers("TPS22919DCKR") == {str(i) for i in range(1, 7)}
assert pin_numbers("C") == {"1", "2"}
assert pin_numbers("RP2040_IO") == {str(i) for i in range(1, 12)}
assert 'Package_TO_SOT_SMD:SOT-23' in symbol_block("DRV5055A3QDBZR")
assert 'Package_SO:SOIC-24W_7.5x15.4mm_P1.27mm' in symbol_block("CD74HC4067M96")
assert 'Package_TO_SOT_SMD:SOT-363_SC-70-6' in symbol_block("TPS22919DCKR")
print("9キー試作KiCadシンボルライブラリ検証: PASS")
