"""DXF plate reader: chain LINE/ARC/SPLINE/LWPOLYLINE into closed loops, CIRCLEs -> holes."""
import math, ezdxf
from kicad_io import chain, area

def _arc(e, n=24):
    c = e.dxf.center; r = e.dxf.radius
    a0 = math.radians(e.dxf.start_angle); a1 = math.radians(e.dxf.end_angle)
    if a1 <= a0: a1 += 2 * math.pi
    return [(c.x + r * math.cos(a0 + (a1 - a0) * i / n), c.y + r * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]

def load(path, spline_n=32):
    d = ezdxf.readfile(path)
    segs, circles = [], []
    for e in d.modelspace():
        t = e.dxftype()
        if t == 'LINE':
            segs.append([(e.dxf.start.x, e.dxf.start.y), (e.dxf.end.x, e.dxf.end.y)])
        elif t == 'ARC':
            segs.append(_arc(e))
        elif t == 'CIRCLE':
            circles.append(((e.dxf.center.x, e.dxf.center.y), e.dxf.radius))
        elif t == 'SPLINE':
            pts = [(p.x, p.y) for p in e.flattening(0.05)]
            segs.append(pts)
        elif t == 'LWPOLYLINE':
            pts = [(p[0], p[1]) for p in e.get_points()]
            if e.closed: pts.append(pts[0])
            segs.append(pts)
    loops = [l for l in chain(segs, tol=5e-2) if len(l) > 2]
    return loops, circles

def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)
