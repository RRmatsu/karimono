#!/usr/bin/env python3
"""9キー統合回路図の構造・参照番号・主要ネットを検査する。"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
path = ROOT / "hardware/schematic/karimono-9key-sensor-mux.kicad_sch"
text = path.read_text(encoding="utf-8")

# S式の括弧と文字列の閉じ忘れを検出する。
depth = 0
quoted = False
escaped = False
for line_no, line in enumerate(text.splitlines(), 1):
    for ch in line:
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
            assert depth >= 0, f"余分な閉じ括弧: {line_no}行"
assert not quoted, "文字列が閉じていません"
assert depth == 0, f"括弧が閉じていません: depth={depth}"

refs = re.findall(r'\(property "Reference" "([^"]+)"', text)
expected = (
    [f"U{i}" for i in range(1, 14)]
    + ["MOD1", "#FLG01"]
    + ["R1"]
    + [f"C{i}" for i in range(1, 15)]
)
# lib_symbols内の既定Referenceも含まれるため、シート配置部分だけを検査する。
placed_start = text.index('(symbol\n\t\t(lib_id "karimono_9key:DRV5055A3QDBZR")')
placed = text[placed_start:]
placed_refs = re.findall(r'\(property "Reference" "([^"]+)"', placed)
assert len(placed_refs) == 30, f"配置部品数不一致: {len(placed_refs)}"
assert set(placed_refs) == set(expected), f"参照番号不一致: {placed_refs}"
assert len(set(placed_refs)) == len(placed_refs), "参照番号が重複しています"

for lib_id, count in {
    "DRV5055A3QDBZR": 9,
    "CD74HC4067M96": 3,
    "TPS22919DCKR": 1,
    '"R"': 1,
    '"C"': 14,
    "RP2040_IO": 0,
    "RaspberryPi_Pico_40Pin": 1,
    "PWR_FLAG": 1,
}.items():
    actual = text.count(f'(lib_id "karimono_9key:{lib_id.strip(chr(34))}")')
    assert actual == count, f"{lib_id}配置数不一致: {actual}"

for net in [
    "+3V3_SENSOR", "+3V3", "GND", "SENSOR_PWR_EN", "MUX_EN",
    "MUX_S0", "MUX_S1", "MUX_S2", "MUX_S3",
    "ADC0_GPIO26", "ADC1_GPIO27", "ADC2_GPIO28",
    *[f"KEY{k}_SENSE" for k in range(1, 10)],
]:
    assert f'"{net}"' in text, f"ネットラベル不足: {net}"

assert text.count("(no_connect ") == 62, "未使用MUX入力・Pico未使用ピン・U13 NCの未接続指定数が不一致"
assert '(property "Footprint" "Module:RaspberryPi_Pico_Common_THT"' in text, "Pico標準フットプリント未割当"
print("9キー統合KiCad回路図 構造検証: PASS（Pico 40ピン実装を含む）")
