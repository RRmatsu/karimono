#include <assert.h>
#include <stdio.h>
#include "keymap.h"

int main(void) {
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

    puts("Keymap tests: PASS");
    return 0;
}
