#include <assert.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>

#include "mock_flash.h"
#include "sensor_calibration.h"
#include "sensor_settings.h"
#include "rt_engine.h"
#include "keymap.h"

uint8_t mock_flash[8192];

typedef struct __attribute__((packed)) {
    uint16_t rest_raw;
    uint16_t bottom_raw;
    uint8_t calibrated;
} legacy_calibration_t;

typedef struct __attribute__((packed)) {
    uint16_t actuation;
    uint16_t release;
    uint16_t rapid_trigger;
    uint8_t rapid_trigger_enabled;
} legacy_rt_config_t;

typedef struct __attribute__((packed)) {
    uint32_t magic;
    uint16_t schema_version;
    uint16_t key_count;
    uint32_t sequence;
    uint32_t reserved;
    legacy_calibration_t keys[KARIMONO_KEY_COUNT];
    legacy_rt_config_t rt[KARIMONO_KEY_COUNT];
    uint32_t crc32;
    uint8_t padding[184];
} legacy_settings_v2_t;

_Static_assert(sizeof(legacy_settings_v2_t) == 768, "legacy v2 size");

static uint32_t test_crc32(const uint8_t *data, size_t length) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < length; ++i) {
        crc ^= data[i];
        for (unsigned bit = 0; bit < 8; ++bit) {
            const uint32_t mask = (uint32_t)-(int32_t)(crc & 1u);
            crc = (crc >> 1) ^ (0xEDB88320u & mask);
        }
    }
    return ~crc;
}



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

    /* schema v2の既存データを読み込み、キーマップ既定値でschema v3へ移行する。 */
    memset(mock_flash, 0xFF, sizeof(mock_flash));
    legacy_settings_v2_t legacy;
    memset(&legacy, 0xFF, sizeof(legacy));
    legacy.magic = 0x4B41524Du;
    legacy.schema_version = 2u;
    legacy.key_count = KARIMONO_KEY_COUNT;
    legacy.sequence = 7u;
    legacy.reserved = 0u;
    legacy.keys[0].rest_raw = 1000u;
    legacy.keys[0].bottom_raw = 3000u;
    legacy.keys[0].calibrated = 1u;
    for (unsigned key = 0; key < KARIMONO_KEY_COUNT; ++key) {
        if (key != 0u) {
            legacy.keys[key].rest_raw = 0u;
            legacy.keys[key].bottom_raw = 0u;
            legacy.keys[key].calibrated = 0u;
        }
        legacy.rt[key].actuation = 500u;
        legacy.rt[key].release = 400u;
        legacy.rt[key].rapid_trigger = 30u;
        legacy.rt[key].rapid_trigger_enabled = 0u;
    }
    legacy.rt[46].actuation = 620u;
    legacy.rt[46].release = 510u;
    legacy.rt[46].rapid_trigger = 24u;
    legacy.rt[46].rapid_trigger_enabled = 1u;
    legacy.crc32 = test_crc32((const uint8_t *)&legacy,
                              offsetof(legacy_settings_v2_t, crc32));
    memcpy(mock_flash, &legacy, sizeof(legacy));

    sensor_calibration_reset();
    rt_engine_init();
    keymap_init();
    assert(sensor_settings_load());
    assert_calibration(0, 1000, 3000);
    assert(rt_engine_get_config(46, &restored));
    assert(restored.actuation == 620 && restored.release == 510);
    assert(restored.rapid_trigger == 24 && restored.rapid_trigger_enabled);
    assert(keymap_get(46, &restored_map));
    assert(restored_map.usage == 0 && restored_map.modifier == 0);

    /* v2から移行した後の新規キーマップもschema v3として保存できる。 */
    const keymap_entry_t migrated_map = {.usage = 0x05, .modifier = 0x01};
    assert(keymap_set(46, &migrated_map));
    assert(sensor_settings_save());
    keymap_init();
    assert(sensor_settings_load());
    assert(keymap_get(46, &restored_map));
    assert(restored_map.usage == 0x05 && restored_map.modifier == 0x01);

    return 0;
}
