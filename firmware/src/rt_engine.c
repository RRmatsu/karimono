#include "rt_engine.h"

static rt_config_t configs[KARIMONO_KEY_COUNT];
static rt_key_state_t states[KARIMONO_KEY_COUNT];

void rt_engine_init(void) {
    for (unsigned i = 0; i < KARIMONO_KEY_COUNT; ++i) {
        configs[i].actuation = 500;
        configs[i].release = 400;
        configs[i].rapid_trigger = 30;
        configs[i].rapid_trigger_enabled = false;
        states[i].pressed = false;
        states[i].peak = 0;
    }
}

void rt_engine_set_config(uint8_t key, const rt_config_t *config) {
    if (key >= KARIMONO_KEY_COUNT || !config) return;
    configs[key] = *config;
}

bool rt_engine_update(uint8_t key, uint16_t travel) {
    if (key >= KARIMONO_KEY_COUNT) return false;
    if (travel > 1000) travel = 1000;

    rt_config_t *cfg = &configs[key];
    rt_key_state_t *state = &states[key];

    if (!state->pressed) {
        if (travel >= cfg->actuation) {
            state->pressed = true;
            state->peak = travel;
        }
        return state->pressed;
    }

    if (travel > state->peak) state->peak = travel;

    if (cfg->rapid_trigger_enabled) {
        if ((uint16_t)(state->peak - travel) >= cfg->rapid_trigger) {
            state->pressed = false;
            state->peak = travel;
        }
    } else if (travel <= cfg->release) {
        state->pressed = false;
        state->peak = travel;
    }

    return state->pressed;
}
