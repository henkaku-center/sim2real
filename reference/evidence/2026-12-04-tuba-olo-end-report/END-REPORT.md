# Olo: Phase 1 end report

APS-II, Sesame S3 kit (ESP32-S3 SuperMini + PCA9685 servo hub + SSD1306 OLED).
Build period: October to December 2026. Earlier step-by-step notes are in PR #16.

![Olo, final build](olo-final.jpg)

## What Olo is

Olo is a small dancing robot. It started as the 4-leg Sesame S3 and ended as a 3-segment, 6-leg centipede (12 servos), with these parts:
- Round glow domes, a face window and a lace skirt.
- A living face on the OLED.
- A metal touch disc on top.
- A ToF "pick-me-up" sensor underneath.
- A microphone.

The idea: I love dancing but I'm always the last one on the dance floor, so I built a robot that matches my energy.

### Final behaviours

| You do | Olo does |
|---|---|
| Pat the disc on top | Happy face and a dance |
| Tap more than once | Heart eyes |
| Pick it up | Panic face, the legs kick, and it asks to sit; when put down it sits and stays down |
| Say a command (sit, stand, walk, dance, hello) | The face shows the word and the legs move (laptop listens, sends it over Wi-Fi) |
| Clap | Runs the routine once: home → stand → sit → walk → dance → groove |

- **Dance:** choreographed by side. All left legs move together, then all right legs, on a steady beat, and the eyes enjoy it.
- **Walk:** a tripod gait (front-right, middle-left and rear-right step together, then the other three).
- **Power:** it runs from a USB-C wall charger. Final demo photo above.

## Timeline

1. **Steps 1–29 (Oct):** carrier, power, hub, S3, OLED, PWM clock, servos plugged in.
2. **Steps 30–33 (Oct):** centred the shafts, fitted the legs, identified the channels and joint directions, calibrated all 8.
3. **Fresh start (Oct 29):** calibration was off, so I reset to the course firmware and redid the calibration cleanly.
4. **Battery runs (Oct 29–30):** brown-outs and a "dead" hub, traced to wiring and power (see below).
5. **Body (Nov):**
   - Brainstorm: Tachikoma, glow heads, worm, then the centipede.
   - Printed the sphere head; taped two frames together to test a 2-segment body.
   - Moved the legs to the segment centres; designed the hinge, caps and middle segment.
6. **Senses (Nov 14):** metal touch disc, ToF pick-me-up, microphone with laptop voice commands.
7. **Board swap (Nov 30):** the first SuperMini died (3V3 short); I replaced it with the spare and re-checked everything.
8. **6 legs (Dec 1):** printed the middle segment with Grisha's v117 front legs, rewired 12 servos, extended the firmware to 12 joints.
9. **Final (Dec):** charger power, choreographed dance, pat/lift/voice/clap behaviours, lace and decoration.

## What failed and how it was resolved

| Problem | Cause | Fix |
|---|---|---|
| Hub stopped answering after the board was handled | Loose hub sockets | Pressed the hub down; later kept cables slack and the board flat |
| Hub fault and board dropping off USB when a servo moved | USB can't supply servo start current, especially with 8–12 servos connected | Test one servo at a time on USB; real motion only on battery or a wall charger |
| CH0 faulted the hub instantly | Servo plug seated wrong | Re-seated: brown → GND, red → V+, orange → signal |
| One servo ground and jerked | Gears damaged by stalling with a leg attached | Replaced with a spare; no legs before the shafts are centred |
| No hardware stop when the hub failed (a servo kept buzzing) | Guide wires OE to GPIO18, which the SuperMini doesn't have | Moved OE to GPIO7 with a pull-up (later also upstream) |
| Every servo angle would have been off | Hub clock ran 11 % fast | Measured the clock (jumper CH15 → GPIO4) and saved the real value |
| Feet pointed down at Rest; Stand looked strange | Feet fitted 90° off; some signs reversed; my stickers had front/back swapped | Re-indexed the feet, flipped the needed signs, remapped by real position |
| Feet seemed to go "up" in tests | Robot sat on the table, so "down" was blocked | Test feet with the robot propped up |
| "Dead hub" and blank face | Hub VCC wire not connected (hub back-fed to 1.4 V through I²C) | Re-did the hub VCC connection; measure VCC directly, not just continuity |
| Brown-out resets on battery during Stand | All servos starting at once sag the 5 V rail | Soft start, one joint at a time for the heavy poses |
| Demo ran while USB was plugged in | Firmware checked "serial port open" instead of "USB cable"; after a flash reset it didn't see USB in time | Detect the USB host properly and never start the demo with USB attached |
| Battery and USB on at the same time (several times) | Battery switch left on while plugging USB | Rule: never both; the log shows it (brown-out or demo after a USB boot) |
| Face went black when the laptop joined Wi-Fi | Supply dip resets the OLED | Face re-sends its settings and re-detects the screen |
| Face dark again and again | Loose OLED wires; later the OLED's VCC sat on the hub's OE pin (header order from the GND end: GND, OE, SCL, SDA, VCC, V+) | Re-seated wires; moved OLED VCC to the VCC pin |
| Mouth not visible | Drawn behind the window edge | Moved the mouth up and drew it thicker |
| Board dead, no USB device | 3V3 shorted on the first SuperMini | Replaced with the spare SuperMini |
| Mic too noisy, wrong words ("sit" heard as "sick", "dance" as "done") | Loose mic wires, low-frequency rumble, sound-alikes | Re-routed wires; speech-band filter; sound-alike words mapped to commands |
| ToF read 3 cm all the time, no panic | Sensor mounted backwards | Window side (two small lenses) faces the floor |
| Board kept rebooting (crash loop) | ToF library divided by zero on a bad sensor read | Only start the ToF when it really answers |
| 12 servos browned out on battery | Battery/regulator can't feed 12 servos at once | Run from a USB-C wall charger; fewer joints moving at once on battery |
| 6-leg walk crept and splayed the front legs | The 4-leg walk swings the front hips the full 0–180° | New tripod gait with smaller hip swings |
| Dance looked random and robotic | Joints played one by one | Choreographed by side: all left legs together, then all right legs |
| Bambu Studio flagged non-manifold edges; printer microSD error | Touching faces in the head STL; card read error | Re-exported clean STLs; re-seated the card |

## What I learned

- **Power is the hardest part.**
  - USB is for flashing and single-servo checks only.
  - Never connect USB and the battery together.
  - 12 servos need a real 5 A supply.
- **Measure, don't assume.** Measure the hub VCC, the clock and the reset reason; reading a log after a battery run beats guessing.
- **Wiring order matters.** Header pin order, plug orientation and sensor direction caused most of the "dead" moments.
- **Test safely.**
  - No legs until the shafts are centred.
  - Test feet with the robot propped up.
  - Change plugs only with everything unplugged.
- **Make the body fit the electronics.** The OLED was bigger and deeper than planned, so it needed a real face window.
- **Movement design matters as much as the hardware.** Grouped, on-beat moves look like dancing; one-by-one moves look like a machine.

## Open for Phase 2

- **Power:** a 5 A+ regulator (or UBEC) and a charged battery, so Olo dances without the charger cable.
- **Voice without a laptop:** a digital (I²S) mic and a board with more flash; or a Raspberry Pi on Tailscale that listens to audio (words and beats) and sends moves to Olo.
- **Reliability:** secure the OLED, ToF and mic connectors (tape or hot glue).
- **Alignment:** the right-side feet.

## Feedback for the course

1. The SuperMini has no GPIO18, so the guide's OE wiring can't be followed as written; GPIO7 worked.
2. The hub sockets on the carrier are loose and cause I²C faults when handled.
3. A warning that USB cannot power servo moves would have saved many failed tests.
4. The LM2596 (~2 A) is too weak for more than a few servos moving at once; a 5 A part would help.
5. The hub's VCC/OE header order is easy to get wrong; a labelled photo in the guide would help.
