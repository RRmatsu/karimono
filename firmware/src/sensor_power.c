#include "sensor_power.h"

#include "hardware/gpio.h"

#define PIN_SENSOR_POWER_EN 8

static bool sensor_power_enabled;

void sensor_power_init(void) {
    gpio_init(PIN_SENSOR_POWER_EN);
    gpio_set_dir(PIN_SENSOR_POWER_EN, GPIO_OUT);
    gpio_put(PIN_SENSOR_POWER_EN, 0);
    sensor_power_enabled = false;
}

void sensor_power_set_enabled(bool enabled) {
    gpio_put(PIN_SENSOR_POWER_EN, enabled ? 1 : 0);
    sensor_power_enabled = enabled;
}

bool sensor_power_is_enabled(void) {
    return sensor_power_enabled;
}
