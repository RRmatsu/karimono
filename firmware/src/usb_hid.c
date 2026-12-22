#include "usb_hid.h"

#include <string.h>
#include "tusb.h"

static uint8_t last_report[7];
static bool have_last_report;

void usb_hid_init(void) {
    memset(last_report, 0, sizeof(last_report));
    have_last_report = false;
    (void)tud_init(0);
}

void usb_hid_task(void) {
    tud_task();
}

bool usb_hid_is_mounted(void) {
    return tud_mounted();
}

bool usb_hid_send_keyboard(uint8_t modifier, const uint8_t keycodes[6]) {
    if (!keycodes || !tud_hid_ready()) return false;

    uint8_t report[7];
    report[0] = modifier;
    memcpy(&report[1], keycodes, 6);

    if (have_last_report && memcmp(report, last_report, sizeof(report)) == 0) {
        return true;
    }

    if (!tud_hid_keyboard_report(0, modifier, keycodes)) return false;
    memcpy(last_report, report, sizeof(report));
    have_last_report = true;
    return true;
}
