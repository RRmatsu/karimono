#pragma once

#include <stdbool.h>
#include <stdint.h>

#include "sensor_scan.h"

void usb_hid_init(void);
void usb_hid_task(void);
bool usb_hid_is_mounted(void);
bool usb_hid_take_bootsel_request(void);
bool usb_hid_send_keyboard(uint8_t modifier, const uint8_t keycodes[6]);
void usb_hid_set_sensor_frame(const sensor_frame_t *frame, bool ready);
