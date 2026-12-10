"""Minimal KiCad parser and geometry helpers used by the NB3 model."""
import math, re


def tokenize(s):
    return re.findall(r'\(|\)|"(?:\\.|[^"\\])*"|[^\s()"]+', s)


def parse(s):
    toks = tokenize(s)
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


def xform(pt, at, rot_deg):
    # Footprint-local point -> board coordinates. KiCad (6+) already stores the
    # geometry of back-side (B.Cu) footprints mirrored, so no flip is applied here.
    x, y = pt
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


def holes(root):
    """Drilled holes: list of (x, y, dia, plated, footprint_ref)."""
    out = []
    for n in root:
        if not isinstance(n, list) or not n or n[0] != 'footprint':
            continue
        at = f1(n, 'at')
        pos = (float(at[1]), float(at[2]))
        rot = float(at[3]) if len(at) > 3 else 0.0
        ref = n[1]
        for p in find(n, 'pad'):
            if p[2] not in ('thru_hole', 'np_thru_hole'):
                continue
            dr = f1(p, 'drill')
            if not dr:
                continue
            vals = [v for v in dr[1:] if re.match(r'^-?[\d.]+$', v)]
            d = float(vals[0])      # oval drills: the first value is the width
            pa = f1(p, 'at')
            pt = xform((float(pa[1]), float(pa[2])), pos, rot)
            out.append((pt[0], pt[1], d, p[2] == 'thru_hole', ref))
    return out


def load(path):
    with open(path, encoding="utf-8") as stream:
        return parse(stream.read())
