cmake_minimum_required(VERSION 3.13)

# Pico SDKの場所は -DPICO_SDK_PATH または環境変数で指定する。
if(NOT PICO_SDK_PATH AND DEFINED ENV{PICO_SDK_PATH})
    set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
if(NOT PICO_SDK_PATH)
    message(FATAL_ERROR "PICO_SDK_PATHを指定してください")
endif()
set(PICO_BOARD_HEADER_DIRS ${CMAKE_CURRENT_LIST_DIR}/boards)
include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)

# Pico SDK 2.1.1のリンカー領域をFlash末尾8KiB分だけ縮小する。
# ボードヘッダー由来のPICO_FLASH_SIZE_BYTES（Flash APIの物理容量）は変更しない。
set(PICO_FLASH_SIZE_BYTES "16 * 1024 * 1024 - 2 * 4096")

project(karimono_firmware VERSION 0.1.0 LANGUAGES C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

pico_sdk_init()

# pico_sdk_init()が提供するtinyusb_deviceターゲットをリンクする。

add_executable(karimono_firmware
    src/main.c
    src/sensor_scan.c
    src/sensor_calibration.c
    src/sensor_settings.c
    src/sensor_power.c
    src/rt_engine.c
    src/keymap.c
    src/usb_hid.c
    src/usb_descriptors.c
)

target_include_directories(karimono_firmware PRIVATE include)
target_compile_definitions(karimono_firmware PRIVATE
    KARIMONO_FW_VERSION_MAJOR=${PROJECT_VERSION_MAJOR}
    KARIMONO_FW_VERSION_MINOR=${PROJECT_VERSION_MINOR}
    KARIMONO_FW_VERSION_PATCH=${PROJECT_VERSION_PATCH}
)
target_link_libraries(karimono_firmware
    pico_stdlib
    hardware_adc
    hardware_gpio
    hardware_flash
    pico_flash
    tinyusb_device
)

pico_enable_stdio_usb(karimono_firmware 0)
pico_enable_stdio_uart(karimono_firmware 0)
pico_add_extra_outputs(karimono_firmware)


# 9キー磁気干渉試験用。通常の47キーHIDファームウェアとは別UF2で出力する。
add_executable(karimono_9key_adc_logger
    src/diagnostic_9key_main.c
)
target_link_libraries(karimono_9key_adc_logger
    pico_stdlib
    hardware_adc
    hardware_gpio
)
pico_enable_stdio_usb(karimono_9key_adc_logger 1)
pico_enable_stdio_uart(karimono_9key_adc_logger 0)
pico_add_extra_outputs(karimono_9key_adc_logger)
