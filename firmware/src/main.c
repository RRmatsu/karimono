#include "pico/stdlib.h"
#include "sensor_scan.h"
#include "sensor_calibration.h"
#include "rt_engine.h"

int main(void) {
    sensor_scan_init();
    sensor_calibration_reset();
    rt_engine_init();

    sensor_frame_t frame = {0};

    while (true) {
        sensor_scan_read(&frame);
        /*
         * 次工程:
         * - 各キーの解放/底打ち値を使った校正
         * - raw ADC値を0-1000の押し込み量へ変換
         * - rt_engine_update() による押下状態更新
         * - TinyUSB HIDレポートへの反映
         *
         * センサー極性と移動量換算はKS-20実機測定前に固定しない。
         */
        tight_loop_contents();
    }
}
