#pragma once

#include <stdint.h>

#define KARIMONO_KEY_COUNT 47

typedef struct {
    uint16_t raw[KARIMONO_KEY_COUNT];
} sensor_frame_t;

/* GPIO2-6 と ADC GPIO26-28 を初期化する。 */
void sensor_scan_init(void);

/* 3個のMUXを16アドレス走査し、47キー分のADC生値を取得する。 */
void sensor_scan_read(sensor_frame_t *frame);
