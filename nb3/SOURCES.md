# NB3 exploded illustration: sources and provenance

## Built directly from your files
- KiCad boards (Edge.Cuts outlines, drills, footprint positions): body, power, charger, ear (x2), mouth.
- DXF plates: cortex_mount, camera_mount, speaker_mount, speaker_frame, servo_mount (x2), spacer.

## Downloaded models
Models sourced from [Adafruit CAD Parts](https://github.com/adafruit/Adafruit_CAD_Parts). Check the upstream repository for updates.

- "64 Halfsize Breadboard" STEP, used for the centre breadboard exterior. The
  standard 400 socket pockets are added procedurally in `scripts/assemble.py`.

From [Pololu](https://www.pololu.com/product/955):

- `models/pololu/pololu-ball-caster-with-0-750in-metal-ball.step`: Ball Caster
  with 3/4″ Metal Ball (#955). The STEP fuses the ball into the housing;
  `scripts/assemble.py` splits them. Dimension drawing:
  https://www.pololu.com/file/0J1640/pololu-ball-caster-with-0-750in-metal-ball.pdf
- `models/pololu/pololu-micro-servo-wheel-60x8mm-black.step`: 60 × 8 mm micro
  servo wheel, used for both drive wheels. Seated with the servo spline
  seated, its hub resting on the boss.
- `models/pololu/FT90R.pdf`: FEETECH FT90R servo datasheet. The servo is
  reconstructed (below) from its dimensions; the boss/spline split of the
  4.3 mm output is scaled from its side view. The left servo is the right one
  turned upside down, because the off-centre shaft cannot be mirrored.

## Reconstructed in CadQuery
Raspberry Pi 4 (published 85x56 outline, 58x49 hole pattern, connector positions), Coral USB Accelerator (65x30x8),
Pi camera module, Arduino Nano, mini breadboards, FEETECH FT90R servo, speaker,
standoffs, M2/M2.5/M3 and #2-56 screws, nuts.

Ball caster mounting: three stacked 3 mm `spacer` discs (the robot uses 3-5)
and 1″ #2-56 screws.

## Not modelled
Batteries, wires, cables, black brass-ended posts, eyes and hindbrain boards (not in the photos), camera board PCB file (empty).

## Regenerate
From the repository root, run `uv run nb3 build`. Outputs are written to `nb3/out/`.
