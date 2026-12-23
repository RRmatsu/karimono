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
        states[i].trough = 0;
        states[i].waiting_for_repress = false;
    }
}

void rt_engine_set_config(uint8_t key, const rt_config_t *config) {
    if (key >= KARIMONO_KEY_COUNT || !config) return;
    configs[key] = *config;
    states[key].pressed = false;
    states[key].peak = 0;
    states[key].trough = 0;
    states[key].waiting_for_repress = false;
    if (configs[key].actuation < 1) configs[key].actuation = 1;
    if (configs[key].actuation > 1000) configs[key].actuation = 1000;
    if (configs[key].release >= configs[key].actuation)
        configs[key].release = configs[key].actuation - 1;
    if (configs[key].rapid_trigger < 1) configs[key].rapid_trigger = 1;
    if (configs[key].rapid_trigger > 1000) configs[key].rapid_trigger = 1000;
}

bool rt_engine_get_config(uint8_t key, rt_config_t *config) {
    if (key >= KARIMONO_KEY_COUNT || !config) return false;
    *config = configs[key];
    return true;
}

bool rt_engine_update(uint8_t key, uint16_t travel) {
    if (key >= KARIMONO_KEY_COUNT) return false;
    if (travel > 1000) travel = 1000;

    rt_config_t *cfg = &configs[key];
    rt_key_state_t *state = &states[key];

    if (!cfg->rapid_trigger_enabled) {
        state->waiting_for_repress = false;
        if (!state->pressed && travel >= cfg->actuation) {
            state->pressed = true;
            state->peak = travel;
        } else if (state->pressed && travel <= cfg->release) {
            state->pressed = false;
            state->peak = travel;
        }
        return state->pressed;
    }

    if (!state->pressed) {
        if (!state->waiting_for_repress) {
            if (travel >= cfg->actuation) {
                state->pressed = true;
                state->peak = travel;
            }
        } else {
            if (travel < state->trough) state->trough = travel;
            if ((uint16_t)(travel - state->trough) >= cfg->rapid_trigger) {
                state->pressed = true;
                state->peak = travel;
                state->waiting_for_repress = false;
            }
        }
        return state->pressed;
    }

    if (travel > state->peak) state->peak = travel;
    if ((uint16_t)(state->peak - travel) >= cfg->rapid_trigger) {
        state->pressed = false;
        state->trough = travel;
        state->waiting_for_repress = true;
    }

    return state->pressed;
}
