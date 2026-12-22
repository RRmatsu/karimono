#include "pico/stdlib.h"
#include "hall_scan.h"
#include "rapid_trigger.h"
#include "keyboard_hid.h"
int main(void){
 stdio_init_all();hall_scan_init();rt_init();keyboard_hid_init();
 uint16_t raw[KARIMONO_KEY_COUNT];bool pressed[KARIMONO_KEY_COUNT]={false};
 while(true){
  hall_scan_read(raw);
  for(uint8_t k=0;k<KARIMONO_KEY_COUNT;k++)pressed[k]=rt_update(k,raw[k]);
  keyboard_hid_update(pressed);keyboard_hid_task();
 }
}
