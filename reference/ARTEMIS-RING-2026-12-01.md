# Artemis-connected ring diagnostic and startup face — December 1

## Current startup: autonomous disco mode

After visually confirming the ring and the rotating head worked, Grisha
explicitly requested startup star eyes, ring illumination and continuous head
rotation. This supersedes the earlier test-only/OFF-at-startup descriptions.

Startup now draws two filled five-point star eyes and a smile, with no debug
banner over that face. The whole-ring GPIO1 white broadcast stays on at64/255.
Channel15 continuously receives1700us, the same pulse used in the demonstrated
rotation test. Leg channels remain fullyOFF. Internal AUTO ownership maintains
only this head mode; it requires neither USB nor a host heartbeat. I2C faults
still switch outputs off, without automatic rearming after the fault.

`disco on` restores this mode; `disco off` stops the motor and extinguishes the
ring. `stop`, `off`, `head stop` and BOOT stop motor output. Display-only face
changes remain available during AUTO ownership. `face stars` selects the new
face explicitly. There is no automatic leg gait or physical head-angle claim.

Recompiled1031305bytes/51896globalRAM and flashed with verified hashes, no full
erase. Calibration JSON again unchanged. Actual startup/status after6seconds
without any external heartbeat: mode8,outputs32768 (CH15 only),hub1,fault0,
owner4 (AUTO),head_channel15,requested_us1700,disco=on,face=stars. The mode was
left running as requested. Physical star-eye appearance awaits user feedback.

## Earlier finite channel15 test

User requested the final rotating-servo check and confirmed it is360° continuous
rotation. Inspection corrected an earlier assumption: this older firmware's
normal raw servo gate only accepts channels0–7, even though PCA9685 has16 outputs.
Added a separate transient Head mode and `head test` / `head stop`, rather than
indexing the eight-leg arrays with15. The output planner emits onlyCH15 in Head
mode, including when a stale leg-enabled mask is present. Ordinary joint setters
are rejected in this mode. `off`, `stop`, and the physical BOOT stop cancel it.

The finite test sends1700us for2seconds, nominal1500us neutral for1second, then
all outputsOFF. Its local heartbeat lasts only for this three-second test;
the underlying watchdog remains in other Head-mode use. No autonomous boot
rotation is introduced. Startup happy face and GPIO1 whole-ring test are retained.

New native channel-isolation/neutral/invalid-pulse/watchdog assertions passed
under AddressSanitizer+UBSan, as did the existing native S3 tests. Arduino build
1029313bytes/51896globalRAM; flash hashes verified. Calibration JSON remains
identical. Actual serial test returned OK HEAD, HEAD neutral1500us, OFF head test
complete, then outputs0/hub1/fault0. Physical rotation and neutral accuracy await
the user's observation; command acknowledgement is not physical confirmation.

User has now visually confirmed the GPIO1 ring lights and the happy OLED face.
The first-pixel/GPIO12 notes below are historical.

## Latest pin change: GPIO1

The user observed no light during the GPIO12 whole-ring test and requested
moving DIN toGPIO1. Updated the pin constant and acknowledgement, rebuilt and
flashed successfully. Calibration JSON again unchanged; status outputs0/hub1/
fault0. Startup happy face retained. The GPIO1 lighting test has not yet run;
wait for the user to finish moving DIN before interpreting a test result.
Branch/worktree names retain gpio12 as historical names, not the active pin.

## Current whole-ring test

User rejected the hard-to-see first-pixel test and explicitly requested the
whole ring. Updated `ring test` broadcasts equal white-channel value64/255 for
10seconds, followed by automatic off.96channel bytes cover32RGB or24RGBW LEDs;
the photographed ring is smaller, and excess data leaves the disconnected DOUT.
`ring off` and startup now clear the entire broadcast range. No LED count or
colour order is inferred for individual addressing; this is uniform white/off.

Recompiled:1028453bytes flash,51880bytes globalRAM. Reflashed without full erase;
all image hashes verified. JSON calibration still identical to the private
pre-flash export. Firmware acknowledged `OK RING all LEDs GPIO12 white 10s`,
then `RING OFF automatic`. Status outputs0/hub1/fault0 afterward. User confirmed
the happy OLED face works; physical whole-ring illumination still awaits their
observation. The earlier first-pixel implementation below is historical.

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

Historical planning note (superseded by dedicated Head mode above): channel15
was initially assumed to be available through the normal raw-channel interface.
A continuous-rotation servo needs pulse-width speed/neutral calibration, not a
joint-angle assumption; the reference1615.28us midpoint is not proof of its stop
pulse. Channel15 also serves the reference clock-calibration feature, so it is
not an unused output for such a calibration while this servo is connected.
