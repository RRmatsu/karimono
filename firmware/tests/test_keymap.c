#include <assert.h>
#include <stdio.h>
#include "keymap.h"

int main(void) {
    keymap_init();
    bool pressed[KARIMONO_KEY_COUNT] = {0};
    uint8_t modifier = 0;
    uint8_t keys[6] = {0};

    pressed[0] = true;  /* ESC */
    pressed[32] = true; /* LSHIFT */
    pressed[12] = true; /* Q */
    keymap_build_report(pressed, &modifier, keys);
    assert(modifier == 0x02);
    assert(keys[0] == 0x29);
    assert(keys[1] == 0x14);

    for (unsigned i = 0; i < KARIMONO_KEY_COUNT; ++i) pressed[i] = false;
    pressed[41] = true; /* LCTRL */
    pressed[42] = true; /* LWIN */
    keymap_build_report(pressed, &modifier, keys);
    assert(modifier == 0x09);
    assert(keys[0] == 0);

    for (unsigned i = 0; i < KARIMONO_KEY_COUNT; ++i) pressed[i] = false;
    for (unsigned i = 0; i < 7; ++i) pressed[i] = true;
    keymap_build_report(pressed, &modifier, keys);
    for (unsigned i = 0; i < 6; ++i) assert(keys[i] == 0x01);

    keymap_entry_t entry;
    assert(keymap_get(46, &entry));
    assert(entry.usage == 0 && entry.modifier == 0);
    const keymap_entry_t custom = {.usage = 0x04, .modifier = 0x02};
    assert(keymap_set(46, &custom));
    assert(keymap_get(46, &entry));
    assert(entry.usage == 0x04 && entry.modifier == 0x02);
    const keymap_entry_t invalid = {.usage = 0x01, .modifier = 0};
    assert(!keymap_set(46, &invalid));
    assert(!keymap_set(47, &custom));
    keymap_init();
    assert(keymap_get(46, &entry));
    assert(entry.usage == 0 && entry.modifier == 0);

    puts("Keymap tests: PASS");
    return 0;
}
