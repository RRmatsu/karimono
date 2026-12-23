#include "usb_hid.h"

#include <string.h>
#include "sensor_calibration.h"
#include "sensor_settings.h"
#include "rt_engine.h"
#include "keymap.h"
#include "tusb.h"

#define KARIMONO_FEATURE_REPORT_ID 2u
#define KARIMONO_FEATURE_REPORT_SIZE 64u
#define KARIMONO_USB_VID 0xCAFEu
#define KARIMONO_USB_PID 0x4010u

#ifndef KARIMONO_FW_VERSION_MAJOR
#define KARIMONO_FW_VERSION_MAJOR 0
#endif
#ifndef KARIMONO_FW_VERSION_MINOR
#define KARIMONO_FW_VERSION_MINOR 1
#endif
#ifndef KARIMONO_FW_VERSION_PATCH
#define KARIMONO_FW_VERSION_PATCH 0
#endif

enum {
    CMD_GET_INFO = 0x01,
    CMD_GET_RAW = 0x02,
    CMD_SET_CALIBRATION = 0x03,
    CMD_GET_CALIBRATION = 0x04,
    CMD_SAVE_SETTINGS = 0x05,
    CMD_LOAD_SETTINGS = 0x06,
    CMD_GET_STATUS = 0x07,
    CMD_GET_RT_CONFIG = 0x08,
    CMD_SET_RT_CONFIG = 0x09,
    CMD_ENTER_BOOTSEL = 0x0A,
    CMD_GET_KEYMAP = 0x0B,
    CMD_SET_KEYMAP = 0x0C
};
enum {
    STATUS_OK = 0x00,
    STATUS_UNKNOWN_COMMAND = 0x01,
    STATUS_INVALID_KEY = 0x02,
    STATUS_INVALID_ARGUMENT = 0x03,
    STATUS_NOT_CALIBRATED = 0x04,
    STATUS_FLASH_ERROR = 0x05,
    STATUS_SENSOR_NOT_READY = 0x07
};

static uint8_t last_report[8];
static bool have_last_report;
static uint8_t host_led_report;
static uint16_t latest_raw[KARIMONO_KEY_COUNT];
static bool sensors_ready;
static bool bootsel_request_pending;
static uint8_t feature_response[KARIMONO_FEATURE_REPORT_SIZE];

static uint16_t read_u16(const uint8_t *p) {
    return (uint16_t)p[0] | ((uint16_t)p[1] << 8);
}
static void write_u16(uint8_t *p, uint16_t value) {
    p[0] = (uint8_t)value;
    p[1] = (uint8_t)(value >> 8);
}
static void process_feature_request(const uint8_t *request, uint8_t *response) {
    memset(response, 0, KARIMONO_FEATURE_REPORT_SIZE);
    response[0] = request[0];
    response[2] = request[2]; /* sequence */
    response[3] = request[3]; /* key_id */
    const uint8_t key = request[3];

    switch (request[0]) {
    case CMD_GET_INFO:
        response[1] = STATUS_OK;
        write_u16(&response[4], 0x0001); /* protocol 0.1 */
        write_u16(&response[6], KARIMONO_KEY_COUNT);
        write_u16(&response[8], 0x001F); /* raw + calibration + Flash + RT + BOOTSEL + keymap */
        write_u16(&response[10], KARIMONO_FW_VERSION_MAJOR);
        write_u16(&response[12], KARIMONO_FW_VERSION_MINOR);
        write_u16(&response[14], KARIMONO_FW_VERSION_PATCH);
        write_u16(&response[16], 0x0001); /* hardware model: karimono-rp2040 */
        write_u16(&response[18], 0x0000); /* hardware revision: 未確定 */
        write_u16(&response[20], KARIMONO_USB_VID);
        write_u16(&response[22], KARIMONO_USB_PID);
        break;
    case CMD_GET_RAW:
        if (key >= KARIMONO_KEY_COUNT) response[1] = STATUS_INVALID_KEY;
        else if (!sensors_ready) response[1] = STATUS_SENSOR_NOT_READY;
        else {
            response[1] = STATUS_OK;
            write_u16(&response[4], latest_raw[key]);
        }
        break;
    case CMD_SET_CALIBRATION: {
        if (key >= KARIMONO_KEY_COUNT) response[1] = STATUS_INVALID_KEY;
        else {
            uint16_t rest = read_u16(&request[4]);
            uint16_t bottom = read_u16(&request[6]);
            response[1] = sensor_calibration_set(key, rest, bottom)
                ? STATUS_OK : STATUS_INVALID_ARGUMENT;
            if (response[1] == STATUS_OK) {
                write_u16(&response[4], rest);
                write_u16(&response[6], bottom);
            }
        }
        break;
    }
    case CMD_GET_CALIBRATION: {
        sensor_calibration_t value;
        if (key >= KARIMONO_KEY_COUNT) response[1] = STATUS_INVALID_KEY;
        else if (!sensor_calibration_get(key, &value) || !value.calibrated)
            response[1] = STATUS_NOT_CALIBRATED;
        else {
            response[1] = STATUS_OK;
            write_u16(&response[4], value.rest_raw);
            write_u16(&response[6], value.bottom_raw);
            write_u16(&response[8], 1);
        }
        break;
    }
    case CMD_SAVE_SETTINGS:
        response[1] = sensor_settings_save() ? STATUS_OK : STATUS_FLASH_ERROR;
        break;
    case CMD_LOAD_SETTINGS:
        response[1] = sensor_settings_load() ? STATUS_OK : STATUS_FLASH_ERROR;
        break;
    case CMD_GET_RT_CONFIG: {
        rt_config_t config;
        if (key >= KARIMONO_KEY_COUNT) response[1] = STATUS_INVALID_KEY;
        else if (!rt_engine_get_config(key, &config)) response[1] = STATUS_INVALID_ARGUMENT;
        else {
            response[1] = STATUS_OK;
            write_u16(&response[4], config.actuation);
            write_u16(&response[6], config.release);
            write_u16(&response[8], config.rapid_trigger);
            response[10] = config.rapid_trigger_enabled ? 1u : 0u;
        }
        break;
    }
    case CMD_SET_RT_CONFIG: {
        if (key >= KARIMONO_KEY_COUNT) response[1] = STATUS_INVALID_KEY;
        else {
            const uint16_t actuation = read_u16(&request[4]);
            const uint16_t release = read_u16(&request[6]);
            const uint16_t rapid_trigger = read_u16(&request[8]);
            const uint8_t enabled = request[10];
            if (actuation < 1u || actuation > 1000u ||
                release >= actuation || rapid_trigger < 1u ||
                rapid_trigger > 1000u || enabled > 1u) {
                response[1] = STATUS_INVALID_ARGUMENT;
            } else {
                const rt_config_t config = {
                    .actuation = actuation,
                    .release = release,
                    .rapid_trigger = rapid_trigger,
                    .rapid_trigger_enabled = enabled != 0u,
                };
                rt_engine_set_config(key, &config);
                response[1] = STATUS_OK;
                write_u16(&response[4], actuation);
                write_u16(&response[6], release);
                write_u16(&response[8], rapid_trigger);
                response[10] = enabled;
            }
        }
        break;
    }
    case CMD_ENTER_BOOTSEL:
        response[1] = STATUS_OK;
        bootsel_request_pending = true;
        break;
    case CMD_GET_KEYMAP: {
        keymap_entry_t entry;
        if (key >= KARIMONO_KEY_COUNT) response[1] = STATUS_INVALID_KEY;
        else if (!keymap_get(key, &entry)) response[1] = STATUS_INVALID_ARGUMENT;
        else {
            response[1] = STATUS_OK;
            response[4] = entry.usage;
            response[6] = entry.modifier;
        }
        break;
    }
    case CMD_SET_KEYMAP: {
        const keymap_entry_t entry = {
            .usage = request[4],
            .modifier = request[6],
        };
        if (key >= KARIMONO_KEY_COUNT) response[1] = STATUS_INVALID_KEY;
        else if (request[5] != 0u || request[7] != 0u ||
                 !keymap_set(key, &entry)) {
            response[1] = STATUS_INVALID_ARGUMENT;
        } else {
            response[1] = STATUS_OK;
            response[4] = entry.usage;
            response[6] = entry.modifier;
        }
        break;
    }
    case CMD_GET_STATUS: {
        uint16_t calibrated = 0;
        for (uint8_t i = 0; i < KARIMONO_KEY_COUNT; ++i) {
            sensor_calibration_t value;
            if (sensor_calibration_get(i, &value) && value.calibrated) ++calibrated;
        }
        response[1] = STATUS_OK;
        write_u16(&response[4], calibrated);
        write_u16(&response[6], sensors_ready ? 1u : 0u);
        write_u16(&response[8], 0u);
        break;
    }
    default:
        response[1] = STATUS_UNKNOWN_COMMAND;
        break;
    }
}

void usb_hid_init(void) {
    memset(last_report, 0, sizeof(last_report));
    memset(latest_raw, 0, sizeof(latest_raw));
    memset(feature_response, 0, sizeof(feature_response));
    have_last_report = false;
    sensors_ready = false;
    bootsel_request_pending = false;
    host_led_report = 0;
    (void)tud_init(0);
}
void usb_hid_task(void) { tud_task(); }
bool usb_hid_is_mounted(void) { return tud_mounted(); }
bool usb_hid_take_bootsel_request(void) {
    const bool requested = bootsel_request_pending;
    bootsel_request_pending = false;
    return requested;
}

void usb_hid_set_sensor_frame(const sensor_frame_t *frame, bool ready) {
    sensors_ready = ready && frame != NULL;
    if (sensors_ready) memcpy(latest_raw, frame->raw, sizeof(latest_raw));
}

bool usb_hid_send_keyboard(uint8_t modifier, const uint8_t keycodes[6]) {
    if (!keycodes || !tud_hid_ready()) return false;
    uint8_t report[8] = {0};
    report[0] = modifier;
    memcpy(&report[2], keycodes, 6);
    if (have_last_report && memcmp(report, last_report, sizeof(report)) == 0) return true;
    if (!tud_hid_keyboard_report(0, modifier, keycodes)) return false;
    memcpy(last_report, report, sizeof(report));
    have_last_report = true;
    return true;
}

uint16_t tud_hid_get_report_cb(uint8_t instance, uint8_t report_id,
                               hid_report_type_t report_type,
                               uint8_t *buffer, uint16_t reqlen) {
    (void)instance;
    if (buffer == NULL) return 0;
    if (report_id == KARIMONO_FEATURE_REPORT_ID &&
        report_type == HID_REPORT_TYPE_FEATURE) {
        uint16_t length = reqlen < KARIMONO_FEATURE_REPORT_SIZE
            ? reqlen : KARIMONO_FEATURE_REPORT_SIZE;
        memcpy(buffer, feature_response, length);
        return length;
    }
    if (report_id == 0 && report_type == HID_REPORT_TYPE_INPUT) {
        uint16_t length = reqlen < sizeof(last_report) ? reqlen : sizeof(last_report);
        memcpy(buffer, last_report, length);
        return length;
    }
    return 0;
}

void tud_hid_set_report_cb(uint8_t instance, uint8_t report_id,
                           hid_report_type_t report_type,
                           uint8_t const *buffer, uint16_t bufsize) {
    (void)instance;
    if (report_id == 0 && report_type == HID_REPORT_TYPE_OUTPUT &&
        buffer != NULL && bufsize > 0) {
        host_led_report = buffer[0];
    } else if (report_id == KARIMONO_FEATURE_REPORT_ID &&
               report_type == HID_REPORT_TYPE_FEATURE &&
               buffer != NULL && bufsize == KARIMONO_FEATURE_REPORT_SIZE) {
        process_feature_request(buffer, feature_response);
    }
}
