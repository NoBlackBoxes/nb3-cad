# NB3 exploded illustration: sources and provenance

## Built directly from your files
- KiCad boards (Edge.Cuts outlines, drills, footprint positions): body, power, charger, ear (x2), mouth.
- DXF plates: cortex_mount, camera_mount, speaker_mount, speaker_frame, servo_mount (x2), spacer.

## Downloaded models
Models sourced from [Adafruit CAD Parts](https://github.com/adafruit/Adafruit_CAD_Parts). Check the upstream repository for updates.

- "64 Halfsize Breadboard" STEP, used for the centre breadboard exterior. The
  standard 400 socket pockets are added procedurally in `scripts/assemble.py`.

## Reconstructed in CadQuery
Raspberry Pi 4 (published 85x56 outline, 58x49 hole pattern, connector positions), Coral USB Accelerator (65x30x8),
Pi camera module, Arduino Nano, mini breadboards, FEETECH FT90R servo, 60x8 wheel, ball caster, speaker,
standoffs, M2.5 screws, nuts, nylon domed caps.

## Not modelled
Batteries, wires, cables, black brass-ended posts, eyes and hindbrain boards (not in the photos), camera board PCB file (empty).

## Regenerate
From the repository root, run `uv run nb3 build`. Outputs are written to `nb3/out/`.
