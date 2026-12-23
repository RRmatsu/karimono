#include <stdint.h>
#include <stdio.h>

#include "hardware/adc.h"
#include "hardware/gpio.h"
#include "pico/stdlib.h"
#include "pico/stdio_usb.h"
#include "pico/time.h"

enum {
    PIN_MUX_S0 = 2, PIN_MUX_S1 = 3, PIN_MUX_S2 = 4, PIN_MUX_S3 = 5,
    PIN_MUX_EN = 6, PIN_SENSOR_POWER_EN = 8,
    PIN_ADC0 = 26, PIN_ADC1 = 27, PIN_ADC2 = 28,
    ADC_COUNT = 3, MUX_CHANNEL_COUNT = 3, KEY_COUNT = 9,
    SAMPLE_INTERVAL_MS = 10, MUX_SETTLE_US = 10
};

/* [ADC入力][MUXチャンネル] -> key1..key9の0始まり添字。 */
static const uint8_t adc_key_index[ADC_COUNT][MUX_CHANNEL_COUNT] = {
    {6u, 3u, 0u}, /* ADC0 / U10: key7, key4, key1 */
    {7u, 4u, 1u}, /* ADC1 / U11: key8, key5, key2 */
    {8u, 5u, 2u}  /* ADC2 / U12: key9, key6, key3 */
};
static const uint8_t adc_gpio[ADC_COUNT] = {PIN_ADC0, PIN_ADC1, PIN_ADC2};
static const uint8_t mux_select_gpio[4] = {PIN_MUX_S0, PIN_MUX_S1, PIN_MUX_S2, PIN_MUX_S3};

static void set_mux_address(uint8_t channel) {
    for (uint8_t bit = 0; bit < 4u; ++bit) {
        gpio_put(mux_select_gpio[bit], (channel >> bit) & 1u);
    }
}

static void initialize_hardware(void) {
    /* 起動直後はセンサー電源OFF、MUX無効を維持する。 */
    gpio_init(PIN_SENSOR_POWER_EN);
    gpio_set_dir(PIN_SENSOR_POWER_EN, GPIO_OUT);
    gpio_put(PIN_SENSOR_POWER_EN, 0);

    for (uint8_t bit = 0; bit < 4u; ++bit) {
        gpio_init(mux_select_gpio[bit]);
        gpio_set_dir(mux_select_gpio[bit], GPIO_OUT);
        gpio_put(mux_select_gpio[bit], 0);
    }

    gpio_init(PIN_MUX_EN);
    gpio_set_dir(PIN_MUX_EN, GPIO_OUT);
    gpio_put(PIN_MUX_EN, 1); /* CD74HC4067 ENはLow有効 */

    adc_init();
    for (uint8_t adc = 0; adc < ADC_COUNT; ++adc) {
        adc_gpio_init(adc_gpio[adc]);
    }
}

static void read_all_sensors(uint16_t raw[KEY_COUNT]) {
    for (uint8_t channel = 0; channel < MUX_CHANNEL_COUNT; ++channel) {
        set_mux_address(channel);
        busy_wait_us_32(MUX_SETTLE_US);

        for (uint8_t adc = 0; adc < ADC_COUNT; ++adc) {
            adc_select_input(adc);
            (void)adc_read(); /* ADC内部入力MUX切替直後の値を破棄 */
            raw[adc_key_index[adc][channel]] = adc_read();
        }
    }
}

int main(void) {
    stdio_init_all();
    initialize_hardware();

    /* PC側がUSB CDCポートを開くまでセンサー電源を入れずに待機。 */
    while (!stdio_usb_connected()) {
        tight_loop_contents();
    }

    gpio_put(PIN_SENSOR_POWER_EN, 1);
    sleep_ms(10); /* TPS22919とセンサー電源レールの立上り待ち */
    gpio_put(PIN_MUX_EN, 0); /* MUX有効 */

    printf("timestamp_us,sequence,key1_raw,key2_raw,key3_raw,key4_raw,key5_raw,key6_raw,key7_raw,key8_raw,key9_raw\n");
    fflush(stdout);

    uint16_t raw[KEY_COUNT] = {0};
    uint32_t sequence = 0;
    while (true) {
        read_all_sensors(raw);
        const uint64_t timestamp_us = time_us_64();
        printf("%llu,%lu", (unsigned long long)timestamp_us, (unsigned long)sequence);
        for (uint8_t key = 0; key < KEY_COUNT; ++key) {
            printf(",%u", (unsigned int)raw[key]);
        }
        printf("\n");
        fflush(stdout);
        ++sequence;
        sleep_ms(SAMPLE_INTERVAL_MS);
    }
}
