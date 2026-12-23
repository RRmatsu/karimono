#pragma once

/* karimono基板：RP2040 + W25Q128JV（128Mbit / 16MiB）候補。 */
#include "boards/pico.h"

#undef PICO_FLASH_SIZE_BYTES
#define PICO_FLASH_SIZE_BYTES (16 * 1024 * 1024)
