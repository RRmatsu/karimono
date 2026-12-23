#pragma once

#include <stdbool.h>
#include <stdint.h>

#define KARIMONO_KEY_COUNT 47

typedef struct {
    uint16_t actuation;       /* 0-1000: 押し込み量 */
    uint16_t release;         /* RT無効時の固定リリース位置 */
    uint16_t rapid_trigger;   /* RT有効時のピークからの戻り量 */
    bool rapid_trigger_enabled;
} rt_config_t;

typedef struct {
    bool pressed;
    uint16_t peak;
    uint16_t trough;
    bool waiting_for_repress;
} rt_key_state_t;

void rt_engine_init(void);
void rt_engine_set_config(uint8_t key, const rt_config_t *config);
bool rt_engine_get_config(uint8_t key, rt_config_t *config);

/* travel は校正済み押し込み量。0=解放、1000=底打ち。戻り値は押下状態。 */
bool rt_engine_update(uint8_t key, uint16_t travel);
