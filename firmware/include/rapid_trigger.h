#pragma once
#include <stdbool.h>
#include <stdint.h>
#include "karimono_config.h"
typedef struct { uint16_t raw_min,raw_max; float actuation,release_threshold,press_delta,release_delta; bool inverted; } rt_config_t;
typedef struct { bool pressed,activated; float peak,trough,position; } rt_key_state_t;
void rt_init(void);
void rt_set_enabled(bool enabled);
bool rt_is_enabled(void);
void rt_set_key_config(uint8_t key,const rt_config_t *config);
bool rt_update(uint8_t key,uint16_t raw);
bool rt_key_pressed(uint8_t key);
