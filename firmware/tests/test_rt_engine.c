#include <assert.h>
#include <stdio.h>

#include "rt_engine.h"

static void test_fixed_actuation_release(void) {
    rt_engine_init();
    rt_config_t cfg = {
        .actuation = 500,
        .release = 400,
        .rapid_trigger = 30,
        .rapid_trigger_enabled = false
    };
    rt_engine_set_config(0, &cfg);

    assert(!rt_engine_update(0, 499));
    assert(rt_engine_update(0, 500));
    assert(rt_engine_update(0, 450));
    assert(!rt_engine_update(0, 400));
}

static void test_rapid_trigger_release_and_repress(void) {
    rt_engine_init();
    rt_config_t cfg = {
        .actuation = 500,
        .release = 400,
        .rapid_trigger = 30,
        .rapid_trigger_enabled = true
    };
    rt_engine_set_config(0, &cfg);

    assert(!rt_engine_update(0, 499));
    assert(rt_engine_update(0, 550));
    assert(rt_engine_update(0, 530)); /* 20 counts return: still pressed */
    assert(!rt_engine_update(0, 515)); /* 35 counts return: released */
    assert(!rt_engine_update(0, 520)); /* not enough re-press travel */
    assert(rt_engine_update(0, 545));  /* 30 counts from trough: pressed */
}

static void test_keys_are_independent(void) {
    rt_engine_init();
    rt_config_t cfg = {
        .actuation = 500,
        .release = 400,
        .rapid_trigger = 30,
        .rapid_trigger_enabled = false
    };
    rt_engine_set_config(0, &cfg);
    rt_engine_set_config(1, &cfg);

    assert(rt_engine_update(0, 600));
    assert(!rt_engine_update(1, 100));
    assert(rt_engine_update(0, 500));
}

static void test_config_values_are_clamped(void) {
    rt_engine_init();
    rt_config_t cfg = {
        .actuation = 2000,
        .release = 2000,
        .rapid_trigger = 0,
        .rapid_trigger_enabled = false
    };
    rt_engine_set_config(0, &cfg);
    assert(!rt_engine_update(0, 999));
    assert(rt_engine_update(0, 1000));
    assert(!rt_engine_update(0, 999));
    rt_config_t readback;
    assert(rt_engine_get_config(0, &readback));
    assert(readback.actuation == 1000);
    assert(readback.release == 999);
    assert(readback.rapid_trigger == 1);
}

int main(void) {
    test_fixed_actuation_release();
    test_rapid_trigger_release_and_repress();
    test_keys_are_independent();
    test_config_values_are_clamped();
    puts("Rapid Trigger tests: PASS");
    return 0;
}
