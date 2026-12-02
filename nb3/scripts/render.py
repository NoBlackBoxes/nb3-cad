"""Explode, export STEP, and render an isometric hidden-line SVG/PNG."""
import argparse
import math, os
import numpy as np
import cadquery as cq
from cadquery import Vector as V
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
from OCP.TopAbs import TopAbs_EDGE
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GCPnts import GCPnts_QuasiUniformDeflection
from shapely.geometry import Polygon
from shapely.ops import unary_union
import assemble as A
from layout import DEFAULT_LAYOUT, LayoutError, load_layout, report_layout

OUT = os.path.join(os.path.dirname(__file__), '..', 'out')
os.makedirs(OUT, exist_ok=True)

def select(parts, groups):
    """Keep only parts whose assembly group is enabled by the layout."""
    return [part for part in parts if part.group in groups]


def exploded(parts, groups):
    return [
        (part, part.shape.translate(V(*groups[part.group])), groups[part.group])
        for part in select(parts, groups)
    ]


# ---------------------------------------------------------------- projection
D = np.array([1.0, 1.0, 1.0]) / math.sqrt(3)       # direction towards the viewer
UP = np.array([0, 0, 1.0])
R = np.cross(UP, D); R /= np.linalg.norm(R)         # screen right
U = np.cross(D, R)                                  # screen up


def proj(p):
    p = np.asarray(p, float)
    return np.array([p @ R, p @ U]), float(p @ D)   # (x,y), depth (bigger = nearer viewer)


def hlr_edges(shape):
    algo = HLRBRep_Algo()
    algo.Add(shape.wrapped)
    ax = gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*D), gp_Dir(*R))
    algo.Projector(HLRAlgo_Projector(ax))
    algo.Update(); algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    res = []
    for getter in (h.VCompound, h.Rg1LineVCompound, h.OutLineVCompound):
        c = getter()
        if c is None or c.IsNull():
            continue
        exp = TopExp_Explorer(c, TopAbs_EDGE)
        while exp.More():
            e = TopoDS.Edge_s(exp.Current())
            try:
                ad = BRepAdaptor_Curve(e)
                disc = GCPnts_QuasiUniformDeflection(ad, 0.02)
                pts = [ad.Value(disc.Parameter(i + 1)) for i in range(disc.NbPoints())]
                res.append([(q.X(), q.Y()) for q in pts])
            except Exception:
                pass
            exp.Next()
    return res          # already in projector (x right, y up) coordinates


def tess(shape, tol=0.08):
    BRepMesh_IncrementalMesh(shape.wrapped, tol, False, 0.3, True)
    tris = []
    from OCP.TopAbs import TopAbs_FACE
    exp = TopExp_Explorer(shape.wrapped, TopAbs_FACE)
    while exp.More():
        f = TopoDS.Face_s(exp.Current())
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(f, loc)
        if tri is not None:
            tr = loc.Transformation()
            pts = []
            for i in range(1, tri.NbNodes() + 1):
                q = tri.Node(i).Transformed(tr)
                pts.append((q.X(), q.Y(), q.Z()))
            rev = f.Orientation() == 1
            for i in range(1, tri.NbTriangles() + 1):
                a, b, c = tri.Triangle(i).Get()
                if rev: b, c = c, b
                tris.append((pts[a - 1], pts[b - 1], pts[c - 1]))
        exp.Next()
    return tris


# ---------------------------------------------------------------- z-buffer for dashed-line visibility
class ZBuf:
    def __init__(self, tris, scale=4.0):
        P = np.array(tris, float).reshape(-1, 3)
        xy = np.stack([P @ R, P @ U], 1); dz = P @ D
        self.s = scale
        self.x0, self.y0 = xy[:, 0].min() - 2, xy[:, 1].min() - 2
        W = int((xy[:, 0].max() - self.x0 + 2) * scale) + 1
        H = int((xy[:, 1].max() - self.y0 + 2) * scale) + 1
        self.buf = np.full((H, W), -1e9)
        T = xy.reshape(-1, 3, 2); Z = dz.reshape(-1, 3)
        for t, z in zip(T, Z):
            px = (t[:, 0] - self.x0) * scale; py = (t[:, 1] - self.y0) * scale
            xa, xb = int(px.min()), int(px.max()) + 1
            ya, yb = int(py.min()), int(py.max()) + 1
            if xb - xa > 400 or yb - ya > 400: continue
            gx, gy = np.meshgrid(np.arange(xa, xb) + .5, np.arange(ya, yb) + .5)
            d = (px[1] - px[0]) * (py[2] - py[0]) - (px[2] - px[0]) * (py[1] - py[0])
            if abs(d) < 1e-9: continue
            l1 = ((gx - px[0]) * (py[2] - py[0]) - (px[2] - px[0]) * (gy - py[0])) / d
            l2 = ((px[1] - px[0]) * (gy - py[0]) - (gx - px[0]) * (py[1] - py[0])) / d
            l0 = 1 - l1 - l2
            m = (l0 >= -1e-6) & (l1 >= -1e-6) & (l2 >= -1e-6)
            if not m.any(): continue
            zz = l0 * z[0] + l1 * z[1] + l2 * z[2]
            sub = self.buf[ya:yb, xa:xb]
            sub[m] = np.maximum(sub[m], zz[m])

    def visible(self, p3, eps=1.5):
        (x, y), z = proj(p3)
        ix = int((x - self.x0) * self.s); iy = int((y - self.y0) * self.s)
        if not (0 <= iy < self.buf.shape[0] and 0 <= ix < self.buf.shape[1]): return True
        return z >= self.buf[iy, ix] - eps


# ---------------------------------------------------------------- dashed alignment lines
def bbox_of(s):
    b = s.BoundingBox()
    return b


def alignment_stacks(items):
    """Return list of (p_start, p_end) 3-D dashed segments in exploded space."""
    segs = []
    fast = [(p, sh, d) for p, sh, d in items if p.kind in ('screw', 'standoff', 'nut')]
    # axis of each fastener from its bounding box (longest dimension)
    lines = {}
    for p, sh, d in fast:
        b = sh.BoundingBox()
        ext = np.array([b.xlen, b.ylen, b.zlen])
        ax = int(np.argmax(ext))
        c = np.array([(b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, (b.zmin + b.zmax) / 2])
        # nuts/domes are short; use the real fastener's axis from the nearest named part
        key_pt = np.delete(c, ax)
        # original (unexploded) coordinates of the line: subtract explode offset on the transverse axes
        orig = c - np.array(d)
        key = (ax, tuple(np.round(np.delete(orig, ax), 0)))
        lines.setdefault(key, []).append((p, sh, d, ax))
    for key, members in lines.items():
        ax = key[0]
        # axis position in exploded space for each member, then connect members sorted along the axis
        ents = []
        for p, sh, d, _ in members:
            b = sh.BoundingBox()
            lo = [b.xmin, b.ymin, b.zmin][ax]; hi = [b.xmax, b.ymax, b.zmax][ax]
            c = np.array([(b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, (b.zmin + b.zmax) / 2])
            ents.append((lo, hi, c, p))
        ents.sort(key=lambda e: e[0])
        for a, b_ in zip(ents, ents[1:]):
            gap = b_[0] - a[1]
            if gap > 3.0:
                pa = a[2].copy(); pb = b_[2].copy()
                pa[ax] = a[1]; pb[ax] = b_[0]
                pb_t = np.delete(pb, ax); pa_t = np.delete(pa, ax)
                pb[[i for i in range(3) if i != ax]] = pa_t if np.linalg.norm(pb_t - pa_t) < 6 else pb_t
                segs.append((pa, pb))
    return segs


def dash(p0, p1, on=2.4, off=1.6):
    p0 = np.array(p0); p1 = np.array(p1)
    L = np.linalg.norm(p1 - p0)
    t = 0; out = []
    while t < L:
        a = p0 + (p1 - p0) * (t / L); b = p0 + (p1 - p0) * (min(t + on, L) / L)
        out.append((a, b)); t += on + off
    return out


# ---------------------------------------------------------------- main
def main(png_px=7000, layout_path=DEFAULT_LAYOUT):
    parts = A.build_all()
    try:
        selected_layout = load_layout(layout_path, (part.group for part in parts))
    except LayoutError as exc:
        raise SystemExit(f'Layout error: {exc}') from exc
    report_layout(selected_layout)
    items = exploded(parts, selected_layout.groups)
    # STEP (assembled + exploded, named, editable)
    asm = cq.Assembly(name='NB3_exploded')
    asm0 = cq.Assembly(name='NB3_assembled')
    for p, sh, d in items:
        asm.add(sh, name=p.name)
    assembled_parts = (
        parts
        if selected_layout.assembled_step == 'all'
        else select(parts, selected_layout.groups)
    )
    for p in assembled_parts:
        asm0.add(p.shape, name=p.name)
    asm.save(os.path.join(OUT, 'NB3_exploded.step'))
    asm0.save(os.path.join(OUT, 'NB3_assembled.step'))
    print('STEP written')

    comp = cq.Compound.makeCompound([sh for _, sh, _ in items])
    print('HLR...', flush=True)
    edges = hlr_edges(comp)
    print('edges', len(edges), flush=True)

    # silhouettes for the heavy exterior contour + z-buffer
    tris_all = []
    polys = []
    for p, sh, d in items:
        t = tess(sh)
        tris_all += t
        for a, b, c in t:
            pa, pb, pc = (proj(q)[0] for q in (a, b, c))
            pg = Polygon([pa, pb, pc])
            if pg.area > 1e-6: polys.append(pg)
    print('tris', len(tris_all), flush=True)
    sil = unary_union(polys).buffer(0.01).buffer(-0.01)
    zb = ZBuf(tris_all)
    print('zbuf done', flush=True)

    segs3 = alignment_stacks(items)
    dashes = []
    for p0, p1 in segs3:
        for a, b in dash(p0, p1):
            m = (a + b) / 2
            if zb.visible(m):
                dashes.append((proj(a)[0], proj(b)[0]))

    # layout
    allpts = np.array([q for e in edges for q in e])
    x0, y0 = allpts.min(0) - 8; x1, y1 = allpts.max(0) + 8
    Wd, Ht = x1 - x0, y1 - y0
    S = 6.0
    def tx(q): return ((q[0] - x0) * S, (y1 - q[1]) * S)
    lines = []
    thin, thick = 0.45, 1.5
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wd*S:.0f}" height="{Ht*S:.0f}" viewBox="0 0 {Wd*S:.0f} {Ht*S:.0f}">',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           f'<g fill="none" stroke="#000" stroke-linecap="round" stroke-linejoin="round" stroke-width="{thin}">']
    for e in edges:
        pts = [tx(q) for q in e]
        svg.append('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts) + '"/>')
    svg.append('</g>')
    svg.append(f'<g fill="none" stroke="#000" stroke-linecap="round" stroke-linejoin="round" stroke-width="{thick}">')
    geoms = list(sil.geoms) if hasattr(sil, 'geoms') else [sil]
    for g in geoms:
        for ring in [g.exterior] + list(g.interiors):
            pts = [tx(q) for q in ring.coords]
            svg.append('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts) + '"/>')
    svg.append('</g>')
    svg.append(f'<g fill="none" stroke="#000" stroke-width="{thin}" stroke-linecap="butt" stroke-dasharray="6 4">')
    for a, b in dashes:
        pa, pb = tx(a), tx(b)
        svg.append(f'<line x1="{pa[0]:.2f}" y1="{pa[1]:.2f}" x2="{pb[0]:.2f}" y2="{pb[1]:.2f}" stroke-dasharray="none"/>')
    svg.append('</g></svg>')
    svg_path = os.path.join(OUT, 'NB3_exploded.svg')
    open(svg_path, 'w').write('\n'.join(svg))
    import cairosvg
    cairosvg.svg2png(url=svg_path, write_to=os.path.join(OUT, 'NB3_exploded.png'), output_width=png_px, background_color='white')
    cairosvg.svg2png(url=svg_path, write_to=os.path.join(OUT, 'preview.png'), output_width=1800, background_color='white')
    print('done', Wd, Ht)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('resolution', nargs='?', type=int, default=7000)
    parser.add_argument('--layout', default=str(DEFAULT_LAYOUT))
    args = parser.parse_args()
    main(args.resolution, args.layout)
