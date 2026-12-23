#include "pico/stdlib.h"
#include "pico/bootrom.h"

#include "keymap.h"
#include "rt_engine.h"
#include "sensor_calibration.h"
#include "sensor_power.h"
#include "sensor_scan.h"
#include "sensor_settings.h"
#include "usb_hid.h"

int main(void) {
    sensor_power_init();  /* GPIO8 pulldownでもハードウェアOFFを保証 */
    sensor_scan_init();   /* MUX_ENは無効状態で待機 */
    sensor_calibration_reset();
    rt_engine_init();
    keymap_init();
    (void)sensor_settings_load(); /* 保存済み校正値とRT設定があれば起動時に復元 */
    usb_hid_init();

    sensor_frame_t frame = {0};
    bool pressed[KARIMONO_KEY_COUNT] = {false};
    bool sensor_ready = false;
    uint8_t modifier = 0;
    uint8_t keycodes[6] = {0};

    while (true) {
        usb_hid_task();

        if (usb_hid_take_bootsel_request()) {
            /* Feature Reportの応答がホストへ届く時間を確保してからROMへ移行する。 */
            sleep_ms(250);
            reset_usb_boot(0, 0);
        }

        /*
         * USB configuration完了前は47個のHallセンサーを給電しない。
         * USB 2.0列挙前のバス電流を抑え、mounted後に500mA構成へ移る。
         */
        if (usb_hid_is_mounted() && !sensor_ready) {
            sensor_power_set_enabled(true);
            sleep_ms(10); /* TPS22918と+3V3_SENSORの立上り待ち */
            sensor_scan_enable(true);
            sensor_ready = true;
        } else if (!usb_hid_is_mounted() && sensor_ready) {
            sensor_scan_enable(false);
            sensor_power_set_enabled(false);
            sensor_ready = false;
        }

        if (sensor_ready) {
            sensor_scan_read(&frame);
        } else {
            for (uint8_t key = 0; key < KARIMONO_KEY_COUNT; ++key) {
                frame.raw[key] = 0;
                pressed[key] = false;
            }
        }

        usb_hid_set_sensor_frame(&frame, sensor_ready);

        for (uint8_t key = 0; key < KARIMONO_KEY_COUNT; ++key) {
            uint16_t travel = 0;
            if (sensor_ready &&
                sensor_calibration_normalize(key, frame.raw[key], &travel)) {
                pressed[key] = rt_engine_update(key, travel);
            } else {
                /* 未校正キーは誤入力防止のため常に解放扱い。 */
                pressed[key] = false;
            }
        }

        keymap_build_report(pressed, &modifier, keycodes);
        (void)usb_hid_send_keyboard(modifier, keycodes);
    }
}
