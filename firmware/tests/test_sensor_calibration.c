#include <assert.h>
#include <stdio.h>

#include "sensor_calibration.h"

static void test_increasing_sensor_output(void) {
    uint16_t travel = 0;
    sensor_calibration_reset();
    assert(!sensor_calibration_normalize(0, 1000, &travel));
    assert(sensor_calibration_set(0, 1000, 3000));
    assert(sensor_calibration_normalize(0, 1000, &travel) && travel == 0);
    assert(sensor_calibration_normalize(0, 2000, &travel) && travel == 500);
    assert(sensor_calibration_normalize(0, 3500, &travel) && travel == 1000);
}

static void test_decreasing_sensor_output(void) {
    uint16_t travel = 0;
    sensor_calibration_reset();
    assert(sensor_calibration_set(1, 3200, 1200));
    assert(sensor_calibration_normalize(1, 3200, &travel) && travel == 0);
    assert(sensor_calibration_normalize(1, 2200, &travel) && travel == 500);
    assert(sensor_calibration_normalize(1, 900, &travel) && travel == 1000);
}

static void test_invalid_calibration(void) {
    uint16_t travel = 0;
    sensor_calibration_reset();
    assert(!sensor_calibration_set(2, 1000, 1020));
    assert(!sensor_calibration_set(47, 1000, 3000));
    assert(!sensor_calibration_set(2, 5000, 1000));
    assert(!sensor_calibration_normalize(2, 1000, &travel));
    assert(!sensor_calibration_normalize(2, 1000, NULL));
}

int main(void) {
    test_increasing_sensor_output();
    test_decreasing_sensor_output();
    test_invalid_calibration();
    puts("Sensor calibration tests: PASS");
    return 0;
}
