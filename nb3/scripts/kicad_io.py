"""Minimal KiCad .kicad_pcb reader: s-expression parser, Edge.Cuts outline
extraction (lines/arcs/circles/rects/polys/curves, including those inside
footprints), and hole (np_thru_hole / thru_hole drill) extraction."""
import math, re


def tokenize(s):
    return re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', s)


def parse(s):
    toks = tokenize(s)
    pos = 0
    stack = [[]]
    for t in toks:
        if t == '(':
            stack.append([])
        elif t == ')':
            x = stack.pop()
            stack[-1].append(x)
        else:
            if t.startswith('"'):
                t = t[1:-1]
            stack[-1].append(t)
    return stack[0][0]


def find(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def f1(node, name):
    r = find(node, name)
    return r[0] if r else None


def xy(n):
    return float(n[1]), float(n[2])


def xform(pt, at, rot_deg, flip=False):
    x, y = pt
    if flip:
        x = -x
    a = math.radians(-rot_deg)  # KiCad y-down, rotation positive = CCW on screen
    c, s = math.cos(a), math.sin(a)
    return (at[0] + x * c - y * s, at[1] + x * s + y * c)


def arc_pts(start, mid, end, n=24):
    # circle through 3 points
    ax, ay = start; bx, by = mid; cx, cy = end
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-9:
        return [start, end]
    ux = ((ax**2 + ay**2) * (by - cy) + (bx**2 + by**2) * (cy - ay) + (cx**2 + cy**2) * (ay - by)) / d
    uy = ((ax**2 + ay**2) * (cx - bx) + (bx**2 + by**2) * (ax - cx) + (cx**2 + cy**2) * (bx - ax)) / d
    r = math.hypot(ax - ux, ay - uy)
    a0 = math.atan2(ay - uy, ax - ux)
    a1 = math.atan2(by - uy, bx - ux)
    a2 = math.atan2(cy - uy, cx - ux)

    def norm(a):
        while a < 0: a += 2 * math.pi
        while a >= 2 * math.pi: a -= 2 * math.pi
        return a
    d1 = norm(a1 - a0); d2 = norm(a2 - a0)
    if d1 <= d2:
        sweep = d2          # ccw
    else:
        sweep = d2 - 2 * math.pi   # cw
    return [(ux + r * math.cos(a0 + sweep * i / n), uy + r * math.sin(a0 + sweep * i / n)) for i in range(n + 1)]


def bezier(p0, p1, p2, p3, n=16):
    out = []
    for i in range(n + 1):
        t = i / n; u = 1 - t
        out.append((u**3 * p0[0] + 3 * u**2 * t * p1[0] + 3 * u * t**2 * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u**2 * t * p1[1] + 3 * u * t**2 * p2[1] + t**3 * p3[1]))
    return out


def layer_of(n):
    l = f1(n, 'layer')
    return l[1] if l else None


def edge_segments(root):
    """Return list of ('seg'|'circle'|'poly', data) in board coordinates."""
    segs = []   # open/closed polylines (list of pts) to be chained
    circles = []

    def handle(n, at=(0, 0), rot=0, flip=False):
        kind = n[0]
        if layer_of(n) != 'Edge.Cuts':
            return
        T = lambda p: xform(p, at, rot, flip)
        if kind == 'gr_line' or kind == 'fp_line':
            segs.append([T(xy(f1(n, 'start'))), T(xy(f1(n, 'end')))])
        elif kind in ('gr_arc', 'fp_arc'):
            s, m, e = xy(f1(n, 'start')), xy(f1(n, 'mid')), xy(f1(n, 'end'))
            segs.append([T(p) for p in arc_pts(s, m, e)])
        elif kind in ('gr_circle', 'fp_circle'):
            c = xy(f1(n, 'center')); e = xy(f1(n, 'end'))
            circles.append((T(c), math.hypot(e[0] - c[0], e[1] - c[1])))
        elif kind in ('gr_rect', 'fp_rect'):
            a = xy(f1(n, 'start')); b = xy(f1(n, 'end'))
            pts = [a, (b[0], a[1]), b, (a[0], b[1]), a]
            segs.append([T(p) for p in pts])
        elif kind in ('gr_poly', 'fp_poly'):
            pts = [xy(p) for p in f1(f1(n, 'pts'), 'xy') and find(f1(n, 'pts'), 'xy')]
            segs.append([T(p) for p in pts] + [T(pts[0])])
        elif kind in ('gr_curve', 'fp_curve'):
            p = [xy(q) for q in find(f1(n, 'pts'), 'xy')]
            segs.append([T(q) for q in bezier(*p)])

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
    return segs, circles


def chain(segs, tol=1e-3):
    """Chain polylines into closed loops."""
    segs = [list(s) for s in segs]
    loops = []
    while segs:
        cur = segs.pop(0)
        changed = True
        while changed:
            changed = False
            if math.dist(cur[0], cur[-1]) < tol and len(cur) > 2:
                break
            for i, s in enumerate(segs):
                if math.dist(cur[-1], s[0]) < tol:
                    cur += s[1:]; segs.pop(i); changed = True; break
                if math.dist(cur[-1], s[-1]) < tol:
                    cur += s[::-1][1:]; segs.pop(i); changed = True; break
                if math.dist(cur[0], s[-1]) < tol:
                    cur = s[:-1] + cur; segs.pop(i); changed = True; break
                if math.dist(cur[0], s[0]) < tol:
                    cur = s[::-1][:-1] + cur; segs.pop(i); changed = True; break
        loops.append(cur)
    return loops


def area(poly):
    a = 0
    for i in range(len(poly) - 1):
        a += poly[i][0] * poly[i + 1][1] - poly[i + 1][0] * poly[i][1]
    return a / 2


def holes(root):
    """Drilled holes: list of (x, y, dia, plated, footprint_ref)."""
    out = []
    for n in root:
        if not isinstance(n, list) or not n or n[0] != 'footprint':
            continue
        at = f1(n, 'at')
        pos = (float(at[1]), float(at[2]))
        rot = float(at[3]) if len(at) > 3 else 0.0
        flip = layer_of(n) == 'B.Cu'
        ref = n[1]
        for p in find(n, 'pad'):
            if p[2] not in ('thru_hole', 'np_thru_hole'):
                continue
            dr = f1(p, 'drill')
            if not dr:
                continue
            vals = [v for v in dr[1:] if re.match(r'^-?[\d.]+$', v)]
            if 'oval' in dr:
                d = float(vals[0])
            else:
                d = float(vals[0])
            pa = f1(p, 'at')
            pt = xform((float(pa[1]), float(pa[2])), pos, rot, flip)
            out.append((pt[0], pt[1], d, p[2] == 'thru_hole', ref))
    return out


def footprints(root):
    out = []
    for n in root:
        if isinstance(n, list) and n and n[0] == 'footprint':
            at = f1(n, 'at')
            ref = None
            for pr in find(n, 'property'):
                if pr[1] == 'Reference':
                    ref = pr[2]
            val = None
            for pr in find(n, 'property'):
                if pr[1] == 'Value':
                    val = pr[2]
            out.append(dict(lib=n[1], ref=ref, value=val, x=float(at[1]), y=float(at[2]),
                            rot=float(at[3]) if len(at) > 3 else 0.0, layer=layer_of(n)))
    return out


def load(path):
    return parse(open(path).read())


def board(path):
    root = load(path)
    segs, circles = edge_segments(root)
    loops = chain(segs)
    loops = [l for l in loops if len(l) > 2]
    return dict(root=root, loops=loops, circles=circles, holes=holes(root), fps=footprints(root))
