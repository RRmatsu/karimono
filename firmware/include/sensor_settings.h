#pragma once

#include <stdbool.h>

/* Flash上の二重スロット設定領域から校正値を読み書きする。 */
bool sensor_settings_load(void);
bool sensor_settings_save(void);
