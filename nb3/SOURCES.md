# NB3 exploded illustration: sources and provenance

## Design files: `src/`
All `src/` KiCad and DXF files are byte-identical to the NoBlackBoxes
LastBlackBox repository (`boxes/*/NB3_*`, checked at commit 52dabe20).

- KiCad boards (Edge.Cuts outlines, drills, footprint positions): body, power,
  charger, ear (x2), mouth.
- DXF plates: cortex_mount, camera_mount, speaker_mount, speaker_frame,
  servo_mount (x2), spacer.
- `NB3_eyes.kicad_pcb` (NB3 Eye PCB, Rev 0.0.1, 8×8 LED matrix board) and
  `NB3_hindbrain.kicad_pcb` (NB3 Hindbrain, Rev 0.0.1, iCE40 FPGA board):
  real NB3 boards that the robot does not currently carry. Kept for when they
  are added; nothing reads them yet.
- `NB3_body.step`, `NB3_charger.step`: KiCad 3D exports of the boards with
  their components, as designed, same date as their `.kicad_pcb`. Reference
  only, not loaded. Parts that use KiCad's own library models (tantalum
  capacitor, inductor, 1×2 headers, J12/J13 servo headers) are boxes sized
  from those models in these exports and in the LastBlackBox power export,
  whose positions for those parts match the current power PCB. The mouth, ear
  and power exports were not copied: they predate their current PCB files.

## Part models: `src/parts/`
One folder per source.

### `lastblackbox/`
From the boards' KiCad part libraries in LastBlackBox, same commit.

- Manufacturer STEPs: MAX98357A amplifier (mouth), ICS-43434 microphone
  (ear), JST S4B-PH socket (body, power), PJ-036AH barrel jack (power),
  JS102011JCQN slide switch and AP64501 regulator (power and charger),
  BH-AA-A5BJ012 AA holder, DC-005 barrel jack, JST B4B-PH header, BQ25172
  charger IC and PMEG3050EP Schottky (charger). Each is placed with its
  footprint's KiCad 3D-model offset and rotation; placements generally match
  the KiCad exports to 0.1 mm (the charger AA holders to 0.4 mm). The amplifier
  and microphone sit on boards that are mounted mirrored, so they are drawn as
  boxes of their STEP's size.
- Datasheets and LCSC order lines (`.pdf`, `.csv`) for the SMD headers that
  plug the mouth and ears into the body: C84005 (2×7) and C261072 (2×5)
  female sockets, 8.5 mm body on 0.6 mm legs; C124390 male 2×3 header,
  2.0 mm plastic, 3.3 mm from its board to the plastic's far face, 6 mm pins.
  These set the mouth and ear height (12.4 mm above the body). The generic
  KiCad models on those footprints are lower (socket top 7.5 mm) and are not
  used.

### `custom/`

- `halfsize_breadboard.step`: project-maintained centre breadboard derived
  from Adafruit's "64 Halfsize Breadboard" model.[^adafruit-cad] It includes
  the standard 400 socket pockets and is placed through `assembly.toml`.
- `mini_breadboard.step`: project-maintained 170-point mini breadboard. One
  model is reused for all four placements through `assembly.toml`.

### `pololu/`
From Pololu.[^pololu-caster]

- `pololu-ball-caster-with-0-750in-metal-ball.step`: Ball Caster with 3/4″
  Metal Ball (#955). The STEP fuses the ball into the housing;
  `scripts/subassemblies/caster.py` splits them. See the manufacturer's
  dimension drawing.[^pololu-caster-drawing]
- `pololu-micro-servo-wheel-60x8mm-black.step`: 60 × 8 mm micro servo wheel,
  used for both drive wheels. The two placements are defined in
  `assembly.toml`; each is seated with the servo spline inserted and its hub
  resting on the boss.
- `FT90R.pdf`: FEETECH FT90R servo datasheet. The servo is reconstructed
  (below) from its dimensions; the boss/spline split of the 4.3 mm output is
  scaled from its side view. The left servo is the right one turned upside
  down, because the off-centre shaft cannot be mirrored.

## Reconstructed in CadQuery
Raspberry Pi 4 (published 85x56 outline, 58x49 hole pattern, connector positions), Coral USB Accelerator (65x30x8),
Pi camera module (including an approximate PCB; no design file), Arduino Nano,
FEETECH FT90R servo, speaker,
standoffs, M2/M2.5/M3 and #2-56 screws, nuts.

Ball caster mounting: three stacked 3 mm `spacer` discs (the robot uses 3-5)
and 1″ #2-56 screws.

## Not modelled
Batteries, wires, cables, black brass-ended posts, eyes and hindbrain boards
(not on the robot yet; see `src/`).

## Regenerate
From the repository root, run `uv run nb3 build`. Outputs are written to `nb3/out/`.

[^adafruit-cad]: [Adafruit CAD Parts repository](https://github.com/adafruit/Adafruit_CAD_Parts)
[^pololu-caster]: [Pololu Ball Caster with 3/4-inch Metal Ball](https://www.pololu.com/product/955)
[^pololu-caster-drawing]: [Pololu ball-caster dimension drawing](https://www.pololu.com/file/0J1640/pololu-ball-caster-with-0-750in-metal-ball.pdf)
