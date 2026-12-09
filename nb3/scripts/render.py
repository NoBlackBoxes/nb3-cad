"""Explode, export STEP, and render an isometric hidden-line SVG/PNG."""
import argparse
import base64
import math, os
import struct
import zlib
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
from shapely.errors import GEOSException
from shapely.geometry import Point, Polygon
from shapely.validation import make_valid
from shapely.ops import unary_union
import assemble as A
from assembly_config import load_assembly_config
from layout import LAYOUT_NAMES, LayoutError, load_named_layout, report_layout

OUT = os.path.join(os.path.dirname(__file__), '..', 'out')
os.makedirs(OUT, exist_ok=True)
# PCB and line-art appearance. Width is in SVG units; geometry tolerances are
# in projected CAD millimetres.
PCB_TOP_FILL = '#e6e6e6'       # Light-gray top faces; use '#ffffff' for white.
PCB_PLANE_EPS = 0.05             # Ignore blockers no more than this far above a PCB.
PCB_SURFACE_HEAL = 0.01          # Close hairline gaps in tessellated PCB surfaces.
OBJECT_OUTLINE_WIDTH = 1.05      # Medium stroke for each visible object boundary.
OBJECT_OUTLINE_TOLERANCE = 0.12  # Match HLR edges to tessellated object boundaries.
LINE_TOLERANCE = 0.5             # Fasteners this close across their axis share an alignment line.

def select(parts, groups):
    """Keep only parts whose assembly group is enabled by the layout."""
    return [part for part in parts if part.group in groups]


def exploded(parts, groups):
    return [
        (part, part.shape.translate(V(*groups[part.group])), groups[part.group])
        for part in select(parts, groups)
    ]


def whole_object_colors(parts, colors):
    """Keep whole-object colors only for groups that contain no PCB."""
    board_groups = {part.group for part in parts if part.kind == 'board'}
    return {
        group: color
        for group, color in colors.items()
        if group not in board_groups
    }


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


def safe_union(geometries):
    """Union projected geometry, repairing invalid inputs if GEOS rejects them."""
    geometries = [geometry for geometry in geometries if not geometry.is_empty]
    if not geometries:
        return Polygon()
    try:
        return unary_union(geometries)
    except GEOSException:
        repaired = [make_valid(geometry) for geometry in geometries]
        return unary_union(repaired, grid_size=1e-6)


def projected_silhouette(tris):
    """Return the 2-D projected union of a triangle mesh."""
    polys = []
    for a, b, c in tris:
        pa, pb, pc = (proj(q)[0] for q in (a, b, c))
        pg = Polygon([pa, pb, pc])
        if pg.area > 1e-6:
            polys.append(pg)
    return safe_union(polys)


def visible_object_outlines(edges, silhouettes, tolerance=OBJECT_OUTLINE_TOLERANCE):
    """Return visible HLR edge runs that bound an individual object.

    The edges have already been clipped by the hidden-line renderer, so this
    only classifies them. Internal edges remain in the thin-line layer while
    runs close to any part's projected exterior are overdrawn at the object
    outline weight.
    """
    exteriors = [
        polygon.exterior
        for silhouette in silhouettes
        for polygon in polygon_parts(silhouette)
    ]
    if not exteriors:
        return []
    outline_band = safe_union(exteriors).buffer(
        tolerance, cap_style='flat', join_style='mitre'
    )
    runs = []
    for edge in edges:
        run = []
        for start, end in zip(edge, edge[1:]):
            midpoint = Point(
                (start[0] + end[0]) / 2,
                (start[1] + end[1]) / 2,
            )
            if outline_band.covers(midpoint):
                if not run:
                    run.append(start)
                run.append(end)
            elif run:
                runs.append(run)
                run = []
        if run:
            runs.append(run)
    return runs


def clipped_silhouette(tris, axis, plane, eps=0.0):
    """Project only mesh geometry lying in front of an axis-aligned PCB plane."""
    limit = plane + eps
    polys = []
    for tri in tris:
        clipped = []
        for a, b in zip(tri, tri[1:] + tri[:1]):
            a_inside = a[axis] >= limit
            b_inside = b[axis] >= limit
            if a_inside:
                clipped.append(a)
            if a_inside != b_inside:
                t = (limit - a[axis]) / (b[axis] - a[axis])
                clipped.append(tuple(
                    a[index] + t * (b[index] - a[index])
                    for index in range(3)
                ))
        if len(clipped) < 3:
            continue
        polygon = Polygon([proj(point)[0] for point in clipped])
        if polygon.area > 1e-6:
            polys.append(polygon)
    return safe_union(polys)


def pcb_top_surface(shape):
    """Return all coplanar viewer-facing top faces of a thin PCB."""
    b = shape.BoundingBox()
    axis = int(np.argmin([b.xlen, b.ylen, b.zlen]))
    faces = []
    for face in shape.Faces():
        if face.geomType() != 'PLANE':
            continue
        normal = face.normalAt()
        if (normal.x, normal.y, normal.z)[axis] > 0.9:
            tris = tess(face, tol=0.04)
            if tris:
                coords = [point[axis] for tri in tris for point in tri]
                faces.append((face.Area(), sum(coords) / len(coords), tris))
    if not faces:
        return Polygon(), axis, 0.0
    _, plane, _ = max(faces, key=lambda candidate: candidate[0])
    top_tris = [
        tri
        for _, candidate_plane, tris in faces
        if abs(candidate_plane - plane) < 1e-4
        for tri in tris
    ]
    surface = projected_silhouette(top_tris)
    if not surface.is_empty:
        surface = surface.buffer(PCB_SURFACE_HEAL).buffer(-PCB_SURFACE_HEAL)
    return surface, axis, plane


def polygon_parts(geometry):
    """Return every Polygon contained in a projected geometry."""
    if geometry.geom_type == 'Polygon':
        return [geometry]
    if hasattr(geometry, 'geoms'):
        return [
            polygon
            for child in geometry.geoms
            for polygon in polygon_parts(child)
        ]
    return []


def visible_pcb_surface(surface, blockers):
    """Return the part of a PCB top surface not covered by foreground geometry."""
    blocked = safe_union(blockers)
    return surface if blocked.is_empty else surface.difference(blocked)


def pcb_fills(meshed_items):
    """Return each PCB group and its visible top surface."""
    fills = []
    blocker_cache = {}
    for part, shape, _, _ in meshed_items:
        if part.kind != 'board':
            continue
        surface, axis, plane = pcb_top_surface(shape)
        if surface.is_empty:
            continue
        blockers = []
        for other, other_shape, _, other_tris in meshed_items:
            if other is part:
                continue
            bounds = other_shape.BoundingBox()
            high = (bounds.xmax, bounds.ymax, bounds.zmax)[axis]
            if high > plane + PCB_PLANE_EPS:
                cache_key = (id(other), axis, round(plane, 6))
                blocker = blocker_cache.get(cache_key)
                if blocker is None:
                    blocker = clipped_silhouette(other_tris, axis, plane)
                    blocker_cache[cache_key] = blocker
                if blocker.intersects(surface):
                    blockers.append(blocker)
        visible = visible_pcb_surface(surface, blockers)
        if not visible.is_empty:
            fills.append((part.group, visible))
    return fills


def svg_polygon_path(geometry, transform):
    """Convert Polygon/MultiPolygon geometry to an even-odd SVG path."""
    polygons = list(geometry.geoms) if hasattr(geometry, 'geoms') else [geometry]
    commands = []
    for polygon in polygons:
        if not hasattr(polygon, 'exterior'):
            continue
        for ring in [polygon.exterior] + list(polygon.interiors):
            points = [transform(point) for point in ring.coords]
            if not points:
                continue
            commands.append(
                'M ' + ' L '.join(f'{x:.2f} {y:.2f}' for x, y in points) + ' Z'
            )
    return ' '.join(commands)


def png_data_uri(rgba):
    """Encode an HxWx4 uint8 array as a PNG data URI without extra dependencies."""
    height, width, channels = rgba.shape
    if channels != 4 or rgba.dtype != np.uint8:
        raise ValueError("PNG input must be an HxWx4 uint8 array")

    def chunk(kind, payload):
        checksum = zlib.crc32(kind + payload) & 0xFFFFFFFF
        return struct.pack(">I", len(payload)) + kind + payload + struct.pack(">I", checksum)

    scanlines = b"".join(
        b"\x00" + np.ascontiguousarray(row).tobytes()
        for row in rgba
    )
    png = (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(scanlines, level=9))
        + chunk(b"IEND", b"")
    )
    return "data:image/png;base64," + base64.b64encode(png).decode("ascii")


# ---------------------------------------------------------------- z-buffer for visibility and whole-object colors
class ZBuf:
    def __init__(self, tris, scale=4.0, owners=None):
        if owners is not None and len(owners) != len(tris):
            raise ValueError("Each triangle must have one owner")
        P = np.array(tris, float).reshape(-1, 3)
        xy = np.stack([P @ R, P @ U], 1); dz = P @ D
        self.s = scale
        self.x0, self.y0 = xy[:, 0].min() - 2, xy[:, 1].min() - 2
        W = int((xy[:, 0].max() - self.x0 + 2) * scale) + 1
        H = int((xy[:, 1].max() - self.y0 + 2) * scale) + 1
        self.buf = np.full((H, W), -1e9)
        self.owners = None if owners is None else np.zeros((H, W), dtype=np.uint16)
        T = xy.reshape(-1, 3, 2); Z = dz.reshape(-1, 3)
        for index, (t, z) in enumerate(zip(T, Z)):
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
            nearer = m & (zz > sub)
            sub[nearer] = zz[nearer]
            if self.owners is not None:
                owner_sub = self.owners[ya:yb, xa:xb]
                owner_sub[nearer] = owners[index]

    def visible(self, p3, eps=1.5):
        (x, y), z = proj(p3)
        ix = int((x - self.x0) * self.s); iy = int((y - self.y0) * self.s)
        if not (0 <= iy < self.buf.shape[0] and 0 <= ix < self.buf.shape[1]): return True
        return z >= self.buf[iy, ix] - eps

    def color_image(self, palette):
        """Return a bottom-to-top-corrected RGBA image for configured owners."""
        if self.owners is None:
            return None
        rgba = np.zeros((*self.owners.shape, 4), dtype=np.uint8)
        for owner, color in palette.items():
            mask = self.owners == owner
            rgb = tuple(int(color[index:index + 2], 16) for index in (1, 3, 5))
            rgba[mask, :3] = rgb
            rgba[mask, 3] = 255
        if not rgba[..., 3].any():
            return None
        return np.ascontiguousarray(np.flipud(rgba))


# ---------------------------------------------------------------- dashed alignment lines
def drive_axle_segments(items):
    """Connect each exploded servo spline, wheel and wheel screw on their X-axis."""
    by_name = {part.name: shape for part, shape, _ in items}
    segments = []
    for side in ('L', 'R'):
        names = (
            f'servo_FT90R_{side}',
            f'wheel_{side}',
            f'wheel_screw_{side}',
        )
        if not all(name in by_name for name in names):
            continue
        shapes = [by_name[name] for name in names]
        wheel_bounds = by_name[f'wheel_{side}'].BoundingBox()
        y = (wheel_bounds.ymin + wheel_bounds.ymax) / 2
        z = (wheel_bounds.zmin + wheel_bounds.zmax) / 2
        shapes.sort(key=lambda shape: (
            shape.BoundingBox().xmin + shape.BoundingBox().xmax
        ) / 2)
        for left, right in zip(shapes, shapes[1:]):
            left_bounds = left.BoundingBox()
            right_bounds = right.BoundingBox()
            if right_bounds.xmin - left_bounds.xmax > 3.0:
                segments.append((
                    np.array((left_bounds.xmax, y, z)),
                    np.array((right_bounds.xmin, y, z)),
                ))
    return segments


def alignment_stacks(items):
    """Return list of (p_start, p_end) 3-D dashed segments in exploded space."""
    segs = []
    fast = [
        (p, sh, d)
        for p, sh, d in items
        if p.kind in ('screw', 'standoff', 'nut')
        and not p.name.startswith('wheel_screw_')
    ]
    # axis of each fastener from its bounding box (longest dimension)
    lines = []      # (axis, transverse position, members)
    for p, sh, d in fast:
        b = sh.BoundingBox()
        ext = np.array([b.xlen, b.ylen, b.zlen])
        ax = int(np.argmax(ext))
        c = np.array([(b.xmin + b.xmax) / 2, (b.ymin + b.ymax) / 2, (b.zmin + b.zmax) / 2])
        # original (unexploded) coordinates of the line: subtract explode offset on the transverse axes
        across = np.delete(c - np.array(d), ax)
        # Same line if within LINE_TOLERANCE across it. Rounding instead would split
        # fasteners at exact .5 mm positions on floating-point noise.
        line = next((l for l in lines if l[0] == ax and np.abs(l[1] - across).max() <= LINE_TOLERANCE), None)
        if line is None:
            line = (ax, across, [])
            lines.append(line)
        line[2].append((p, sh, d, ax))
    for ax, _, members in lines:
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
    return segs + drive_axle_segments(items)


def dash(p0, p1, on=2.4, off=1.6):
    p0 = np.array(p0); p1 = np.array(p1)
    L = np.linalg.norm(p1 - p0)
    t = 0; out = []
    while t < L:
        a = p0 + (p1 - p0) * (t / L); b = p0 + (p1 - p0) * (min(t + on, L) / L)
        out.append((a, b)); t += on + off
    return out


def output_stem(layout_name):
    """Return the common output stem for a named layout."""
    return f'NB3_{layout_name}'


def png_filename(layout_name, resolution):
    """Return the generated PNG name for a layout and pixel width."""
    return f'{output_stem(layout_name)}_{resolution}.png'


# ---------------------------------------------------------------- main
def main(png_px, layout_name):
    config = load_assembly_config()
    parts = A.build_all(config)
    try:
        selected_layout = load_named_layout(
            layout_name, (part.group for part in parts), config.colors
        )
    except LayoutError as exc:
        raise SystemExit(f'Layout error: {exc}') from exc
    report_layout(selected_layout)
    items = exploded(parts, selected_layout.groups)
    stem = output_stem(selected_layout.name)
    # STEP for the selected layout (named and editable)
    asm = cq.Assembly(name=stem)
    for p, sh, d in items:
        asm.add(sh, name=p.name)
    asm.save(os.path.join(OUT, f'{stem}.step'))
    print('STEP written')

    comp = cq.Compound.makeCompound([sh for _, sh, _ in items])
    print('HLR...', flush=True)
    edges = hlr_edges(comp)
    print('edges', len(edges), flush=True)

    # Per-object silhouettes classify visible bounding edges; meshes also feed
    # the PCB fill occlusion and dashed-line z-buffer.
    tris_all = []
    triangle_owners = []
    object_silhouettes = []
    meshed_items = []
    solid_colors = whole_object_colors(
        (part for part, _, _ in items), selected_layout.colors
    )
    group_owner = {
        group: index
        for index, group in enumerate(solid_colors, start=1)
    }
    color_palette = {
        group_owner[group]: color
        for group, color in solid_colors.items()
    }
    for p, sh, d in items:
        t = tess(sh)
        meshed_items.append((p, sh, d, t))
        tris_all += t
        owner = group_owner.get(p.group, 0)
        triangle_owners.extend([owner] * len(t))
        object_silhouettes.append(projected_silhouette(t))
    print('tris', len(tris_all), flush=True)
    object_outlines = visible_object_outlines(edges, object_silhouettes)
    print('object outline runs', len(object_outlines), flush=True)
    board_fills = pcb_fills(meshed_items)
    zb = ZBuf(
        tris_all,
        owners=triangle_owners if color_palette else None,
    )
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
    thin = 0.45
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{Wd*S:.0f}" height="{Ht*S:.0f}" viewBox="0 0 {Wd*S:.0f} {Ht*S:.0f}">',
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<g stroke="none" fill-rule="evenodd">']
    for group, geometry in board_fills:
        path = svg_polygon_path(geometry, tx)
        if path:
            color = selected_layout.colors.get(group, PCB_TOP_FILL)
            svg.append(f'<path fill="{color}" d="{path}"/>')
    svg.append('</g>')
    color_image = zb.color_image(color_palette)
    if color_image is not None:
        image_x = (zb.x0 - x0) * S
        image_y = (y1 - (zb.y0 + zb.buf.shape[0] / zb.s)) * S
        image_width = zb.buf.shape[1] / zb.s * S
        image_height = zb.buf.shape[0] / zb.s * S
        svg.append(
            f'<image x="{image_x:.2f}" y="{image_y:.2f}" '
            f'width="{image_width:.2f}" height="{image_height:.2f}" '
            f'preserveAspectRatio="none" href="{png_data_uri(color_image)}"/>'
        )
    svg.append(f'<g fill="none" stroke="#000" stroke-linecap="round" stroke-linejoin="round" stroke-width="{thin}">')
    for e in edges:
        pts = [tx(q) for q in e]
        svg.append('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts) + '"/>')
    svg.append('</g>')
    svg.append(f'<g fill="none" stroke="#000" stroke-linecap="round" stroke-linejoin="round" stroke-width="{OBJECT_OUTLINE_WIDTH}">')
    for edge in object_outlines:
        pts = [tx(q) for q in edge]
        svg.append('<polyline points="' + ' '.join(f'{x:.2f},{y:.2f}' for x, y in pts) + '"/>')
    svg.append('</g>')
    svg.append(f'<g fill="none" stroke="#000" stroke-width="{thin}" stroke-linecap="butt">')
    for a, b in dashes:
        pa, pb = tx(a), tx(b)
        svg.append(f'<line x1="{pa[0]:.2f}" y1="{pa[1]:.2f}" x2="{pb[0]:.2f}" y2="{pb[1]:.2f}"/>')
    svg.append('</g></svg>')
    svg_path = os.path.join(OUT, f'{stem}.svg')
    open(svg_path, 'w').write('\n'.join(svg))
    import cairosvg
    png_path = os.path.join(
        OUT, png_filename(selected_layout.name, png_px)
    )
    cairosvg.svg2png(url=svg_path, write_to=png_path, output_width=png_px, background_color='white')
    print('done', Wd, Ht)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('resolution', nargs='?', type=int, default=7000)
    parser.add_argument('--layout', choices=LAYOUT_NAMES, default='exploded')
    args = parser.parse_args()
    main(args.resolution, args.layout)
