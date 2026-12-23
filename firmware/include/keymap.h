#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "sensor_scan.h"

typedef struct {
    uint8_t usage;
    uint8_t modifier;
} keymap_entry_t;

/* HID Keyboard/Keypad Usage 0x04〜0x73、または未割当0を許可する。 */
bool keymap_entry_is_valid(const keymap_entry_t *entry);
void keymap_init(void);
bool keymap_get(uint8_t key, keymap_entry_t *entry);
bool keymap_get_default(uint8_t key, keymap_entry_t *entry);
bool keymap_set(uint8_t key, const keymap_entry_t *entry);

/* 47キーの現在のマップからUSB HID Keyboard Input Reportを構築する。 */
void keymap_build_report(
    const bool pressed[KARIMONO_KEY_COUNT],
    uint8_t *modifier,
    uint8_t keycodes[6]
);
