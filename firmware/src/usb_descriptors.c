#include "tusb.h"

enum {
    ITF_NUM_HID = 0,
    ITF_NUM_TOTAL
};

enum {
    EPNUM_HID = 0x81
};

/* 開発用仮VID/PID。量産・一般配布前に正式な割当へ変更すること。 */
#define KARIMONO_USB_VID 0xCAFE
#define KARIMONO_USB_PID 0x4010

#define CONFIG_TOTAL_LEN (TUD_CONFIG_DESC_LEN + TUD_HID_DESC_LEN)

static tusb_desc_device_t const device_descriptor = {
    .bLength = sizeof(tusb_desc_device_t),
    .bDescriptorType = TUSB_DESC_DEVICE,
    .bcdUSB = 0x0200,
    .bDeviceClass = 0x00,
    .bDeviceSubClass = 0x00,
    .bDeviceProtocol = 0x00,
    .bMaxPacketSize0 = CFG_TUD_ENDPOINT0_SIZE,
    .idVendor = KARIMONO_USB_VID,
    .idProduct = KARIMONO_USB_PID,
    .bcdDevice = 0x0100,
    .iManufacturer = 1,
    .iProduct = 2,
    .iSerialNumber = 0,
    .bNumConfigurations = 1
};

uint8_t const *tud_descriptor_device_cb(void) {
    return (uint8_t const *)&device_descriptor;
}

uint8_t const hid_report_descriptor[] = {
    TUD_HID_REPORT_DESC_KEYBOARD(),
    0x06, 0x00, 0xFF,       /* Usage Page (Vendor 0xFF00) */
    0x09, 0x01,             /* Usage */
    0xA1, 0x01,             /* Collection (Application) */
    0x85, 0x02,             /* Report ID 2 */
    0x09, 0x02,             /* Usage */
    0x15, 0x00,             /* Logical Minimum 0 */
    0x26, 0xFF, 0x00,       /* Logical Maximum 255 */
    0x75, 0x08,             /* Report Size 8 bits */
    0x96, 0x40, 0x00,       /* Report Count 64 */
    0xB1, 0x02,             /* Feature (Data, Variable, Absolute) */
    0xC0                    /* End Collection */
};

uint8_t const *tud_hid_descriptor_report_cb(uint8_t instance) {
    (void)instance;
    return hid_report_descriptor;
}

static uint8_t const configuration_descriptor[] = {
    TUD_CONFIG_DESCRIPTOR(
        1,
        ITF_NUM_TOTAL,
        0,
        CONFIG_TOTAL_LEN,
        0x80, /* Bus-powered; remote wakeup is not advertised. */
        500
    ),
    TUD_HID_DESCRIPTOR(
        ITF_NUM_HID,
        0,
        HID_ITF_PROTOCOL_KEYBOARD,
        sizeof(hid_report_descriptor),
        EPNUM_HID,
        CFG_TUD_HID_EP_BUFSIZE,
        1
    )
};

uint8_t const *tud_descriptor_configuration_cb(uint8_t index) {
    (void)index;
    return configuration_descriptor;
}

static uint16_t string_descriptor[32];

uint16_t const *tud_descriptor_string_cb(uint8_t index, uint16_t langid) {
    (void)langid;

    const char *text;
    switch (index) {
        case 0:
            string_descriptor[0] = (uint16_t)((TUSB_DESC_STRING << 8) | 4);
            string_descriptor[1] = 0x0409;
            return string_descriptor;
        case 1: text = "karimono"; break;
        case 2: text = "karimono Hall Effect Keyboard"; break;
        default: return NULL;
    }

    unsigned length = 0;
    while (text[length] && length < 30) {
        string_descriptor[1 + length] = (uint8_t)text[length];
        ++length;
    }
    string_descriptor[0] = (uint16_t)((TUSB_DESC_STRING << 8) | (2 * length + 2));
    return string_descriptor;
}
