#!/usr/bin/env python3
"""DRV5055-Q1 Rev.Eの電流値から9/47キーのHall負荷を検証する。"""
SENSOR_TYP_MA = 6
SENSOR_MAX_MA = 10
for count, expected_typ, expected_max in ((9, 54, 90), (47, 282, 470)):
    assert count * SENSOR_TYP_MA == expected_typ
    assert count * SENSOR_MAX_MA == expected_max
assert 47 * SENSOR_MAX_MA < 1500  # TPS22919の1.5A定格未満。ただしシステム電源合格を意味しない。
print("9キー/47キー Hall電源予算検証: PASS")
