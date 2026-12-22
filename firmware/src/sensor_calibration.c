#include "sensor_calibration.h"

#include <stddef.h>

#define ADC_MAX_VALUE 4095u
#define MIN_CALIBRATION_SPAN 32u

static sensor_calibration_t calibration[KARIMONO_KEY_COUNT];

void sensor_calibration_reset(void) {
    for (unsigned i = 0; i < KARIMONO_KEY_COUNT; ++i) {
        calibration[i].rest_raw = 0;
        calibration[i].bottom_raw = 0;
        calibration[i].calibrated = false;
    }
}

bool sensor_calibration_set(uint8_t key, uint16_t rest_raw, uint16_t bottom_raw) {
    if (key >= KARIMONO_KEY_COUNT) return false;
    if (rest_raw > ADC_MAX_VALUE || bottom_raw > ADC_MAX_VALUE) return false;

    uint16_t span = rest_raw > bottom_raw
        ? (uint16_t)(rest_raw - bottom_raw)
        : (uint16_t)(bottom_raw - rest_raw);
    if (span < MIN_CALIBRATION_SPAN) return false;

    calibration[key].rest_raw = rest_raw;
    calibration[key].bottom_raw = bottom_raw;
    calibration[key].calibrated = true;
    return true;
}

bool sensor_calibration_get(uint8_t key, sensor_calibration_t *value) {
    if (key >= KARIMONO_KEY_COUNT || value == NULL) return false;
    *value = calibration[key];
    return true;
}

bool sensor_calibration_normalize(uint8_t key, uint16_t raw, uint16_t *travel) {
    if (key >= KARIMONO_KEY_COUNT || !travel) return false;
    if (!calibration[key].calibrated) return false;

    const uint16_t rest = calibration[key].rest_raw;
    const uint16_t bottom = calibration[key].bottom_raw;
    const uint16_t span = rest > bottom
        ? (uint16_t)(rest - bottom)
        : (uint16_t)(bottom - rest);

    uint32_t progressed;
    if (bottom > rest) {
        progressed = raw <= rest ? 0u : (uint32_t)(raw - rest);
    } else {
        progressed = raw >= rest ? 0u : (uint32_t)(rest - raw);
    }

    if (progressed >= span) {
        *travel = 1000;
    } else {
        *travel = (uint16_t)((progressed * 1000u + span / 2u) / span);
    }
    return true;
}
