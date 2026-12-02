"""2D outline extraction that keeps true arcs/lines/splines (no faceting).

Typed segments:
  ('L', p0, p1)
  ('A', p0, pm, p1)          3-point arc
  ('S', [p0, p1, ...])       spline through points
Loops are lists of segments, chained and oriented head-to-tail.
Used by both the KiCad (Edge.Cuts) and DXF readers.
"""
import math
import cadquery as cq
from kicad_io import (load as kc_load, find, f1, xy, xform, layer_of, bezier)
import ezdxf


# ----------------------------------------------------------------- chaining
def _ends(seg):
    k = seg[0]
    if k == 'L': return seg[1], seg[2]
    if k == 'A': return seg[1], seg[3]
    return seg[1][0], seg[1][-1]


def _rev(seg):
    k = seg[0]
    if k == 'L': return ('L', seg[2], seg[1])
    if k == 'A': return ('A', seg[3], seg[2], seg[1])
    return ('S', seg[1][::-1])


def chain_segments(segs, tol=2e-2):
    segs = list(segs)
    loops = []
    while segs:
        cur = [segs.pop(0)]
        while True:
            a0 = _ends(cur[0])[0]; a1 = _ends(cur[-1])[1]
            if math.dist(a0, a1) < tol and len(cur) > 1:
                break
            found = False
            for i, s in enumerate(segs):
                s0, s1 = _ends(s)
                if math.dist(a1, s0) < tol:
                    cur.append(s); segs.pop(i); found = True; break
                if math.dist(a1, s1) < tol:
                    cur.append(_rev(s)); segs.pop(i); found = True; break
                if math.dist(a0, s1) < tol:
                    cur.insert(0, s); segs.pop(i); found = True; break
                if math.dist(a0, s0) < tol:
                    cur.insert(0, _rev(s)); segs.pop(i); found = True; break
            if not found:
                break
        loops.append(cur)
    return loops


def loop_closed(loop, tol=2e-2):
    return math.dist(_ends(loop[0])[0], _ends(loop[-1])[1]) < tol


def loop_points(loop, n=16):
    """Polyline approximation (for area / bbox / shapely)."""
    pts = []
    for seg in loop:
        k = seg[0]
        if k == 'L':
            pts += [seg[1]]
        elif k == 'A':
            from kicad_io import arc_pts
            pts += arc_pts(seg[1], seg[2], seg[3], n)[:-1]
        else:
            pts += list(seg[1][:-1])
    pts.append(_ends(loop[-1])[1])
    return pts


def poly_area(pts):
    a = 0
    for i in range(len(pts) - 1):
        a += pts[i][0] * pts[i + 1][1] - pts[i + 1][0] * pts[i][1]
    return a / 2


# ------------------------------------------------------------ KiCad reading
def kicad_segments(path):
    """Return (segments, circles, holes, footprints_root_nodes) for Edge.Cuts."""
    root = kc_load(path)
    segs, circles = [], []

    def handle(n, at=(0, 0), rot=0, flip=False):
        if layer_of(n) != 'Edge.Cuts':
            return
        T = lambda p: xform(p, at, rot, flip)
        k = n[0]
        if k in ('gr_line', 'fp_line'):
            segs.append(('L', T(xy(f1(n, 'start'))), T(xy(f1(n, 'end')))))
        elif k in ('gr_arc', 'fp_arc'):
            segs.append(('A', T(xy(f1(n, 'start'))), T(xy(f1(n, 'mid'))), T(xy(f1(n, 'end')))))
        elif k in ('gr_circle', 'fp_circle'):
            c = xy(f1(n, 'center')); e = xy(f1(n, 'end'))
            circles.append((T(c), math.hypot(e[0] - c[0], e[1] - c[1])))
        elif k in ('gr_rect', 'fp_rect'):
            a = xy(f1(n, 'start')); b = xy(f1(n, 'end'))
            pts = [a, (b[0], a[1]), b, (a[0], b[1]), a]
            for i in range(4):
                segs.append(('L', T(pts[i]), T(pts[i + 1])))
        elif k in ('gr_poly', 'fp_poly'):
            pts = [xy(p) for p in find(f1(n, 'pts'), 'xy')]
            pts.append(pts[0])
            for i in range(len(pts) - 1):
                segs.append(('L', T(pts[i]), T(pts[i + 1])))
        elif k in ('gr_curve', 'fp_curve'):
            p = [xy(q) for q in find(f1(n, 'pts'), 'xy')]
            segs.append(('S', [T(q) for q in bezier(*p, n=12)]))

    for n in root:
        if not isinstance(n, list) or not n:
            continue
        if n[0].startswith('gr_'):
            handle(n)
        elif n[0] == 'footprint':
            at = f1(n, 'at')
            pos = (float(at[1]), float(at[2]))
            rot = float(at[3]) if len(at) > 3 else 0.0
            flip = layer_of(n) == 'B.Cu'
            for c in n:
                if isinstance(c, list) and c and c[0].startswith('fp_'):
                    handle(c, pos, rot, flip)
    return segs, circles, root


# --------------------------------------------------------------- DXF reading
def dxf_segments(path):
    d = ezdxf.readfile(path)
    segs, circles = [], []
    for e in d.modelspace():
        t = e.dxftype()
        if t == 'LINE':
            segs.append(('L', (e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)))
        elif t == 'ARC':
            c = e.dxf.center; r = e.dxf.radius
            a0 = math.radians(e.dxf.start_angle); a1 = math.radians(e.dxf.end_angle)
            if a1 <= a0: a1 += 2 * math.pi
            am = (a0 + a1) / 2
            P = lambda a: (c.x + r * math.cos(a), c.y + r * math.sin(a))
            segs.append(('A', P(a0), P(am), P(a1)))
        elif t == 'CIRCLE':
            circles.append(((e.dxf.center.x, e.dxf.center.y), e.dxf.radius))
        elif t == 'SPLINE':
            pts = [(p.x, p.y) for p in e.flattening(0.02)]
            segs.append(('S', pts))
        elif t == 'LWPOLYLINE':
            pts = [(p[0], p[1]) for p in e.get_points()]
            if e.closed: pts.append(pts[0])
            for i in range(len(pts) - 1):
                segs.append(('L', pts[i], pts[i + 1]))
    return segs, circles


# ------------------------------------------------------------ CadQuery build
def _v(p, T):
    x, y = T(p)
    return cq.Vector(x, y, 0)


def seg_to_edge(seg, T):
    k = seg[0]
    if k == 'L':
        return cq.Edge.makeLine(_v(seg[1], T), _v(seg[2], T))
    if k == 'A':
        return cq.Edge.makeThreePointArc(_v(seg[1], T), _v(seg[2], T), _v(seg[3], T))
    pts = [_v(p, T) for p in seg[1]]
    # thin out dense spline samples
    if len(pts) > 60:
        step = max(1, len(pts) // 60)
        pts = pts[::step] + ([pts[-1]] if (len(pts) - 1) % step else [])
    return cq.Edge.makeSpline(pts)


def loop_to_wire(loop, T):
    return cq.Wire.assembleEdges([seg_to_edge(s, T) for s in loop])


def circle_wire(c, r, T):
    x, y = T(c)
    return cq.Wire.makeCircle(r, cq.Vector(x, y, 0), cq.Vector(0, 0, 1))


def extrude_plate(outer_loop, inner_loops, circles, thickness, T, z0=0.0, extra_circles=()):
    """Extrude a plate from typed loops. T maps native 2D -> world XY."""
    ow = loop_to_wire(outer_loop, T)
    iw = [loop_to_wire(l, T) for l in inner_loops]
    iw += [circle_wire(c, r, T) for c, r in list(circles) + list(extra_circles)]
    face = cq.Face.makeFromWires(ow, iw)
    solid = cq.Solid.extrudeLinear(face, cq.Vector(0, 0, thickness))
    return solid.translate(cq.Vector(0, 0, z0))


def split_outer_inner(loops):
    """Largest-area loop is the outer boundary; remaining closed loops are windows."""
    closed = [l for l in loops if loop_closed(l)]
    closed.sort(key=lambda l: -abs(poly_area(loop_points(l))))
    return closed[0], closed[1:]
