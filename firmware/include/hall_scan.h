#pragma once
#include <stdint.h>
#include "karimono_config.h"
void hall_scan_init(void);
void hall_scan_read(uint16_t raw[KARIMONO_KEY_COUNT]);
