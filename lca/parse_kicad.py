"""Parse KiCad .kicad_pcb files: board outline area, copper layers, footprints.

Usage: python parse_kicad.py board.kicad_pcb [...]  -> writes data/<name>.json
"""
import json, math, re, sys, os
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import polygonize, unary_union

TOK = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')


def sexp(text):
    stack, cur = [], []
    for m in TOK.finditer(text):
        t = m.group(0)
        if t == '(':
            stack.append(cur); cur = []
        elif t == ')':
            done = cur; cur = stack.pop(); cur.append(done)
        else:
            cur.append(t[1:-1] if t.startswith('"') else t)
    return cur[0]


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def first(node, key):
    r = find(node, key)
    return r[0] if r else None


def xy(node):
    return float(node[1]), float(node[2])


def arc_pts(s, m, e, n=24):
    (x1, y1), (x2, y2), (x3, y3) = s, m, e
    d = 2 * (x1 * (y2 - y3) + x2 * (y3 - y1) + x3 * (y1 - y2))
    if abs(d) < 1e-12:
        return [s, e]
    ux = ((x1**2 + y1**2) * (y2 - y3) + (x2**2 + y2**2) * (y3 - y1) + (x3**2 + y3**2) * (y1 - y2)) / d
    uy = ((x1**2 + y1**2) * (x3 - x2) + (x2**2 + y2**2) * (x1 - x3) + (x3**2 + y3**2) * (x2 - x1)) / d
    r = math.hypot(x1 - ux, y1 - uy)
    a1, a2, a3 = (math.atan2(p[1] - uy, p[0] - ux) for p in (s, m, e))
    # choose direction passing through mid
    def norm(a):
        return a % (2 * math.pi)
    ccw_total = norm(a3 - a1); ccw_mid = norm(a2 - a1)
    sweep = ccw_total if ccw_mid <= ccw_total else -(2 * math.pi - ccw_total)
    return [(ux + r * math.cos(a1 + sweep * i / n), uy + r * math.sin(a1 + sweep * i / n)) for i in range(n + 1)]


def shape_geoms(items, layer, tf=None):
    """Return list of LineStrings (open) and Polygons (closed shapes) on a layer."""
    lines, polys = [], []
    T = tf or (lambda p: p)
    for it in items:
        if not isinstance(it, list) or not it:
            continue
        k = it[0]
        if k not in ('gr_line', 'gr_arc', 'gr_circle', 'gr_rect', 'gr_poly',
                     'fp_line', 'fp_arc', 'fp_circle', 'fp_rect', 'fp_poly', 'gr_curve', 'fp_curve'):
            continue
        ly = first(it, 'layer')
        if not ly or ly[1] != layer:
            continue
        kind = k[3:]
        if kind == 'line':
            lines.append(LineString([T(xy(first(it, 'start'))), T(xy(first(it, 'end')))]))
        elif kind == 'arc':
            pts = arc_pts(xy(first(it, 'start')), xy(first(it, 'mid')), xy(first(it, 'end')))
            lines.append(LineString([T(p) for p in pts]))
        elif kind == 'curve':
            P = [xy(q) for q in find(first(it, 'pts'), 'xy')]
            pts = [tuple(sum(w * P[j][d] for j, w in enumerate(((1-t)**3, 3*(1-t)**2*t, 3*(1-t)*t**2, t**3))) for d in (0, 1))
                   for t in [i / 24 for i in range(25)]]
            lines.append(LineString([T(p) for p in pts]))
        elif kind == 'circle':
            c = xy(first(it, 'center')); e = xy(first(it, 'end'))
            r = math.hypot(e[0] - c[0], e[1] - c[1])
            polys.append(Polygon([T((c[0] + r * math.cos(2 * math.pi * i / 64), c[1] + r * math.sin(2 * math.pi * i / 64))) for i in range(64)]))
        elif kind == 'rect':
            (x1, y1), (x2, y2) = xy(first(it, 'start')), xy(first(it, 'end'))
            polys.append(Polygon([T(p) for p in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]]))
        elif kind == 'poly':
            pts = [T(xy(p)) for p in find(first(it, 'pts'), 'xy')]
            if len(pts) >= 3:
                polys.append(Polygon(pts))
    return lines, polys


def even_odd_area(lines, polys):
    rings = list(polys)
    if lines:
        # snap endpoints closer than 0.05 mm together
        ends = []
        for l in lines:
            cs = list(l.coords); ends += [cs[0], cs[-1]]
        reps = []
        def snap(p):
            for r in reps:
                if math.hypot(p[0]-r[0], p[1]-r[1]) < 0.05:
                    return r
            reps.append(p); return p
        for e in ends: snap(e)
        fixed = []
        for l in lines:
            cs = list(l.coords); cs[0] = snap(cs[0]); cs[-1] = snap(cs[-1]); fixed.append(LineString(cs))
        merged = unary_union(fixed)
        rings += [p for p in polygonize(merged)]
    # keep only exterior shells, dedupe
    shells = [Polygon(r.exterior) for r in rings if r.area > 0.01]
    shells.sort(key=lambda p: -p.area)
    uniq = []
    for s in shells:
        if not any(abs(s.area - u.area) < 1e-3 and s.representative_point().within(u) for u in uniq):
            uniq.append(s)
    area = 0.0; outer = []
    for s in uniq:
        rp = s.representative_point()
        depth = sum(1 for u in uniq if u is not s and u.area > s.area and u.contains(rp))
        area += s.area if depth % 2 == 0 else -s.area
        if depth == 0:
            outer.append(s)
    return area, outer


def parse(path):
    root = sexp(open(path, encoding='utf-8').read())
    layers = first(root, 'layers')
    cu = [l[1] for l in layers[1:] if isinstance(l, list) and l[1].endswith('.Cu')]
    setup = first(root, 'setup')
    thickness = None
    gen = first(root, 'general')
    if gen and first(gen, 'thickness'):
        thickness = float(first(gen, 'thickness')[1])

    lines, polys = shape_geoms(root, 'Edge.Cuts')
    fps = []
    for fp in find(root, 'footprint'):
        at = first(fp, 'at'); ox, oy = float(at[1]), float(at[2]); rot = float(at[3]) if len(at) > 3 else 0.0
        c, s = math.cos(math.radians(-rot)), math.sin(math.radians(-rot))
        tf = lambda p, ox=ox, oy=oy, c=c, s=s: (ox + p[0] * c - p[1] * s, oy + p[0] * s + p[1] * c)
        fl, fpoly = shape_geoms(fp, 'Edge.Cuts', tf)
        lines += fl; polys += fpoly
        props = {p[1]: p[2] for p in find(fp, 'property')}
        attr = first(fp, 'attr') or []
        side = first(fp, 'layer')[1]
        # courtyard area (local coords)
        cl, cp = shape_geoms(fp, side[0] + '.CrtYd')
        cy_area, _ = even_odd_area(cl, cp)
        pads = find(fp, 'pad')
        npads = len(pads); nth = sum(1 for p in pads if p[2] == 'thru_hole')
        if cy_area <= 0 and pads:  # fallback: pad bbox
            xs, ys = [], []
            for p in pads:
                pa = first(p, 'at'); sz = first(p, 'size')
                if pa and sz:
                    xs += [float(pa[1]) - float(sz[1]) / 2, float(pa[1]) + float(sz[1]) / 2]
                    ys += [float(pa[2]) - float(sz[2]) / 2, float(pa[2]) + float(sz[2]) / 2]
            cy_area = (max(xs) - min(xs)) * (max(ys) - min(ys)) if xs else 0
        fps.append(dict(ref=props.get('Reference', '?'), value=props.get('Value', ''), lib=fp[1],
                        mpn=props.get('MPN', props.get('Manufacturer Part Number', props.get('LCSC', ''))),
                        side=side, attrs=[a for a in attr[1:]], dnp=('dnp' in attr) or ('dnp' in [first(fp, 'dnp') and 'dnp']),
                        excl_bom=('exclude_from_bom' in attr), board_only=('board_only' in attr),
                        courtyard_mm2=round(cy_area, 3), pads=npads, th_pads=nth))
    area, outer = even_odd_area(lines, polys)
    bbox = unary_union(outer).bounds if outer else None
    return dict(file=os.path.basename(path), copper_layers=len(cu), thickness_mm=thickness,
                board_area_mm2=round(area, 1), outlines=len(outer),
                outline_areas=[round(o.area, 1) for o in outer], bbox=bbox, footprints=fps)


if __name__ == '__main__':
    out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
    os.makedirs(out_dir, exist_ok=True)
    for p in sys.argv[1:]:
        d = parse(p)
        name = os.path.splitext(os.path.basename(p))[0]
        json.dump(d, open(os.path.join(out_dir, name + '.json'), 'w'), indent=1)
        n = len(d['footprints'])
        print(f"{name}: {d['copper_layers']} Cu, thick {d['thickness_mm']}, area {d['board_area_mm2']} mm2, "
              f"outlines {d['outline_areas']}, bbox {d['bbox']}, footprints {n}")
