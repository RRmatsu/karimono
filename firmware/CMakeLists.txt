cmake_minimum_required(VERSION 3.13)

# Pico SDKの場所は -DPICO_SDK_PATH または環境変数で指定する。
if(NOT PICO_SDK_PATH AND DEFINED ENV{PICO_SDK_PATH})
    set(PICO_SDK_PATH $ENV{PICO_SDK_PATH})
endif()
if(NOT PICO_SDK_PATH)
    message(FATAL_ERROR "PICO_SDK_PATHを指定してください")
endif()
include(${PICO_SDK_PATH}/external/pico_sdk_import.cmake)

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


# 校正値保存用にFlash末尾の2セクター（8KiB）をアプリ領域から除外する。
# PICO_FLASH_SIZE_BYTESは物理Flash容量を示す値のまま維持し、
# リンカーの実行領域だけを縮小する。
set(KARIMONO_FLASH_RESERVED_BYTES "2 * 4096")
math(EXPR KARIMONO_APP_FLASH_SIZE_BYTES
    "(\${PICO_FLASH_SIZE_BYTES}) - (\${KARIMONO_FLASH_RESERVED_BYTES})")
set(PICO_FLASH_SIZE_BYTES_STRING "\${KARIMONO_APP_FLASH_SIZE_BYTES}")
set(KARIMONO_FLASH_LINKER_DIR "\${CMAKE_CURRENT_BINARY_DIR}/karimono_flash_region")
file(MAKE_DIRECTORY "\${KARIMONO_FLASH_LINKER_DIR}")
configure_file(
    "\${PICO_SDK_PATH}/src/rp2_common/pico_standard_link/pico_flash_region.template.ld"
    "\${KARIMONO_FLASH_LINKER_DIR}/pico_flash_region.ld"
    @ONLY
)
pico_add_linker_script_override_path(
    karimono_firmware
    "\${KARIMONO_FLASH_LINKER_DIR}"
    FILES pico_flash_region.ld
)
