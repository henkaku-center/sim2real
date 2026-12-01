// SPDX-License-Identifier: Apache-2.0
#pragma once
#include <Arduino.h>
#include <esp32-hal-rmt.h>

namespace sesame_ring {
constexpr uint8_t PIN = 1;

// Uniform white/off broadcast: enough data for 32 RGB or 24 RGBW pixels.
// Equal channel values work with either byte order; excess data leaves DOUT.
inline bool allPixels(uint8_t brightness) {
  if (!rmtInit(PIN, RMT_TX_MODE, RMT_MEM_NUM_BLOCKS_1, 20000000)) return false;
  static rmt_data_t symbols[96 * 8] = {};
  unsigned at = 0;
  for (unsigned byte = 0; byte < 96; ++byte) for (int bit = 7; bit >= 0; --bit) {
    const bool one = brightness & (1u << bit);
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
