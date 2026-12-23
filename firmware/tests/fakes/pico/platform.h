#pragma once
#include <stdint.h>
#include "mock_flash.h"
#define PICO_FLASH_SIZE_BYTES 8192u
#define XIP_BASE ((uintptr_t)mock_flash)
