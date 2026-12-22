#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "sensor_scan.h"

typedef struct {
    uint16_t rest_raw;
    uint16_t bottom_raw;
    bool calibrated;
} sensor_calibration_t;

/* キーごとに解放位置と底打ち位置のADC値を登録する。 */
bool sensor_calibration_set(uint8_t key, uint16_t rest_raw, uint16_t bottom_raw);

/* 生ADC値を0〜1000の押し込み量へ変換する。未校正キーはfalse。 */
bool sensor_calibration_normalize(uint8_t key, uint16_t raw, uint16_t *travel);

/* 校正値を取得する。未校正または不正なキーではfalse。 */
bool sensor_calibration_get(uint8_t key, sensor_calibration_t *value);

/* 全キーの校正状態を初期化する。 */
void sensor_calibration_reset(void);
