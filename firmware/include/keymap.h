#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "sensor_scan.h"

/* 47キーの標準US配列初期マップ。RIGHT1/RIGHT2は未割当。 */
void keymap_build_report(
    const bool pressed[KARIMONO_KEY_COUNT],
    uint8_t *modifier,
    uint8_t keycodes[6]
);
