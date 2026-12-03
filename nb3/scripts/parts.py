"""NB3 parts library (CadQuery). All parts are returned in ASSEMBLED world coordinates.

World frame (mm): origin on the body-board centre line, Z up, body board occupies z = 0..1.6.
  X = kx - 124.5 (right), Y = 123.25 - ky (front = +Y), where (kx, ky) are KiCad body-board coordinates.
"""
import math, os
import cadquery as cq
from cadquery import Vector as V

import geom2d as g2
from kicad_io import find, f1, xy, xform, layer_of, holes as kc_holes

SRC = os.path.join(os.path.dirname(__file__), '..', 'src')
MODELS = os.path.join(os.path.dirname(__file__), '..', 'models')

PCB_T = 1.6          # all NB3 boards (from KiCad general.thickness)
ACRYLIC_T = 3.0      # from the DXF slot sizes (3.2 mm slots for tabs)
CX, CY0 = 124.5, 123.25


def W(kx, ky):
    """KiCad body-board coords -> world XY."""
    return (kx - CX, CY0 - ky)


# ------------------------------------------------------------------ primitives
def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, V(x0, y0, z0))


def cyl(r, p, d, h):
    return cq.Solid.makeCylinder(r, h, V(*p), V(*d))


def cut(a, *bs):
    r = cq.Workplane('XY').add(a)
    for b in bs:
        r = r.cut(cq.Workplane('XY').add(b))
    return r.val()


def fuse(*ss):
    r = cq.Workplane('XY').add(ss[0])
    for s in ss[1:]:
        r = r.union(cq.Workplane('XY').add(s))
    return r.val()


def plane_at(p, d, xd=None):
    d = V(*d)
    if xd is None:
        xd = V(1, 0, 0) if abs(d.x) < 0.9 else V(0, 1, 0)
    return cq.Plane(origin=V(*p), xDir=V(*xd), normal=d)


def hex_prism(af, p, d, L, bore=None):
    """Hex prism, across-flats af, starting at p along d, length L."""
    pl = plane_at(p, d)
    w = cq.Workplane(pl).polygon(6, af / math.cos(math.radians(30))).extrude(L)
    if bore:
        w = w.cut(cq.Workplane(pl).circle(bore / 2).extrude(L))
    return w.val()


# ------------------------------------------------------------------ fasteners
# Nominal metric fastener dimensions (mm). M2 and M3 use ISO 7045 pan-head
# (dk, k) and ISO 4032 hex-nut (s, m) maxima. M2.5 keeps the values the model
# already used (its nut matches ISO 4032; its 1.7 mm head is below ISO 7045's
# 2.0 mm). The M3 standoff across-flats is the common 5.5 mm size; it has not
# been checked against the supplier datasheet.
FASTENER_SIZES = {
    'M2':   dict(dia=2.0, head_d=4.0, head_h=1.6, nut_af=4.0, nut_t=1.6, standoff_af=4.0),
    'M2.5': dict(dia=2.5, head_d=5.0, head_h=1.7, nut_af=5.0, nut_t=2.0, standoff_af=5.0),
    'M3':   dict(dia=3.0, head_d=5.6, head_h=2.4, nut_af=5.5, nut_t=2.4, standoff_af=5.5),
}


def screw(head_at, d, L, size='M2.5'):
    """Pan-head Phillips screw. head_at = point on the clamped surface under the head,
    d = direction from head towards the tip, L = shank length (under head)."""
    dims = FASTENER_SIZES[size]
    dia, head_d, head_h = dims['dia'], dims['head_d'], dims['head_h']
    d = V(*d).normalized()
    p = V(*head_at)
    pl = plane_at((p.x, p.y, p.z), (d.x, d.y, d.z))
    shank = cq.Workplane(pl).circle(dia / 2).extrude(L)
    head = (cq.Workplane(cq.Plane(origin=p, xDir=pl.xDir, normal=-d))
            .circle(head_d / 2).extrude(head_h))
    # fillet the outer top edge of the head (the end away from the shank)
    try:
        head = head.faces('>Z').edges().fillet(0.55)
    except Exception:
        pass
    # cross recess
    rp = cq.Plane(origin=p - d * head_h, xDir=pl.xDir, normal=d)
    rec = (cq.Workplane(rp).rect(2.4, 0.5).extrude(0.9)
           .union(cq.Workplane(rp).rect(0.5, 2.4).extrude(0.9)))
    s = shank.union(head).cut(rec)
    return s.val()


def standoff(p, d, L, size='M2.5'):
    """Female-female hex standoff; threads are represented by a clearance bore."""
    dims = FASTENER_SIZES[size]
    return hex_prism(dims['standoff_af'], p, d, L, dims['dia'])


def male_female_standoff(p, d, L, stud=6.0, size='M2.5'):
    """Hex standoff with a female bore at ``p`` and a male stud after its body.

    Threads are not modelled. The solid stud makes the mounting direction and
    assembled stack unambiguous in both the STEP and exploded illustration.
    """
    dims = FASTENER_SIZES[size]
    af, bore = dims['standoff_af'], dims['dia']
    axis = V(*d).normalized()
    end = V(*p) + axis * L
    body = hex_prism(af, p, d, L, bore)
    male = cq.Solid.makeCylinder(bore / 2, stud, end, axis)
    return fuse(body, male)


def nut(p, d, size='M2.5'):
    dims = FASTENER_SIZES[size]
    return hex_prism(dims['nut_af'], p, d, dims['nut_t'], dims['dia'])


def square_nut(p, d, t=2.0, side=5.5, size='M2.5'):
    """Square captive nut, sized for a 6.0 x 2.5 mm acrylic pocket."""
    bore = FASTENER_SIZES[size]['dia']
    pl = plane_at(p, d)
    return (cq.Workplane(pl)
            .rect(side, side)
            .extrude(t)
            .cut(cq.Workplane(pl).circle(bore / 2).extrude(t))
            .val())


def dome_cap(p, d, h=4.0):
    """Nylon domed cap nut (the white domes seen on the underside). Base at p, dome along d."""
    base = cq.Workplane('XY').polygon(6, 5.0 / math.cos(math.radians(30))).extrude(h - 1.4)
    cap = cq.Workplane('XY').add(cq.Solid.makeSphere(2.9, V(0, 0, h - 1.4 - 1.5), V(0, 0, 1), -90, 90, 360))
    keep = cq.Workplane('XY').add(box(-6, 6, -6, 6, 0, h + 1))
    s = base.union(cap).intersect(keep).val()
    return s.moved(cq.Location(plane_at(p, d)))


# ------------------------------------------------------------------ boards
def load_board(name):
    path = os.path.join(SRC, f'NB3_{name}.kicad_pcb')
    segs, circles, root = g2.kicad_segments(path)
    loops = g2.chain_segments(segs)
    outer, inner = g2.split_outer_inner(loops)
    drills = kc_holes(root)
    return dict(root=root, outer=outer, inner=inner, drills=drills, circles=circles)


def board_plate(b, Tb, z0, min_hole=1.9, t=PCB_T):
    holes = [((x, y), d / 2) for (x, y, d, pl, ref) in b['drills'] if d >= min_hole]
    return g2.extrude_plate(b['outer'], b['inner'], holes, t, Tb, z0=z0)


def fp_nodes(root):
    out = []
    for n in root:
        if isinstance(n, list) and n and n[0] == 'footprint':
            at = f1(n, 'at')
            ref = [p[2] for p in find(n, 'property') if p[1] == 'Reference'][0]
            out.append(dict(node=n, lib=n[1], ref=ref, x=float(at[1]), y=float(at[2]),
                            rot=float(at[3]) if len(at) > 3 else 0.0, layer=layer_of(n)))
    return out


def crtyd_local(node):
    xs, ys = [], []
    for l in node:
        if isinstance(l, list) and l and l[0] in ('fp_line', 'fp_rect', 'fp_poly', 'fp_circle') \
                and layer_of(l) in ('F.CrtYd', 'B.CrtYd'):
            if l[0] == 'fp_poly':
                for p in find(f1(l, 'pts'), 'xy'):
                    q = xy(p); xs.append(q[0]); ys.append(q[1])
            else:
                for k in ('start', 'end', 'center'):
                    s = f1(l, k)
                    if s:
                        q = xy(s); xs.append(q[0]); ys.append(q[1])
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def fp_world_rect(fp, local, Tb):
    """local bbox (xmin,ymin,xmax,ymax) in footprint frame -> world axis-aligned rect."""
    x0, y0, x1, y1 = local
    pts = [xform(p, (fp['x'], fp['y']), fp['rot'], fp['layer'] == 'B.Cu') for p in
           [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]]
    wp = [Tb(p) for p in pts]
    xs = [p[0] for p in wp]; ys = [p[1] for p in wp]
    return min(xs), min(ys), max(xs), max(ys)


def smd_socket(rect, z0, up=True, h=8.5):
    """Black female socket body with square pin pockets."""
    x0, y0, x1, y1 = rect
    z1 = z0 + h if up else z0 - h
    zz0, zz1 = min(z0, z1), max(z0, z1)
    body = box(x0, x1, y0, y1, zz0, zz1)
    # square pin pockets on the free face
    ztop = zz1 if up else zz0
    pk = []
    cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
    if (x1 - x0) > (y1 - y0):   # rows along x
        n = int(round((x1 - x0) / 2.54))
        for i in range(n):
            for j in (-1, 1):
                px = cxm - (n - 1) * 1.27 + i * 2.54; py = cym + j * 1.27
                pk.append(box(px - 0.5, px + 0.5, py - 0.5, py + 0.5, ztop - 1.2 if up else ztop, ztop if up else ztop + 1.2))
    else:
        n = int(round((y1 - y0) / 2.54))
        for i in range(n):
            for j in (-1, 1):
                py = cym - (n - 1) * 1.27 + i * 2.54; px = cxm + j * 1.27
                pk.append(box(px - 0.5, px + 0.5, py - 0.5, py + 0.5, ztop - 1.2 if up else ztop, ztop if up else ztop + 1.2))
    return cut(body, *pk)


def pin_header(rect, z0, up=True, plastic=2.5, pin_len=6.0, pin=0.64):
    """Male 2.54 mm header: plastic body + square pins on the far side."""
    x0, y0, x1, y1 = rect
    s = 1 if up else -1
    body = box(x0, x1, y0, y1, min(z0, z0 + s * plastic), max(z0, z0 + s * plastic))
    cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
    ps = []
    if (x1 - x0) > (y1 - y0):
        n = int(round((x1 - x0) / 2.54))
        pts = [(cxm - (n - 1) * 1.27 + i * 2.54, cym + j * 1.27) for i in range(n) for j in (-1, 1)]
    else:
        n = int(round((y1 - y0) / 2.54))
        pts = [(cxm + j * 1.27, cym - (n - 1) * 1.27 + i * 2.54) for i in range(n) for j in (-1, 1)]
    za, zb = z0 + s * plastic, z0 + s * (plastic + pin_len)
    for (px, py) in pts:
        ps.append(box(px - pin / 2, px + pin / 2, py - pin / 2, py + pin / 2, min(za, zb), max(za, zb)))
    return fuse(body, *ps)


def aa_holder(rect, z0, h=15.0):
    """Open AA cell trough (cell omitted)."""
    x0, y0, x1, y1 = rect
    b = box(x0, x1, y0, y1, z0, z0 + h)
    along_x = (x1 - x0) > (y1 - y0)
    r = 7.4
    zc = z0 + 1.2 + r
    if along_x:
        # contact end walls stay: shorten cut
        c = cyl(r, (x0 + 2.0, (y0 + y1) / 2, zc), (1, 0, 0), (x1 - x0) - 4.0)
        top = box(x0 + 2.0, x1 - 2.0, (y0 + y1) / 2 - r, (y0 + y1) / 2 + r, zc, z0 + h + 1)
    else:
        c = cyl(r, ((x0 + x1) / 2, y0 + 2.0, zc), (0, 1, 0), (y1 - y0) - 4.0)
        top = box((x0 + x1) / 2 - r, (x0 + x1) / 2 + r, y0 + 2.0, y1 - 2.0, zc, z0 + h + 1)
    return cut(b, c, top)


# ------------------------------------------------------------------ big boards
def body_board():
    b = load_board('body')
    Tb = lambda p: W(*p)
    return b, Tb


# generic component placement for the NB3 PCBs ---------------------------------
COMP_RULES = [
    # (substring in lib, kind, height)
    ('Barrel_Jack', 'box', 11.0),
    ('Switch_SPDT', 'box', 3.5),
    ('Connector_S4B-PH', 'box', 6.0),
    ('Connector_B4B-PH', 'box', 6.0),
    ('CP_EIA-7343', 'box', 2.8),
    ('L_Bourns_SRN6045', 'box', 4.5),
    ('Voltage_Regulator_AP64501', 'box', 1.8),
    ('NiMH_Charger_BQ25172', 'box', 0.8),
    ('AA_Battery_Holder', 'aa', 15.0),
    ('PinHeader_1x02_P2.54mm_Vertical', 'hdr', 2.5),
    ('PinHeader_1x02_P2.54mm_Horizontal', 'box', 2.5),
    ('Thermistor', 'skip', 0), ('Schottky', 'box', 2.3), ('PMOS', 'skip', 0),
    ('R_0', 'skip', 0), ('C_0', 'skip', 0), ('LED_0', 'skip', 0), ('Fiducial', 'skip', 0),
    ('Logo', 'skip', 0), ('MountingHole', 'skip', 0), ('TestPoint', 'skip', 0),
]


def board_components(b, Tb, z_face, up=True, skip_refs=(), only_refs=None):
    """Create simple solid bodies for the significant footprints of a board."""
    parts = []
    for fp in fp_nodes(b['root']):
        if fp['ref'] in skip_refs:
            continue
        if only_refs is not None and fp['ref'] not in only_refs:
            continue
        lib = fp['lib']
        rule = None
        for sub, kind, h in COMP_RULES:
            if sub in lib:
                rule = (kind, h); break
        if rule is None or rule[0] == 'skip':
            continue
        kind, h = rule
        loc = crtyd_local(fp['node'])
        if loc is None:
            continue
        rect = fp_world_rect(fp, loc, Tb)
        x0, y0, x1, y1 = rect
        if kind == 'box':
            z0, z1 = (z_face, z_face + h) if up else (z_face - h, z_face)
            parts.append((fp['ref'], lib, box(x0, x1, y0, y1, z0, z1)))
        elif kind == 'aa':
            parts.append((fp['ref'], lib, aa_holder(rect, z_face, h)))
        elif kind == 'hdr':
            parts.append((fp['ref'], lib, pin_header(rect, z_face, up)))
    return parts
