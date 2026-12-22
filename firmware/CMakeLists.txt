cmake_minimum_required(VERSION 3.13)

# Pico SDKの場所は -DPICO_SDK_PATH または環境変数で指定する。
if(NOT PICO_SDK_PATH AND DEFINED ENV{PICO_SDK_PATH})
    set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
if(NOT PICO_SDK_PATH)
    message(FATAL_ERROR "PICO_SDK_PATHを指定してください")
endif()
include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)

project(karimono_firmware C CXX ASM)
set(CMAKE_C_STANDARD 11)
set(CMAKE_CXX_STANDARD 17)

pico_sdk_init()

# Pico SDKに同梱されたTinyUSBを使用する。
add_subdirectory(${PICO_SDK_PATH}/lib/tinyusb ${CMAKE_CURRENT_BINARY_DIR}/tinyusb)
target_include_directories(tinyusb_device INTERFACE ${CMAKE_CURRENT_LIST_DIR}/include)

add_executable(karimono_firmware
    src/main.c
    src/sensor_scan.c
    src/sensor_calibration.c
    src/sensor_power.c
    src/rt_engine.c
    src/keymap.c
    src/usb_hid.c
    src/usb_descriptors.c
)

target_include_directories(karimono_firmware PRIVATE include)
target_link_libraries(karimono_firmware
    pico_stdlib
    hardware_adc
    hardware_gpio
    tinyusb_device
)

pico_enable_stdio_usb(karimono_firmware 0)
pico_enable_stdio_uart(karimono_firmware 0)
pico_add_extra_outputs(karimono_firmware)
