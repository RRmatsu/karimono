#include "pico/stdlib.h"

#include "keymap.h"
#include "rt_engine.h"
#include "sensor_calibration.h"
#include "sensor_scan.h"
#include "usb_hid.h"

int main(void) {
    sensor_scan_init();
    sensor_calibration_reset();
    rt_engine_init();
    usb_hid_init();

    sensor_frame_t frame = {0};
    bool pressed[KARIMONO_KEY_COUNT] = {false};
    uint8_t modifier = 0;
    uint8_t keycodes[6] = {0};

    while (true) {
        usb_hid_task();
        sensor_scan_read(&frame);

        for (uint8_t key = 0; key < KARIMONO_KEY_COUNT; ++key) {
            uint16_t travel = 0;
            if (sensor_calibration_normalize(key, frame.raw[key], &travel)) {
                pressed[key] = rt_engine_update(key, travel);
            } else {
                /* 校正値未登録のキーは誤入力防止のため常に解放扱い。 */
                pressed[key] = false;
            }
        }

        keymap_build_report(pressed, &modifier, keycodes);
        (void)usb_hid_send_keyboard(modifier, keycodes);
    }
}
