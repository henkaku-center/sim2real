// SPDX-License-Identifier: Apache-2.0
#include <cassert>
#include <cmath>
#include "safe_action.h"

int main() {
  using namespace sesame;
  SafeAction gate;
  uint16_t wanted[16];
  constexpr uint8_t prescale = 101;
  assert(gate.arm(Mode::Head, -1, 100));
  gate.headPulseUs = 1700;
  gate.enabled = 255; // Even a stale leg mask cannot drive legs in head mode.
  assert(planOutputs(gate, prescale, wanted));
  for (int ch = 0; ch < 15; ++ch) assert(wanted[ch] == 4096);
  assert(wanted[15] == pulseTicks(1700, gate.cal.oscillator, prescale));
  assert(!gate.set(0, 100, 101));
  gate.headPulseUs = 1500;
  assert(planOutputs(gate, prescale, wanted));
  assert(wanted[15] == pulseTicks(1500, gate.cal.oscillator, prescale));
  gate.headPulseUs = NAN;
  assert(!planOutputs(gate, prescale, wanted));
  for (auto value : wanted) assert(value == 4096);
  gate.headPulseUs = 1700;
  assert(!gate.step(601)); // A non-test head session retains the watchdog.
  assert(planOutputs(gate, prescale, wanted));
  for (auto value : wanted) assert(value == 4096);
}
