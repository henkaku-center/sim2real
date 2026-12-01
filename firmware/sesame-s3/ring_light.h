// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <Arduino.h>
#include <esp32-hal-rmt.h>

namespace sesame_ring {
constexpr uint8_t PIN = 12;

// First-pixel diagnostic only: GRB plus a zero white byte. A 24-bit RGB
// pixel consumes the first three bytes; a 32-bit RGBW pixel consumes all four.
// No other pixel receives a complete colour. Exact ring type/count is pending.
inline bool firstPixel(uint8_t red, uint8_t green, uint8_t blue) {
  if (!rmtInit(PIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 20000000)) return false;
  const uint8_t bytes[] = {green, red, blue, 0};
  rmt_data_t symbols[32] = {};
  unsigned at = 0;
  for (const uint8_t value : bytes) for (int bit = 7; bit >= 0; --bit) {
    const bool one = value & (1u << bit);
    symbols[at].level0 = 1;
    symbols[at].duration0 = one ? 14 : 7;
    symbols[at].level1 = 0;
    symbols[at].duration1 = one ? 11 : 18;
    ++at;
  }
  const bool ok = rmtWrite(PIN, symbols, RMT_SYMBOLS_OF(symbols), 20);
  delayMicroseconds(100);
  return ok;
}
} // namespace sesame_ring
