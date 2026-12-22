#pragma once

#include <stdbool.h>

void sensor_power_init(void);
void sensor_power_set_enabled(bool enabled);
bool sensor_power_is_enabled(void);
