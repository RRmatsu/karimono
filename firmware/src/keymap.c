#include "keymap.h"

#include <string.h>

#define HID_MOD_LCTRL  0x01u
#define HID_MOD_LSHIFT 0x02u
#define HID_MOD_LALT   0x04u
#define HID_MOD_LGUI   0x08u
#define HID_KEY_ERROR_ROLLOVER 0x01u

/* docs/key-layout-draft.csv / hardware/sensor-mux-assignment.csv と同じ順番。 */
static const uint8_t default_usages[KARIMONO_KEY_COUNT] = {
    0x29,
    0x1e, 0x1f, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27,
    0x2b,
    0x14, 0x1a, 0x08, 0x15, 0x17, 0x1c, 0x18, 0x0c, 0x12, 0x13,
    0x39,
    0x04, 0x16, 0x07, 0x09, 0x0a, 0x0b, 0x0d, 0x0e, 0x0f,
    0x00,
    0x1d, 0x1b, 0x06, 0x19, 0x05, 0x11, 0x10,
    0x28,
    0x00,
    0x00,
    0x00,
    0x2c,
    0x00,
    0x00
};

static const uint8_t default_modifiers[KARIMONO_KEY_COUNT] = {
    [32] = HID_MOD_LSHIFT,
    [41] = HID_MOD_LCTRL,
    [42] = HID_MOD_LGUI,
    [43] = HID_MOD_LALT
};

static uint8_t usages[KARIMONO_KEY_COUNT] = {
    0x29,
    0x1e, 0x1f, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27,
    0x2b,
    0x14, 0x1a, 0x08, 0x15, 0x17, 0x1c, 0x18, 0x0c, 0x12, 0x13,
    0x39,
    0x04, 0x16, 0x07, 0x09, 0x0a, 0x0b, 0x0d, 0x0e, 0x0f,
    0x00,
    0x1d, 0x1b, 0x06, 0x19, 0x05, 0x11, 0x10,
    0x28,
    0x00,
    0x00,
    0x00,
    0x2c,
    0x00,
    0x00
};

static uint8_t modifiers[KARIMONO_KEY_COUNT] = {
    [32] = HID_MOD_LSHIFT,
    [41] = HID_MOD_LCTRL,
    [42] = HID_MOD_LGUI,
    [43] = HID_MOD_LALT
};

bool keymap_entry_is_valid(const keymap_entry_t *entry) {
    if (!entry) return false;
    return entry->usage == 0u ||
        (entry->usage >= 0x04u && entry->usage <= 0x73u);
}

void keymap_init(void) {
    memcpy(usages, default_usages, sizeof(usages));
    memcpy(modifiers, default_modifiers, sizeof(modifiers));
}

bool keymap_get(uint8_t key, keymap_entry_t *entry) {
    if (key >= KARIMONO_KEY_COUNT || !entry) return false;
    entry->usage = usages[key];
    entry->modifier = modifiers[key];
    return true;
}

bool keymap_get_default(uint8_t key, keymap_entry_t *entry) {
    if (key >= KARIMONO_KEY_COUNT || !entry) return false;
    entry->usage = default_usages[key];
    entry->modifier = default_modifiers[key];
    return true;
}

bool keymap_set(uint8_t key, const keymap_entry_t *entry) {
    if (key >= KARIMONO_KEY_COUNT || !keymap_entry_is_valid(entry)) return false;
    usages[key] = entry->usage;
    modifiers[key] = entry->modifier;
    return true;
}

void keymap_build_report(
    const bool pressed[KARIMONO_KEY_COUNT],
    uint8_t *modifier,
    uint8_t keycodes[6]
) {
    if (!pressed || !modifier || !keycodes) return;

    *modifier = 0;
    for (unsigned i = 0; i < 6; ++i) keycodes[i] = 0;

    unsigned count = 0;
    for (unsigned i = 0; i < KARIMONO_KEY_COUNT; ++i) {
        if (!pressed[i]) continue;

        *modifier |= modifiers[i];
        const uint8_t usage = usages[i];
        if (usage == 0) continue;

        bool duplicate = false;
        for (unsigned j = 0; j < count && j < 6; ++j) {
            if (keycodes[j] == usage) duplicate = true;
        }
        if (duplicate) continue;

        if (count >= 6) {
            for (unsigned j = 0; j < 6; ++j) keycodes[j] = HID_KEY_ERROR_ROLLOVER;
            return;
        }
        keycodes[count++] = usage;
    }
}
