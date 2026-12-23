#include <assert.h>
#include <stdint.h>
#include <string.h>

#include "mock_flash.h"
#include "sensor_calibration.h"
#include "sensor_settings.h"
#include "rt_engine.h"
#include "keymap.h"

uint8_t mock_flash[8192];

void flash_range_erase(uint32_t offset, size_t count) {
    assert(offset + count <= sizeof(mock_flash));
    memset(&mock_flash[offset], 0xFF, count);
}

void flash_range_program(uint32_t offset, const uint8_t *data, size_t count) {
    assert(offset + count <= sizeof(mock_flash));
    assert((offset % 256u) == 0u);
    assert((count % 256u) == 0u);
    for (size_t i = 0; i < count; ++i) {
        mock_flash[offset + i] &= data[i];
    }
}

int flash_safe_execute(void (*func)(void *), void *param, uint32_t timeout_ms) {
    (void)timeout_ms;
    func(param);
    return 0;
}

static void assert_calibration(uint8_t key, uint16_t rest, uint16_t bottom) {
    sensor_calibration_t value;
    assert(sensor_calibration_get(key, &value));
    assert(value.calibrated);
    assert(value.rest_raw == rest);
    assert(value.bottom_raw == bottom);
}

int main(void) {
    memset(mock_flash, 0xFF, sizeof(mock_flash));
    sensor_calibration_reset();

    rt_engine_init();
    keymap_init();
    /* 初回起動時に保存データがなければ未校正として扱う。 */
    assert(!sensor_settings_load());

    /* 初回保存と再起動後の復元。 */
    assert(sensor_calibration_set(0, 1000, 3000));
    assert(sensor_calibration_set(46, 4095, 2000));
    rt_config_t custom = {.actuation = 620, .release = 510, .rapid_trigger = 24, .rapid_trigger_enabled = true};
    rt_engine_set_config(46, &custom);
    const keymap_entry_t custom_map = {.usage = 0x04, .modifier = 0x02};
    assert(keymap_set(46, &custom_map));
    assert(sensor_settings_save());
    sensor_calibration_reset();
    rt_engine_init();
    keymap_init();
    assert(sensor_settings_load());
    assert_calibration(0, 1000, 3000);
    assert_calibration(46, 4095, 2000);
    rt_config_t restored;
    assert(rt_engine_get_config(46, &restored));
    assert(restored.actuation == 620 && restored.release == 510);
    assert(restored.rapid_trigger == 24 && restored.rapid_trigger_enabled);
    keymap_entry_t restored_map;
    assert(keymap_get(46, &restored_map));
    assert(restored_map.usage == 0x04 && restored_map.modifier == 0x02);

    /* 2回目は別スロットへ保存し、最新スロットを優先する。 */
    assert(sensor_calibration_set(1, 500, 1500));
    assert(sensor_settings_save());
    sensor_calibration_reset();
    assert(sensor_settings_load());
    assert_calibration(0, 1000, 3000);
    assert_calibration(1, 500, 1500);

    /* 最新スロットのCRC破損時は直前の正常スロットへ戻る。 */
    mock_flash[4096 + 20] ^= 0x01;
    sensor_calibration_reset();
    assert(sensor_settings_load());
    assert_calibration(0, 1000, 3000);
    sensor_calibration_t value;
    assert(sensor_calibration_get(1, &value));
    assert(!value.calibrated);

    /* 全スロット破損時は校正値を無効化する。 */
    mock_flash[20] ^= 0x01;
    sensor_calibration_reset();
    assert(!sensor_settings_load());
    assert(sensor_calibration_get(0, &value));
    assert(!value.calibrated);

    return 0;
}
