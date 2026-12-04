# Kappa power and brownout evidence — December 2026

Student build (shohei81, Yopparatta Kappa); see the
[retrospective](../../retrospectives/2026-12-shohei81.md). Firmware commit
hashes below are on the student's local branch (local, unpublished).

## Observations

- **USB:** holds rest/stand for minutes; full-speed stand reset the board
  (`rst:0x3`, 1d253d6); eight servos moving together gave `E BOD` (4c64caf).
- **One servo at a time** never browned out.
- **Speed cap alone failed:** all eight at 120°/s still browned out (8f345a4).
- **Stagger worked:** 150–250 ms between joints in the stand, 40 ms per step in
  motions (8f345a4, later commits).
- **Low-power mode after a brownout reset** kept the behaviour running.
- **Exhibit supply:** stands and pours browned it out; a supply dip reset the
  hub about once a minute after waking (7ec971a, 1faf864, 66409ef).
- **Battery path never fixed:** 0.2 V measured at the battery plug; the robot
  was exhibited on a USB-C supply.

Prefer the open implementations over re-deriving this:
[#15](https://github.com/henkaku-center/sim2real/pull/15) (robust bring-up and
battery runs) and [#29](https://github.com/henkaku-center/sim2real/pull/29)
(staggered servo start, brownout/low-battery warning).

## Wave

Unless the R2 side lowers first, the robot tips forward on the first wave
(0cda78d); relevant to [#38](https://github.com/henkaku-center/sim2real/pull/38).
