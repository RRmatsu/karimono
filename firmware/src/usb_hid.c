#include "usb_hid.h"

#include <string.h>
#include "tusb.h"

static uint8_t last_report[8];
static bool have_last_report;
static uint8_t host_led_report;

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

    uint8_t report[8] = {0};
    report[0] = modifier;
    report[1] = 0; /* Reserved byte in the standard keyboard input report. */
    memcpy(&report[2], keycodes, 6);

    if (have_last_report && memcmp(report, last_report, sizeof(report)) == 0) {
        return true;
    }

    if (!tud_hid_keyboard_report(0, modifier, keycodes)) return false;
    memcpy(last_report, report, sizeof(report));
    have_last_report = true;
    return true;
}

/* Host GET_REPORT request: return the current 8-byte boot keyboard input report. */
uint16_t tud_hid_get_report_cb(uint8_t instance, uint8_t report_id,
                               hid_report_type_t report_type,
                               uint8_t *buffer, uint16_t reqlen) {
    (void)instance;
    if (report_id != 0 || report_type != HID_REPORT_TYPE_INPUT || buffer == NULL) {
        return 0;
    }

    uint16_t length = reqlen < sizeof(last_report) ? reqlen : sizeof(last_report);
    memcpy(buffer, last_report, length);
    return length;
}

/* Host SET_REPORT request: capture the keyboard LED output report. */
void tud_hid_set_report_cb(uint8_t instance, uint8_t report_id,
                           hid_report_type_t report_type,
                           uint8_t const *buffer, uint16_t bufsize) {
    (void)instance;
    if (report_id == 0 && report_type == HID_REPORT_TYPE_OUTPUT &&
        buffer != NULL && bufsize > 0) {
        host_led_report = buffer[0];
    }
}
