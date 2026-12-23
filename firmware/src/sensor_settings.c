#include "sensor_settings.h"

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include "hardware/flash.h"
#include "pico/flash.h"
#include "pico/platform.h"
#include "sensor_calibration.h"
#include "rt_engine.h"
#include "keymap.h"

#ifndef PICO_FLASH_SIZE_BYTES
#error "PICO_FLASH_SIZE_BYTES must be defined by the selected board"
#endif

#define SETTINGS_MAGIC 0x4B41524Du
#define SETTINGS_SCHEMA_VERSION 3u
#define SETTINGS_RECORD_SIZE 768u
#define SETTINGS_SLOT_COUNT 2u
#define SETTINGS_RESERVED_BYTES (SETTINGS_SLOT_COUNT * FLASH_SECTOR_SIZE)
#define SETTINGS_SLOT0_OFFSET (PICO_FLASH_SIZE_BYTES - SETTINGS_RESERVED_BYTES)
#define SETTINGS_SLOT1_OFFSET (PICO_FLASH_SIZE_BYTES - FLASH_SECTOR_SIZE)

typedef struct __attribute__((packed)) {
    uint16_t rest_raw;
    uint16_t bottom_raw;
    uint8_t calibrated;
} stored_calibration_t;

typedef struct __attribute__((packed)) {
    uint16_t actuation;
    uint16_t release;
    uint16_t rapid_trigger;
    uint8_t rapid_trigger_enabled;
} stored_rt_config_t;

typedef struct __attribute__((packed)) {
    uint8_t usage;
    uint8_t modifier;
} stored_keymap_entry_t;

typedef struct __attribute__((packed)) {
    uint32_t magic;
    uint16_t schema_version;
    uint16_t key_count;
    uint32_t sequence;
    uint32_t reserved;
    stored_calibration_t keys[KARIMONO_KEY_COUNT];
    stored_rt_config_t rt[KARIMONO_KEY_COUNT];
    stored_keymap_entry_t keymap[KARIMONO_KEY_COUNT];
    uint32_t crc32;
    uint8_t padding[SETTINGS_RECORD_SIZE - 16u - (KARIMONO_KEY_COUNT * sizeof(stored_calibration_t)) - (KARIMONO_KEY_COUNT * sizeof(stored_rt_config_t)) - (KARIMONO_KEY_COUNT * sizeof(stored_keymap_entry_t)) - sizeof(uint32_t)];
} settings_record_t;

/* schema v2互換：校正値とRapid Trigger設定のみを保存していた旧形式。 */
typedef struct __attribute__((packed)) {
    uint32_t magic;
    uint16_t schema_version;
    uint16_t key_count;
    uint32_t sequence;
    uint32_t reserved;
    stored_calibration_t keys[KARIMONO_KEY_COUNT];
    stored_rt_config_t rt[KARIMONO_KEY_COUNT];
    uint32_t crc32;
    uint8_t padding[SETTINGS_RECORD_SIZE - 16u - (KARIMONO_KEY_COUNT * sizeof(stored_calibration_t)) - (KARIMONO_KEY_COUNT * sizeof(stored_rt_config_t)) - sizeof(uint32_t)];
} settings_record_v2_t;

_Static_assert(sizeof(settings_record_t) == SETTINGS_RECORD_SIZE,
               "設定レコードのサイズが不正です");
_Static_assert(sizeof(settings_record_v2_t) == SETTINGS_RECORD_SIZE,
               "旧設定レコードのサイズが不正です");
_Static_assert(PICO_FLASH_SIZE_BYTES >= SETTINGS_RESERVED_BYTES,
               "Flash容量が設定保存領域より小さいです");

typedef struct {
    uint32_t offset;
    const uint8_t *data;
} flash_program_args_t;

static uint32_t crc32_compute(const uint8_t *data, size_t length) {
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

static bool record_is_valid(const settings_record_t *record) {
    if (record->magic != SETTINGS_MAGIC ||
        record->schema_version != SETTINGS_SCHEMA_VERSION ||
        record->key_count != KARIMONO_KEY_COUNT) {
        return false;
    }
    if (record->crc32 != crc32_compute(
            (const uint8_t *)record, offsetof(settings_record_t, crc32))) {
        return false;
    }
    for (unsigned key = 0; key < KARIMONO_KEY_COUNT; ++key) {
        const stored_calibration_t *item = &record->keys[key];
        if (item->calibrated > 1u) return false;
        if (item->calibrated) {
            const uint16_t rest = item->rest_raw;
            const uint16_t bottom = item->bottom_raw;
            const uint16_t span = rest > bottom ? rest - bottom : bottom - rest;
            if (rest > 4095u || bottom > 4095u || span < 32u) return false;
        }
    }
    for (unsigned key = 0; key < KARIMONO_KEY_COUNT; ++key) {
        const stored_rt_config_t *cfg = &record->rt[key];
        if (cfg->actuation < 1u || cfg->actuation > 1000u ||
            cfg->release >= cfg->actuation ||
            cfg->rapid_trigger < 1u || cfg->rapid_trigger > 1000u ||
            cfg->rapid_trigger_enabled > 1u) return false;
        const keymap_entry_t entry = {
            .usage = record->keymap[key].usage,
            .modifier = record->keymap[key].modifier,
        };
        if (!keymap_entry_is_valid(&entry)) return false;
    }
    return true;
}

static bool record_v2_is_valid(const settings_record_v2_t *record) {
    if (record->magic != SETTINGS_MAGIC ||
        record->schema_version != 2u ||
        record->key_count != KARIMONO_KEY_COUNT) return false;
    if (record->crc32 != crc32_compute(
            (const uint8_t *)record, offsetof(settings_record_v2_t, crc32))) {
        return false;
    }
    for (unsigned key = 0; key < KARIMONO_KEY_COUNT; ++key) {
        const stored_calibration_t *item = &record->keys[key];
        if (item->calibrated > 1u) return false;
        if (item->calibrated) {
            const uint16_t rest = item->rest_raw;
            const uint16_t bottom = item->bottom_raw;
            const uint16_t span = rest > bottom ? rest - bottom : bottom - rest;
            if (rest > 4095u || bottom > 4095u || span < 32u) return false;
        }
        const stored_rt_config_t *cfg = &record->rt[key];
        if (cfg->actuation < 1u || cfg->actuation > 1000u ||
            cfg->release >= cfg->actuation ||
            cfg->rapid_trigger < 1u || cfg->rapid_trigger > 1000u ||
            cfg->rapid_trigger_enabled > 1u) return false;
    }
    return true;
}

static bool read_slot(uint32_t offset, settings_record_t *record) {
    const uint8_t *flash_data = (const uint8_t *)(XIP_BASE + offset);
    const uint16_t schema_version =
        (uint16_t)flash_data[4] | ((uint16_t)flash_data[5] << 8);
    if (schema_version == SETTINGS_SCHEMA_VERSION) {
        memcpy(record, flash_data, sizeof(*record));
        return record_is_valid(record);
    }
    if (schema_version == 2u) {
        settings_record_v2_t legacy;
        memcpy(&legacy, flash_data, sizeof(legacy));
        if (!record_v2_is_valid(&legacy)) return false;

        memset(record, 0xFF, sizeof(*record));
        record->magic = legacy.magic;
        record->schema_version = SETTINGS_SCHEMA_VERSION;
        record->key_count = legacy.key_count;
        record->sequence = legacy.sequence;
        record->reserved = legacy.reserved;
        memcpy(record->keys, legacy.keys, sizeof(record->keys));
        memcpy(record->rt, legacy.rt, sizeof(record->rt));
        for (uint8_t key = 0; key < KARIMONO_KEY_COUNT; ++key) {
            keymap_entry_t entry;
            if (!keymap_get_default(key, &entry)) return false;
            record->keymap[key].usage = entry.usage;
            record->keymap[key].modifier = entry.modifier;
        }
        record->crc32 = crc32_compute(
            (const uint8_t *)record, offsetof(settings_record_t, crc32));
        return true;
    }
    return false;
}

static bool sequence_is_newer(uint32_t a, uint32_t b) {
    return (int32_t)(a - b) > 0;
}

static void erase_sector(void *param) {
    const uint32_t offset = *(const uint32_t *)param;
    flash_range_erase(offset, FLASH_SECTOR_SIZE);
}

static void program_page(void *param) {
    const flash_program_args_t *args = (const flash_program_args_t *)param;
    flash_range_program(args->offset, args->data, SETTINGS_RECORD_SIZE);
}

static bool find_latest(settings_record_t *record, unsigned *slot) {
    settings_record_t a;
    settings_record_t b;
    const bool valid_a = read_slot(SETTINGS_SLOT0_OFFSET, &a);
    const bool valid_b = read_slot(SETTINGS_SLOT1_OFFSET, &b);
    if (!valid_a && !valid_b) return false;

    if (valid_a && (!valid_b || sequence_is_newer(a.sequence, b.sequence))) {
        *record = a;
        *slot = 0;
    } else {
        *record = b;
        *slot = 1;
    }
    return true;
}

bool sensor_settings_load(void) {
    settings_record_t record;
    unsigned slot;
    if (!find_latest(&record, &slot)) {
        sensor_calibration_reset();
        return false;
    }
    (void)slot;

    /* レコード全体の検証後にRAMへ反映する。 */
    sensor_calibration_reset();
    for (uint8_t key = 0; key < KARIMONO_KEY_COUNT; ++key) {
        const stored_calibration_t *item = &record.keys[key];
        if (item->calibrated &&
            !sensor_calibration_set(key, item->rest_raw, item->bottom_raw)) {
            sensor_calibration_reset();
            return false;
        }
        const stored_rt_config_t *saved = &record.rt[key];
        const rt_config_t config = {
            .actuation = saved->actuation,
            .release = saved->release,
            .rapid_trigger = saved->rapid_trigger,
            .rapid_trigger_enabled = saved->rapid_trigger_enabled != 0u,
        };
        rt_engine_set_config(key, &config);
        const keymap_entry_t map = {
            .usage = record.keymap[key].usage,
            .modifier = record.keymap[key].modifier,
        };
        if (!keymap_set(key, &map)) return false;
    }
    return true;
}

bool sensor_settings_save(void) {
    settings_record_t previous;
    unsigned previous_slot = 0;
    const bool has_previous = find_latest(&previous, &previous_slot);

    settings_record_t record;
    memset(&record, 0xFF, sizeof(record));
    record.magic = SETTINGS_MAGIC;
    record.schema_version = SETTINGS_SCHEMA_VERSION;
    record.key_count = KARIMONO_KEY_COUNT;
    record.sequence = has_previous ? previous.sequence + 1u : 1u;
    record.reserved = 0u;

    for (uint8_t key = 0; key < KARIMONO_KEY_COUNT; ++key) {
        sensor_calibration_t current;
        if (!sensor_calibration_get(key, &current)) return false;
        record.keys[key].rest_raw = current.rest_raw;
        record.keys[key].bottom_raw = current.bottom_raw;
        record.keys[key].calibrated = current.calibrated ? 1u : 0u;
        rt_config_t config;
        if (!rt_engine_get_config(key, &config)) return false;
        record.rt[key].actuation = config.actuation;
        record.rt[key].release = config.release;
        record.rt[key].rapid_trigger = config.rapid_trigger;
        record.rt[key].rapid_trigger_enabled = config.rapid_trigger_enabled ? 1u : 0u;
        keymap_entry_t map;
        if (!keymap_get(key, &map)) return false;
        record.keymap[key].usage = map.usage;
        record.keymap[key].modifier = map.modifier;
    }
    record.crc32 = crc32_compute(
        (const uint8_t *)&record, offsetof(settings_record_t, crc32));

    /* 直前の正常スロットを残したまま、もう一方へ書き込む。 */
    const uint32_t target_offset = has_previous
        ? (previous_slot == 0 ? SETTINGS_SLOT1_OFFSET : SETTINGS_SLOT0_OFFSET)
        : SETTINGS_SLOT0_OFFSET;

    int result = flash_safe_execute(erase_sector, (void *)&target_offset, UINT32_MAX);
    if (result != PICO_OK) return false;

    const flash_program_args_t args = {
        .offset = target_offset,
        .data = (const uint8_t *)&record,
    };
    result = flash_safe_execute(program_page, (void *)&args, UINT32_MAX);
    if (result != PICO_OK) return false;

    settings_record_t verify;
    return read_slot(target_offset, &verify) &&
           verify.sequence == record.sequence &&
           verify.crc32 == record.crc32;
}
