#pragma once
#include <stdbool.h>
#include "karimono_config.h"
void keyboard_hid_init(void);
void keyboard_hid_task(void);
void keyboard_hid_update(const bool pressed[KARIMONO_KEY_COUNT]);
