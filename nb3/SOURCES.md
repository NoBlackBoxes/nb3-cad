# NB3 exploded illustration: sources and provenance

## Built directly from your files
- KiCad boards (Edge.Cuts outlines, drills, footprint positions): body, power, charger, ear (x2), mouth.
- DXF plates: cortex_mount, camera_mount, speaker_mount, speaker_frame, servo_mount (x2), spacer.

## Downloaded (kept in models/adafruit/repo, sparse clone of adafruit/Adafruit_CAD_Parts)
- "64 Halfsize Breadboard" STEP, used as-is for the centre breadboard.
- Also fetched but not used: 3202 Spy Camera, 610 DC Jack, 2307 MicroServo MG923B, 1143 Micro Servo High Torque Metal Gear.

## Reconstructed in CadQuery (vendor sites unreachable from the sandbox)
Raspberry Pi 4 (published 85x56 outline, 58x49 hole pattern, connector positions), Coral USB Accelerator (65x30x8),
Pi camera module, Arduino Nano, mini breadboards, FEETECH FT90R servo, 60x8 wheel, ball caster, speaker,
standoffs, M2.5 screws, nuts, nylon domed caps.

## Not modelled
Batteries, wires, cables, black brass-ended posts, eyes and hindbrain boards (not in the photos), camera board PCB file (empty).

## Regenerate
`PYTHONPATH=scripts python3 scripts/render.py 7000 --layout layouts/full.toml` -> out/NB3_exploded.{svg,png,step}, out/NB3_assembled.step
