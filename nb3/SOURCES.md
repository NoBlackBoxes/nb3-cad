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
  the standard 400 socket pockets, with the two inner rows 7.62 mm apart, and is
  placed through `assembly.toml`.
- `mini_breadboard.step`: project-maintained 170-point mini breadboard. One
  model is reused for all four placements through `assembly.toml`.
- `raspberry_pi_4b_pcb.step`, `raspberry_pi_4b_components.step`: Raspberry Pi
  4 Model B, derived from "Raspberry Pi 4B" in the FreeCAD Parts
  Library[^freecad-pi] (commit `71fae7e9bd207078f3dc27efadd7a02da7e2efee`,
  file `Computing/SingleBoardComputers/Raspberry/Raspberry Pi 4B/Raspberry Pi 4B.step`),
  licensed CC BY 3.0.[^cc-by-3] No original author is named upstream.
  Changes: the open surface fragments of the two micro-HDMI ports and the upper
  USB port were sewn (0.01 mm tolerance) into closed solids; the PCB was split
  from the components so it keeps the `board` role; the 40 GPIO pins were
  shortened from 10.0 to 8.5 mm and the header straightened (it was skewed by
  0.1 mm) to match the drawing below; the 4 PoE header pins were shortened by
  the same 1.5 mm; the lettering on the PCB, three chips and the upper USB port
  was removed; both files were exported without STEP p-curves to reduce size.
  Geometry is otherwise unchanged, in the source frame (origin at a board corner
  on the top face, Y up, board along -Z).
  Checked against the official mechanical drawing:[^rpi4-drawing] outline,
  holes and connector positions match to about 0.1 mm, connector heights to
  0.4 mm (the USB ports are 15.6 and 16.3 mm; drawing: 16.0 mm). Not covered by
  the drawing: the 1.6 mm board thickness, kept from the model, and the PoE pin
  height, assumed equal to the GPIO's 8.5 mm. Copper pads stand 0.1 mm proud of
  the board.

### `kicad/`

- `USB_Mini-B_Lumberg_2486_01_Horizontal.step`: Mini-USB connector of the
  Arduino Nano, unchanged from the KiCad 3D model library[^kicad-usb] (CC BY-SA
  4.0 with the KiCad library exception[^kicad-licence]). Arduino's board file
  does not name its connector; this one has the same 4.4 mm peg spacing.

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
Coral USB Accelerator (65x30x8),
Pi camera module (including an approximate PCB; no design file), Arduino Nano
(below), FEETECH FT90R servo, speaker,
standoffs, M2/M2.5/M3 and #2-56 screws, nuts.

Arduino Nano: `scripts/subassemblies/nano.py` follows Arduino's official board
file `NanoV3.3.brd`[^arduino-nano] (A000005, CC BY-SA 4.0[^cc-by-sa-4]) for the
outline, holes, pins, and the position, side, and rotation of each component.
- The datasheet's mechanical drawing[^arduino-nano-datasheet] gives the 1.6 mm
  board, the 2.5 mm header plastic, and the 18.6 mm overall height. It rounds
  the 17.78 mm board width to 18 mm and shows an older, larger main chip; the
  board file is followed for both.
- The USB chip's 10.2 x 5.3 x 1.75 mm body is from distributor data. The other
  component heights are typical package values, and the reset button's is
  estimated; none are in Arduino's files.
- Small resistors, capacitors, and the fuse on the underside are not modelled.

Ball caster mounting: three stacked 3 mm `spacer` discs (the robot uses 3-5)
and 1″ #2-56 screws.

## Not modelled
Batteries, wires, cables, black brass-ended posts, eyes and hindbrain boards
(not on the robot yet; see `src/`).

## Regenerate
From the repository root, run `uv run nb3 build`. Outputs are written to `nb3/out/`.

[^adafruit-cad]: [Adafruit CAD Parts repository](https://github.com/adafruit/Adafruit_CAD_Parts)
[^freecad-pi]: [FreeCAD Parts Library: Raspberry Pi 4B](https://github.com/FreeCAD/FreeCAD-library/tree/71fae7e9bd207078f3dc27efadd7a02da7e2efee/Computing/SingleBoardComputers/Raspberry/Raspberry%20Pi%204B)
[^cc-by-3]: [Creative Commons Attribution 3.0](https://creativecommons.org/licenses/by/3.0/); the FreeCAD Parts Library [licence statement](https://github.com/FreeCAD/FreeCAD-library#license)
[^rpi4-drawing]: [Raspberry Pi 4 Model B mechanical drawing](https://datasheets.raspberrypi.com/rpi4/raspberry-pi-4-mechanical-drawing.pdf)
[^arduino-nano]: [Arduino Nano documentation](https://docs.arduino.cc/hardware/nano/), [CAD files](https://docs.arduino.cc/static/e3c4fe1f9bee7ec63df398422b3257f4/A000005-cad-files.zip) (SHA-256 `a0c14d7e4d39ec9f032b6220148bc3d0c6c08d116fc7759126d86206cc677832`)
[^arduino-nano-datasheet]: [Arduino Nano datasheet](https://docs.arduino.cc/resources/datasheets/A000005-datasheet.pdf), section 6
[^cc-by-sa-4]: [Creative Commons Attribution-ShareAlike 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
[^kicad-usb]: [KiCad packages3D: USB Mini-B Lumberg 2486_01](https://gitlab.com/kicad/libraries/kicad-packages3D/-/blob/f944fc456c61b9a2dbfe4915003932d1105a14c7/Connector_USB.3dshapes/USB_Mini-B_Lumberg_2486_01_Horizontal.step)
[^kicad-licence]: [KiCad library licence](https://www.kicad.org/libraries/license/)
[^pololu-caster]: [Pololu Ball Caster with 3/4-inch Metal Ball](https://www.pololu.com/product/955)
[^pololu-caster-drawing]: [Pololu ball-caster dimension drawing](https://www.pololu.com/file/0J1640/pololu-ball-caster-with-0-750in-metal-ball.pdf)
