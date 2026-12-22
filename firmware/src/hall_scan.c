#include "hall_scan.h"
#include "hardware/adc.h"
#include "hardware/gpio.h"
#include "pico/stdlib.h"
typedef struct { uint8_t mux; uint8_t channel; } key_route_t;
/* Order matches docs/key-layout-draft.csv and hardware/sensor-mux-assignment.csv. */
static const key_route_t routes[KARIMONO_KEY_COUNT] = {
{0,0},{1,0},{2,0},{0,1},{1,1},{2,1},{0,2},{1,2},{2,2},{0,3},{1,3},{2,3},
{0,4},{1,4},{2,4},{0,5},{1,5},{2,5},{0,6},{1,6},{2,6},{0,7},{1,7},{2,7},
{0,8},{1,8},{2,8},{0,9},{1,9},{2,9},{0,10},{1,10},{2,10},{0,11},{1,11},
{2,11},{0,12},{1,12},{2,12},{0,13},{1,13},{2,13},{0,14},{1,14},{2,14},{0,15},{1,15}
};
static const uint8_t adc_inputs[3] = {0,1,2};
static uint16_t mux_samples[3][16];
static void mux_set_address(uint8_t a) {
 gpio_put(PIN_MUX_S0,(a>>0)&1u); gpio_put(PIN_MUX_S1,(a>>1)&1u);
 gpio_put(PIN_MUX_S2,(a>>2)&1u); gpio_put(PIN_MUX_S3,(a>>3)&1u);
}
void hall_scan_init(void) {
 const uint8_t pins[4]={PIN_MUX_S0,PIN_MUX_S1,PIN_MUX_S2,PIN_MUX_S3};
 for(unsigned i=0;i<4;i++){gpio_init(pins[i]);gpio_set_dir(pins[i],GPIO_OUT);gpio_put(pins[i],0);}
 gpio_init(PIN_MUX_EN);gpio_set_dir(PIN_MUX_EN,GPIO_OUT);gpio_put(PIN_MUX_EN,1);
 adc_init(); adc_gpio_init(PIN_MUX1_SIG); adc_gpio_init(PIN_MUX2_SIG); adc_gpio_init(PIN_MUX3_SIG);
 gpio_put(PIN_MUX_EN,0);
}
void hall_scan_read(uint16_t raw[KARIMONO_KEY_COUNT]) {
 for(uint8_t a=0;a<16;a++){
  mux_set_address(a); sleep_us(3);
  for(uint8_t m=0;m<3;m++){adc_select_input(adc_inputs[m]);sleep_us(2);mux_samples[m][a]=adc_read();}
 }
 for(uint8_t k=0;k<KARIMONO_KEY_COUNT;k++) raw[k]=mux_samples[routes[k].mux][routes[k].channel];
}
