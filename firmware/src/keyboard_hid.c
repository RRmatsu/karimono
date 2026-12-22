#include "keyboard_hid.h"
#include "tusb.h"
static const uint8_t report_desc[]={TUD_HID_REPORT_DESC_KEYBOARD()};
static const uint8_t keycodes[KARIMONO_KEY_COUNT]={
 HID_KEY_ESCAPE,HID_KEY_1,HID_KEY_2,HID_KEY_3,HID_KEY_4,HID_KEY_5,HID_KEY_6,HID_KEY_7,HID_KEY_8,HID_KEY_9,HID_KEY_0,
 HID_KEY_TAB,HID_KEY_Q,HID_KEY_W,HID_KEY_E,HID_KEY_R,HID_KEY_T,HID_KEY_Y,HID_KEY_U,HID_KEY_I,HID_KEY_O,HID_KEY_P,
 HID_KEY_CAPS_LOCK,HID_KEY_A,HID_KEY_S,HID_KEY_D,HID_KEY_F,HID_KEY_G,HID_KEY_H,HID_KEY_J,HID_KEY_K,HID_KEY_L,
 HID_KEY_LEFT_SHIFT,HID_KEY_Z,HID_KEY_X,HID_KEY_C,HID_KEY_V,HID_KEY_B,HID_KEY_N,HID_KEY_M,HID_KEY_ENTER,
 HID_KEY_LEFT_CTRL,HID_KEY_LEFT_GUI,HID_KEY_LEFT_ALT,HID_KEY_SPACE,0,0
};
uint8_t const *tud_hid_descriptor_report_cb(uint8_t instance){(void)instance;return report_desc;}
uint16_t tud_hid_get_report_cb(uint8_t instance,uint8_t id,hid_report_type_t type,uint8_t *buffer,uint16_t len){
 (void)instance;(void)id;(void)type;(void)buffer;(void)len;return 0;
}
void tud_hid_set_report_cb(uint8_t instance,uint8_t id,hid_report_type_t type,uint8_t const *buffer,uint16_t size){
 (void)instance;(void)id;(void)type;(void)buffer;(void)size;
}
void keyboard_hid_init(void){tusb_init();}
void keyboard_hid_task(void){tud_task();}
void keyboard_hid_update(const bool pressed[KARIMONO_KEY_COUNT]){
 if(!tud_hid_ready())return;
 uint8_t mods=0,keys[6]={0},n=0;
 for(uint8_t i=0;i<KARIMONO_KEY_COUNT;i++){
  if(!pressed[i]||keycodes[i]==0)continue;
  uint8_t code=keycodes[i];
  if(code>=HID_KEY_CONTROL_LEFT&&code<=HID_KEY_GUI_RIGHT){uint8_t bit=code-HID_KEY_CONTROL_LEFT;if(bit<8)mods|=(uint8_t)(1u<<bit);}
  else if(n<6)keys[n++]=code;
 }
 tud_hid_keyboard_report(0,mods,keys);
}
