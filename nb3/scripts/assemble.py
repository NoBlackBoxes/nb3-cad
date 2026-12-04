"""Build the NB3 assembly (assembled coordinates) as a list of Part objects.

Everything here is derived from: KiCad Edge.Cuts / drills (boards), DXF plate outlines (acrylic),
manufacturer STEP models and datasheets (../src/parts), measurements of the robot (stack heights, positions)
and published part dimensions (see ../SOURCES.md).
"""
import os
import cadquery as cq
from cadquery import Vector as V

import parts as P
from parts import (box, cyl, cut, fuse, screw, standoff, male_female_standoff, nut, square_nut, W, PCB_T, ACRYLIC_T,
                   CX, CY0, board_plate, board_components, load_board, smd_socket, pin_header,
                   fp_nodes, fp_world_rect)
import geom2d as g2

SRC = P.SRC
PARTS_DIR = P.PARTS_DIR

class Part:
    def __init__(self, name, shape, group, kind='misc'):
        self.name, self.shape, self.group, self.kind = name, shape, group, kind


PARTS = []


def add(name, shape, group, kind='misc'):
    PARTS.append(Part(name, shape, group, kind))
    return PARTS[-1]


def rotx(shape, deg):
    return shape.rotate(V(0, 0, 0), V(1, 0, 0), deg)


# ------------------------------------------------------------------ key positions
Z_BODY_TOP = PCB_T                       # 1.6
PI_HOLES_K = [(100, 45), (149, 45), (100, 103), (149, 103)]        # body-board holes for the Pi (58 x 49)
PWR_HOLES_K = [(91, 56.5), (135.5, 56.5), (91, 96), (135.5, 96)]  # power-board holes (44.5 x 39.5)
CHG_HOLES_K = [(100, 103), (149, 103), (100, 219.5), (149, 219.5)]  # charger (under the body)

SO7, SO15, SO20 = 7.0, 15.0, 20.0        # standoff lengths given by the user
Z_PWR_BOARD = Z_BODY_TOP + SO7           # 8.6
Z_PI = Z_BODY_TOP + SO20                 # 21.6  (underside of the Pi PCB, on the 20 mm standoffs)
PI_T = 1.4
Z_CORTEX = Z_PI + PI_T + SO20            # 43.0  (underside of cortex acrylic plate)
Z_CHARGER_TOP = -SO20                    # charger PCB top face = -20 ; its underside = -21.6

# Body sockets and the mouth/ear headers: the LCSC parts listed in the boards' part
# libraries (datasheets in src/parts/lastblackbox). C84005/C261072 SMD female socket: 8.5 mm body
# on 0.6 mm legs. C124390 SMD male header: 2.0 mm plastic whose far face is 3.3 mm
# from its board, 6 mm pins. The header plastic rests on the socket top.
SOCKET_LIFT, SOCKET_H = 0.6, 8.5
HDR_LIFT, HDR_PLASTIC = 1.3, 2.0
Z_PLUGGED = Z_BODY_TOP + SOCKET_LIFT + SOCKET_H + HDR_LIFT + HDR_PLASTIC   # underside of mouth and ears


# ================================================================== BODY
def build_body():
    b, Tb = P.body_board()
    plate = board_plate(b, Tb, 0.0)
    add('body_board', plate, 'body', 'board')
    # sockets / headers / JST on the body (all on F.Cu)
    for fp in fp_nodes(b['root']):
        lib, ref = fp['lib'], fp['ref']
        if 'PinSocket_2x' in lib and 'SMD' in lib:
            m = re_search(r'2x(\d+)', lib); n = int(m)
            loc = (-2.54, -n * 1.27, 2.54, n * 1.27)
            rect = fp_world_rect(fp, loc, Tb)
            add(f'socket_{ref}', smd_socket(rect, Z_BODY_TOP + SOCKET_LIFT, h=SOCKET_H), 'body', 'socket')
        elif 'PinHeader_2x03_P2.54mm_Vertical' in lib:     # J12/J13 servo headers (pin1 at origin)
            loc = (-1.27, -1.27, 3.81, 6.35)
            rect = fp_world_rect(fp, loc, Tb)
            # 2.54 mm plastic: the footprint's KiCad model, measured in src/NB3_body.step
            add(f'header_{ref}', pin_header(rect, Z_BODY_TOP, True, plastic=2.54), 'body', 'socket')
        elif 'Connector_S4B-PH' in lib:
            add(f'jst_{ref}', P.footprint_model(fp, Tb, Z_BODY_TOP), 'body', 'socket')
    return b, Tb


def re_search(pat, s):
    import re
    return re.search(pat, s).group(1)


# ================================================================== POWER BOARD (7 mm standoffs)
def build_power():
    b = load_board('power')
    Tb = lambda p: W(p[0] - 42.25, p[1] - 31.5)       # power board holes -> body holes
    plate = board_plate(b, Tb, Z_PWR_BOARD)
    add('power_board', plate, 'power', 'board')
    for ref, lib, shp in board_components(b, Tb, Z_PWR_BOARD + PCB_T, up=True):
        add(f'power_{ref}', shp, 'power', 'comp')
    for i, (kx, ky) in enumerate(PWR_HOLES_K):
        X, Y = W(kx, ky)
        add(f'pwr_standoff7_{i}', male_female_standoff(
            (X, Y, Z_BODY_TOP), (0, 0, 1), SO7
        ), 'pwr_standoff', 'standoff')
        add(f'pwr_screw_bot_{i}', screw((X, Y, 0.0), (0, 0, 1), 6.0), 'pwr_screw_bot', 'screw')
        add(f'pwr_nut_top_{i}', nut(
            (X, Y, Z_PWR_BOARD + PCB_T), (0, 0, 1)
        ), 'pwr_nut_top', 'nut')


# ================================================================== CHARGER (underside, AA holders kept, cells omitted)
def build_charger():
    b = load_board('charger')
    Tb = lambda p: W(p[0] + 16.0, p[1] + 48.37)       # charger holes -> body holes (100,103)...(149,219.5)
    z0 = Z_CHARGER_TOP - PCB_T                         # -21.6 .. -20
    plate = board_plate(b, Tb, z0)
    add('charger_board', plate, 'charger', 'board')
    for ref, lib, shp in board_components(b, Tb, Z_CHARGER_TOP, up=True):
        add(f'charger_{ref}', shp, 'charger', 'comp')
    for i, (kx, ky) in enumerate(CHG_HOLES_K):
        X, Y = W(kx, ky)
        if (kx, ky) in PI_HOLES_K:
            # Rear Pi holes: the male stud passes up through the body into the
            # Pi's lower standoff (replacing pi_screw_bot_rear). Length 20 mm is
            # provisional until checked on the physical robot.
            add(f'chg_standoff20_{i}', male_female_standoff(
                (X, Y, -SO20), (0, 0, 1), SO20
            ), 'chg_standoff', 'standoff')
            add(f'chg_screw_{i}', screw((X, Y, z0), (0, 0, 1), 6.0), 'chg_screw', 'screw')
        else:
            add(f'chg_standoff20_{i}', standoff((X, Y, -SO20), (0, 0, 1), SO20), 'chg_standoff', 'standoff')
            add(f'chg_screw_{i}', screw((X, Y, z0), (0, 0, 1), 6.0), 'chg_screw', 'screw')
            add(f'chg_screw_top_{i}', screw((X, Y, Z_BODY_TOP), (0, 0, -1), 6.0), 'chg_screw_top', 'screw')


# ================================================================== PI STACK
def pw(u, v):
    """Pi (u along 85 mm side from the front edge, v across 56 mm from the left/USB-C side) -> world XY."""
    return (v - 28.0, 81.75 - u)


def pbox(u0, u1, v0, v1, z0, z1):
    (xa, ya), (xb, yb) = pw(u0, v0), pw(u1, v1)
    return box(min(xa, xb), max(xa, xb), min(ya, yb), max(ya, yb), z0, z1)


def build_pi():
    z0, z1 = Z_PI, Z_PI + PI_T
    # PCB with 3 mm corner radius and 2.75 mm holes
    pcb = pbox(0, 85, 0, 56, z0, z1)
    pcb = cq.Workplane('XY').add(pcb).edges('|Z').fillet(3.0).val()
    holes = []
    for (u, v) in [(3.5, 3.5), (61.5, 3.5), (3.5, 52.5), (61.5, 52.5)]:
        x, y = pw(u, v)
        holes.append(cyl(1.375, (x, y, z0 - 1), (0, 0, 1), PI_T + 2))
    pcb = cut(pcb, *holes)
    add('pi4_pcb', pcb, 'pi', 'board')
    t = z1
    # edge connectors (standard Raspberry Pi 4 B positions)
    add('pi4_eth', pbox(66.0, 87.0, 37.8, 53.7, t, t + 13.5), 'pi', 'comp')
    add('pi4_usb_a', pbox(69.5, 87.0, 20.45, 33.55, t, t + 16.0), 'pi', 'comp')
    add('pi4_usb_b', pbox(69.5, 87.0, 2.45, 15.55, t, t + 16.0), 'pi', 'comp')
    add('pi4_usbc', pbox(11.2 - 4.5, 11.2 + 4.5, -0.5, 6.8, t, t + 3.2), 'pi', 'comp')
    add('pi4_hdmi0', pbox(26.0 - 3.5, 26.0 + 3.5, -0.5, 5.5, t, t + 3.0), 'pi', 'comp')
    add('pi4_hdmi1', pbox(39.5 - 3.5, 39.5 + 3.5, -0.5, 5.5, t, t + 3.0), 'pi', 'comp')
    add('pi4_audio', pbox(53.5 - 3.5, 53.5 + 3.5, -1.5, 13.5, t, t + 5.6), 'pi', 'comp')
    # 2x20 GPIO header (right-hand side of the robot)
    gp = pbox(7.1, 57.9, 49.96, 55.04, t, t + 2.5)
    rect = gp.BoundingBox()
    add('pi4_gpio', pin_header((rect.xmin, rect.ymin, rect.xmax, rect.ymax), t, True), 'pi', 'comp')
    # SoC heat-spreader (approximate position)
    add('pi4_soc', pbox(26.0, 41.0, 17.0, 32.0, t, t + 2.4), 'pi', 'comp')
    # microSD socket underneath the front edge
    add('pi4_sd', pbox(-2.0, 11.0, 22.0, 34.0, z0 - 1.5, z0), 'pi', 'comp')
    # The lower male-female posts support the Pi and pass through its PCB. The
    # female-female upper posts screw onto those studs like nuts, clamp the Pi,
    # and provide the female thread for the cortex-plate screws.
    for i, (kx, ky) in enumerate(PI_HOLES_K):
        X, Y = W(kx, ky)
        add(f'pi_lower20_{i}', male_female_standoff(
            (X, Y, Z_BODY_TOP), (0, 0, 1), SO20
        ), 'pi_lower', 'standoff')
        add(f'pi_upper20_{i}', standoff((X, Y, Z_PI + PI_T), (0, 0, 1), SO20), 'pi_upper', 'standoff')
        add(f'cortex_screw_{i}', screw(
            (X, Y, Z_CORTEX + ACRYLIC_T), (0, 0, -1), 6.0
        ), 'cortex_screw', 'screw')
        # The rear holes are shared with the charger. When the charger is fitted,
        # its male-female standoffs take the place of these two screws, so they
        # have their own group that a layout can omit.
        rear = (kx, ky) in CHG_HOLES_K
        add(f'pi_screw_bot_{i}', screw(
            (X, Y, 0.0), (0, 0, 1), 6.0
        ), 'pi_screw_bot_rear' if rear else 'pi_screw_bot', 'screw')


# ================================================================== CORTEX PLATE, CAMERA, CORAL
def build_cortex():
    segs, circ = g2.dxf_segments(os.path.join(SRC, 'NB3_cortex_mount.dxf'))
    loops = g2.chain_segments(segs)
    outer, inner = g2.split_outer_inner(loops)
    T = lambda p: (p[0], 83.25 + p[1])          # cortex frame (0,0) = front centre -> world
    plate = g2.extrude_plate(outer, inner, circ, ACRYLIC_T, T, z0=Z_CORTEX)
    add('cortex_plate', plate, 'cortex', 'acrylic')

    # ---- camera mount plate (stands vertically on the cortex plate, feet through the 3.2 mm slots)
    segs, circ = g2.dxf_segments(os.path.join(SRC, 'NB3_camera_mount.dxf'))
    loops = g2.chain_segments(segs)
    outer, inner = g2.split_outer_inner(loops)
    Tc = lambda p: (p[0] - 15.0, p[1])
    pl = g2.extrude_plate(outer, inner, circ, ACRYLIC_T, Tc)          # local XY plate, thickness along +Z
    pl = rotx(pl, 90)                                                   # -> XZ plane, thickness along -Y
    pl = pl.translate(V(0, 83.25 + 1.5, Z_CORTEX + ACRYLIC_T))
    add('camera_mount_plate', pl, 'camera_plate', 'acrylic')
    yf = 83.25 + 1.5                                                     # front face of the plate

    # ---- Raspberry Pi camera module (25 x 24 mm, 1 mm PCB, 2.2 mm holes at 21 x 12.5)
    zc0 = Z_CORTEX + ACRYLIC_T
    pcb = box(-12.5, 12.5, yf, yf + 1.0, zc0 + 10.5, zc0 + 34.5)
    hs = []
    for (u, v) in [(4.5, 32.5), (25.5, 32.5), (4.5, 20.0), (25.5, 20.0)]:
        hs.append(cyl(1.1, (u - 15, yf - 1, zc0 + v), (0, 1, 0), 3))
    pcb = cut(pcb, *hs)
    add('camera_pcb', pcb, 'camera', 'board')
    lens = box(-6.0, 6.0, yf + 1.0, yf + 9.0, zc0 + 12.5, zc0 + 24.5)
    barrel = cyl(4.2, (0, yf + 9.0, zc0 + 18.5), (0, 1, 0), 2.5)
    add('camera_lens', fuse(lens, barrel), 'camera', 'comp')
    for i, (u, v) in enumerate([(4.5, 32.5), (25.5, 32.5), (4.5, 20.0), (25.5, 20.0)]):
        add(f'camera_screw_{i}', screw((u - 15, yf + 1.0, zc0 + v), (0, -1, 0), 7.0, size='M2'), 'camera_screw', 'screw')
        add(f'camera_nut_{i}', nut((u - 15, yf - ACRYLIC_T - 0.0, zc0 + v), (0, -1, 0), size='M2'), 'camera_nut', 'nut')
    # Centre screw + square nut captured by the 6.0 x 2.5 mm cross-slot in the
    # camera plate. The nut lies horizontally and the screw enters from below.
    add('camera_clamp_screw', screw((0, 83.25, Z_CORTEX), (0, 0, 1), 10.0, size='M3'), 'camera_clamp', 'screw')
    add('camera_clamp_nut', square_nut(
        (0, 83.25, Z_CORTEX + ACRYLIC_T + 5.2), (0, 0, 1), size='M3'
    ), 'camera_clamp_nut', 'nut')

    # ---- Coral USB Accelerator 65 x 30 x 8 mm, four corner holes at 23 x 58
    cy0, cy1 = 83.25 - 37.5 - 32.5, 83.25 - 37.5 + 32.5
    z0c = Z_CORTEX + ACRYLIC_T
    body = cq.Workplane('XY').add(box(-15, 15, cy0, cy1, z0c, z0c + 8.0)).edges('|Z').fillet(3.0).val()
    cuts = []
    for sx in (-11.5, 11.5):
        for yy in (83.25 - 8.5, 83.25 - 66.5):
            cuts.append(cyl(1.4, (sx, yy, z0c - 1), (0, 0, 1), 10))
    cuts.append(box(-4.5, 4.5, cy0 - 0.1, cy0 + 8.0, z0c + 2.4, z0c + 5.8))      # USB-C mouth at the rear end
    for i in range(10):                                                          # diagonal cooling grooves on top
        yc = cy0 + 9 + i * 5.2
        gv = cq.Workplane('XY').add(box(-19, 19, -0.6, 0.6, z0c + 6.4, z0c + 8.1)).val()
        gv = gv.rotate(V(0, 0, 0), V(0, 0, 1), 60).translate(V(0, yc, 0))
        cuts.append(gv)
    # keep grooves clear of the screw positions
    body = cut(body, *cuts)
    add('coral_usb', body, 'coral', 'comp')
    for i, (sx, yy) in enumerate([(-11.5, 83.25 - 8.5), (11.5, 83.25 - 8.5), (-11.5, 83.25 - 66.5), (11.5, 83.25 - 66.5)]):
        add(f'coral_screw_{i}', screw((sx, yy, Z_CORTEX), (0, 0, 1), 14.0), 'coral_screw', 'screw')
        add(f'coral_nut_{i}', nut((sx, yy, z0c + 8.0), (0, 0, 1)), 'coral_nut', 'nut')


# ================================================================== FRONT: speaker bracket, frame, speaker, mouth
def build_front():
    Z_B = Z_BODY_TOP                             # speaker bracket sits directly on the body PCB
    Yh = CY0 - 29.0                              # y of the two body holes (94.5,29),(154.5,29)
    segs, circ = g2.dxf_segments(os.path.join(SRC, 'NB3_speaker_mount.dxf'))
    outer, inner = g2.split_outer_inner(g2.chain_segments(segs))
    T = lambda p: (p[1] - 39.0, Yh + (16.7 - p[0]))
    br = g2.extrude_plate(outer, inner, circ, ACRYLIC_T, T, z0=Z_B)
    add('speaker_bracket', br, 'spk_bracket', 'acrylic')
    y_front = Yh + 16.7
    for i, kx in enumerate((94.5, 154.5)):
        X = kx - CX
        # Screw from above through bracket and body PCB, nut underneath the body.
        add(f'spk_screw_{i}', screw(
            (X, Yh, Z_B + ACRYLIC_T), (0, 0, -1), 6.0
        ), 'spk_screw', 'screw')
        add(f'spk_nut_bot_{i}', nut((X, Yh, 0.0), (0, 0, -1)), 'spk_nut_bot', 'nut')

    # speaker frame: vertical plate, 15 mm M3 male-female standoffs
    z_ax = Z_B + ACRYLIC_T / 2
    y_back = y_front + SO15
    segs, circ = g2.dxf_segments(os.path.join(SRC, 'NB3_speaker_frame.dxf'))
    outer, inner = g2.split_outer_inner(g2.chain_segments(segs))
    Tf = lambda p: (p[1], p[0] - 16.0)
    fr = g2.extrude_plate(outer, inner, circ, ACRYLIC_T, Tf)
    fr = rotx(fr, 90).translate(V(0, y_back + ACRYLIC_T, z_ax))
    add('speaker_frame', fr, 'spk_frame', 'acrylic')
    for i, sx in enumerate((-31.5, 31.5)):
        # Female end faces the frame. The male end points into the bracket's
        # T-slot and is retained by a captive square nut.
        add(f'spk_hexstand_{i}', male_female_standoff(
            (sx, y_back, z_ax), (0, -1, 0), SO15, size='M3'
        ), 'spk_hexstand', 'standoff')
        add(f'spk_hexscrew_{i}', screw(
            (sx, y_back + ACRYLIC_T, z_ax), (0, -1, 0), 6.0, size='M3'
        ), 'spk_hexscrew', 'screw')
        add(f'spk_square_nut_{i}', square_nut(
            (sx, y_front - 5.0, z_ax), (0, 1, 0), size='M3'
        ), 'spk_square_nut', 'nut')
    # speaker (29 x 32 body through the window, flange + mounting tabs on the front face)
    yfront = y_back + ACRYLIC_T
    sp = box(-14.5, 14.5, yfront - 15.0, yfront, z_ax - 16.0, z_ax + 16.0)
    flange = box(-14.5, 14.5, yfront, yfront + 1.5, z_ax - 16.0, z_ax + 16.0)
    mount_tabs = [cyl(4.0, (sx, yfront, z_ax), (0, 1, 0), 1.5) for sx in (-18.25, 18.25)]
    bridge = box(-18.25, 18.25, yfront, yfront + 1.5, z_ax - 4.0, z_ax + 4.0)
    cone = cq.Workplane('XY').add(cq.Solid.makeSphere(16, V(0, yfront + 1.5 - 13.0, z_ax), V(0, 1, 0), -90, 90, 360)) \
        .intersect(cq.Workplane('XY').add(cyl(11.5, (0, yfront + 1.5, z_ax), (0, 1, 0), 4))).val()
    dot = cyl(2.6, (0, yfront + 3.6, z_ax), (0, 1, 0), 0.4)
    # M2 mounting holes through the mounting tabs, matching the frame's 2.1 mm
    # holes at x = +/-18.25 (NB3_speaker_frame.dxf).
    mount_holes = [cyl(1.05, (sx, yfront - 0.1, z_ax), (0, 1, 0), 1.7) for sx in (-18.25, 18.25)]
    speaker = cut(fuse(sp, flange, bridge, *mount_tabs, cone, dot), *mount_holes)
    add('speaker', speaker, 'speaker', 'comp')
    for i, sx in enumerate((-18.25, 18.25)):
        add(f'spk_mount_screw_{i}', screw((sx, yfront + 1.5, z_ax), (0, -1, 0), 8.0, size='M2'), 'spk_mount_screw', 'screw')
        mount_nut_t = P.FASTENER_SIZES['M2']['nut_t']           # nut seated against the frame's back face
        add(f'spk_mount_nut_{i}', nut((sx, y_back - mount_nut_t, z_ax), (0, 1, 0), size='M2'), 'spk_mount_nut', 'nut')

    # ---- mouth board, plugged into J9 (2x07 SMD socket at (124.5,31)), flipped (components underneath)
    b = load_board('mouth')
    # Face-down and turned so its pins match J9 column for column: mouth J1/J2 run
    # EN..SD in KiCad x, body J9 runs SDO..EN. The mouth's header centre
    # (151.4, 109.025) lands on J9's centre (124.5, 31.0).
    Tm = lambda p: W(124.5 + (151.4 - p[0]), 31.0 + (p[1] - 109.025))
    z_m = Z_PLUGGED
    add('mouth_board', board_plate(b, Tm, z_m), 'mouth', 'board')
    for fp in fp_nodes(b['root']):
        if 'PinHeader_2x03_P2.54mm_Vertical_SMD' in fp['lib']:
            r = fp_world_rect(fp, (-2.54, -3.81, 2.54, 3.81), Tm)
            add(f'mouth_{fp["ref"]}', pin_header(r, z_m - HDR_LIFT, False, plastic=HDR_PLASTIC), 'mouth', 'comp')
        elif 'PinHeader_1x02_P2.54mm_Horizontal' in fp['lib']:
            add('mouth_J3', P.horizontal_header(fp, Tm, z_m + PCB_T), 'mouth', 'comp')
        elif 'MAX98357' in fp['lib']:     # size from src/parts/lastblackbox/I2S_DAC-AMP_MAX98357A.step
            r = fp_world_rect(fp, (-1.55, -1.55, 1.55, 1.55), Tm)
            add('mouth_amp', box(r[0], r[2], r[1], r[3], z_m - 0.8, z_m), 'mouth', 'comp')


# ================================================================== EARS
def build_ears():
    b = load_board('ear')
    z_e = Z_PLUGGED
    for side, Tm in (('L', lambda p: W(42.5 + (p[1] - 109.8), p[0] - 33.08)),
                     ('R', lambda p: W(206.5 - (p[1] - 109.8), 269.08 - p[0]))):
        add(f'ear_board_{side}', board_plate(b, Tm, z_e), f'ear_{side}', 'board')
        for fp in fp_nodes(b['root']):
            if 'PinHeader_2x03_P2.54mm_Vertical_SMD' in fp['lib']:
                r = fp_world_rect(fp, (-2.54, -3.81, 2.54, 3.81), Tm)
                add(f'ear_{side}_{fp["ref"]}', pin_header(r, z_e - HDR_LIFT, False, plastic=HDR_PLASTIC), f'ear_{side}', 'comp')
            elif 'Mic_ICS' in fp['lib']:     # size from src/parts/lastblackbox/Mic_ICS-43434.step
                r = fp_world_rect(fp, (-1.325, -1.75, 1.325, 1.75), Tm)
                add(f'ear_{side}_mic', box(r[0], r[2], r[1], r[3], z_e - 0.98, z_e), f'ear_{side}', 'comp')


# ================================================================== BREADBOARDS + NANO
def mini_breadboard():
    L, Wd, H = 47.0, 35.0, 8.5
    base = box(-Wd / 2, Wd / 2, -L / 2, L / 2, 0, H)
    cuts = [box(-1.5, 1.5, -L / 2 + 1, L / 2 - 1, H - 1.0, H + 1)]      # centre channel
    for i in range(17):
        y = (i - 8) * 2.54
        for j in range(5):
            for s in (-1, 1):
                x = s * (3.81 + j * 2.54)
                if abs(x) < 4: continue
                cuts.append(box(x - 0.45, x + 0.45, y - 0.45, y + 0.45, H - 1.2, H + 1))
    # tidy: remove the two centre-most pockets that fall inside the channel
    return cut(base, *cuts)


def detailed_halfsize_breadboard(bb):
    """Cut the standard 400 socket pockets into the simplified Adafruit STEP.

    The imported shell already contains the centre and power-rail channels.
    Its four top strips carry 30 x 10 terminal sockets and 4 x 25 rail
    sockets, all on the standard 2.54 mm pitch.
    """
    pitch = 2.54
    pocket_size = 0.9
    pocket_depth = 1.2
    bounds = bb.BoundingBox()
    x_mid = (bounds.xmin + bounds.xmax) / 2
    z_top = bounds.zmax
    terminal_strip_mids = (17.875, 37.125)
    rail_strip_mids = (3.875, 51.125)
    pockets = []

    def pocket(x, y):
        half = pocket_size / 2
        pockets.append(box(x - half, x + half, y - half, y + half,
                           z_top - pocket_depth, z_top + 0.1))

    for row in range(30):
        x = x_mid + (row - 14.5) * pitch
        for strip_mid in terminal_strip_mids:
            for column in range(5):
                pocket(x, strip_mid + (column - 2) * pitch)

    for row in range(25):
        x = x_mid + (row - 12) * pitch
        for strip_mid in rail_strip_mids:
            for rail in (-0.5, 0.5):
                pocket(x, strip_mid + rail * pitch)

    return bb.cut(cq.Compound.makeCompound(pockets))


def build_breadboards_nano():
    # four mini breadboards (adhesive on the body)
    for name, (kx, ky) in {'mid_L': (64.5, 113.0), 'mid_R': (184.5, 113.0),
                           'spinal_L': (73.1, 192.6), 'spinal_R': (175.9, 192.6)}.items():
        X, Y = W(kx, ky)
        add(f'mini_breadboard_{name}', mini_breadboard().translate(V(X, Y, Z_BODY_TOP)), f'mini_{name}', 'comp')
    # half-size breadboard: Adafruit STEP (downloaded), long axis turned to run front-to-back
    step = os.path.join(PARTS_DIR, 'adafruit', 'halfsize_breadboard.step')
    bb = detailed_halfsize_breadboard(cq.importers.importStep(step).val())
    bb = bb.translate(V(-42.5, -27.5, 0)).rotate(V(0, 0, 0), V(0, 0, 1), 90)       # centre it, long axis -> Y
    Xh, Yh = W(124.5, 179.5)
    bb = bb.translate(V(Xh, Yh, Z_BODY_TOP))
    add('halfsize_breadboard', bb, 'halfboard', 'comp')
    z_top = Z_BODY_TOP + 9.7
    # Arduino Nano (43.2 x 18.5 x 1.6) straddling the centre channel, USB mini-B to the rear
    Yn = Yh + 0.0
    z_n = z_top + 2.5
    pcb = box(-9.25, 9.25, Yn - 21.6, Yn + 21.6, z_n, z_n + 1.6)
    add('arduino_nano_pcb', pcb, 'nano', 'board')
    add('nano_usb', box(-3.7, 3.7, Yn - 25.0, Yn - 16.0,
                        z_n + 1.6, z_n + 1.6 + 3.9), 'nano', 'comp')
    add('nano_mcu', box(-3.5, 3.5, Yn - 3.5, Yn + 3.5,
                        z_n + 1.6, z_n + 2.8), 'nano', 'comp')
    add('nano_usb_serial', box(-2.0, 2.0, Yn - 10.5, Yn - 6.5,
                               z_n + 1.6, z_n + 2.6), 'nano', 'comp')
    add('nano_reset', box(-1.8, 1.8, Yn + 14.0, Yn + 18.0,
                          z_n + 1.6, z_n + 3.3), 'nano', 'comp')
    for s in (-7.62, 7.62):                                                         # 15-pin rows
        strip = box(s - 1.27, s + 1.27, Yn - 19.05, Yn + 19.05, z_n - 2.5, z_n)
        lower_pins = [
            box(s - 0.32, s + 0.32,
                Yn - 19.05 + i * 2.54 - 0.32,
                Yn - 19.05 + i * 2.54 + 0.32,
                z_n - 8.5, z_n)
            for i in range(15)
        ]
        upper_pins = [
            box(s - 0.32, s + 0.32,
                Yn - 19.05 + i * 2.54 - 0.32,
                Yn - 19.05 + i * 2.54 + 0.32,
                z_n + PCB_T, z_n + 3.0)
            for i in range(15)
        ]
        side = 'L' if s < 0 else 'R'
        # The invisible section inside the PCB is omitted: overlapping solids
        # make OpenCascade expose through-board pin edges during HLR.
        add(f'nano_header_{side}', fuse(strip, *lower_pins), 'nano', 'comp')
        add(f'nano_pin_tops_{side}', cq.Compound.makeCompound(upper_pins),
            'nano', 'comp')


# ================================================================== UNDERSIDE: ball caster, servos, wheels
# FEETECH FT90R (src/parts/pololu/FT90R.pdf): case 22.9 x 12.1, tab span 32.5,
# case height 22.2, 26.5 including the output. The 4.3 mm output split into
# boss and spline is scaled from the side view (not dimensioned).
SERVO_W, SERVO_T, SERVO_TAB_SPAN = 22.9, 12.1, 32.5
SERVO_CASE_L = 22.2
SERVO_BOSS_H, SERVO_SPLINE_H = 2.5, 1.8
Z_SERVO_C = -SERVO_T / 2               # servo hung directly under the board

# Pololu 60 x 8 mm wheel STEP frame: axis along X, faces at x = +/-4. The
# spline socket opens on the +X face and bottoms at x = 0.55 (3.45 mm deep);
# the horn-screw head seats 1.45 mm inside the -X face.
WHEEL_STEP = 'pololu-micro-servo-wheel-60x8mm-black.step'
# The 1.8 mm spline is shorter than the 3.45 mm socket, so the hub rests on the boss.
WHEEL_SEAT = SERVO_BOSS_H  # servo output face -> wheel's inner face
WHEEL_SCREW_SEAT = 1.45    # wheel centre -> screw-head seat, measured outward

# Pololu #955 caster, from its STEP: 20.95 mm mounting face to ball bottom,
# 2.16 mm base, 3/4" ball centred 11.42 mm from the mounting face.
CASTER_STEP = 'pololu-ball-caster-with-0-750in-metal-ball.step'
CASTER_BALL_R, CASTER_BALL_CY, CASTER_BASE_T = 9.525, 11.42, 2.16
# Three 3 mm spacers (the robot uses 3-5). The ball then sits about 6 mm above
# the wheels' ground plane.
CASTER_SPACERS = 3
CASTER_SCREW_L = 25.4                   # 1" #2-56


def build_underside():
    # ---- Pololu #955 ball caster (3/4" steel ball), manufacturer STEP, hung
    # under a stack of 3 mm acrylic spacers. Centred on the body PCB's two
    # 2.2 mm caster holes at x = +/-7.75.
    Xs, Ys = 0.0, CY0 - 40.0
    segs, circ = g2.dxf_segments(os.path.join(SRC, 'NB3_spacer.dxf'))
    big = max(circ, key=lambda c: c[1])
    small = [c for c in circ if c is not big]
    # The DXF's holes sit 0.5 mm off the disc centre; align the holes with the PCB.
    hole_mid = sum(c[0][0] for c in small) / len(small)
    Tsp = lambda p: (p[0] - hole_mid + Xs, Ys + p[1])
    for k in range(CASTER_SPACERS):
        z0 = -(k + 1) * ACRYLIC_T
        disc = cq.Solid.makeCylinder(big[1], ACRYLIC_T, V(*Tsp(big[0]), z0))
        holes = [cyl(c[1], (*Tsp(c[0]), z0 - 1), (0, 0, 1), ACRYLIC_T + 2) for c in small]
        add(f'caster_spacer_{k}', cut(disc, *holes), 'caster_spacer', 'acrylic')
    z_mount = -CASTER_SPACERS * ACRYLIC_T          # caster mounting face
    # STEP frame: mounting face at y = 0, ball along +y. Turn it ball-down.
    caster = cq.importers.importStep(os.path.join(PARTS_DIR, 'pololu', CASTER_STEP)).val()
    caster = caster.rotate(V(0, 0, 0), V(1, 0, 0), -90).translate(V(Xs, Ys, z_mount))
    # The STEP fuses the ball into the housing; split them so each can be
    # exploded separately.
    ball_c = V(Xs, Ys, z_mount - CASTER_BALL_CY)
    ball = cq.Solid.makeSphere(CASTER_BALL_R, ball_c, V(0, 0, 1), -90, 90, 360)
    housing = cut(caster, cq.Solid.makeSphere(CASTER_BALL_R + 0.05, ball_c, V(0, 0, 1), -90, 90, 360))
    add('caster_body', housing, 'caster_body', 'comp')
    add('caster_ball', ball, 'caster_ball', 'comp')
    # #2-56 screws go in head-first from inside the housing (the ball sits
    # over the holes, so nothing may protrude there); nuts on top of the body.
    z_head = z_mount - CASTER_BASE_T
    for i, dx in enumerate((-7.75, 7.75)):
        add(f'caster_screw_{i}', screw((Xs + dx, Ys, z_head), (0, 0, 1),
                                       CASTER_SCREW_L, size='#2-56'), 'caster_screw', 'screw')
        add(f'caster_nut_{i}', nut((Xs + dx, Ys, Z_BODY_TOP), (0, 0, 1), size='#2-56'),
            'caster_nut', 'nut')

    # ---- two FEETECH FT90R servos + acrylic straps + wheels
    wheel = cq.importers.importStep(os.path.join(PARTS_DIR, 'pololu', WHEEL_STEP)).val()
    Yc = CY0 - 200.0
    ysh = Yc + 5.95                                # output shaft, off-centre along the case
    # Right-hand servo, output face flush with the board edge at x = +100.
    Xface = 100.0
    case = box(Xface - SERVO_CASE_L, Xface, Yc - SERVO_W / 2, Yc + SERVO_W / 2,
               Z_SERVO_C - SERVO_T / 2, Z_SERVO_C + SERVO_T / 2)
    tabs = box(Xface - 7.0, Xface - 4.5, Yc - SERVO_TAB_SPAN / 2, Yc + SERVO_TAB_SPAN / 2,
               Z_SERVO_C - SERVO_T / 2, Z_SERVO_C + SERVO_T / 2)
    boss = cyl(5.9, (Xface, ysh, Z_SERVO_C), (1, 0, 0), SERVO_BOSS_H)
    spl = cyl(2.4, (Xface + SERVO_BOSS_H, ysh, Z_SERVO_C), (1, 0, 0), SERVO_SPLINE_H)
    servo_R = fuse(case, tabs, boss, spl)
    # The shaft is off-centre, so a mirrored servo does not exist: the left one
    # is the same part turned upside down (180 deg about Y), which keeps both
    # shafts, and so both wheels, on one axle line.
    servo_L = servo_R.rotate(V(0, 0, Z_SERVO_C), V(0, 1, Z_SERVO_C), 180)
    for side, s in (('L', -1), ('R', 1)):
        Xface = s * 100.0                          # servo output face (flush with the board edge)
        add(f'servo_FT90R_{side}', servo_L if s < 0 else servo_R, f'servo_{side}', 'comp')
        # strap plate
        segs, circ = g2.dxf_segments(os.path.join(SRC, 'NB3_servo_mount.dxf'))
        outer, inner = g2.split_outer_inner(g2.chain_segments(segs))
        Tst = lambda p: (s * 90.0 - s * p[1], Yc + p[0])
        strap_z = -SERVO_T - ACRYLIC_T
        strap = g2.extrude_plate(outer, inner, circ, ACRYLIC_T, Tst, z0=strap_z)
        add(f'servo_strap_{side}', strap, f'servo_strap_{side}', 'acrylic')
        for k, dy in enumerate((-14.0, 14.0)):
            Y = Yc + dy
            X = s * 90.0
            add(f'servo_standoff_{side}{k}', standoff(
                (X, Y, -SERVO_T), (0, 0, 1), SERVO_T
            ), f'servo_standoff_{side}', 'standoff')
            add(f'strap_screw_{side}{k}', screw(
                (X, Y, strap_z), (0, 0, 1), 6.0
            ), f'strap_screw_{side}', 'screw')
            add(f'strap_screw_top_{side}{k}', screw(
                (X, Y, Z_BODY_TOP), (0, 0, -1), 6.0
            ), f'strap_screw_top_{side}', 'screw')
        # wheel: Pololu 60 x 8 mm micro servo wheel, manufacturer STEP
        add(f'wheel_{side}', build_wheel(wheel, Xface, ysh, Z_SERVO_C, s), f'wheel_{side}', 'comp')
        # Horn screw seated in the wheel's outer recess; its tip ends inside the spline.
        add(f'wheel_screw_{side}', screw((Xface + s * (WHEEL_SEAT + 4.0 + WHEEL_SCREW_SEAT), ysh, Z_SERVO_C),
                                         (-s, 0, 0), 5.0), f'wheel_screw_{side}', 'screw')


def build_wheel(wheel, x_face, y, z, s):
    """Place the wheel STEP on the servo whose output face is at x_face (outward sign s)."""
    w = wheel if s < 0 else wheel.rotate(V(0, 0, 0), V(0, 0, 1), 180)    # socket faces the servo
    return w.translate(V(x_face + s * (WHEEL_SEAT + 4.0), y, z))


def build_all():
    PARTS.clear()
    build_body()
    build_power()
    build_charger()
    build_pi()
    build_cortex()
    build_front()
    build_ears()
    build_breadboards_nano()
    build_underside()
    return PARTS


if __name__ == '__main__':
    ps = build_all()
    bad = [p.name for p in ps if not p.shape.isValid()]
    print('parts', len(ps), 'invalid', bad)
    from collections import Counter
    print(Counter(p.kind for p in ps))
