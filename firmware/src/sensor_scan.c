#include "sensor_scan.h"

#include "hardware/adc.h"
#include "hardware/gpio.h"
#include "pico/stdlib.h"

typedef struct {
    uint8_t mux;      /* 0, 1, 2 */
    uint8_t channel;  /* CD74HC4067 channel 0-15 */
    uint8_t adc_input;/* RP2040 ADC input 0-2 */
} key_route_t;

/* hardware/sensor-mux-assignment.csv と同じキー順。 */
static const key_route_t routes[KARIMONO_KEY_COUNT] = {
    {0,0,0}, {1,0,1}, {2,0,2}, {0,1,0}, {1,1,1}, {2,1,2},
    {0,2,0}, {1,2,1}, {2,2,2}, {0,3,0}, {1,3,1}, {2,3,2},
    {0,4,0}, {1,4,1}, {2,4,2}, {0,5,0}, {1,5,1}, {2,5,2},
    {0,6,0}, {1,6,1}, {2,6,2}, {0,7,0}, {1,7,1}, {2,7,2},
    {0,8,0}, {1,8,1}, {2,8,2}, {0,9,0}, {1,9,1}, {2,9,2},
    {0,10,0},{1,10,1},{2,10,2},{0,11,0},{1,11,1},{2,11,2},
    {0,12,0},{1,12,1},{2,12,2},{0,13,0},{1,13,1},{2,13,2},
    {0,14,0},{1,14,1},{2,14,2},{0,15,0},{1,15,1}
};

enum {
    PIN_MUX_S0 = 2,
    PIN_MUX_S1 = 3,
    PIN_MUX_S2 = 4,
    PIN_MUX_S3 = 5,
    PIN_MUX_EN = 6
};

static bool mux_enabled;

static void mux_set_address(uint8_t address) {
    gpio_put(PIN_MUX_S0, (address >> 0) & 1u);
    gpio_put(PIN_MUX_S1, (address >> 1) & 1u);
    gpio_put(PIN_MUX_S2, (address >> 2) & 1u);
    gpio_put(PIN_MUX_S3, (address >> 3) & 1u);
}

void sensor_scan_init(void) {
    const uint pins[] = {PIN_MUX_S0, PIN_MUX_S1, PIN_MUX_S2, PIN_MUX_S3, PIN_MUX_EN};
    for (unsigned i = 0; i < sizeof(pins) / sizeof(pins[0]); ++i) {
        gpio_init(pins[i]);
        gpio_set_dir(pins[i], GPIO_OUT);
        gpio_put(pins[i], pins[i] == PIN_MUX_EN ? 1 : 0);
    }

    adc_init();
    adc_gpio_init(26); /* ADC0 / MUX1 SIG */
    adc_gpio_init(27); /* ADC1 / MUX2 SIG */
    adc_gpio_init(28); /* ADC2 / MUX3 SIG */

    /* MUX_EN はアクティブHIGH無効。USB列挙後の電源投入まで無効を維持。 */
    gpio_put(PIN_MUX_EN, 1);
    mux_enabled = false;
}

void sensor_scan_enable(bool enabled) {
    mux_enabled = enabled;
    gpio_put(PIN_MUX_EN, enabled ? 0 : 1);
}

void sensor_scan_read(sensor_frame_t *frame) {
    if (!frame) return;
    if (!mux_enabled) {
        for (uint8_t key = 0; key < KARIMONO_KEY_COUNT; ++key) frame->raw[key] = 0;
        return;
    }

    for (uint8_t channel = 0; channel < 16; ++channel) {
        mux_set_address(channel);
        /* MUX切替後の整定待ち。実機測定後に最適化する初期値。 */
        busy_wait_us_32(10);

        /* 3つのADC入力はRP2040内部ADCを共有するため逐次変換。 */
        for (uint8_t adc_input = 0; adc_input < 3; ++adc_input) {
            adc_select_input(adc_input);
            /* RP2040内部ADC入力MUXの切替直後のサンプルは捨てる。 */
            (void)adc_read();
            const uint16_t value = adc_read();

            for (uint8_t key = 0; key < KARIMONO_KEY_COUNT; ++key) {
                if (routes[key].channel == channel &&
                    routes[key].adc_input == adc_input) {
                    frame->raw[key] = value;
                    break;
                }
            }
        }
    }
}
