# Artemis-connected ring diagnostic and startup face — December 1

User explicitly requested flashing new firmware, a happy startup face and
checking an LED ring powered from5V/GND with DIN on GPIO12. They confirmed
DOUT disconnected and corrected the extra continuous-rotation servo's PCA9685
channel from17 to15. No channel15 or leg motion was requested or sent.

Device: ESP32-S3 native USB `90:DA:72:73:A4:F0` on Artemis. Existing firmware
reported manifest `8d75c0ea0b2c68e7`; matching source candidate is `1aea3c8`.
The feature branch preserves that manifest rather than upgrading motion-space
or calibration definitions. A matching manifest is not a byte-identical backup
of the old application. Existing main checkout was clean and left untouched.

Changes:
- Startup selects `happy`, with the bench/debug overlay disabled by default.
- `ring test` sends low-brightness RGB8/8/8 to the first pixel for5seconds.
- `ring off` clears the first pixel. Startup also clears that pixel.
- GPIO12 uses the installed ESP32 core's public RMT API,20MHz ticks with800kHz
  symbols. Sends GRB plus a zero white byte to allow a first-pixel RGB/RGBW
  diagnostic. Exact ring type/count and full-chain operation remain unverified.
- GPIO13 is not driven. Servo startup remains outputsOFF.

Compiled with existing ArduinoESP32 core3.3.11 and existing Adafruit libraries:
`esp32:esp32:esp32s3:CDCOnBoot=cdc,FlashSize=4M,PartitionScheme=default,PSRAM=disabled,EraseFlash=none`.
Sketch1028517bytes (78%), global variables48808bytes (14%). Upload verified all
written image hashes; no full flash erase. Calibration exported privately before
upload to `~/.local/state/artemis-ring-20261201/calibration-before.json` (0600),
then exported again and compared as JSON: unchanged. No NVS migration/save command.

After upload: `mode=0 outputs=0 hub=1 fault=0 owner=0 motion=none`. Earlier hub0
was no longer present; no claim that the LED code repaired physical wiring.
`ring test` returned `OK RING first pixel GPIO12 dim white 5s`, followed by
`RING OFF automatic`. Final status again outputs0/hub1/fault0. Transmission
and timer acknowledgement do not prove that the physical LED lit; user visual
confirmation is still required. Happy startup selection is source-verified;
the user had confirmed the OLED itself worked before flashing.

Channel15 uses the existing raw-channel PWM interface if subsequently requested.
A continuous-rotation servo needs pulse-width speed/neutral calibration, not a
joint-angle assumption; the reference1615.28us midpoint is not proof of its stop
pulse. Channel15 also serves the reference clock-calibration feature, so it is
not an unused output for such a calibration while this servo is connected.
