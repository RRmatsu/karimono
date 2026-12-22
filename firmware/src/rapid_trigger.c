#include "rapid_trigger.h"
#include <string.h>
static rt_config_t configs[KARIMONO_KEY_COUNT];
static rt_key_state_t states[KARIMONO_KEY_COUNT];
static bool enabled=true;
static float clamp01(float x){return x<0.0f?0.0f:(x>1.0f?1.0f:x);}
void rt_init(void){
 memset(states,0,sizeof(states));
 for(uint8_t i=0;i<KARIMONO_KEY_COUNT;i++){
  configs[i].raw_min=0;
  configs[i].raw_max=4095;
  configs[i].actuation=0.55f;
  configs[i].release_threshold=0.45f;
  configs[i].press_delta=0.025f;
  configs[i].release_delta=0.025f;
  configs[i].inverted=SENSOR_INVERTED;
  states[i].trough=0.0f;
 }
}
void rt_set_enabled(bool value){enabled=value;}
bool rt_is_enabled(void){return enabled;}
void rt_set_key_config(uint8_t key,const rt_config_t *cfg){
 if(key<KARIMONO_KEY_COUNT&&cfg)configs[key]=*cfg;
}
bool rt_update(uint8_t key,uint16_t raw){
 if(key>=KARIMONO_KEY_COUNT)return false;
 const rt_config_t *c=&configs[key];
 rt_key_state_t *s=&states[key];
 uint16_t span=c->raw_max>c->raw_min?(c->raw_max-c->raw_min):1;
 float p=clamp01((float)((int32_t)raw-(int32_t)c->raw_min)/(float)span);
 if(c->inverted)p=1.0f-p;
 s->position=p;

 if(!enabled){
  if(s->pressed){if(p<=c->release_threshold)s->pressed=false;}
  else if(p>=c->actuation)s->pressed=true;
  s->peak=p;
  s->trough=p;
  return s->pressed;
 }

 if(s->pressed){
  if(p>s->peak)s->peak=p;
  if((s->peak-p)>=c->release_delta){
   s->pressed=false;
   s->trough=p;
  }
 }else{
  if(p<s->trough)s->trough=p;
  if(!s->activated){
   if(p>=c->actuation){
    s->pressed=true;
    s->activated=true;
    s->peak=p;
   }
  }else if((p-s->trough)>=c->press_delta){
   s->pressed=true;
   s->peak=p;
  }
 }
 return s->pressed;
}
bool rt_key_pressed(uint8_t key){
 return key<KARIMONO_KEY_COUNT?states[key].pressed:false;
}
