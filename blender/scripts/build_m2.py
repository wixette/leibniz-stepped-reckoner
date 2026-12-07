"""M2: the full Leibniz stepped reckoner (16-digit register, 8-digit carriage).

Run headless:
  Blender --background --factory-startup --python build_m2.py -- [--out PATH] [--blend PATH]

Register (fixed), digit k at x = -36.5 k:
  pi.sum_wheel.k     result shaft, receiving gear, digit disc, Einzahn, small ten-wheel (k >= 1)
  pi.carry_store.k   intermediate shaft half-way to the next result shaft: five-horn p (pushed by
                     the Einzahn, turning the next ten-wheel), detent wheel, five-horn s (struck by
                     the Zweihorn), pentagon. The carry parts are the original's (BADUR2026, lib/carry.py)
  pi.window          16 reading windows (static)
  frame.static       frame: brass side walls 610 apart; steel beams a, b, c below, register front bar and rear beam above (static)
  frame.lead_screw   36.5 mm lead screw + end crank outside the case (rotate about +X)
Carriage pm.carriage (translate along +X), carriage digit j at x = -36.5 j (offset 0):
  pm.carriage_panel  front panel (static; hideable for a cut-away view)
  pm.drum_shaft.j / pm.drum.j / pm.setting_rack.j / pm.setting_dial.j / pm.setting_plate.j / pm.setting_stop.j
  pm.setting_disc.j  the digit disc under the plate, a static child of pm.setting_dial.j (turns with it)
  pm.lever.j / pm.zweihorn.j (the original's Zweihorn, one part, two horns) / pm.zweihorn_r.j (the ripple set's)
  Front to back (Abb. II 9): large gears, the bearing bar, the drum axes' heads (pm.setting_rack.j:
  a sleeve with the rack teeth on an upright wall, meshing the knob's pinion), the drive row
  (17 gears: each drum's gear slides with the drum along the long gear on the lever shaft to
  its left), the drums; pm.counter_shaft, the 17th, half a place right of the units drum, will
  drive the revolution counter (its train is not modelled yet).
  pm.large_gear_a / _b / _c: B on drum 4's shaft (the crank's axis), A and C on levers 6 and 1
  pm.magna_rota (rotate about +Y, with the crank), pm.counter_plate (static), pm.counter_ring and
  pm.counter_pin (rotate about +Z), pm.counter_pin_park (static),
  pm.main_crank (rotate about +Y, 360 deg per turn; sits in the middle of the Magna Rota)
Casing (all static; the page hides them together to show the mechanism):
  frame.base             four turned brass feet under the side walls, on wooden blocks on a board (hidden with the case)
  pm.carriage_cover      brass top plates and end walls of the carriage, counter dial plate (moves with it)
"""

import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy  # noqa: E402
from lib import bl, carry, counter_train, geom, kinematics, params  # noqa: E402
from lib.bl import MeshBuilder  # noqa: E402

DEFAULT_OUT = os.path.join(params.MACHINE_DIR, "assets", "m2-full-machine.glb")



def lead_screw_with_groove(mb, length, r, w, d, lead, mat, per_turn=13, x0=0.0):
    """A screw along x from 0 to length, radius r, with one helical groove w wide (along x) and
    d deep, lead per turn: four helical surfaces (the land, the groove's bottom and its two
    walls) and the two end faces. The groove's middle passes x = x0 at angle 0 (angles from +y
    toward +z), and x0 + lead / 4 at the top."""
    mi = mb._mat(mat)
    t0, t1 = -1.0 - x0 / lead, (length - x0) / lead
    n = int(math.ceil((t1 - t0) * per_turn))
    rb = r - d

    def pt(x, th, rr):
        return (min(max(x, 0.0), length), rr * math.cos(th), rr * math.sin(th))

    def quad(q, out):
        a_, b_, c_ = q[0], q[1], q[2]
        ab = [b_[k] - a_[k] for k in range(3)]
        ac = [c_[k] - a_[k] for k in range(3)]
        nrm = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
        if nrm[0] * out[0] + nrm[1] * out[1] + nrm[2] * out[2] < 0:
            q = q[::-1]
        base = len(mb.verts)
        mb.verts.extend(q)
        mb._add([base, base + 1, base + 2, base + 3], mi, True)

    for i in range(n):
        ta, tb = t0 + i / per_turn, t0 + (i + 1) / per_turn
        tha, thb = 2 * math.pi * ta, 2 * math.pi * tb
        ca, cb = x0 + lead * ta, x0 + lead * tb           # the groove's middle at each angle
        thm = (tha + thb) / 2.0
        radial = (0.0, math.cos(thm), math.sin(thm))
        quad([pt(ca + w / 2, tha, r), pt(ca + lead - w / 2, tha, r), pt(cb + lead - w / 2, thb, r), pt(cb + w / 2, thb, r)], radial)
        quad([pt(ca - w / 2, tha, rb), pt(ca + w / 2, tha, rb), pt(cb + w / 2, thb, rb), pt(cb - w / 2, thb, rb)], radial)
        quad([pt(ca - w / 2, tha, rb), pt(ca - w / 2, tha, r), pt(cb - w / 2, thb, r), pt(cb - w / 2, thb, rb)], (1.0, 0.0, 0.0))
        quad([pt(ca + w / 2, tha, rb), pt(ca + w / 2, tha, r), pt(cb + w / 2, thb, r), pt(cb + w / 2, thb, rb)], (-1.0, 0.0, 0.0))
    ring = [(r * math.cos(2 * math.pi * k / 24), r * math.sin(2 * math.pi * k / 24)) for k in range(24)]
    mb.polygon([(0.0, y, z) for y, z in ring], (-1, 0, 0), mat)
    mb.polygon([(length, y, z) for y, z in ring], (1, 0, 0), mat)


def _quad_out(mb, q, out, mi, smooth=False):
    """Add a quad facing `out` (its winding set from it)."""
    ab = [q[1][k] - q[0][k] for k in range(3)]
    ac = [q[2][k] - q[0][k] for k in range(3)]
    nrm = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
    if nrm[0] * out[0] + nrm[1] * out[1] + nrm[2] * out[2] < 0:
        q = q[::-1]
    base = len(mb.verts)
    mb.verts.extend(q)
    mb._add([base, base + 1, base + 2, base + 3], mi, smooth)


def tube(mb, pts, r, mat, n=10):
    """A round rod of radius r along the polyline pts (3D), closed at both ends."""
    mi = mb._mat(mat)

    def norm(v):
        L = math.sqrt(sum(c * c for c in v))
        return [c / L for c in v]

    def cross(a, b):
        return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]

    rings = []
    for i, p0 in enumerate(pts):
        t = norm([pts[min(i + 1, len(pts) - 1)][k] - pts[max(i - 1, 0)][k] for k in range(3)])
        ref = [0.0, 0.0, 1.0] if abs(t[2]) < 0.9 else [1.0, 0.0, 0.0]
        u = norm(cross(t, ref))
        w = cross(t, u)
        rings.append([[p0[k] + r * (math.cos(2 * math.pi * j / n) * u[k] + math.sin(2 * math.pi * j / n) * w[k]) for k in range(3)] for j in range(n)])
    for i in range(len(pts) - 1):
        for j in range(n):
            a, b = rings[i][j], rings[i][(j + 1) % n]
            c, d = rings[i + 1][(j + 1) % n], rings[i + 1][j]
            mid = [(pts[i][k] + pts[i + 1][k]) / 2.0 for k in range(3)]
            fc = [(a[k] + b[k] + c[k] + d[k]) / 4.0 for k in range(3)]
            _quad_out(mb, [tuple(a), tuple(b), tuple(c), tuple(d)], [fc[k] - mid[k] for k in range(3)], mi, True)
    for i, sgn in ((0, -1), (len(pts) - 1, 1)):
        t = norm([pts[min(i + 1, len(pts) - 1)][k] - pts[max(i - 1, 0)][k] for k in range(3)])
        mb.polygon([tuple(v) for v in rings[i]], tuple(c * sgn for c in t), mat)


def upright_strip(mb, path, z_top, heights, t, mat):
    """A thin upright strip: its front face along path [(x, y), ...] (in plan), thickness t behind
    it (toward +y, square to the path), from z_top down by heights[i] at each point."""
    mi = mb._mat(mat)
    n = len(path)
    back = []
    for i, (x, y) in enumerate(path):
        x0, y0 = path[max(i - 1, 0)]
        x1, y1 = path[min(i + 1, n - 1)]
        dx, dy = x1 - x0, y1 - y0
        L = math.hypot(dx, dy)
        nx, ny = -dy / L, dx / L                    # left of the path's direction
        if ny < 0:
            nx, ny = -nx, -ny                       # toward +y (the back)
        back.append((x + nx * t, y + ny * t))
    F = lambda i, z: (path[i][0], path[i][1], z)
    B = lambda i, z: (back[i][0], back[i][1], z)
    for i in range(n - 1):
        zb0, zb1 = z_top - heights[i], z_top - heights[i + 1]
        cy = (path[i][1] + back[i][1]) / 2.0
        _quad_out(mb, [F(i, zb0), F(i + 1, zb1), F(i + 1, z_top), F(i, z_top)], (path[i][0] - back[i][0], path[i][1] - back[i][1], 0.0), mi)
        _quad_out(mb, [B(i, zb0), B(i + 1, zb1), B(i + 1, z_top), B(i, z_top)], (back[i][0] - path[i][0], back[i][1] - path[i][1], 0.0), mi)
        _quad_out(mb, [F(i, z_top), F(i + 1, z_top), B(i + 1, z_top), B(i, z_top)], (0.0, 0.0, 1.0), mi)
        _quad_out(mb, [F(i, zb0), F(i + 1, zb1), B(i + 1, zb1), B(i, zb0)], (0.0, 0.0, -1.0), mi)
    for i, sgn in ((0, -1), (n - 1, 1)):
        zb = z_top - heights[i]
        j = 1 if i == 0 else n - 2
        out = (path[i][0] - path[j][0], path[i][1] - path[j][1], 0.0)
        _quad_out(mb, [F(i, zb), F(i, z_top), B(i, z_top), B(i, zb)], out, mi)


def loop_span(loop, x):
    """The lowest and highest y where the vertical line at x crosses the closed loop (or None)."""
    ys = []
    n = len(loop)
    for i in range(n):
        (x0, y0), (x1, y1) = loop[i], loop[(i + 1) % n]
        if (x0 - x) * (x1 - x) <= 0 and x0 != x1:
            ys.append(y0 + (y1 - y0) * (x - x0) / (x1 - x0))
    return (min(ys), max(ys)) if ys else None


def bent_band(mb, front, tops, bots, t, mat):
    """An upright band, its front face along `front` [(x, y), ...] in plan, thickness t behind it
    (toward +y, square to the path), from bots[i] up to tops[i] at each point."""
    mi = mb._mat(mat)
    n = len(front)
    back = []
    for i, (x, y) in enumerate(front):
        x0, y0 = front[max(i - 1, 0)]
        x1, y1 = front[min(i + 1, n - 1)]
        L = math.hypot(x1 - x0, y1 - y0)
        nx, ny = -(y1 - y0) / L, (x1 - x0) / L
        if ny < 0:
            nx, ny = -nx, -ny
        back.append((x + nx * t, y + ny * t))
    F = lambda i, z: (front[i][0], front[i][1], z)
    B = lambda i, z: (back[i][0], back[i][1], z)
    for i in range(n - 1):
        out = (front[i][0] - back[i][0], front[i][1] - back[i][1], 0.0)
        _quad_out(mb, [F(i, bots[i]), F(i + 1, bots[i + 1]), F(i + 1, tops[i + 1]), F(i, tops[i])], out, mi)
        _quad_out(mb, [B(i, bots[i]), B(i + 1, bots[i + 1]), B(i + 1, tops[i + 1]), B(i, tops[i])], (-out[0], -out[1], 0.0), mi)
        _quad_out(mb, [F(i, tops[i]), F(i + 1, tops[i + 1]), B(i + 1, tops[i + 1]), B(i, tops[i])], (0.0, 0.0, 1.0), mi)
        _quad_out(mb, [F(i, bots[i]), F(i + 1, bots[i + 1]), B(i + 1, bots[i + 1]), B(i, bots[i])], (0.0, 0.0, -1.0), mi)
    for i, j in ((0, 1), (n - 1, n - 2)):
        _quad_out(mb, [F(i, bots[i]), F(i, tops[i]), B(i, tops[i]), B(i, bots[i])], (front[i][0] - front[j][0], front[i][1] - front[j][1], 0.0), mi)


GLYPH_TOL = 0.06   # how closely the digits' outlines follow the font's curves (mm)


def glyph_into(mb, text, size, font, matrix, mat, depth=0.0):
    """A digit from the font's simplified outlines: a flat face (depth 0) or a solid depth thick,
    centred and facing +Z in its own frame, placed by matrix (bl.frame_matrix)."""
    t = MeshBuilder()
    loops = bl.glyph_loops(text, size, font, GLYPH_TOL)
    outs = [lp for lp, c in loops if not c]
    ins = [lp for lp, c in loops if c]
    if depth <= 0.0:
        t.flat_fill(outs, ins, 0.0, mat)
    else:
        inside = lambda pt, lp: sum(1 for i in range(len(lp)) if (lp[i][1] > pt[1]) != (lp[i - 1][1] > pt[1]) and pt[0] < lp[i][0] + (lp[i - 1][0] - lp[i][0]) * (pt[1] - lp[i][1]) / (lp[i - 1][1] - lp[i][1])) % 2 == 1
        for o in outs:
            t.prism_holes(o, [h for h in ins if inside(h[0], o)], "XY", -depth / 2.0, depth / 2.0, mat)
    mb.add_mesh_data(t.verts, t.faces, matrix, mat)


def engraved_plate(mb, rim, holes, z0, z1, mat, glyphs, depth, font, smooth_rim=False):
    """A flat plate (XY, z0 to z1) with digits engraved in its top: its top layer, depth deep, has
    the glyphs' outlines cut out (their counters left standing), and each glyph's floor is filled
    with wax (the period's way of making engraved figures read). glyphs: [(text, size, (cx, cy),
    (ux, uy), wax material)], u the text's x axis in the plane."""
    g_holes, g_isl = [], []
    for text, size, (cx, cy), (ux, uy), wax in glyphs:
        to_w = lambda x, y: (cx + x * ux - y * uy, cy + x * uy + y * ux)
        outs, ins = [], []
        for lp, counter in bl.glyph_loops(text, size, font, GLYPH_TOL):
            (ins if counter else outs).append([to_w(x, y) for x, y in lp])
        g_holes += outs
        g_isl += ins
        mb.flat_fill(outs, ins, z1 - depth + 0.02, wax)   # the wax at the engraving's floor
    mb.prism_holes(rim, holes, "XY", z0, z1 - depth, mat)
    mb.prism_holes(rim, holes + g_holes, "XY", z1 - depth - 0.01, z1, mat, islands=g_isl)


def scalloped(r, ct):
    """The counter's dial plate's outline, radius r with ct['scallops'] small scallops (Badur's
    photo of the original), as [(x, y)] about its centre."""
    n, d = ct["scallops"], ct["scallop_depth"]
    m = n * 8
    return [((r - d + d * abs(math.cos(math.pi * n * i / m))) * math.cos(2 * math.pi * i / m),
             (r - d + d * abs(math.cos(math.pi * n * i / m))) * math.sin(2 * math.pi * i / m)) for i in range(m)]


def pit_half_width(s_, r, e):
    """The detent pit's half width at depth s_ behind the rail's face (mm): a half circle r
    centred on the face, its edges rounded into the face by e."""
    xf = math.sqrt((r + e) ** 2 - e * e)
    s1 = e * r / (r + e)
    if s_ < s1:
        return xf - math.sqrt(max(0.0, e * e - (e - s_) ** 2))
    return math.sqrt(max(0.0, r * r - s_ * s_))


def insert_with_pit(mb, g, f, t, zt, d, w, tn, r, e, pz, mat, n_arc=5, n_fillet=1, m_back=3):
    """A detent insert in the front rail's top-front edge (x along the rail, its middle at g; the
    rail's front face at y = f, its back at f + t; top at zt, d deep; w half wide at the top,
    widening by tn per mm downward: a dovetail), with its pit (the owner, after the photos): from
    above a half circle r centred on the face, its edges rounded into the face by e; a ball's
    shape, so round-bottomed from the front and its back-bottom corner rounded from the side;
    pz down from the top at its middle; all inside the insert. One mesh, faces outward."""
    zb, zc = zt - d, zt - pz + r
    wb = w + d * tn
    s1 = e * r / (r + e)

    def u_curve(rr):  # the pit's section across the rail at one depth: down, round, up
        return [(-rr, zt)] + [(rr * math.cos(math.pi + math.pi * k / n_arc), zc + rr * math.sin(math.pi + math.pi * k / n_arc)) for k in range(n_arc + 1)] + [(rr, zt)]

    depths = [s1 * k / n_fillet for k in range(n_fillet + 1)]
    a1 = math.asin(s1 / r)
    depths += [r * math.sin(a1 + (math.pi / 2 - a1) * k / m_back) for k in range(1, m_back + 1)]
    stations = [(f + s_, pit_half_width(s_, r, e)) for s_ in depths]
    yc = f
    secs = [[(g + x, y, z) for x, z in u_curve(rr)] for y, rr in stations]
    mi = mb._mat(mat)
    for sa, sb in zip(secs, secs[1:]):
        for j in range(len(sa) - 1):
            quad = [sa[j], sa[j + 1], sb[j + 1], sb[j]]
            # facing into the pit: toward its core (the ball's path, on the face line)
            cx = sum(q[0] for q in quad) / 4.0
            cy = sum(q[1] for q in quad) / 4.0
            cz = sum(q[2] for q in quad) / 4.0
            core = (g, yc, max(cz, zc))
            a_, b_, c_ = quad[0], quad[1], quad[2]
            ab = (b_[0] - a_[0], b_[1] - a_[1], b_[2] - a_[2])
            ac = (c_[0] - a_[0], c_[1] - a_[1], c_[2] - a_[2])
            nrm = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
            if abs(nrm[0]) + abs(nrm[1]) + abs(nrm[2]) < 1e-12:
                a_, b_, c_ = quad[0], quad[2], quad[3]
                ab = (b_[0] - a_[0], b_[1] - a_[1], b_[2] - a_[2])
                ac = (c_[0] - a_[0], c_[1] - a_[1], c_[2] - a_[2])
                nrm = (ab[1] * ac[2] - ab[2] * ac[1], ab[2] * ac[0] - ab[0] * ac[2], ab[0] * ac[1] - ab[1] * ac[0])
            into = (core[0] - cx, core[1] - cy, core[2] - cz)
            if nrm[0] * into[0] + nrm[1] * into[1] + nrm[2] * into[2] < 0:
                quad = quad[::-1]
            base = len(mb.verts)
            mb.verts.extend(quad)
            mb._add([base, base + 1, base + 2, base + 3], mi, False)
    # the front face with the pit's mouth, open at the top
    front = [(g - wb, f, zb), (g + wb, f, zb), (g + w, f, zt)] + secs[0][::-1] + [(g - w, f, zt)]
    mb.polygon(front, (0, -1, 0), mat)
    # the top with the pit's opening: a capsule open to the front
    left = [(p[0][0], p[0][1], zt) for p in secs]
    right = [(p[-1][0], p[-1][1], zt) for p in secs]
    top = [(g - w, f, zt)] + left + right[::-1][1:] + [(g + w, f, zt), (g + w, f + t, zt), (g - w, f + t, zt)]
    mb.polygon(top, (0, 0, 1), mat)
    mb.polygon([(g - wb, f + t, zb), (g - w, f + t, zt), (g + w, f + t, zt), (g + wb, f + t, zb)], (0, 1, 0), mat)
    mb.polygon([(g - wb, f, zb), (g - wb, f + t, zb), (g + wb, f + t, zb), (g + wb, f, zb)], (0, 0, -1), mat)
    mb.polygon([(g - wb, f, zb), (g - w, f, zt), (g - w, f + t, zt), (g - wb, f + t, zb)], (-1, 0, tn), mat)
    mb.polygon([(g + wb, f, zb), (g + wb, f + t, zb), (g + w, f + t, zt), (g + w, f, zt)], (1, 0, tn), mat)

def ang(dx, dz):
    return math.degrees(math.atan2(dz, dx))


def mesh_phase(teeth1_first, z1, c1, c2, z2):
    p1, p2 = 360.0 / z1, 360.0 / z2
    b12 = ang(c2[0] - c1[0], c2[1] - c1[1])
    b21 = ang(c1[0] - c2[0], c1[1] - c2[1])
    delta = ((teeth1_first - b12 + p1 / 2) % p1) - p1 / 2
    return b21 - delta * (z1 / z2) + p2 / 2


def annulus_half(r_out, r_in, start_deg, n=48):
    """Half an annulus as one simple polygon (two halves make a ring with a hole)."""
    a = [math.radians(start_deg + 180.0 * i / n) for i in range(n + 1)]
    return [(r_out * math.cos(t), r_out * math.sin(t)) for t in a] + [(r_in * math.cos(t), r_in * math.sin(t)) for t in reversed(a)]


def plate_with_hole_row(mb, x0, y0, x1, y1, hy0, hy1, holes, z0, z1, mat):
    """Flat plate (XY, z0..z1) with a row of rectangular holes (x ranges) in the band hy0..hy1."""
    mb.prism(geom.rect(x0, y0, x1, hy0), "XY", z0, z1, mat)
    mb.prism(geom.rect(x0, hy1, x1, y1), "XY", z0, z1, mat)
    edges = [x0] + [v for a, b in sorted(holes) for v in (a, b)] + [x1]
    for a, b in zip(edges[0::2], edges[1::2]):
        if b > a:
            mb.prism(geom.rect(a, hy0, b, hy1), "XY", z0, z1, mat)


def ripple_frame(mb, outline, closed, n_ridges, ridge_w, ridge_h, samples, base, plane, face, mat, widths=None, cut=None):
    """A moulded frame of n_ridges convex ridges side by side (an oil painting's frame), laid on a
    face along a polyline outline: the frame lies to the left of the outline's direction (inside a
    counter-clockwise closed outline). plane "XZ": the face is y = face, outline (x, z), the
    ridges stand towards -y; "XY": the face is z = face, outline (x, y), the ridges stand up.
    Each ridge is an arc rising ridge_h above a base; the frame's edges sink 0.2 into the face.
    widths: the frame's width along each segment (n_ridges x ridge_w if not given).
    cut: for each outline vertex, how far into the frame a round opening is cut there (0: none);
    the ridges drop to the base inside it, so the cut's edge stands as a face."""
    n = len(outline)
    W = n_ridges * ridge_w

    def unit(dx, dy):
        ln = math.hypot(dx, dy)
        return dx / ln, dy / ln

    segs = n if closed else n - 1
    nrm = []
    for i in range(segs):
        (x0, y0), (x1, y1) = outline[i], outline[(i + 1) % n]
        ux, uy = unit(x1 - x0, y1 - y0)
        nrm.append((-uy, ux))                                 # left of the direction

    sc = [1.0] * segs if widths is None else [w_ / W for w_ in widths]

    def offset(d):
        out = []
        for i in range(n):
            ia = (i - 1) % segs if (closed or i > 0) else None
            ib = i if (closed or i < n - 1) else None
            ia = ib if ia is None else ia
            ib = ia if ib is None else ib
            a, b = nrm[ia], nrm[ib]
            da, db = d * sc[ia], d * sc[ib]
            px, py_ = outline[i]
            det = a[0] * b[1] - a[1] * b[0]
            if abs(det) < 1e-9:                       # straight on: the plain offset
                out.append((px + da * a[0], py_ + da * a[1]))
            else:                                     # where the two offset lines meet
                ca, cb = px * a[0] + py_ * a[1] + da, px * b[0] + py_ * b[1] + db
                out.append(((ca * b[1] - cb * a[1]) / det, (a[0] * cb - b[0] * ca) / det))
        return out

    prof = [(0.0, -0.2)]
    for r in range(n_ridges):
        for t in range(0 if r == 0 else 1, samples + 1):
            f = t / samples
            prof.append(((r + f) * ridge_w, base + ridge_h * math.sin(math.pi * f)))
    prof.append((W, -0.2))

    def to3(u, w, h):
        return (u, face - h, w) if plane == "XZ" else (u, w, face + h)

    def prof_h(dd):
        """The profile's height at dd across the frame (linear between its samples)."""
        for (d0, h0), (d1, h1) in zip(prof, prof[1:]):
            if d0 <= dd <= d1 and d1 > d0:
                return h0 + (h1 - h0) * (dd - d0) / (d1 - d0)
        return prof[-1][1]

    rings = []
    for d, h in prof:
        rings.append([len(mb.verts) + k for k in range(n)])
        # 0.05 inside the outline: on a box's edge the frame's sunk sides would share its faces (A2-14)
        pts = offset(d + 0.05)
        if cut is not None:
            o0 = offset(0.05)
            hs = []
            for k in range(n):
                c, sk = cut[k], sc[min(k, segs - 1)]
                if c > 0 and d * sk < c:
                    # inside the opening: on its edge, the first sample at the base, the others at
                    # the profile's height there, so that the edge runs smoothly along the circle
                    nx_, ny_ = nrm[min(k, segs - 1)]
                    pts[k] = (o0[k][0] + nx_ * c, o0[k][1] + ny_ * c)
                    hs.append(-0.2 if d == 0.0 and h < 0 else prof_h(c / sk))
                else:
                    hs.append(h)
            mb.verts.extend(to3(u, w, hk) for (u, w), hk in zip(pts, hs))
            continue
        mb.verts.extend(to3(u, w, h) for u, w in pts)
    mi = mb._mat(mat)
    faces = []
    for a, b in zip(rings, rings[1:]):
        for i in range(segs):
            j = (i + 1) % n
            faces.append([a[i], a[j], b[j], b[i]])
    caps = [] if closed else [[r[0] for r in rings], [r[-1] for r in reversed(rings)]]

    def normal(f):
        vs = [mb.verts[v] for v in f]
        nx = ny = nz = 0.0
        for (x0, y0, z0), (x1, y1, z1) in zip(vs, vs[1:] + vs[:1]):
            nx += (y0 - y1) * (z0 + z1)
            ny += (z0 - z1) * (x0 + x1)
            nz += (x0 - x1) * (y0 + y1)
        return nx, ny, nz

    # orient: a ridge's crest faces away from the face it lies on
    crest = faces[(samples // 2) * segs]
    out_dir = (0.0, -1.0, 0.0) if plane == "XZ" else (0.0, 0.0, 1.0)
    if sum(a * b for a, b in zip(normal(crest), out_dir)) < 0:
        faces = [f[::-1] for f in faces]
    for f in faces:
        mb._add(f, mi, True)
    # the open ends: closed by the profile, facing out along the outline
    for cap, (pi_, qi) in zip(caps, ((0, 1), (n - 1, n - 2))):
        (x0, y0), (x1, y1) = outline[qi], outline[pi_]
        ex_, ey_ = unit(x1 - x0, y1 - y0)
        want = (ex_, 0.0, ey_) if plane == "XZ" else (ex_, ey_, 0.0)
        if sum(a * b for a, b in zip(normal(cap), want)) < 0:
            cap = cap[::-1]
        mb._add(cap, mi, False)


def static(obj):
    obj["motion"] = "static"
    return obj


def lathe(mb, profile, mat, origin=(0.0, 0.0, 0.0), n=40):
    """A turned part about the vertical: profile [(r, z), ...] from the axis round to the axis
    again (r 0 at both ends), revolved n times; z absolute, origin (x, y) its axis."""
    ox, oy, oz = origin
    rings = []
    for r, z in profile:
        rings.append([(ox + r * math.cos(2 * math.pi * k / n), oy + r * math.sin(2 * math.pi * k / n), oz + z) for k in range(n)])
    verts = [v for ring in rings for v in ring]
    faces = []
    for i in range(len(rings) - 1):
        for k in range(n):
            a, b = i * n + k, i * n + (k + 1) % n
            faces.append((a, b, b + n, a + n))
    mb.add_mesh_data(verts, faces, bl.frame_matrix((0, 0, 0), (1, 0, 0), (0, 1, 0)), mat)


def build(p):
    bl.reset_scene()
    col = bpy.context.scene.collection
    root = bl.empty("lsr_m2", col)

    G, M1, M2 = "geometry.", "geometry.m1.", "geometry.m2."
    R, C = p.v(M2 + "register_digits"), p.v(M2 + "carriage_digits")
    pitch_x = p.v("layout.digit_pitch")
    X = [-pitch_x * k for k in range(R)]
    zd = p.v(G + "drum.axis_z")
    L = p.v(G + "drum.length")
    step = p.v(G + "drum.rib_length_step")
    add, ded = p.v(G + "drum.tooth_addendum"), p.v(G + "drum.tooth_dedendum")
    drum_gear = geom.GearSpec(p.v(G + "drum.virtual_teeth"), p.v(G + "drum.module"), p.v(G + "drum.rib_thickness_factor"), add, ded)
    RG = G + "receiving_gear."
    rg = geom.GearSpec(p.v(RG + "teeth"), p.v(RG + "module"), 1.0, p.v(RG + "addendum"), p.v(RG + "dedendum"),
                       p.v(RG + "profile_shift"))
    zs = zd + p.v(RG + "centre_distance")
    kin = kinematics.Kin(p)
    y_gear, g_th = p.v(G + "receiving_gear.y"), p.v(G + "receiving_gear.thickness")
    Fdx, Fdz = p.v(G + "carry_store.offset_xz")
    zf = zs + Fdz
    dxL, zL = p.v(M1 + "lever_axis_dx"), p.v(M1 + "lever_axis_z")
    F = [(x + Fdx, zf) for x in X]

    # the carry of the original (BADUR2026; lib/carry.py, design/v1.3-notes.md)
    cg = p.v(G + "carry")
    cp = p.v(M2 + "carry_planes")
    pair, ov = cp["pair"], cp["mesh_overhang"]
    dl = p.v(M2 + "digit_labels")  # enlarged for teaching (see params: not a documented size)
    # the digits: EB Garamond's old-style figures (blender/fonts), sized so that its
    # tallest figures (6, 8) stand as tall as the plain digits did; the others are smaller, as on
    # the original's engraved figures (the owner, after Badur's photo, 2026-12-03)
    dfont = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", dl["font"])
    _h = lambda t, f: (lambda ys: max(ys) - min(ys))([q[1] for lp, _ in bl.glyph_loops(t, 1.0, f) for q in lp])
    dfac = _h("0", None) / _h("6", dfont)
    edepth = dl["engrave_depth"]
    dy0, dy1 = dl["result_disc_y"]
    rd = dl["result_disc_r"]                    # the disc, without its rim
    rim_dr, rim_t = dl["result_rim"]
    pent = p.v(M2 + "pentagon")  # the original's size, in two staggered rows (even digits in front)
    pr = pent["circumradius"]
    wall0, wall1 = p.v(M2 + "rear_wall_y")
    dr = p.v(M2 + "drive_row")
    gy0, gy1 = dr["long_gear_y"]

    # =========================================================== register (fixed)
    for k in range(R):
        x = X[k]
        mb = MeshBuilder()
        # the result shaft (BADUR2026 Pos. 25, Welle 8; photo 026): the dish on its thin front end,
        # a Ø5 journal in the register frame's front bar, a square 6 with its edges chamfered (an
        # octagon, the cut faces the short ones) to the receiving gear, which sits on its rear end,
        # and a Ø5 journal carrying the Einzahn and the ten-wheel to the frame's rear bar
        rs_ = p.v(M2 + "result_shaft")
        rq0, rq1 = rs_["square_y"]
        h_, c_ = rs_["square"] / 2.0, rs_["chamfer"]
        octa = [(h_, -h_ + c_), (h_, h_ - c_), (h_ - c_, h_), (-h_ + c_, h_), (-h_, h_ - c_), (-h_, -h_ + c_), (-h_ + c_, -h_), (h_ - c_, -h_)]
        mb.prism(geom.circle(1.5, 16), "XZ", dy0 - rim_t - 0.5, dy1, "steel", smooth=True)   # the disc at its front end
        mb.prism(geom.circle(rs_["journal_radius"], 20), "XZ", dy1 - 0.5, rq0 + 0.1, "steel", smooth=True)
        mb.prism(octa, "XZ", rq0, rq1, "steel")
        mb.prism(geom.circle(rs_["journal_radius"], 20), "XZ", rq1 - 0.1, cp["frame_bar"]["y"][1] - 0.4, "steel", smooth=True)   # ends inside the bar
        z0_ = len(mb.verts)
        mb.prism(geom.gear_outline(rg, 18.0), "XZ", y_gear - g_th / 2, y_gear + g_th / 2, "brass_polished")
        mb.prism(geom.circle(rs_["gear_hub_radius"], 24), "XZ", y_gear - g_th / 2 - 2, y_gear + g_th / 2 + 2, "brass_satin", smooth=True)
        zones_ = [bl.zone(mb, z0_, "part.receivingGear")]
        # the result disc, a dish (BADUR2026 Pos. 32): the rim ring (digits on its outer face),
        # open to the front round the hub, a thin face plate at its back
        dish = dl["result_dish"]
        r_out = rd + rim_dr
        # the rim: a gold ring at each edge, recessed 0.3 under the white band between them (the
        # digits on the band: black on white reads best, as in v1.2.0); the band stands 0.36 off the
        # brass under it and its ends just inside the gold rings, so no two faces share a place
        DISH_SEG = 80   # the result disc's circles (96 before 1.6: 0.014 mm at the rim; triangle budget)
        band = dish["band_edge"]
        mb.prism_holes(geom.circle(r_out, DISH_SEG), [geom.circle(dish["recess_r"], DISH_SEG)], "XZ", dy0, dy0 + band, "brass_polished")
        mb.prism_holes(geom.circle(r_out, DISH_SEG), [geom.circle(dish["recess_r"], DISH_SEG)], "XZ", dy1 - band, dy1, "brass_polished")
        mb.prism_holes(geom.circle(r_out - 0.3, DISH_SEG), [geom.circle(dish["recess_r"], DISH_SEG)], "XZ", dy0 + band - 0.01, dy1 - band + 0.01, "brass_polished")
        mb.prism_holes(geom.circle(r_out + 0.06, DISH_SEG), [geom.circle(r_out - 0.5, DISH_SEG)], "XZ", dy0 + band + 0.02, dy1 - band - 0.02, "enamel_white")
        mb.prism(geom.circle(dish["recess_r"] + 0.05, DISH_SEG), "XZ", dy1 - dish["face"], dy1 - 0.05, "brass_satin", smooth=True)
        mb.prism(geom.circle(dish["hub_r"], 32), "XZ", dy0 + 0.5, dy1 - dish["face"], "brass_satin", smooth=True)
        glyphs = []
        for d in range(10):
            a = math.radians(90.0 + 36.0 * d)   # the wheel turns the other way in the model (m2Pose.js)
            nrm, tan = (math.cos(a), 0.0, math.sin(a)), (math.sin(a), 0.0, -math.cos(a))
            o = (nrm[0] * (r_out + 0.12), (dy0 + dy1) / 2.0, nrm[2] * (r_out + 0.12))
            glyphs.append(o)
            glyph_into(mb, str(d), dl["result_glyph_size"] * dfac, dfont, bl.frame_matrix(o, tan, (0, 1, 0)), "ink_black", 0.25)
        # the Einzahn (one pointed tooth on a ring) in the plane of its own store's five-horn p,
        # and the small ten-wheel in the plane of the store below (k - 1), which turns it
        ea, eb = pair[k % 2]
        # mirrored about the line to its store: the solve (lib/carry_solve.py) turns the parts the
        # other way round from the model (m2Pose.js), which by symmetry gives the same contacts
        z0_ = len(mb.verts)
        mb.prism(carry.einzahn(p, 360.0 - cg["einzahn"]["tooth_local"]), "XZ", ea - ov, eb + ov, "brass_polished")
        zones_.insert(0, bl.zone(mb, z0_, "part.einzahn"))
        if k >= 1:
            ta, tb = pair[(k - 1) % 2]
            z0_ = len(mb.verts)
            mb.prism(carry.ten_wheel(p, cg["ten_wheel"]["first_tooth"]), "XZ", ta - ov, tb + ov, "brass_polished")
            # its hub on the side away from the Einzahn's plane (the planes are 1 mm apart)
            if ea > tb:
                mb.prism(geom.circle(3.0, 24), "XZ", ta - ov - 1.0, ta - ov, "brass_satin", smooth=True)
            else:
                mb.prism(geom.circle(3.0, 24), "XZ", tb + ov, tb + ov + 1.0, "brass_satin", smooth=True)
            zones_.insert(1, bl.zone(mb, z0_, "part.tenWheel"))
        wheel = mb.build(f"pi.sum_wheel.{k}", col, (x, 0, zs))
        bl.set_zones(wheel, zones_)   # the hover's names for its parts (the disc is the wheel)
        bl.set_anchors(wheel, "glyph_anchors", glyphs)
        bl.set_anchors(wheel, "gear_center", [(0.0, y_gear, 0.0)])
        bl.set_motion(wheel, "rotate", (0, 1, 0), f"Result wheel {k}", f"Zählrad {k}")
        bl.parent(wheel, root)

        pa, pb = pent["y_rows"][k % 2]
        fx, fz = F[k]
        # the intermediate shaft: the five-horn p (pushed by the Einzahn, turning the next
        # ten-wheel), the detent wheel, the five-horn s (struck by the Zweihorn), the pentagon
        mb = MeshBuilder()
        # the intermediate shaft (BADUR2026 Pos. 23/24): Ø5 journals and a square part, 6 across,
        # carrying s, p and the detent wheel; long concave cuts along its four edges narrow the flats
        # to 3.5 in the middle of each cut (R 100), short square ends left; steel
        ssh = p.v(M2 + "store_shaft")
        sq0, sq1 = ssh["square_y"]
        jr = ssh["journal_radius"]
        half = ssh["square"] / 2.0
        mb.prism(geom.circle(jr, 20), "XZ", cp["store_shaft_front"], sq0 + 0.2, "steel", smooth=True)
        # behind the square part a thinner journal: the ripple set's star s' sits on it, and its
        # hollows reach down to radius 2.1
        mb.prism(geom.circle(ssh["rear_journal_radius"], 20), "XZ", sq1 - 0.2, pb + 1.0, "steel", smooth=True)
        edges = [sq0] + [y for c_ in ssh["cuts_y"] for y in c_] + [sq1]
        for a, b in zip(edges[0::2], edges[1::2]):
            mb.prism(geom.rect(-half, -half, half, half), "XZ", a, b, "steel")    # the square ends
        cmax = half - ssh["cut_flat"] / 2.0
        for c0, c1 in ssh["cuts_y"]:
            nseg_ = 24
            rings = []
            for i_ in range(nseg_ + 1):
                y_ = c0 + (c1 - c0) * i_ / nseg_
                u_ = 2.0 * i_ / nseg_ - 1.0                          # -1 .. 1 along the cut
                cut_ = max(cmax * (1.0 - u_ * u_), 1e-4)        # the cut's depth at each edge (> 0 keeps the points in order)
                pts = []
                for sx, sz in ((1, -1), (1, 1), (-1, 1), (-1, -1)):
                    pts += [(sx * half, sz * (half - cut_)), (sx * (half - cut_), sz * half)]
                pts.sort(key=lambda q: math.atan2(q[1], q[0]))   # anticlockwise seen from the front
                ring = [(x_, y_, z_) for x_, z_ in pts]
                rings.append(ring)
            verts = [v_ for r_ in rings for v_ in r_]
            faces = []
            for i_ in range(nseg_):
                for q_ in range(8):
                    a_, b_ = i_ * 8 + q_, i_ * 8 + (q_ + 1) % 8
                    faces.append((a_, a_ + 8, b_ + 8, b_))
            mb.add_mesh_data(verts, faces, bl.frame_matrix((0, 0, 0), (1, 0, 0), (0, 1, 0)), "steel")
        qa, qb = pair[k % 2]
        hub = cg["five_horn"]["hub_radius"]
        z0_ = len(mb.verts)
        mb.prism(carry.five_horn(p, cg["p_phase"]), "XZ", qa, qb, "brass_polished")
        mb.prism(geom.circle(hub, 32), "XZ", qa - 0.8, qb + 1.0, "brass_satin", smooth=True)
        zones_ = [bl.zone(mb, z0_, "part.fiveHornP")]
        da, db = cp["detent"]
        z0_ = len(mb.verts)
        mb.prism(carry.detent_wheel(p, 90.0), "XZ", da, db, "brass_satin", fan=(0.0, 0.0))   # its caps fanned: the notches left slivers
        zones_.append(bl.zone(mb, z0_, "part.detentWheel"))
        sa, sb = cp["s"]
        z0_ = len(mb.verts)
        mb.prism(geom.regular_polygon(pr, 5, 54.0), "XZ", pa, pb, "steel_pentagon")
        zones_.insert(0, bl.zone(mb, z0_, "part.pentagon"))
        store = mb.build(f"pi.carry_store.{k}", col, (fx, 0, fz))
        bl.set_zones(store, zones_)
        bl.set_anchors(store, "pentagon_corners", [(u, pb, w) for u, w in geom.regular_polygon(pr, 5, 54.0)])
        bl.set_motion(store, "rotate", (0, 1, 0), f"Carry store {k}", f"Übertragsspeicher {k}")
        bl.parent(store, root)
        # the five-horn struck by the Zweihorn, exchangeable with the carry set (one of the two is
        # shown, js/scene/m2Pose.js): the original's s (Badur), or the ripple set's star s' (our design)
        mb = MeshBuilder()
        mb.prism(carry.five_horn(p, cg["s_phase"]), "XZ", sa, sb, "brass_polished")
        mb.prism(geom.circle(hub, 32), "XZ", sb, sb + 1.0, "brass_satin", smooth=True)
        s_node = mb.build(f"pi.five_horn_s.{k}", col, (fx, 0, fz))
        bl.set_motion(s_node, "rotate", (0, 1, 0), f"Front five-horn {k} (the original's)", f"Vorderes Fünfhorn {k} (Original)")
        bl.parent(s_node, root)
        # the ripple set's s' stands behind the drum axes' rear end, between the frame bar and
        # the rear wall (geometry.m2.carry_planes.ripple_s), where its long Zweihorn turns clear
        # of the drum axes; a collar fixes it to the shaft
        ra, rb = cp["ripple_s"]
        mb = MeshBuilder()
        mb.prism(carry.ripple_star(p, cg["s_phase"]), "XZ", ra, rb, "steel")
        mb.prism(geom.circle(2.0, 24), "XZ", rb, rb + 0.5, "brass_satin", smooth=True)   # inside the hollows (r 2.1)
        s_node = mb.build(f"pi.five_horn_sr.{k}", col, (fx, 0, fz))
        bl.set_motion(s_node, "rotate", (0, 1, 0), f"Front five-horn {k} (ripple set)", f"Vorderes Fünfhorn {k} (Staffelsatz)")
        bl.parent(s_node, root)

    # window plate (hung from the rear wall at both ends), between the frame's side walls
    fx_ = p.v(M2 + "frame_x")
    in_x0, in_x1 = X[-1] - fx_["inner_left"], X[0] + fx_["inner_right"]
    zw = zs + rd + 2.0
    # the plate reaches over the side walls, its ends lying on them (the owner)
    swl = fx_["side_wall"]
    xl, xr = in_x0 - swl, in_x1 + swl
    mb = MeshBuilder()
    (wy0, wy1), (ry0w, ry1w) = dl["window_y"], dl["window_rail_y"]
    mb.prism(geom.rect(xl, ry0w, xr, wy0), "XY", zw, zw + 1.5, "brass_satin")
    mb.prism(geom.rect(xl, wy1, xr, ry1w), "XY", zw, zw + 1.5, "brass_satin")
    whx = dl["window_half_x"]
    edges = [xl] + [v for x in reversed(X) for v in (x - whx, x + whx)] + [xr]
    for a, b in zip(edges[0::2], edges[1::2]):
        mb.prism(geom.rect(a, wy0, b, wy1), "XY", zw, zw + 1.5, "brass_satin")
    fr_w = p.v(M2 + "frame")
    for bx in (xl, xr - swl):
        # an end strip over each side wall, standing on it on two posts: at the front on the wall's
        # low front part, at the back on its tall rear part
        mb.prism(geom.rect(bx, ry1w, bx + swl, wall0), "XY", zw, zw + 1.5, "brass_satin")
        cxw = bx + swl / 2.0
        mb.prism(geom.rect(cxw - 2.5, ry1w, cxw + 2.5, ry1w + 5.0), "XY", fr_w["side_wall_low_z"] - 0.5, zw + 0.01, "brass_satin")
        mb.prism(geom.rect(cxw - 2.5, wall0 - 5.5, cxw + 2.5, wall0 - 0.5), "XY", fr_w["side_wall_top_z"] - 0.5, zw + 0.01, "brass_satin")
    window = static(mb.build("pi.window", col))
    bl.set_anchors(window, "read_points", [(x, (wy0 + wy1) / 2.0, zw + 3.0) for x in X])
    window["read_half_size_mm"] = dl["read_half_size"]
    bl.parent(window, root)

    # frame: side walls 610 apart, the rear beam and the register's front bar between them, the
    # front beam in front of the lead screw (the lower frame of beams is frame.base); the lead
    # screw runs in a notch in each wall's low front part
    ls = p.v(M2 + "lead_screw")
    fr = p.v(M2 + "frame")
    sw = fx_["side_wall"]
    base_x0 = in_x0 - fx_["end_bar_left"]   # where the lead screw starts from
    mb = MeshBuilder()
    # the rear beam (the rear wall slimmed, the owner 2026-11-26): it carries the result and
    # intermediate shafts' rear bearings
    rb0, rb1 = fr["rear_beam_z"]
    z0_ = len(mb.verts)
    mb.prism(geom.rect(in_x0, rb0, in_x1, rb1), "XZ", wall0, wall1, "steel")
    fzones = [bl.zone(mb, z0_, "part.rearBeam")]
    # the lower frame (NL183/465 p. 94 'Rahmen Unterteil'; TSD (02), (10)): three upright steel
    # beams between the side walls, no plate. The carriage rides on a and b. a, just in front of
    # the lead screw, has the 8 detent pits, one at the carriage's catch at each place (p. 108
    # 'Rastbohrungen 8x', 36.5 apart; on the original '8 Rastnuten', K. Badur 2026-11-28, cut in
    # brass inserts glued into the rail, his base-frame sheet); b stands right behind the
    # carriage; c under the pentagons
    lf = fr["lower_frame"]
    cr_ = fr["carriage_runners"]
    (ay0, ay1), (az0, az1) = lf["a"]["y"], lf["a"]["z"]
    cat_ = cr_["catch"]
    x_end = X[C - 1] - p.v(M2 + "carriage_floor")["x_margin_left"]   # the carriage's left end (offset 0)
    catch_x = x_end + cat_["pin_dx"]
    pits = sorted(catch_x - p.v("layout.digit_pitch") * k for k in range(C))
    iw_, id_ = cat_["insert"]["width"] / 2.0, cat_["insert"]["depth"]
    tn_ = math.tan(math.radians(cat_["insert"]["dovetail_deg"]))
    z0_ = len(mb.verts)
    beam_xz = [(in_x0, az0), (in_x1, az0), (in_x1, az1)]
    for g in reversed(pits):                       # the steel rail, with a dovetail for each insert
        beam_xz += [(g + iw_, az1), (g + iw_ + id_ * tn_, az1 - id_), (g - iw_ - id_ * tn_, az1 - id_), (g - iw_, az1)]
    beam_xz.append((in_x0, az1))
    mb.prism_holes(beam_xz, [], "XZ", ay0, ay1, "steel")
    fzones.append(bl.zone(mb, z0_, "part.beamFront"))
    # each insert, brass, with its pit (insert_with_pit)
    pa_, pe_, pz_d = cat_["pit"]["width"] / 2.0, cat_["pit"]["mouth_fillet"], cat_["pit"]["z_depth"]
    for g in pits:
        z0_ = len(mb.verts)
        insert_with_pit(mb, g, ay0, ay1 - ay0, az1, id_, iw_, tn_, pa_, pe_, pz_d, "brass_polished")
        fzones.append(bl.zone(mb, z0_, "part.beamFront"))
    for key, zkey in (("b", "part.beamMiddle"), ("c", "part.beamBack")):
        z0_ = len(mb.verts)
        mb.prism(geom.rect(in_x0, lf[key]["y"][0], in_x1, lf[key]["y"][1]), "XY", lf[key]["z"][0], lf[key]["z"][1], "steel")
        fzones.append(bl.zone(mb, z0_, zkey))
    # the register frame's front bar, right behind the result dishes (photo 026; Badur's plan
    # view): the result and intermediate shafts' front journals run in it; a rail along each side
    # wall joins it to the rear beam
    fb0, fb1 = fr["register_front_bar_y"]
    fz0, fz1 = fr["register_front_bar_z"]
    z0_ = len(mb.verts)
    mb.prism(geom.rect(in_x0, fz0, in_x1, fz1), "XZ", fb0, fb1, "steel")
    fzones.append(bl.zone(mb, z0_, "part.registerBar"))
    for bx in (in_x0, in_x1 - 3.0):
        mb.prism(geom.rect(bx, fb1, bx + 3.0, wall0), "XY", zs - 4.5, zs + 4.5, "brass_satin")
    # each side wall's low front part has a round lobe about the lead screw's axis, and the screw
    # runs through a round hole in its middle (the photo of Lehmann's replica 'Die Rechenmaschine
    # von Leibniz (Nachbau) 2001 02'; Badur's end plates have the screw's bushes): the lobe as
    # large as reaches the wall's foot, rising a little above its top edge
    ysp, zlow = fr["side_wall_y_split"], fr["side_wall_low_z"]
    lr_, hr_w = ls["z"], ls["radius"] + ls["wall_hole_clear"]
    dyl = math.sqrt(max(0.0, lr_ * lr_ - (zlow - ls["z"]) ** 2))
    a0 = math.degrees(math.atan2(zlow - ls["z"], dyl))
    bump = [(ls["y"] + lr_ * math.cos(math.radians(a)), ls["z"] + lr_ * math.sin(math.radians(a))) for a in [a0 + (180.0 - 2 * a0) * k / 12 for k in range(13)]]
    low_part = [(fr["y"][0], 0.0), (ysp, 0.0), (ysp, zlow)] + bump + [(fr["y"][0], zlow)]
    hole_w = [(ls["y"] + u, ls["z"] + w) for u, w in geom.circle(hr_w, 32)]
    for wx0 in (in_x0 - sw, in_x1):
        mb.prism_holes(low_part, [hole_w], "YZ", wx0, wx0 + sw, "brass_satin")
        for r0 in (geom.rect(ysp, 0.0, wall0, fr["side_wall_top_z"]),
                   geom.rect(wall0, 0.0, fr["lower_frame"]["side_wall_back_y"], fr["lower_frame"]["side_wall_back_z"])):
            mb.prism(r0, "YZ", wx0, wx0 + sw, "brass_satin")
    da, db = cp["detent"]
    fb = cp["frame_bar"]
    # the register frame's bar (BADUR2026 Zaehlwerkrahmen): the shafts pass through it, the
    # springs' studs stand in it
    z0_ = len(mb.verts)
    mb.prism(geom.rect(in_x0, fb["z"][0], in_x1, fb["z"][1]), "XZ", fb["y"][0], fb["y"][1], "brass_satin")
    fzones.append(bl.zone(mb, z0_, "part.registerFrameBar"))
    frame = static(mb.build("frame.static", col))
    bl.set_zones(frame, fzones)   # the side walls are the frame
    bl.parent(frame, root)
    # the detent springs (the owner's drawing of 2026-12-06 after BADUR2026's photo 026 of the
    # original; Badur's reply of that day; sheet 4): one pair a place, a Z leaf (Rastfeder 3,
    # Pos. 54, flat) on a J leaf (Rastfeder 1/2, Pos. 52/53, its leg cranked down before the tip),
    # screwed together to a bar on the frame bar: the Z's tip over store k's detent wheel, the J's
    # over the ten-wheel r of wheel k+1, each clear of its wheel's outermost point (the model does
    # not bend the springs under load). Working parts: a node apart from the frame.
    from mathutils import Vector
    from mathutils.geometry import tessellate_polygon
    ds = p.v(M2 + "detent_springs")
    dw = ds["drawing"]
    bz0, bz1 = ds["bar_z"]
    by0, by1 = ds["bar_y"]
    tJ, tZ = ds["leaf_thickness"]["J"], ds["leaf_thickness"]["Z"]
    rt_ = ds["tip_diameter"] / 2.0
    cone_h = rt_ / math.tan(math.radians(ds["tip_cone_deg"] / 2.0))
    ten_ra = max(math.hypot(u, w) for u, w in carry.ten_wheel(p))
    det_ra = cg["detent"]["radius"]
    g_ = ds["gap"]
    ident = bl.frame_matrix((0, 0, 0), (1, 0, 0), (0, 1, 0))
    mb = MeshBuilder()
    # the bar under the leaves: on the frame bar, reaching behind it under the screw line
    mb.prism(geom.rect(in_x0, by0, in_x1, by1), "XY", bz0, bz1, "brass_satin")
    rails = static(mb.build("frame.spring_bars", col))
    bl.parent(rails, root)

    def stretch(poly, ax, cut, delta, side):
        """The outline lengthened by delta along axis ax beyond the line ax = cut (on the side
        `side` of it): the points there move, the edges crossing the line get a point on it
        (delta 0: only the points added)."""
        out, n = [], len(poly)
        for i in range(n):
            a, b = poly[i], poly[(i + 1) % n]
            out.append(tuple(a))
            if (side * (a[ax] - cut) > 0) != (side * (b[ax] - cut) > 0):
                t = (cut - a[ax]) / (b[ax] - a[ax])
                if 1e-6 < t < 1 - 1e-6:
                    out.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        return [tuple(q[j] + (delta if j == ax and side * (q[ax] - cut) > 0 else 0.0) for j in range(2)) for q in out]

    def leaf(mb, poly, x0, y0, z0, t, drop=None, hidden=None):
        """A leaf: the outline (from (x0, y0)) t thick from z0 up, bent down by drop(y) at y.
        hidden: "top" or "bottom", the cap left out where the other leaf lies on it (its rear
        strip, w >= -3: the two leaves' rear strips are drawn alike)."""
        if bl._signed_area(poly) < 0:
            poly = list(reversed(poly))
        f, n = drop or (lambda y: 0.0), len(poly)
        tris = tessellate_polygon([[Vector((u, w, 0.0)) for u, w in poly]])
        verts = [(x0 + u, y0 + w, z0 + dz - f(y0 + w)) for dz in (0.0, t) for u, w in poly]
        faces = []
        for a, b, c in tris:
            if bl._signed_area([poly[a], poly[b], poly[c]]) < 0:
                b, c = c, b
            under = all(poly[i][1] >= -3.0 for i in (a, b, c))
            if not (under and hidden == "top"):
                faces.append((n + a, n + b, n + c))
            if not (under and hidden == "bottom"):
                faces.append((c, b, a))
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        mb.add_mesh_data(verts, faces, ident, "bronze_spring")

    def post(mb, poly, x, y, z0, z1):
        """A convex outline from z0 up to z1 at (x, y), steel, without its bottom cap (it stands
        on a leaf)."""
        if bl._signed_area(poly) < 0:
            poly = list(reversed(poly))
        n = len(poly)
        verts = [(x + u, y + w, z) for z in (z0, z1) for u, w in poly]
        faces = [(n, n + i, n + i + 1) for i in range(1, n - 1)]
        faces += [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
        mb.add_mesh_data(verts, faces, ident, "steel")

    def head(mb, x, y, z, d, h, slot=None, ang=0.0):
        """A round head on a leaf at height z; slot: a screw's, across it at angle ang (the head
        two halves either side of it)."""
        if slot is None:
            post(mb, geom.circle(d / 2.0, 8), x, y, z, z + h)
            return
        a0 = math.acos(slot / d)
        c, s_ = math.cos(ang), math.sin(ang)
        for sg in (1.0, -1.0):
            half = [(sg * d / 2.0 * math.cos(-a0 + 2 * a0 * i / 5), d / 2.0 * math.sin(-a0 + 2 * a0 * i / 5)) for i in range(6)]
            post(mb, [(u * c - w * s_, u * s_ + w * c) for u, w in half], x, y, z, z + h)

    def pin(mb, x, y, under_z, point_z):
        """A tip: a steel pin of 8 sides from a leaf's underside down to its 90 deg cone, point at
        point_z (no caps: its top is in the leaf)."""
        base = point_z + cone_h
        ring = [(x + rt_ * math.cos(2 * math.pi * i / 8), y + rt_ * math.sin(2 * math.pi * i / 8)) for i in range(8)]
        verts = [(u, w, base) for u, w in ring] + [(u, w, under_z + 0.05) for u, w in ring] + [(x, y, point_z)]
        faces = [(i, (i + 1) % 8, 8 + (i + 1) % 8, 8 + i) for i in range(8)] + [(i, 16, (i + 1) % 8) for i in range(8)]
        mb.add_mesh_data(verts, faces, ident, "steel")

    y_scr = ds["detent_strip_y"] - dw["Z_tip"][1]          # the screw line: the Z's tip over the detent wheel
    z_dx = (X[0] + Fdx - X[1]) - dw["Z_tip"][0]             # the Z's arm: its tip half a pitch from the J's
    leaf_z = stretch(dw["Z"], 0, ds["z_arm_cut_x"], z_dx, 1)
    jz0, zz0 = bz1, bz1 + tJ                                 # the J on the bar, the Z on the J
    cr_ = ds["j_crank"]
    sh = ds["screw_head"]
    mb = MeshBuilder()
    for k in range(R - 1):
        x0 = X[k + 1]                                       # the J's tip, over r of wheel k+1
        yr = sum(pair[k % 2]) / 2.0                         # r's plane
        leaf_j = stretch(dw["J"], 1, ds["j_leg_cut_y"], (yr - y_scr) - dw["J_tip"][1], -1)
        # the crank: flat round the tip, a smooth bend behind it, ending in front of the bar
        yb0 = yr + rt_ + 0.5
        yb1 = min(yb0 + cr_["run"], by0)
        D = cr_["drop"]
        for i in range(1, 6):
            leaf_j = stretch(leaf_j, 1, yb0 + (yb1 - yb0) * i / 6 - y_scr, 0.0, -1)
        leaf_j = stretch(stretch(leaf_j, 1, yb0 - y_scr, 0.0, -1), 1, yb1 - y_scr, 0.0, -1)
        crank = lambda y, yb0=yb0, yb1=yb1, D=D: D if y <= yb0 else (0.0 if y >= yb1 else D * (1 + math.cos(math.pi * (y - yb0) / (yb1 - yb0))) / 2.0)
        leaf(mb, leaf_j, x0, y_scr, jz0, tJ, crank, "top")
        leaf(mb, leaf_z, x0, y_scr, zz0, tZ, None, "bottom")
        for i, hx in enumerate(dw["holes_x"]):               # two screws, then a rivet
            if i < 2:
                head(mb, x0 + hx, y_scr, zz0 + tZ, sh["d"], sh["h"], sh["slot"], math.radians((47 * k + 71 * i) % 180))
            else:
                head(mb, x0 + hx, y_scr, zz0 + tZ, ds["rivet_head_d"], ds["head_h"])
        head(mb, x0, yr, jz0 + tJ - D, ds["tip_head_d"], ds["head_h"])
        pin(mb, x0, yr, jz0 - D, zs + ten_ra + g_)
        xz = x0 + dw["Z_tip"][0] + z_dx
        head(mb, xz, ds["detent_strip_y"], zz0 + tZ, ds["tip_head_d"], ds["head_h"])
        pin(mb, xz, ds["detent_strip_y"], zz0, zf + det_ra + g_)
    springs = static(mb.build("frame.springs", col))
    bl.parent(springs, root)

    # the feet under the frame's side walls: four turned brass feet at its corners (NL183/465 p. 25 "Fuesse", photos of the
    # replica). A separate node, hidden with the case and frame.
    ft_ = p.v(M2 + "feet")
    mb = MeshBuilder()
    # two feet under each side wall (the feet sheet: 'je 2x'), the walls standing on them
    prof_ = [(r, -z) for r, z in ft_["profile"]]          # from the top (z 0, under the walls) down
    feet_xy = [(wx_, fy_) for wx_ in (in_x0 - sw / 2.0, in_x1 + sw / 2.0) for fy_ in fr["lower_frame"]["feet_y"]]
    # a square pad under the wall at each foot: the foot's collar (14 across) is wider than the
    # wall (10), so it bears on the pad (the owner)
    pw_, ph_ = ft_["pad"]
    for fx_, fy_ in feet_xy:
        mb.prism(geom.rect(fx_ - pw_ / 2.0, fy_ - pw_ / 2.0, fx_ + pw_ / 2.0, fy_ + pw_ / 2.0), "XY", -ph_, 0.0, "steel")
        lathe(mb, [(0.0, prof_[-1][1] - ph_)] + [(r, z - ph_) for r, z in reversed(prof_)] + [(0.0, -ph_)], "brass_polished", (fx_, fy_, 0.0), 20)
    # a light wooden block under each foot (TSD (03): the replica stands on four), so that the
    # cranks clear the table
    bs_, bh_ = ft_["block"]
    for fx_, fy_ in feet_xy:
        mb.prism(geom.rect(fx_ - bs_ / 2.0, fy_ - bs_ / 2.0, fx_ + bs_ / 2.0, fy_ + bs_ / 2.0), "XY", prof_[-1][1] - ph_ - bh_, prof_[-1][1] - ph_, "oak_dark")
    # the blocks on a wooden board (TSD (01)), the same margin beyond them on every side (the
    # main crank's handle reaches over its front edge)
    bd_ = ft_["board"]
    bz1_ = prof_[-1][1] - ph_ - bh_
    xs_ = [fx_ for fx_, _ in feet_xy]
    ys_ = [fy_ for _, fy_ in feet_xy]
    mg_ = bd_["margin"]
    mb.prism(geom.rect(min(xs_) - bs_ / 2.0 - mg_, min(ys_) - bs_ / 2.0 - mg_, max(xs_) + bs_ / 2.0 + mg_, max(ys_) + bs_ / 2.0 + mg_), "XY", bz1_ - bd_["thickness"], bz1_, "oak_dark")   # dark oak: the machine stands out
    table_z = bz1_ - bd_["thickness"]
    base = static(mb.build("frame.base", col))
    # the table the feet stand on: the operability check (A2-13) compares the crank knobs with it
    bl.set_anchors(base, "table", [(0.0, 0.0, table_z)])
    bl.parent(base, root)

    # the lead screw with its cut groove (K. Badur: a filed thread groove), and the end crank (left
    # end, outside the left wall)
    sx0, sx1 = base_x0 + fr["screw_start_dx"], in_x1 + sw
    mb = MeshBuilder()
    # the groove passes under the nut's pin (on top of the screw, in the nut's middle) at rest;
    # as the carriage moves a place the screw turns once, so the groove stays under the pin
    pin_x = X[0] + (ls["nut"]["x"][0] + ls["nut"]["x"][1]) / 2.0
    lead_screw_with_groove(mb, sx1 - sx0, ls["radius"], ls["groove"]["width"], ls["groove"]["depth"], pitch_x, "steel",
                           x0=(pin_x - sx0 - pitch_x / 4.0) % pitch_x)
    # the end crank (the owner's drawing, design/drawings/end-crank-details.svg, at the Magna Rota
    # drawing's scale, so its handle is the main crank's): a hub on the screw's end, a bent bar
    # down and outward to a rounded cap, and the turned oak handle with its gold ball pointing away
    # from the machine. The drawing's front view: x right (the machine's x), y down; its axis end
    # (axis_centre) is the screw's end. At rest the crank points down.
    from lib.svgplate import _area as _ec_area, plate_frame as _ec_frame, shape_loops as _ec_loops
    ec = p.v(M2 + "end_crank")
    mcd = p.v(M2 + "magna_rota_crank")
    root_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    es, _, _ = _ec_frame(os.path.join(root_dir, mcd["drawing"]), mcd["front_ref"], 2.0 * p.v(M2 + "magna_rota_radius"))
    edwg = os.path.join(root_dir, ec["drawing"])
    ax0, ay0 = ec["axis_centre"]

    def ex(xd):
        return (xd - ax0) * es

    def ez(yd):
        return -(yd - ay0) * es

    def turned_x(shape_id, oz, mat, n):
        """A turned part on an axis along x at height oz (drawing y handle_axis_y): the upper half
        of its front-view outline, in the outline's order, revolved."""
        loop = max(_ec_loops(edwg, shape_id, es, 0.05), key=lambda lp: abs(_ec_area(lp)))
        loop = [q for i, q in enumerate(loop) if i == 0 or q != loop[i - 1]]
        if loop[0] == loop[-1]:
            loop = loop[:-1]
        hy, nn = ec["handle_axis_y"], len(loop)
        upper = [q[1] <= hy + 1e-6 for q in loop]
        i0 = next(i for i in range(nn) if upper[i] and not upper[i - 1])
        chain = []
        for k in range(nn):
            if not upper[(i0 + k) % nn]:
                break
            q = loop[(i0 + k) % nn]
            chain.append((max(0.0, (hy - q[1]) * es), ex(q[0])))
        if chain[0][1] > chain[-1][1]:
            chain.reverse()
        prof = ([] if chain[0][0] == 0.0 else [(0.0, chain[0][1])]) + chain
        prof += [] if prof[-1][0] == 0.0 else [(0.0, prof[-1][1])]
        n0 = len(mb.verts)
        lathe(mb, prof, mat, (0.0, 0.0, 0.0), n)
        mb.verts[n0:] = [(vz, vx, vy + oz) for vx, vy, vz in mb.verts[n0:]]   # the lathe's axis along x

    hz_ = ez(ec["handle_axis_y"])
    sl, axs, bo_ = ec["sleeve"], ec["axis"], ec["boss"]
    mb.prism(geom.circle(axs["radius"] * es, 24), "YZ", ex(axs["x"][0]) - 0.01, ex(axs["x"][1]) + 0.3, "steel_crank", smooth=True)
    mb.prism(geom.circle(sl["radius"] * es, 32), "YZ", ex(sl["x"][0]), ex(sl["x"][1]), "steel_crank", smooth=True)
    mb.prism([(u, w + ez(bo_["centre_y"])) for u, w in geom.circle(bo_["radius"] * es, 32)], "YZ", ex(bo_["x"][0]), ex(bo_["x"][1]), "steel_crank", smooth=True)
    bar = max(_ec_loops(edwg, ec["bar"], es, 0.03), key=lambda lp: abs(_ec_area(lp)))
    hw_ = ec["bar_half_width"] * es
    mb.prism([(ex(xd), ez(yd)) for xd, yd in bar], "XZ", -hw_, hw_, "steel_crank")
    turned_x(ec["cap"], hz_, "steel_crank", 24)
    turned_x(ec["wood"], hz_, "oak_handle", 32)
    turned_x(ec["ball"], hz_, "brass_polished", 20)
    mb.cylinder_uvs("oak_handle", (0.0, 0.0, hz_), (1.0, 0.0, 0.0), 10.0)
    screw = mb.build("frame.lead_screw", col, (sx0, ls["y"], ls["z"]))
    bl.set_motion(screw, "rotate", (1, 0, 0), "Lead screw and end crank (shifts the carriage)",
                  "Schraube und Seitenkurbel (verschiebt den Schlitten)")
    bl.parent(screw, root)

    # =========================================================== carriage
    fl = p.v(M2 + "carriage_floor")
    cx0, cx1 = X[C - 1] - fl["x_margin_left"], X[0] + fl["x_margin_right"]
    cs_ = p.v(M2 + "carriage_counter_section")
    xt, zt = X[0] + cs_["top_dx"], cs_["top_z"]
    xs, xr, zn = X[0] + cs_["step_dx"], X[0] + cs_["end_dx"], cs_["step_z"]
    mb = MeshBuilder()
    # (no floor: the carriage rides on the frame's beams a and b, NL183/465 p. 94, 102, 105)
    # the carriage frame's front wall (Badur's sheet 9, 333 long): the bearing bar of the drive
    # row's 17 shafts and the crank's, standing on a post at its left end over the floor (its
    # right end passes over the frame's right side wall)
    by0, by1 = dr["bearing_bar_y"]
    bz0, bz1 = dr["bearing_bar_z"]
    bx0, bx1 = X[C - 1] - dr["bearing_bar_x_margins"][0], X[0] + dr["bearing_bar_x_margins"][1]
    czones, z_bar = [], len(mb.verts)       # the hover's names for the carriage's own parts
    mb.prism(geom.rect(bx0, bz0, bx1, bz1), "XZ", by0, by1, "brass_satin")
    # the carriage rides on the base frame's front and middle rails (K. Badur's base frame, Pos. 1;
    # design/v1.4-notes.md): a floor plate from the bearing bar back over the front rail, a foot
    # over the middle rail, each with a shoe at both ends (a pad resting on the rail, lips in
    # front of it and behind it), and an end bar at each end of the carriage joining them to the
    # rear bearings' bar, as the original's carriage frame is a rectangle
    cr_ = fr["carriage_runners"]
    lfa, lfb = fr["lower_frame"]["a"], fr["lower_frame"]["b"]
    (fy0_, fy1_), (fz0_, fz1_) = cr_["front"]["y"], cr_["front"]["z"]
    rx_ = X[0] + cr_["right_x_dx"]
    ci0, ci1 = cx0 + 0.3, cx1 - 0.3                  # 0.3 inside the carriage's ends (the cover's faces)
    # the floor plate reaches forward only to the plane the detent catch's strip hangs in (gap in
    # front of the rail's face); along its front edge a bar above the rail, standing in for the
    # lower front of Badur's carriage frame, carries the strip's tab (the owner, 2026-11-30)
    s_plane = lfa["y"][0] - cr_["catch"]["strip"]["gap"]
    fb_ = cr_["front_bar"]
    mb.prism(geom.rect(ci0, s_plane, rx_, fy1_), "XY", fz0_, fz1_, "brass_satin")
    mb.prism(geom.rect(ci0, s_plane + 0.1, ci1, s_plane + 0.1 + fb_["depth"]), "XY", fb_["z"][0], fb_["z"][1], "brass_satin")   # 0.1 behind the strip
    bar_zone = bl.zone(mb, z_bar, "part.bearingBar")
    (sy0_, sy1_), (sz0_, sz1_) = cr_["shoe_y"], cr_["shoe_z"]
    gap_ = cr_["pad_gap"]

    def shoes(rail, x_list, z_foot, behind=None):
        # a pad on the rail's top under the foot, a lip in front of the rail and one behind it
        (r0, r1), rt = rail["y"], rail["z"][1]
        b0, b1 = behind if behind else (r1 + 0.5, r1 + 2.0)
        for sx_ in x_list:
            z0_ = len(mb.verts)
            mb.prism(geom.rect(sx_, r0 - 1.5, sx_ + 8.0, b1), "XY", rt + gap_, z_foot + 0.01, "brass_satin")
            mb.prism(geom.rect(sx_, r0 - 1.5, sx_ + 8.0, r0 - 0.3), "XY", sz0_, rt + gap_ + 0.01, "brass_satin")
            mb.prism(geom.rect(sx_, b0, sx_ + 8.0, b1), "XY", sz0_, rt + gap_ + 0.01, "brass_satin")
            czones.append(bl.zone(mb, z0_, "part.slideShoe"))
    # the two guide frames on the front rail, centred under drums 7 and 0 (K. Badur, 2026-12-02:
    # 'Mittig zu den Lagerbohrungen 2 und 16' of his carriage frame, the drum shafts 7 and 0)
    shoes(lfa, (X[C - 1] - 4.0, X[0] - 4.0), fz0_, (sy0_, sy1_))
    (my0_, my1_), (mz0_, mz1_) = cr_["middle"]["y"], cr_["middle"]["z"]
    mb.prism(geom.rect(ci0, my0_, ci1, my1_), "XY", mz0_, mz1_, "brass_satin")
    shoes(lfb, (cx0 + 6.0, cx1 - 14.0), mz0_, (lfb["y"][1] + 0.3, my1_))
    # its rear bearings stand on a bar at the back, carried by the end bars
    (ry0_, ry1_), (rz0_, rz1_) = cr_["rear"]["y"], cr_["rear"]["z"]
    z0_ = len(mb.verts)
    # within the drums' span: at the carriage's ends only its front part passes over the side
    # walls' low parts (K. Badur: in its first place the carriage reaches 3.5 past the right wall)
    em_ = cr_["end_bar"]["drum_margin"]
    rbx0, rbx1 = X[C - 1] - em_, X[0] + em_
    mb.prism(geom.rect(rbx0, ry0_, rbx1, ry1_), "XY", rz0_, rz1_, "brass_satin")
    rear_zone = bl.zone(mb, z0_, "part.rearBearings")
    ew_, (ez0_, ez1_) = cr_["end_bar"]["width"], cr_["end_bar"]["z"]
    for ex0_ in (rbx0, rbx1 - ew_):
        mb.prism(geom.rect(ex0_, fy0_, ex0_ + ew_, ry1_), "XY", ez0_, ez1_, "brass_satin")
        mb.prism(geom.rect(ex0_, ry0_, ex0_ + ew_, ry1_), "XY", rz0_, ez0_ + 0.01, "brass_satin")
    # the detent catch (K. Badur's sheet 7, Pos. 75, as the owner reads it): its shapes from the
    # drawing design/drawings/catch-pos75.svg, scaled by the strip's length; front view x along the
    # machine and y down from the rail's top, top view y forward from the line the strip lies on
    from lib.svgplate import shape_loops as _cl_loops, _area as _cl_area
    cdwg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", cat_["drawing"])
    st_ = cat_["strip"]
    s_t = st_["thickness"]
    rail_top = lfa["z"][1]
    big = lambda sid, k=1.0, tol=0.05: max(_cl_loops(cdwg, sid, k, tol), key=lambda lp: abs(_cl_area(lp)))
    sf0 = big("StripFront")
    ks_ = st_["length"] / (max(q[0] for q in sf0) - min(q[0] for q in sf0))       # mm per unit
    sf = big("StripFront", ks_)
    stop = big("StripTop", ks_)
    pin_top = big("PinTop", ks_)
    pxu = (min(q[0] for q in pin_top) + max(q[0] for q in pin_top)) / 2.0         # the pin, in units
    ytop_u = loop_span(stop, pxu)[0]                                             # the line, at the pin
    yrail_u = min(q[1] for q in big("RailFront", ks_))                           # the rail's top
    sy1 = lfa["y"][0] - st_["gap"]                     # the strip's back face on the line
    mmx = lambda u: catch_x + (u - pxu) * ks_          # drawing x -> machine x
    def strip_at(d):
        """The strip at d mm from the pin: its front face's y (bent along the top view), top, bottom."""
        u = pxu + d / ks_
        up = min(max(u, min(q[0] for q in stop) + 0.01), max(q[0] for q in stop) - 0.01)   # within the top view's ends
        fwd = (loop_span(stop, up)[0] - ytop_u) * ks_
        y0, y1 = loop_span(sf, u)
        return sy1 - s_t - fwd, min(rail_top - (y0 - yrail_u) * ks_, st_["top_clip"]), max(rail_top - (y1 - yrail_u) * ks_, 0.3)
    xs_u = [q[0] for q in sf]
    d_lo, d_hi = (min(xs_u) - pxu) * ks_ + 0.02, (max(xs_u) - pxu) * ks_ - 0.02
    piv = st_["pivot_dx"]
    pvx = catch_x + piv
    pvy = sy1 - s_t / 2.0
    # its fixed part, from pivot_dx on, its tab screwed through its slot onto the bar above
    z_strip = len(mb.verts)
    tab_u = [q[0] for q in sf if (q[0] - pxu) * ks_ > piv and loop_span(sf, q[0]) and (yrail_u - loop_span(sf, q[0])[0]) * ks_ > 1.5]
    tab_d = [(min(tab_u) - pxu) * ks_, (max(tab_u) - pxu) * ks_] if tab_u else []
    fixed_d = sorted(set([piv + 0.2, piv + 2.0, d_hi - 2.5, d_hi - 1.0, d_hi] +
                         [d + e for d in tab_d for e in (-0.15, 0.15)] + [piv + 4.0 * k for k in range(1, 4)]))
    rows = [strip_at(d) for d in fixed_d]
    # (its own material, though the carriage's node holds it: "Color by part" colours it as the
    # catch, and hiding the frame keeps it; js/scene/teachScene.js, js/app/stage.js)
    bent_band(mb, [(catch_x + d, r[0]) for d, r in zip(fixed_d, rows)], [r[1] for r in rows], [r[2] for r in rows], s_t, "steel_strip")
    sx_ = catch_x + st_["screw_dx"]
    syf = strip_at(st_["screw_dx"])[0]
    mb.prism([(sx_ + u, st_["screw_z"] + w) for u, w in geom.circle(1.4, 8)], "XZ", syf - 0.6, syf + 0.01, "steel_strip", smooth=True)
    czones.append(bl.zone(mb, z_strip, "part.detentCatch"))
    # the nut (K. Badur's sheet 4, Pos. 49): a brass cylinder round the lead screw, with a collar
    # at its left end, and three guide pins pressed in from outside, 120 deg apart, each riding
    # in the screw's groove; a bracket from the floor plate's back edge carries it
    nt_ = ls["nut"]
    nx0, nx1, ny, nz = X[0] + nt_["x"][0], X[0] + nt_["x"][1], ls["y"], ls["z"]
    bore = ls["radius"] + 0.2
    z_nut = len(mb.verts)
    ring_o = [(ny + u, nz + w) for u, w in geom.circle(nt_["radius"], 32)]
    ring_i = [(ny + u, nz + w) for u, w in geom.circle(bore, 32)]
    # (the nut and its bracket in materials of their own, as the strip's fixed part: its own
    # colour, and kept when the frame is hidden, since it drives the carriage)
    mb.prism_holes(ring_o, [ring_i], "YZ", nx0, nx1, "brass_nut")
    co_ = nt_["collar"]
    mb.prism_holes([(ny + u, nz + w) for u, w in geom.circle(co_["radius"], 32)], [ring_i], "YZ", nx0 - co_["length"], nx0 + 0.01, "brass_nut")
    bx0_, bx1_ = X[0] + nt_["bracket_x"][0], X[0] + nt_["bracket_x"][1]
    mb.prism(geom.rect(bx0_, fy1_ - 0.5, bx1_, ny), "XY", nz + nt_["radius"] - 0.5, fz1_ - 0.1, "brass_nut")   # 0.1 under the floor plate's top: no shared face
    # the pins: the groove's middle passes the top (90 deg) at the nut's middle (the screw's
    # phase, above), and an angle a further round at lead x a / 360 further along
    pcx = (nx0 + nx1) / 2.0
    tip_r = ls["radius"] - ls["groove"]["depth"] + nt_["tip_clear"]
    for k in range(nt_["pins"]):
        a_deg = 30.0 + 360.0 * k / nt_["pins"]          # none at the top, under the bracket
        px_ = pcx + pitch_x * (a_deg - 90.0) / 360.0
        if px_ > pcx + pitch_x / 2.0:
            px_ -= pitch_x
        n0 = len(mb.verts)
        mb.prism([(px_ + u, w) for u, w in geom.circle(nt_["pin_radius"], 10)], "XY", tip_r, nt_["radius"] + 0.4, "brass_nut_pin", smooth=True)
        # turn it from pointing up (+z) to pointing out at a_deg in the screw's section
        ca, sa = math.cos(math.radians(a_deg - 90.0)), math.sin(math.radians(a_deg - 90.0))
        mb.verts[n0:] = [(vx, ny - vz * sa, nz + vz * ca) for vx, vy, vz in mb.verts[n0:]]
    czones.append(bl.zone(mb, z_nut, "part.leadNut"))
    x_pl = p.v(G + "setting.rack_pitch_line_x")
    pm_ = p.v(G + "setting.pinion_module")
    pin_g = geom.GearSpec(p.v(G + "setting.pinion_teeth"), pm_)
    py = p.v(G + "setting.pinion_y")
    z_plate = p.v(M2 + "knob_plate_z")
    for j in range(C):
        x = X[j]
        rb0, rb1 = p.v(M2 + "carriage_rear")["bearing_y"]
        z0_ = len(mb.verts)
        mb.prism(geom.rect(x - 4, rb0, x + 4, rb1), "XY", fr["carriage_runners"]["rear"]["z"][1], zd, "brass_satin")
        mb.prism(geom.circle(5, 24), "XZ", rb0, rb1, "brass_satin", smooth=True, offset=(x, 0, zd))
        czones.append(bl.zone(mb, z0_, "part.rearBearings"))
    carriage = mb.build("pm.carriage", col)
    bl.set_zones(carriage, czones + [rear_zone, bar_zone])
    bl.set_motion(carriage, "translate", (1, 0, 0), "Carriage (pars mobilis)", "Schlitten (pars mobilis)", unit="mm")
    bl.parent(carriage, root)

    # the detent catch's free part (all steel, as K. Badur's are: only the rail's inserts are brass; it can only be released by hand, before the lead screw is
    # turned): the strip from its free end to pivot_dx, bent along the drawing's top view; at its
    # free end the cross-shaped base riveted to its front, the pin through it into its pit (a cone
    # at its end, inside the pit's ball shape), and the hook on top of the base, a bar of upright
    # rectangular section, forward and round to the left. The animator pulls it forward about
    # pivot_dx before a shift and lets go after (js/scene/m2Pose.js catchAngle). Built in its
    # node's frame, the origin at the pivot.
    mb = MeshBuilder()
    free_d = [d_lo + (-5.0 - d_lo) * k / 6 for k in range(7)] + [-4.0, -2.5, -1.0, 0.5, 2.5, 4.5] + \
             [6.0 + 3.6 * k for k in range(1, 11)] + [55.0, 70.0, 82.0, 85.0, 87.5, piv]
    rows = [strip_at(d) for d in free_d]
    bent_band(mb, [(catch_x + d - pvx, r[0] - pvy) for d, r in zip(free_d, rows)], [r[1] for r in rows], [r[2] for r in rows], s_t, "steel")
    ox = catch_x - pvx                                  # the pin, in the node's frame
    sy0p = sy1 - s_t - pvy                              # the strip's front face at the pin
    zf = lambda yu: rail_top - (yu - yrail_u) * ks_     # front view y -> height
    # the cross-shaped base: the drawing's front-view +, as deep as its top view shows it
    ct_ = big("CrossTop", ks_)
    cdep = (max(q[1] for q in ct_) - min(q[1] for q in ct_)) * ks_
    cf_ = big("CrossFront", ks_)
    mb.prism([(mmx(u) - pvx, max(zf(v), 0.3)) for u, v in cf_], "XZ", sy0p - cdep, sy0p + 0.01, "steel")
    for rid in ("CrossRivetTop", "CrossRivetBottom"):
        rv = big(rid, ks_, 0.15)
        mb.prism([(mmx(u) - pvx, zf(v)) for u, v in rv], "XZ", sy0p - cdep - 0.4, sy0p - cdep + 0.01, "steel", smooth=True)
    # the pin: from inside the base, through the strip, to the rail's face, its end a cone
    pr_ = cat_["pin"]["radius"]
    pit_c = rail_top - cat_["pit"]["z_depth"] + cat_["pit"]["width"] / 2.0   # the pit's ball centre height
    face = lfa["y"][0] - pvy
    mb.prism([(ox + u, pit_c + w) for u, w in geom.circle(pr_, 12)], "XZ", sy0p - cdep / 2.0, face + 0.1, "steel", smooth=True)
    n0 = len(mb.verts)
    lathe(mb, [(0.0, 0.1), (pr_, 0.1), (0.12, 0.1 + (pr_ - 0.12)), (0.0, 0.1 + pr_)], "steel", (0.0, 0.0, 0.0), 12)
    mb.verts[n0:] = [(ox + vx, face + vz, pit_c - vy) for vx, vy, vz in mb.verts[n0:]]
    # the hook: the drawing's top-view outline at the front view's height, on a stem on the base
    hf_ = big("HookFront", ks_)
    hz1 = zf(min(q[1] for q in hf_))                    # its top
    hook_top = big("HookTop", ks_, 0.12)
    hz0 = zf(loop_span(hf_, min(q[0] for q in hf_) + 1.0 / ks_)[1])   # its bottom, at its left end
    ymm = lambda v: sy1 - (v - ytop_u) * ks_ - pvy
    mb.prism_holes([(mmx(u) - pvx, ymm(v)) for u, v in hook_top], [], "XY", hz0, hz1, "steel")
    stem_x = [mmx(u) - pvx for u, v in hf_ if zf(v) < hz0 - 0.1]
    if stem_x:
        mb.prism(geom.rect(min(stem_x), sy0p - cdep + 0.3, max(stem_x), sy0p - 0.3), "XY", rail_top - 0.01, hz0 + 0.01, "steel")
    catch = mb.build("pm.carriage_catch", col, (pvx, pvy, 0.0))
    bl.set_motion(catch, "rotate", (0, 0, 1), "Carriage detent catch (pulled out of its pit by hand before a shift)", "Schlittenrastung (vor dem Verschieben von Hand ausgerastet)")
    bl.parent(catch, carriage)

    # front panel (hideable)
    pnl0, pnl1 = p.v(M2 + "carriage_front_panel_y")
    pz0, pz1 = p.v(M2 + "carriage_front_panel_z")
    crank_drum = p.v(M2 + "magna_rota_center")["drum"]
    mx, mz = X[crank_drum], zd   # the crank turns drum 4 directly
    mb = MeshBuilder()
    # full height to the step (lower top from xt), then only the upper part (it passes over
    # the frame's right end)
    fw = p.v(M2 + "carriage_front_wall")
    ws_, wz_ = cx0 + fw["x0_dx"], fw["top_z"]
    for r0 in (geom.rect(cx0, pz0, xt, mz - 4.0), geom.rect(cx0, mz + 4.0, ws_, pz1), geom.rect(ws_, mz + 4.0, xt, wz_ - fw["thickness"]),
               geom.rect(cx0, mz - 4.0, mx - 4.0, mz + 4.0), geom.rect(mx + 4.0, mz - 4.0, xt, mz + 4.0),
               geom.rect(xt, pz0, xs, zt - 2.0), geom.rect(xs, zn, xr, zt - 2.0)):
        mb.prism(r0, "XZ", pnl0, pnl1, "brass_polished")
    # the moulded frames on the front (the owner's schematic): left of the Magna Rota, right of it
    # to the counter's section, and round the counter section's L-shaped front
    rf = p.v(M2 + "ripple_frame")
    mrad_f = p.v(M2 + "magna_rota_radius") + rf["magna_rota_gap"]
    for outline in ([(ws_, pz0), (mx - mrad_f, pz0), (mx - mrad_f, wz_), (ws_, wz_)],
                    [(mx + mrad_f, pz0), (xt, pz0), (xt, wz_), (mx + mrad_f, wz_)],
                    [(xt, pz0), (xs, pz0), (xs, zn), (xr, zn), (xr, zt), (xt, zt)]):
        # counter-clockwise seen from the front (x right, z up)
        ripple_frame(mb, outline, True, 3, rf["ridge_width"], rf["ridge_height"], rf["samples"], rf["base"], "XZ", pnl0, "brass_polished")
    # the Magna Rota's spring detent ("federnde Raste" behind the disc, K. Badur 2026-11-25): a leaf
    # with a V tip against the rear steel plate's rim, on a stud in the front panel; drawn just
    # clear of the rim (the model does not bend it)
    mrad_ = p.v(M2 + "magna_rota_radius")
    py0, py1 = p.v(M2 + "magna_rota_plates")["y"][-1]
    tip = mrad_ + 0.15
    panel = static(mb.build("pm.carriage_panel", col))
    bl.parent(panel, carriage)
    mb = MeshBuilder()
    # its stud stands in the gap between the plate's rim and the moulded frame (the owner: not on
    # the frame), the leaf running down from it to the tip
    sx_, sz_ = 60.3, 9.5
    leaf = [(sx_ + 0.4, sz_ - 0.6), (sx_ - 0.4, sz_ + 0.6), (tip + 1.0, 1.0), (tip, 0.0), (tip + 1.0, -0.4)]
    mb.prism([(mx + u, mz + w) for u, w in leaf], "XZ", py0 + 0.2, py1 - 0.2, "steel")
    mb.prism([(mx + sx_ + u, mz + sz_ + w) for u, w in geom.circle(1.1, 16)], "XZ", py0 + 0.1, pnl0 + 0.5, "brass_satin", smooth=True)
    mdet = static(mb.build("pm.magna_rota_detent", col))
    bl.parent(mdet, carriage)

    # drive chain phases
    Lv = [(X[j] + dxL, zL) for j in range(C)]
    D = [(X[j], zd) for j in range(C)]
    cdl = math.hypot(Lv[0][0] - D[0][0], Lv[0][1] - D[0][1])
    zg = p.v(M1 + "drive_gear_teeth")
    dg = geom.GearSpec(zg, cdl / zg, p.v(M1 + "drive_gear_thickness_factor"),
                       (p.v(M1 + "drive_gear_tip_diameter") - cdl) / 2.0 / (cdl / zg))  # pitch diameter = centre distance
    drum_first, lever_first = [0.0] * C, [0.0] * C
    drum_first[0] = ang(Lv[0][0] - D[0][0], Lv[0][1] - D[0][1])
    for j in range(C):
        lever_first[j] = mesh_phase(drum_first[j], zg, D[j], Lv[j], zg)
        if j + 1 < C:
            drum_first[j + 1] = mesh_phase(lever_first[j], zg, Lv[j], D[j + 1], zg)

    first = p.v(G + "drum.rib_first_angle")
    rib_pitch = p.v("pars_mobilis.drum.rib_pitch")
    sq = 3.0
    # Each lever's Zweihorn is one part (BADUR2026 Pos. 21, Abb. II 9 't'): a hub round the lever
    # shaft and two horns, the adding horn at local 180 deg (pointing the other way: the model
    # mirrors the solve about the vertical through the lever, and m2Pose.js negates the angles)
    # and the subtracting horn the lever's spread further on. The spreads come from the
    # simulator (params/lever-phases.json, `pnpm phases`): 82 deg on every lever of the
    # original's set, 127 down to 43 deg across the ripple set's levers, units first.
    with open(os.path.join(params.MACHINE_DIR, "params", "lever-phases.json"), encoding="utf-8") as f:
        lever_phases = json.load(f)

    def spread(mode, j):
        ph = lever_phases[mode][j]
        return (ph["add"] - ph["sub"]) % 360.0

    lever_r = cp["lever_shaft_radius"]
    # The drive row: the drum's gear (on a sleeve in front of the drum, sliding with it) has its
    # front face at drum_gear_y_at_9 at setting 9 and is 28.35 mm further back at setting 0;
    # the long gears on the lever shafts cover that travel.
    dgw = dr["drum_gear_width"]
    g_lo = dr["drum_gear_y_at_9"] - kin.drum_front_y(9)   # in the drum's frame (front face = 0)
    sleeve_r, shaft_front = dr["drum_sleeve_radius"], dr["shaft_front_y"]
    sh = p.v(M2 + "setting_head")
    lg = p.v(M2 + "large_gears")
    lgy0, lgy1 = lg["y"]
    big_levers = {lg["lever_shafts"]["A"]: "a", lg["lever_shafts"]["C"]: "c"}
    for j in range(C):
        x = X[j]
        mb = MeshBuilder()
        # The drum axis, a round shaft (Abb. II 9) from the bearing bar to the rear bearing
        # (y 74-78); the drum and the axis's head slide along it, and the drum is turned by its
        # own gear in the drive row. The crank's drum shaft reaches forward through the large
        # gear B and the front panel to the Magna Rota.
        y_front = p.v(M2 + "magna_rota_plates")["y"][-1][1] + 0.1 if j == crank_drum else shaft_front
        mb.prism(geom.circle(sq, 32), "XZ", y_front, p.v(M2 + "carriage_rear")["drum_shaft_back"], "steel", smooth=True)
        shaft = mb.build(f"pm.drum_shaft.{j}", col, (x, 0, zd))
        bl.set_motion(shaft, "rotate", (0, 1, 0), f"Drum shaft {j} with drive gear", f"Staffelwalzenwelle {j}")
        bl.parent(shaft, carriage)

        mb = MeshBuilder()
        mb.prism(geom.circle(drum_gear.rf, 64), "XZ", 0, L, "brass_polished", smooth=True)
        # the bore ends inside the front flange and the boss, not 0.01 mm from the core's end
        # faces, where the two would flicker (A2-14)
        mb.prism(geom.circle(sq + 0.4, 32), "XZ", -0.5, L + 0.5, "steel_dark", smooth=True)
        for kk in range(1, 10):
            # mirrored about the vertical: the drum turns the other way in the model (m2Pose.js)
            tooth = geom.tooth_polygon(drum_gear, 180.0 - (first + (kk - 1) * rib_pitch), root_r=drum_gear.rf - 0.3)
            mb.prism(tooth, "XZ", 0.0, kk * step, "brass_polished")   # all ribs start at the front face (Abb. II 1)
        mb.prism(geom.circle(9.0, 40), "XZ", -4.0, -3.0, "brass_satin", smooth=True)
        mb.prism(geom.circle(7.0, 40), "XZ", -3.0, -1.0, "brass_satin", smooth=True)
        mb.prism(geom.circle(9.0, 40), "XZ", -1.0, 0.0, "brass_satin", smooth=True)
        boss = p.v(G + "drum.boss")
        mb.prism(geom.circle(boss["diameter"] / 2.0, 40), "XZ", L - 0.01, L + boss["length"], "brass_polished", smooth=True)
        # the sleeve forward to the drum's gear in the drive row (it ends inside the flange)
        mb.prism(geom.circle(sleeve_r, 32), "XZ", g_lo + dgw - 0.5, -3.5, "brass_satin", smooth=True)
        z0_ = len(mb.verts)
        mb.prism(geom.gear_outline(dg, drum_first[j]), "XZ", g_lo, g_lo + dgw, "steel_dark")
        dzone = bl.zone(mb, z0_, "part.drumGear")
        drum = mb.build(f"pm.drum.{j}", col, (x, 0, zd))
        bl.set_zones(drum, [dzone])
        drum["core_radius_mm"], drum["rib_tip_radius_mm"] = drum_gear.rf, drum_gear.ra
        bl.set_motion(drum, "translate", (0, 1, 0), f"Stepped drum {j}", f"Staffelwalze {j}", unit="mm")
        bl.parent(drum, shaft)

        # The head of the drum axis (Abb. II 9 'v'): a sleeve sliding with the drum, in front of
        # its gear, with an upright wall whose top carries the rack teeth (pointing right, to
        # the knob's pinion). It slides along the drum axis and does not turn.
        mb = MeshBuilder()
        rack_c = kin.rack_centres()
        v_lo, v_hi = min(rack_c) - kin.rack_pitch / 2.0 - 1.5, g_lo - sh["gap_to_drum_gear"]
        tz0, tz1 = sh["teeth_z"][0] - zd, sh["teeth_z"][1] - zd
        mb.prism(geom.circle(sh["sleeve_radius"], 32), "XZ", v_lo, v_hi, "brass_satin", smooth=True)
        mb.prism(geom.rect(sh["wall_x0"], 0.0, x_pl - 1.25 * pm_ - 0.2, tz1), "XZ", v_lo, v_hi, "brass_satin")
        for poly in geom.rack_teeth(x_pl, pm_, rack_c, back_u=sh["wall_x0"]):
            mb.prism(poly, "XY", tz0, tz1, "brass_satin")
        rack = mb.build(f"pm.setting_rack.{j}", col, (x, 0, zd))
        bl.set_motion(rack, "translate", (0, 1, 0), f"Setting rack {j}", f"Einstellzahnstange {j}", unit="mm")
        bl.parent(rack, carriage)

        px = x + x_pl + pin_g.rp
        mb = MeshBuilder()
        mb.prism(geom.gear_outline(pin_g, 0.0), "XY", sh["teeth_z"][0], sh["teeth_z"][1], "steel_dark")
        kzones = [bl.zone(mb, 0, "part.settingPinion")]
        # The finger lever (Lehmann's 'Fingerhebel', NL183/465 p. 23), one black steel part: a body
        # on the axle, a flat pointer arm with a pointed tip and a pin under it that stands in the
        # hole beside the set digit, and the strip bent up from the body into a C, open towards
        # the pointer, by which the lever is lifted and turned (the lift is not animated). Built
        # pointing to -y, then turned to point at 0 (angle_deg).
        hd_ = p.v(M2 + "setting_handle")
        pt_, pl_, dk_ = hd_["pointer"], hd_["plate"], hd_["disc"]
        a0_ = hd_["angle_deg"]
        n_lever = len(mb.verts)
        tl_, tz_ = pt_["tail_half"], z_plate + 2.05 + pt_["tail_height"]
        mb.prism(geom.rect(-tl_, -tl_, tl_, tl_), "XY", z_plate + 2.05, tz_, "steel_dark")
        mb.prism(geom.pointer_outline(tl_ - 0.5, pt_["tip_r"], pt_["width"], -90.0), "XY", z_plate + 2.05, z_plate + 2.05 + pt_["thickness"], "steel_dark")  # not flush with the plate
        mb.prism(geom.circle(pt_["pin_radius"], 10), "XY", z_plate + 2.1 - pt_["pin_length"], z_plate + 2.1, "steel_dark", smooth=True, offset=(0.0, -pt_["pin_r"], 0.0))
        rc_, (th_, wd_) = hd_["radius"], hd_["strip"]
        cz_ = tz_ + rc_ + th_ / 2.0 - 0.3                    # the C's foot sits just in the body's top
        g0_, g1_ = hd_["gap_deg"]                            # the gap, in degrees from the pointer's way, up positive
        arc_ = [g1_ + (360.0 - (g1_ - g0_)) * i / 32 for i in range(33)]
        # in the YZ plane: u is y, and the pointer points to -y
        c_out = [(-math.cos(math.radians(a)) * (rc_ + th_ / 2.0), cz_ + math.sin(math.radians(a)) * (rc_ + th_ / 2.0)) for a in arc_]
        c_in = [(-math.cos(math.radians(a)) * (rc_ - th_ / 2.0), cz_ + math.sin(math.radians(a)) * (rc_ - th_ / 2.0)) for a in reversed(arc_)]
        mb.prism(c_out + c_in, "YZ", -wd_ / 2.0, wd_ / 2.0, "steel")
        rot_ = math.radians(a0_ + 90.0)
        cr_, sr_ = math.cos(rot_), math.sin(rot_)
        mb.verts[n_lever:] = [(vx * cr_ - vy * sr_, vx * sr_ + vy * cr_, vz) for vx, vy, vz in mb.verts[n_lever:]]
        lever_zone = bl.zone(mb, n_lever, "part.fingerLever")
        # the axle rises inside the C to a flat, wide, knurled bronze nut, bevelled top and
        # bottom, just under the C's centre (photos)
        nut_ = hd_["nut"]
        nz1 = cz_ - nut_["below_centre"]
        nz0 = nz1 - nut_["height"]
        mb.prism(geom.circle(1.5, 16), "XY", sh["teeth_z"][0] + 0.5, nz0 + 0.2, "steel", smooth=True)
        kn, nr_, bv_ = nut_["knurls"], nut_["radius"], nut_["bevel"]
        knurl = [geom._polar(nr_ + (0.25 if i % 2 else 0.0), 360.0 * i / (2 * kn)) for i in range(2 * kn)]
        mb.prism(knurl, "XY", nz0 + bv_, nz1 - bv_, "bronze")
        lathe(mb, [(0.0, nz0), (nr_ - bv_, nz0), (nr_ + 0.1, nz0 + bv_), (nr_ + 0.1, nz1 - bv_), (nr_ - bv_, nz1), (0.0, nz1)], "bronze", (0.0, 0.0, 0.0), 24)
        # the digit disc under the plate (Lehmann's 'Ziffernscheibe', p. 35), clamped to the axle:
        # digit s lies where the knob set to s brings it under the window, upright to a reader in
        # front; a tab on its rim meets the hidden stop at 0 and at 9
        # white, like the result discs' bands, so that the digit in the window stands out from
        # the plate's; a gap below the plate shows that these are two plates
        dz1 = z_plate - dk_["gap"]
        dz0 = dz1 - dk_["thickness"]
        kzones += [lever_zone]
        dial = mb.build(f"pm.setting_dial.{j}", col, (px, py, 0))
        bl.set_zones(dial, kzones)
        a0r = math.radians(a0_)
        bl.set_anchors(dial, "pointer_tip", [(pt_["tip_r"] * math.cos(a0r), pt_["tip_r"] * math.sin(a0r), z_plate + 2.6)])
        bl.set_motion(dial, "rotate", (0, 0, 1), f"Setting knob {j}", f"Stellgriff {j}")
        # the digit disc: a part of its own, fixed to the knob (a child that turns with it), so
        # that taking the machine apart lifts it less than the plate above it (the owner,
        # 2026-12-04: it rose above the plate with the knob)
        mb = MeshBuilder()
        # brass inside, under the pin's holes (which then look dark, as on the photos), white outside
        wr_ = pl_["window_r"][0] - 0.2
        mb.prism(geom.circle(wr_, 16), "XY", dz0, dz1, "brass_satin", smooth=True)
        mb.prism_holes(geom.circle(dk_["radius"], 32), [geom.circle(wr_, 16)], "XY", dz0, dz1, "enamel_white")
        mb.prism(geom.radial_bar(dk_["radius"] - 0.5, dk_["tab_r"], 2.0 * dk_["tab_half_width"], a0_), "XY", dz0 + 0.1, dz1 - 0.1, "brass_satin")  # inside the white ring's faces (A2-14)
        wg = []
        for s_ in range(10):
            ph = math.radians(90.0 + kin.dial_step * s_)
            ur, ut = (math.cos(ph), math.sin(ph)), (math.sin(ph), -math.cos(ph))
            gx, gy = dk_["glyph_r"] * ur[0], dk_["glyph_r"] * ur[1]
            wg.append((gx, gy, dz1 + 0.15))
            glyph_into(mb, str(s_), dl["setting_glyph_size"] * dfac, dfont, bl.frame_matrix((gx, gy, dz1 + 0.05), (ut[0], ut[1], 0), (ur[0], ur[1], 0)), "ink_black")   # flat: read from above only
        disc = static(mb.build(f"pm.setting_disc.{j}", col, (px, py, 0)))
        bl.set_zones(disc, [bl.zone(mb, 0, "part.digitDisc")])
        bl.set_anchors(dial, "window_glyphs", wg)   # on the knob, which turns them
        bl.parent(disc, dial)       # before the knob joins the carriage (parent keeps world positions)
        bl.parent(dial, carriage)

        # the cover plate round the knob (p. 53, detail A): digits clockwise from just right of
        # the window, a hole beside each for the lever's pin, the window in the middle of the blank
        # between 9 and 0 (at the back); it lies in a round hole of the carriage's cover, flush with it
        mb = MeshBuilder()
        holes_, pg, eng = [], [], []
        wr0, wr1 = pl_["window_r"]
        hw_ = pl_["window_half_width"]
        holes_.append([(-hw_, wr0), (hw_, wr0), (hw_, wr1), (-hw_, wr1)])
        for s_ in range(10):
            a = math.radians(a0_ - kin.dial_step * s_)   # clockwise, as the knob turns
            holes_.append([(u + pt_["pin_r"] * math.cos(a), w + pt_["pin_r"] * math.sin(a)) for u, w in geom.circle(pl_["hole_radius"], 10)])
            gx, gy = dl["setting_glyph_r"] * math.cos(a), dl["setting_glyph_r"] * math.sin(a)
            pg.append((gx, gy, z_plate + 2.25))
            eng.append((str(s_), dl["setting_glyph_size"] * dfac * dl["setting_plate_glyph_scale"], (gx, gy), (1.0, 0.0), "ink_black"))
        engraved_plate(mb, geom.circle(dl["setting_plate_r"], 72), holes_, z_plate, z_plate + 2.0, "brass_satin", eng, edepth, dfont)
        plate = static(mb.build(f"pm.setting_plate.{j}", col, (px, py, 0)))
        bl.set_anchors(plate, "glyph_anchors", pg)
        bl.set_anchors(plate, "window", [(0.0, (wr0 + wr1) / 2.0, z_plate)])
        bl.parent(plate, carriage)
        # the stop (p. 38), hidden under the cover: a lug hanging from the cover's underside into
        # the blank, which the disc's tab meets at 0 and at 9
        mb = MeshBuilder()
        mb.prism(geom.stop_lug(hd_["stop_r"][0], hd_["stop_r"][1], a0_, a0_ + 360.0 - kin.dial_step * 9, dk_["tab_half_width"] + 0.15), "XY", dz0, z_plate, "brass_satin")
        stop = static(mb.build(f"pm.setting_stop.{j}", col, (px, py, 0)))
        bl.parent(stop, carriage)

        lx, lz = Lv[j]
        mb = MeshBuilder()
        # from the bearing bar (or the large gear A or C in front of it) to the rear wall
        y_front = lgy0 + 0.2 if j in big_levers else shaft_front
        mb.prism(geom.circle(lever_r, 16), "XZ", y_front, wall0 - 0.3, "steel", smooth=True)
        z0_ = len(mb.verts)
        mb.prism(geom.gear_outline(dg, lever_first[j]), "XZ", gy0, gy1, "steel_dark")   # the long drive gear
        lzone = bl.zone(mb, z0_, "part.longGear")
        lever = mb.build(f"pm.lever.{j}", col, (lx, 0, lz))
        bl.set_zones(lever, [lzone])
        bl.set_motion(lever, "rotate", (0, 1, 0), f"Carry lever shaft {j}", f"Zweihornwelle {j}")
        bl.parent(lever, carriage)
        for name, key, mode, (ay0, ay1), le, ld in (
                (f"pm.zweihorn.{j}", "zweihorn", "simultaneous", cp["zweihorn"], f"Zweihorn {j}", f"Zweihorn {j}"),
                (f"pm.zweihorn_r.{j}", "ripple_zweihorn", "ripple", cp["ripple_zweihorn"],
                 f"Zweihorn {j} (ripple set)", f"Zweihorn {j} (Staffelsatz)")):
            mb = MeshBuilder()
            mb.prism_holes(carry.zweihorn_part(p, spread(mode, j), key), [geom.circle(lever_r + 0.15, 16)], "XZ", ay0, ay1, "steel_dark")
            horn = mb.build(name, col, (lx, 0, lz))
            bl.set_motion(horn, "rotate", (0, 1, 0), le, ld)
            bl.parent(horn, carriage)

    # The 17th shaft of the drive row, half a place right of the units drum at the levers'
    # height: its long gear meshes the units drum's gear; it will drive the revolution counter.
    P17 = (X[0] - dxL, zL)
    mb = MeshBuilder()
    mb.prism(geom.circle(1.5, 16), "XZ", shaft_front, dr["counter_shaft_back_y"], "steel", smooth=True)
    mb.prism(geom.gear_outline(dg, mesh_phase(drum_first[0], zg, D[0], P17, zg)), "XZ", gy0, gy1, "steel_dark")
    # its single tooth, which steps the counter's star wheel K once a turn (lib/counter_train.py)
    hub_, tooth_ = counter_train.driver_tooth(p)
    dy_ = p.v(M2 + "counter_train")["driver"]["y"]
    mb.prism(carry.star_union([hub_, tooth_]), "XZ", dy_[0], dy_[1], "steel_dark")   # one outline: no faces inside faces
    cshaft = mb.build("pm.counter_shaft", col, (P17[0], 0, P17[1]))
    bl.set_motion(cshaft, "rotate", (0, 1, 0), "Counter drive shaft (the 17th of the drive row)",
                  "Antriebswelle des Umdrehungszählers (die 17. der Antriebsreihe)")
    bl.parent(cshaft, carriage)

    # The three large gears behind the Magna Rota: B on the crank's drum shaft, A and C on two
    # lever shafts 2.5 places either side; each with three spokes.
    lc = Lv[lg["lever_shafts"]["C"]]
    cdb = math.hypot(lc[0] - D[crank_drum][0], lc[1] - D[crank_drum][1])   # 91.455 (A is as far on the other side)
    big = geom.GearSpec(lg["teeth"], cdb / lg["teeth"], 0.95)

    def spoked_gear(first_deg):
        m_ = MeshBuilder()
        r1, r0 = big.rf - lg["rim_width"], lg["hub_radius"]
        holes = []
        for s in range(lg["spokes"]):
            a0, a1 = 360.0 / lg["spokes"] * s, 360.0 / lg["spokes"] * (s + 1)
            d1 = math.degrees(math.asin(lg["spoke_width"] / 2.0 / r1))
            d0 = math.degrees(math.asin(min(0.95, lg["spoke_width"] / 2.0 / r0)))
            outer = [(r1, a0 + d1 + (a1 - a0 - 2 * d1) * i / 24) for i in range(25)]
            inner = [(r0 + 2.0, a1 - d0 - (a1 - a0 - 2 * d0) * i / 12) for i in range(13)]
            holes.append([(r * math.cos(math.radians(a)), r * math.sin(math.radians(a))) for r, a in outer + inner])
        m_.prism_holes(geom.gear_outline(big, first_deg, samples=4, root_samples=2), holes, "XZ", lgy0, lgy1, "brass_satin")
        m_.prism(geom.circle(r0, 32), "XZ", lgy1, lgy1 + 0.3, "brass_polished", smooth=True)   # boss on the back
        return m_

    for key, centre, first_deg, sign_en, sign_de in (
            ("b", D[crank_drum], 0.0, "on the crank's axis, turns drum 4", "auf der Kurbelachse, dreht Walze 4"),
            ("a", Lv[lg["lever_shafts"]["A"]], mesh_phase(0.0, big.z, D[crank_drum], Lv[lg["lever_shafts"]["A"]], big.z),
             "on carry lever shaft 6", "auf der Welle des Übertragshebels 6"),
            ("c", Lv[lg["lever_shafts"]["C"]], mesh_phase(0.0, big.z, D[crank_drum], Lv[lg["lever_shafts"]["C"]], big.z),
             "on carry lever shaft 1", "auf der Welle des Übertragshebels 1")):
        g = spoked_gear(first_deg).build(f"pm.large_gear_{key}", col, (centre[0], 0, centre[1]))
        bl.set_motion(g, "rotate", (0, 1, 0), f"Large gear {key.upper()} ({sign_en})", f"Großes Zahnrad {key.upper()} ({sign_de})")
        bl.parent(g, carriage)

    # Magna Rota: three plates of the owner's drawing (design/drawings/magna-rota.svg), fixed to
    # the crank and turning with it: the pierced brass plate in front, two steel plates behind.
    from lib.svgplate import _area as _svg_area, plate_frame, read_plate, shape_loops
    mr_cfg = p.v(M2 + "magna_rota_plates")
    mrad = p.v(M2 + "magna_rota_radius")
    # the owner's drawing of the crank and the bolts (design/drawings/magna-rota-details.svg): its
    # front view gives outlines (x right, y down), its side view depths (x to the front, from the
    # brass plate's front face); one scale, from the plate's measured diameter
    mc = p.v(M2 + "magna_rota_crank")
    dwg = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", mc["drawing"])
    s_, cx_, cy_ = plate_frame(dwg, mc["front_ref"], 2.0 * mrad)
    yf_ = mr_cfg["y"][0][0]                                  # the brass plate's front face

    def depth(xd):
        """y of a side-view x (in front of the plates)."""
        return yf_ - (xd - mc["side_plate_front_x"]) * s_

    drawing = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", mr_cfg["drawing"])
    mb = MeshBuilder()
    for pid, (y0, y1), mat in zip(mr_cfg["ids"], mr_cfg["y"], mr_cfg["materials"]):
        rim, holes = read_plate(drawing, pid, 2.0 * mrad, mr_cfg["tolerance"])
        # the drawing's x right and y up are the machine's x and z, seen from the front
        mb.prism_holes(rim, holes, "XZ", y0, y1, mat)
    # the two bolts holding the plates together, left and right (the owner's drawing): a shank
    # through the plates' holes, a round nut in front with a domed head
    bo = mc["bolts"]
    for sx_ in (-1.0, 1.0):
        bx, bz = sx_ * bo["x"], bo["z"]
        mb.prism([(u + bx, w + bz) for u, w in geom.circle(bo["shank_radius"], 12)], "XZ", yf_ + 0.2, mr_cfg["y"][-1][1] - 0.1, "steel", smooth=True)
        y_nut = depth(bo["nut_front_x"])
        mb.prism([(u + bx, w + bz) for u, w in geom.circle(bo["nut_radius"], 24)], "XZ", y_nut, yf_ + 0.01, "steel", smooth=True)
        yc = depth(bo["head_centre_x"])
        hr = bo["head_radius"]
        n0 = len(mb.verts)
        lathe(mb, [(0.0, -0.3)] + [(hr * math.cos(math.radians(a)), hr * math.sin(math.radians(a))) for a in range(0, 91, 15)], "steel", (0.0, 0.0, 0.0), 20)
        mb.verts[n0:] = [(bx + vx, yc - vz, bz + vy) for vx, vy, vz in mb.verts[n0:]]
        mb.prism([(u + bx, w + bz) for u, w in geom.circle(hr, 20)], "XZ", yc, y_nut + 0.01, "steel", smooth=True)
    mrota = mb.build("pm.magna_rota", col, (mx, 0, mz))
    bl.set_motion(mrota, "rotate", (0, 1, 0), "Magna Rota (turns with the crank)", "Magna Rota (dreht sich mit der Kurbel)")
    bl.parent(mrota, carriage)

    # main crank (the owner's drawing, design/drawings/magna-rota-details.svg): a steel rod across
    # the Magna Rota's face, a boss on the centre, and a turned oak handle with a steel ball on an
    # axis at the rod's lower end, standing out to the front; the plates are held by two bolts.
    # The drawing's front view gives the outlines (x right, y down), its side view the depths
    # (x to the front, from the brass plate's front face); one scale, from the plate's diameter.
    def lathe_y(m_, profile_px, mat, ox, oz, n=32):
        """A turned part on an axis along y at (ox, oz): profile [(r, x)] in side-view units."""
        n0 = len(m_.verts)
        lathe(m_, [(r * s_, (xd - mc["side_plate_front_x"]) * s_) for r, xd in profile_px], mat, (0.0, 0.0, 0.0), n)
        # turned a quarter about x: the lathe's axis (+z) points to the front (-y)
        m_.verts[n0:] = [(ox + vx, yf_ - vz, oz + vy) for vx, vy, vz in m_.verts[n0:]]

    def side_profile(shape_id):
        """The upper half of a side-view outline about the handle's axis, in the outline's own
        order (so a lip that curls back is kept), as [(r, x)] from the axis round to the axis."""
        loop = max(shape_loops(dwg, shape_id, s_, 0.05), key=lambda lp: abs(_svg_area(lp)))
        loop = [q for i, q in enumerate(loop) if i == 0 or q != loop[i - 1]]
        if loop[0] == loop[-1]:
            loop = loop[:-1]
        ay, n = mc["side_axis_y"], len(loop)
        upper = [q[1] <= ay + 1e-6 for q in loop]
        i0 = next(i for i in range(n) if upper[i] and not upper[i - 1])   # where the outline enters the upper half
        chain = []
        for k in range(n):
            q = loop[(i0 + k) % n]
            if not upper[(i0 + k) % n]:
                break
            chain.append((max(0.0, ay - q[1]), q[0]))
        if chain[0][1] > chain[-1][1]:
            chain.reverse()                                   # from the plate to the front
        prof = ([] if chain[0][0] == 0.0 else [(0.0, chain[0][1])]) + chain
        return prof + ([] if prof[-1][0] == 0.0 else [(0.0, prof[-1][1])])

    mb = MeshBuilder()
    mb.prism(geom.circle(3.0, 24), "XZ", depth(mc["centre"]["front_x"]) + 0.5, pnl0 - 2.6, "steel", smooth=True)
    # the rod, centred on the crank's axis (the drawing has it about 0.2 off)
    rl = shape_loops(dwg, mc["rod"], s_, 0.03)
    rod = max(rl, key=lambda lp: abs(_svg_area(lp)))
    rx0, rx1 = min(q[0] for q in rod), max(q[0] for q in rod)
    rcx = (rx0 + rx1) / 2.0
    rod_mm = [((xd - rcx) * s_, -(yd - cy_) * s_) for xd, yd in rod]
    ry0, ry1 = (depth(v) for v in mc["rod_side_x"])
    mb.prism(rod_mm, "XZ", ry1, ry0, "steel")
    cb = mc["centre"]
    mb.prism(geom.circle(cb["radius"], 32), "XZ", depth(cb["front_x"]), ry1 + 0.3, "steel", smooth=True)
    ha = mc["handle_axis"]
    hz = ha["z"]
    mb.prism([(u, w + hz) for u, w in geom.circle(ha["radius"], 32)], "XZ", depth(ha["front_x"]), ry1 + 0.3, "steel", smooth=True)
    mb.prism([(u, w + hz) for u, w in geom.circle(ha["pin_radius"], 24)], "XZ", depth(ha["pin_front_x"]) - 2.0, depth(ha["front_x"]) - 0.01, "steel", smooth=True)   # 2 into the handle's bore
    lathe_y(mb, side_profile(mc["wood"]), "oak_handle", 0.0, hz, 32)
    mb.cylinder_uvs("oak_handle", (0.0, 0.0, hz), (0.0, -1.0, 0.0), 10.0)   # the grain along the handle, not box-projected
    lathe_y(mb, side_profile(mc["ball"]), "brass_polished", 0.0, hz, 20)   # gold, as on the photos
    crank = mb.build("pm.main_crank", col, (mx, 0, mz))
    bl.set_motion(crank, "rotate", (0, 1, 0), "Main crank (one turn = one addition or subtraction)", "Hauptkurbel")
    bl.parent(crank, carriage)

    # =========================================================== casing
    cs = p.v(M2 + "casing")
    # (the oak case is gone for now, the owner 2026-11-26: the machine stands on its four feet;
    # the case will be rebuilt round it later)

    # (no cover over the register, as on the original, the owner 2026-11-26: the digits are read
    # through the window plate, pi.window, which frames each one)

    # carriage cover: top plate on the front panel, under the knob plates (holes for the
    # knob shafts), and end walls hanging from it above the lead screw
    kz0, kz1 = cs["carriage_cover_z"]
    ky0, ky1 = cs["carriage_cover_y"]
    mb = MeshBuilder()
    # round holes for the setting knobs' plates, which lie in them flush with this top, a little
    # clear all round (photos: the plates are in the cover's plane)
    hr_ = dl["setting_plate_r"] + p.v(M2 + "setting_handle")["plate"]["cover_gap"]
    knob_holes = [[(u + X[j] + x_pl + pin_g.rp, w + py) for u, w in geom.circle(hr_, 48)] for j in range(C)]
    fw = p.v(M2 + "carriage_front_wall")
    ws_, wz_, wy1, wt_ = cx0 + fw["x0_dx"], fw["top_z"], fw["y1"], fw["thickness"]
    # the top behind the short front wall (the knobs' part, at the counter's height), and to the
    # wall's left, where it reaches the front
    # knob 0's plate reaches past this top's right edge (xt, the counter's section, as on the
    # original: Badur's photo): that hole becomes a bite out of the edge, and the counter's top
    # has the rest of it
    k0c = (X[0] + x_pl + pin_g.rp, py)
    k0_bite, k0_rest = [], []
    if k0c[0] + hr_ > xt:
        hy0 = math.sqrt(hr_ * hr_ - (xt - k0c[0]) ** 2)
        a0 = math.degrees(math.atan2(hy0, xt - k0c[0]))
        k0_bite = [(k0c[0] + hr_ * math.cos(math.radians(-a0 - (360.0 - 2 * a0) * i / 96)), k0c[1] + hr_ * math.sin(math.radians(-a0 - (360.0 - 2 * a0) * i / 96))) for i in range(97)]
        k0_rest = [(k0c[0] + hr_ * math.cos(math.radians(a0 - 2 * a0 * i / 24)), k0c[1] + hr_ * math.sin(math.radians(a0 - 2 * a0 * i / 24))) for i in range(25)]
        knob_holes = knob_holes[1:]
    mb.prism_holes([(cx0, ky0), (ws_, ky0), (ws_, wy1), (xt, wy1)] + k0_bite + [(xt, ky1), (cx0, ky1)], knob_holes, "XY", kz0, kz1, "brass_polished")
    # the short wall at the front (the owner's schematic and the photo of the original): its top,
    # its back, and its two ends standing on the top; its front is the front panel's upper part
    mb.prism(geom.rect(ws_, ky0, xt, wy1), "XY", wz_ - wt_, wz_, "brass_polished")
    mb.prism(geom.rect(ws_, wy1 - wt_, xt, wy1), "XY", kz0, wz_ - wt_, "brass_polished")
    mb.prism(geom.rect(ws_, pnl1, ws_ + wt_, wy1 - wt_), "XY", kz0, wz_ - wt_, "brass_polished")
    mb.prism(geom.rect(xt - wt_, pnl1, xt, wy1 - wt_), "XY", kz0, wz_ - wt_, "brass_polished")
    # lower top on the right, with a round hole under the counter's ring for the sleeve that
    # turns it (the counter's train below, lib/counter_train.py)
    cdx, cdy = X[0] + cs_["counter_dx"], py + cs_["counter_dy"]
    # (the ring round the counter, out to just beyond its outer numbers, is the counter's dial
    # plate: pm.counter_plate, so that the numbers keep their plate when the frame is hidden)
    # the dial reaches past this top's left edge (xt), so the top is one outline with a round bite
    # out of that edge rather than a plate with a hole
    rh = p.v(M2 + "counter")["dial_plate_radius"] + 0.05
    ctp = p.v(M2 + "counter")
    pa0 = math.radians(ctp["park_deg"])
    # the hole the put-away pin stands in
    park_hole = [(u + cdx + ctp["park_r"] * math.cos(pa0), w + cdy + ctp["park_r"] * math.sin(pa0)) for u, w in geom.circle(ctp["hole_radius"], 20)]
    if cdx - rh > xt:
        # the dial lies inside this top: a hole for it, scalloped like the dial plate's edge
        mb.prism_holes([(xt, ky0), (xr, ky0), (xr, ky1), (xt, ky1)] + k0_rest[::-1], [[(u + cdx, w + cdy) for u, w in scalloped(rh, ctp)], park_hole], "XY", zt - 2.0, zt, "brass_polished")
    else:
        # the dial reaches past the top's left edge: one outline with a round bite out of it
        hy = math.sqrt(rh * rh - (cdx - xt) ** 2)
        a1 = math.degrees(math.atan2(hy, xt - cdx))          # where the circle leaves the edge at the back
        n_arc = 120
        sweep = 360.0 - 2.0 * (180.0 - a1)                    # the arc inside the plate, clockwise
        arc = [(cdx + rh * math.cos(math.radians(a1 - sweep * i / n_arc)), cdy + rh * math.sin(math.radians(a1 - sweep * i / n_arc))) for i in range(n_arc + 1)]
        mb.prism_holes([(xt, ky0), (xr, ky0), (xr, ky1), (xt, ky1)] + arc, [park_hole], "XY", zt - 2.0, zt, "brass_polished")
    # the walls start behind the front panel: sharing its front face made them flicker (z-fighting)
    # the moulded frame round the counter's top, thin, on three sides (left, front, right; none at
    # the back: TSD (02)); the outline runs from the back left round to the back right
    rf = p.v(M2 + "ripple_frame")
    # and round the knobs' part on its back and left sides (the owner): three ridges, from the
    # counter's section along the back and down the left end to the front
    ripple_frame(mb, [(xt, ky1), (cx0, ky1), (cx0, ky0)], False, 3, rf["ridge_width"], rf["ridge_height"], rf["samples"], rf["base"], "XY", kz1, "brass_polished")
    # and along its front, right behind the short front wall (TSD's DSC4411): three wider ridges,
    # from the left frame's inner edge to the counter's section; the knobs then stand a little
    # behind the middle of the framed area, as on the photo
    ripple_frame(mb, [(cx0 + 3 * rf["ridge_width"], wy1), (xt, wy1)], False, 3, rf["front_ridge_width"], rf["ridge_height"], 4, rf["base"], "XY", kz1, "brass_polished")
    # three ridges a side, as wide as the other frames' (counter_widths: left, front, right); it lies 0.25 above the top,
    # so that it passes over knob 0's plate's edge, as on the photo
    cw_ = rf["counter_widths"]
    # where knob 0's plate reaches into the section, a round opening is cut in the straight left
    # frame (Badur's photo of the original): the whole dial shows
    left_side = [(xt, ky1), (xt, ky0)]
    cuts = None
    if k0_rest:
        rk = hr_ + 0.4
        ys_ = [k0c[1] + rk * math.sin(math.radians(a_)) for a_ in range(90, -91, -6)]
        left_side = [(xt, ky1)] + [(xt, y_) for y_ in ys_] + [(xt, ky0)]
        cut_at = lambda y_: max(0.0, k0c[0] + math.sqrt(max(0.0, rk * rk - (y_ - k0c[1]) ** 2)) - xt)
        cuts = [0.0] + [cut_at(y_) for y_ in ys_] + [0.0, 0.0, 0.0]
    c_out = left_side + [(xr, ky0), (xr, ky1)]
    c_w = [cw_[0]] * (len(left_side) - 1) + [cw_[1], cw_[2]]
    ripple_frame(mb, c_out, False, 3, max(cw_) / 3.0, rf["ridge_height"], 4, rf["base"], "XY", zt + 0.25, "brass_polished", widths=c_w, cut=cuts)
    wz0 = cs["carriage_wall_z0"]
    mb.prism(geom.rect(cx0, pnl1, cx0 + 3.0, ky1), "XY", wz0, kz0, "brass_satin")       # left end
    # the narrow side wall: the carriage's left end coming down in front of the rail, from the
    # front panel back to just in front of the catch (Badur's replica, the photos); it continues
    # the left end, so the two are one part (and one colour in "Color by part")
    nw_ = fr["carriage_runners"]["narrow_wall"]
    mb.prism(geom.rect(ci0, p.v(M2 + "carriage_front_panel_y")[1] + 0.1, ci0 + nw_["thickness"], nw_["y_back"]), "XY", nw_["z"][0], nw_["z"][1], "brass_satin")
    mb.prism(geom.rect(xs - 3.0, pnl1, xr, ky1), "XY", zn, zn + 2.0, "brass_satin")       # underside of the right part
    mb.prism(geom.rect(xr - 3.0, pnl1, xr, ky1), "XY", zn + 2.0, zt - 2.0, "brass_satin") # right end
    dx, dy, dz = X[0] + cs_["counter_dx"], py + cs_["counter_dy"], zt   # the revolution counter's centre: 64 right of the 17th shaft, in line with the knobs (Badur)
    ccover = static(mb.build("pm.carriage_cover", col))
    bl.parent(ccover, carriage)

    # Revolution counter (decision in design/v1.3-notes.md), as on the original: a fixed plate with
    # the black circle on the brass centre (clockwise from 0 at the stop, counting additions) and
    # the red circle round the ring (anticlockwise, counting subtractions), the stop at the top;
    # the steel ring with 10 holes steps 36 deg a crank turn about the vertical, anticlockwise seen
    # from above when adding; the pin sits in a hole and reaches the stop after m turns from black
    # m (or m turns back from red m). The params' red_r / black_r name the circles' old colours.
    ct = p.v(M2 + "counter")
    r_in, r_out = ct["ring_radius"]
    hp, gs = ct["hole_path_radius"], ct["glyph_size"]
    st = ct["stop"]
    # the stop stands at the top, centred, half a step from the holes and the numbers on both sides
    # (photos of the original and the replica); a wedge as wide, where the holes' circle crosses it,
    # as the gap between two holes less the pin and the gap: the pin in the hole beside it rests on it
    sr0, sr1 = st["strip_r"]
    stop_a = 90.0
    # it stands at the height of the pin's head, its sides pointing at the centre, each the head's
    # radius and the gap from a pin in the hole beside it: the pin's head rests against it
    side = math.radians(18.0) - math.asin((ct["pin_head"]["radius"] + st["gap"]) / hp)
    half_hp = hp * math.tan(side)                           # half its width at the holes' circle
    mb = MeshBuilder()
    # the dial plate: the ring of the carriage's top that carries the outer numbers, flush with it
    # (the top has a hole for it), from the drive sleeve's hole to just beyond the numbers
    sleeve_hole = p.v(M2 + "counter_train")["sleeve_radius"][1] + 0.4
    # cut straight where it passes the top's left edge (xt), flush with the top's bite
    u_cut = xt - dx + 0.05
    rdp = ct["dial_plate_radius"]
    dial = [(max(u, u_cut), w) for u, w in scalloped(rdp, ct)]
    # (the dial plate and the brass centre are built with their engraved numbers, below)
    # the centre: a turned steel tower of five rings with a small ball on top (photos of the
    # original and the replica, Brandt's Abb. II 5), standing on the brass centre
    zc = dz + ct["centre_z"][1] - 0.3            # its foot just inside the brass, not on its face
    tower = [(0.0, zc), (6.2, zc), (6.2, zc + 1.2), (5.7, zc + 1.25)]     # the base disc
    # five rounded rings on a cone, each a bulge running into the next (Brandt's Abb. II 5)
    z_lo, z_hi, n_r = zc + 1.2, zc + 9.6, 5
    env = lambda z: 5.7 + (1.9 - 5.7) * (z - z_lo) / (z_hi - z_lo)          # the cone through the bulges
    for i_ in range(n_r):
        for q_ in range(1, 11):
            t_ = q_ / 10.0
            z_ = z_lo + (z_hi - z_lo) * (i_ + t_) / n_r
            tower.append((env(z_) - 0.7 * (1.0 - math.sin(math.pi * t_)), z_))
    tower += [(0.75, z_hi + 0.35), (0.7, z_hi + 0.7)]                        # the neck
    for k_ in range(9):                                                      # the small knob, r 1.05
        a_ = math.radians(-60.0 + 150.0 * k_ / 8)
        tower.append((1.05 * math.cos(a_), z_hi + 1.6 + 1.05 * math.sin(a_)))
    tower.append((0.0, z_hi + 2.65))
    lathe(mb, tower, "steel")
    black, red = [], []
    eng_b, eng_r = [], []
    # as on the original (Badur's photo): the centre's numbers run clockwise from 0 at the stop
    # and count additions (black), the outer circle's anticlockwise and count subtractions (red);
    # engraved, upright for the operator at the front
    for k in range(10):
        for rr, a_deg, txt, mat, z, store, eng_ in ((ct["red_r"], 72.0 - 36.0 * k, str(k), "ink_black", dz + ct["centre_z"][1] + 0.05, black, eng_b),
                                                    (ct["black_r"], 108.0 + 36.0 * k, str(k), "ink_red", dz + 0.05, red, eng_r)):
            a = math.radians(a_deg)
            gx, gy = rr * math.cos(a), rr * math.sin(a)
            store.append((gx, gy, z))
            eng_.append((txt, gs * dfac, (gx, gy), (1.0, 0.0), mat))
    engraved_plate(mb, dial, [geom.circle(sleeve_hole, 64)], dz - 2.0, dz, "brass_polished", eng_r, edepth, dfont)
    engraved_plate(mb, geom.circle(r_in - 0.3, 64), [], dz, dz + ct["centre_z"][1], "brass_satin", eng_b, edepth, dfont)
    # the stop: a tapered steel strip raised over the ring in the pin's neck's plane, its wide end
    # on two screws on the plate beyond the ring, its tip on a screw on the brass centre by the tower
    ua = math.radians(stop_a)
    u_, n_ = (math.cos(ua), math.sin(ua)), (-math.sin(ua), math.cos(ua))
    at_ = lambda r, t: (u_[0] * r + n_[0] * t, u_[1] * r + n_[1] * t)
    wr = lambda r: half_hp * r / hp                       # the wedge's half width: its sides point at the centre
    r_tip = st["tip_width"] / 2.0 * hp / half_hp           # where the wedge narrows to the tip's width
    tw = st["tip_width"] / 2.0
    strip = [at_(sr0, -tw), at_(r_tip, -tw), at_(sr1, -wr(sr1)), at_(sr1, wr(sr1)), at_(r_tip, tw), at_(sr0, tw)]
    sw1 = 2.0 * wr(sr1)
    fz0, fz1 = st["finger_z"]
    z_stop = len(mb.verts)
    mb.prism(strip, "XY", dz + fz0, dz + fz1, "steel")
    leg_o = [at_(sr1 - 2.2, -wr(sr1 - 2.2)), at_(sr1, -wr(sr1)), at_(sr1, wr(sr1)), at_(sr1 - 2.2, wr(sr1 - 2.2))]
    mb.prism(leg_o, "XY", dz - 0.5, dz + fz0 + 0.1, "steel")                     # down to the plate (into it)
    leg_i = [at_(sr0, -tw), at_(sr0 + 2.2, -tw), at_(sr0 + 2.2, tw), at_(sr0, tw)]
    mb.prism(leg_i, "XY", dz + ct["centre_z"][1] - 0.5, dz + fz0 + 0.1, "steel")   # down to the brass centre
    for r_, t_ in ((sr1 - 1.2, -sw1 / 4), (sr1 - 1.2, sw1 / 4), (sr0 + 1.2, 0.0)):  # the screws' heads
        cx_, cy_ = at_(r_, t_)
        mb.prism([(cx_ + q[0], cy_ + q[1]) for q in geom.circle(1.0, 16)], "XY", dz + fz1 - 0.1, dz + fz1 + 0.5, "steel_dark", smooth=True)
    stop_zone = bl.zone(mb, z_stop, "part.counterStop")
    cplate = static(mb.build("pm.counter_plate", col, (dx, dy, 0)))   # static: the sweep tests its stop against the pin and the ring
    bl.set_zones(cplate, [stop_zone])
    bl.set_anchors(cplate, "black_glyphs", black)
    bl.set_anchors(cplate, "red_glyphs", red)
    sa = math.radians(stop_a)
    bl.set_anchors(cplate, "stop_point", [(hp * math.cos(sa), hp * math.sin(sa), dz + sum(st["finger_z"]) / 2.0)])
    bl.parent(cplate, carriage)

    mb = MeshBuilder()
    holes = [[(u + hp * math.cos(math.radians(72.0 + 36.0 * k)), w + hp * math.sin(math.radians(72.0 + 36.0 * k)))
              for u, w in geom.circle(ct["hole_radius"], 20)] for k in range(10)]
    mb.prism_holes(geom.circle(r_out, 96), [geom.circle(r_in, 96)] + holes, "XY", dz + ct["ring_z"][0], dz + ct["ring_z"][1], "steel")
    cring = mb.build("pm.counter_ring", col, (dx, dy, 0))
    bl.set_motion(cring, "rotate", (0, 0, 1), "Revolution counter: ring with 10 holes", "Umdrehungszähler: Ring mit 10 Löchern")
    bl.parent(cring, carriage)

    def pin_mesh(cx, cy, dz_off=0.0):
        # the pin: its stem in the hole, a flat cone resting on the ring, a neck and a big round head
        # (photos of the original and Brandt's Abb. II 5)
        m_ = MeshBuilder()
        sk, hd = ct["pin_skirt"], ct["pin_head"]
        pr_ = ct["pin_radius"]
        prof = [(0.0, dz + ct["pin_z"][0]), (pr_, dz + ct["pin_z"][0]), (pr_, dz + sk["z"][0]),
                (sk["radius"][0], dz + sk["z"][0]), (sk["radius"][0], dz + sk["z"][0] + 0.25), (sk["radius"][1], dz + sk["z"][1]),
                (pr_ - 0.1, dz + sk["z"][1] + 0.3)]
        rh_, hz_ = hd["radius"], dz + hd["centre_z"]
        for k_ in range(13):
            a_ = math.radians(-70.0 + 160.0 * k_ / 12)
            prof.append((rh_ * math.cos(a_), hz_ + rh_ * math.sin(a_)))
        prof.append((0.0, hz_ + rh_))
        lathe(m_, prof, "brass_polished", (cx, cy, dz_off))
        return m_

    a0 = math.radians(72.0)                                # the hole of black (inner) 0, right of the stop
    cpin = pin_mesh(hp * math.cos(a0), hp * math.sin(a0)).build("pm.counter_pin", col, (dx, dy, 0))   # built at black 0, turned to its hole
    bl.set_motion(cpin, "rotate", (0, 0, 1), "Pin of the revolution counter", "Stift des Umdrehungszählers")
    bl.parent(cpin, carriage)
    pa_ = math.radians(ct["park_deg"])
    px_, py_ = ct["park_r"] * math.cos(pa_), ct["park_r"] * math.sin(pa_)
    # put away it stands on the top itself, its cone on the top and its stem in a hole of the top
    mb = pin_mesh(px_, py_, -(ct["pin_skirt"]["z"][0] - 0.05))
    cpark = static(mb.build("pm.counter_pin_park", col, (dx, dy, 0)))   # where the pin waits, shown when it is out
    bl.set_anchors(cpark, "hole", [(px_, py_, dz)])                    # its hole in the top (a click there puts the pin away)
    bl.parent(cpark, carriage)

    # The counter's train (BADUR2026 sheet 8, Burkhardt 1897; lib/counter_train.py): the 17th
    # shaft's single tooth steps the star wheel K a tooth a turn; J on K's axis turns the crown
    # wheel L (the Teilrad) a tooth, 36 deg; M on L's axis turns N on the counter's axis, whose
    # web and sleeve rise through the carriage's top to the ring. K's axis runs front to back
    # under L's, in two lugs from the top; the counter's fixed spindle stands on a cross-bar
    # (Pos. 39, "Traverse") hung from the top on two posts; a leaf holds K between its steps.
    tct, s17, (klx, kz), drv, kspec = counter_train.layout(p)
    ztop = zt - 2.0                                   # the underside of the carriage's top here
    lz_p = kz + tct["j"]["teeth"] * tct["j"]["module"] / 2.0   # J's top on the pitch circle: L's pitch plane
    ky = tct["k"]["y"]
    jy = tct["j"]["y"]
    # K and J on their axle (turning about the front-back axis)
    mb = MeshBuilder()
    k_out, _beta = counter_train.k_outline(p)
    mb.prism_holes(k_out, [geom.circle(1.6, 16)], "XZ", ky[0], ky[1], "steel_dark")
    jspec = geom.GearSpec(tct["j"]["teeth"], tct["j"]["module"], tct["j"]["thickness_factor"])
    mb.prism_holes(geom.gear_outline(jspec, 90.0), [geom.circle(1.6, 16)], "XZ", jy[0], jy[1], "steel_dark")
    lug_y = tct["k_axle_lugs_y"]
    # the axle from K's front collar, through J and both lugs (K in front, J at L's front edge)
    mb.prism(geom.circle(2.0, 20), "XZ", min(ky[0], jy[0]) - 0.6, lug_y[1][1] + 0.5, "steel", smooth=True)   # ends inside the front collar
    for a, b in ((ky[0] - 0.8, ky[0]), (ky[1], ky[1] + 0.8), (jy[0] - 0.8, jy[0]), (jy[1], jy[1] + 0.8)):
        mb.prism(geom.circle(5.0, 24), "XZ", a, b, "brass_satin", smooth=True)    # collars
    ck = mb.build("pm.counter_k", col, (klx, 0, kz))
    bl.set_motion(ck, "rotate", (0, 1, 0), "Revolution counter: star wheel K and gear J", "Umdrehungszähler: Sternrad K und Zahnrad J")
    bl.parent(ck, carriage)
    # L (a crown wheel: rack-profile teeth on its underside, meshing J at right angles) and M
    mb = MeshBuilder()
    lt = tct["l"]
    lpitch = lt["teeth"] * lt["module"] / 2.0                 # 11.25: 10 x 7.07 round the circle
    disc0, disc1 = lz_p + lt["disc_z_above_pitch"][0], lz_p + lt["disc_z_above_pitch"][1]
    mb.prism(geom.circle(lt["r"][1], 64), "XY", disc0, disc1, "brass_polished", smooth=True)
    zroot, ztip = disc0, disc0 - lt["tooth_height"]
    half_p = math.pi * lt["module"] / 4.0                     # half the tooth's width on the pitch line
    tan_a = math.tan(math.radians(20.0))
    for i in range(lt["teeth"]):
        a = math.radians(-90.0 + 18.0 + 36.0 * i)            # a gap faces J (towards the front) at rest
        u, n = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
        verts = []
        for r in (lt["r"][0], lt["r"][1]):
            sc = r / lpitch                                    # a crown tooth widens outwards
            for t_, z_ in ((-(half_p + (zroot - lz_p) * tan_a) * sc, zroot + 0.05), ((half_p + (zroot - lz_p) * tan_a) * sc, zroot + 0.05),
                           ((half_p - (lz_p - ztip) * tan_a) * sc * 0.9, ztip), (-(half_p - (lz_p - ztip) * tan_a) * sc * 0.9, ztip)):
                verts.append((u[0] * r + n[0] * t_, u[1] * r + n[1] * t_, z_))
        faces = [(0, 1, 2, 3), (7, 6, 5, 4), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        mb.add_mesh_data(verts, faces, bl.frame_matrix((0, 0, 0), (1, 0, 0), (0, 1, 0)), "brass_polished")
    mt = tct["m"]
    mspec = geom.GearSpec(mt["teeth"], mt["module"], tct["k"]["thickness_factor"], 1.0, 1.25, mt["shift_mm"] / mt["module"])
    mb.prism_holes(geom.gear_outline(mspec, 0.0), [geom.circle(1.6, 16)], "XY", mt["z"][0], mt["z"][1], "brass_polished")
    mb.prism(geom.circle(2.0, 20), "XY", disc0 - 0.5, ztop - 0.3, "steel", smooth=True)
    mb.prism(geom.circle(5.0, 24), "XY", disc1, mt["z"][0], "brass_satin", smooth=True)
    cl = mb.build("pm.counter_l", col, (klx, cdy, 0))
    bl.set_motion(cl, "rotate", (0, 0, 1), "Revolution counter: crown wheel L and gear M", "Umdrehungszähler: Teilrad L und Zahnrad M")
    bl.parent(cl, carriage)
    # N, its web and the sleeve up to the ring: part of the ring (they turn together)
    mb = MeshBuilder()
    nspec = mspec
    mb.prism_holes(geom.gear_outline(nspec, 180.0 + 18.0), [geom.circle(3.3, 24)], "XY", mt["z"][0], mt["z"][1], "brass_polished")
    s0, s1 = tct["sleeve_radius"]
    mb.prism_holes(geom.circle(s1, 72), [geom.circle(3.3, 24)], "XY", mt["z"][1] + 0.5, mt["z"][1] + 1.5, "brass_satin")
    mb.prism_holes(geom.circle(s1, 72), [geom.circle(s0, 72)], "XY", mt["z"][1] + 1.5, zt + 0.12, "brass_satin")  # 0.08 under the ring
    cn = mb.build("pm.counter_n", col, (cdx, cdy, 0))
    bl.set_motion(cn, "rotate", (0, 0, 1), "Revolution counter: gear N and the sleeve to the ring", "Umdrehungszähler: Zahnrad N und Hülse zum Ring")
    bl.parent(cn, carriage)
    # the fixed parts: the lugs, the cross-bar with its posts, the spindle down to it, the leaf
    mb = MeshBuilder()
    for y0_, y1_ in lug_y:
        mb.prism_holes(geom.rect(klx - cdx - 2.5, kz - 3.0, klx - cdx + 2.5, ztop - 0.05), [[(u + klx - cdx, w + kz) for u, w in geom.circle(2.15, 20)]],
                       "XZ", y0_ - cdy, y1_ - cdy, "brass_satin")
    tb = tct["traverse"]
    mb.prism(geom.rect(-tb["width"] / 2.0, -tb["length"] / 2.0, tb["width"] / 2.0, tb["length"] / 2.0), "XY", tb["z"][0], tb["z"][1], "brass_satin")
    for sy in (-1.0, 1.0):
        mb.prism([(u, w + sy * (tb["length"] / 2.0 - 3.0)) for u, w in geom.circle(2.5, 20)], "XY", tb["z"][1], ztop - 0.05, "brass_satin", smooth=True)
    mb.prism(geom.circle(ct["spindle_radius"], 24), "XY", tb["z"][0] + 0.5, zt + 0.5, "steel", smooth=True)   # the fixed spindle
    ka = math.radians(tct["leaf_deg"])
    ra = kspec.ra + 0.15
    # the leaf's V tip 0.15 off K's tip circle, every edge outside it (drawn rigid)
    tip = (klx - cdx + ra * math.cos(ka), kz + ra * math.sin(ka))
    ka2 = ka - math.radians(4.0)
    side = (klx - cdx + (ra + 0.6) * math.cos(ka2), kz + (ra + 0.6) * math.sin(ka2))
    leaf = [tip, side, (side[0] + 1.5, ztop - 0.05), (tip[0], ztop - 0.05)]
    ctrain = static(mb.build("pm.counter_frame", col, (cdx, cdy, 0)))
    bl.parent(ctrain, carriage)
    mb = MeshBuilder()
    mb.prism(leaf, "XZ", ky[0] - cdy + 0.2, ky[1] - cdy - 0.2, "steel")
    cleaf = static(mb.build("pm.counter_leaf", col, (cdx, cdy, 0)))
    bl.parent(cleaf, carriage)

    # =========================================================== teaching extras (M3)
    labels = {
        "frame.static": ("Frame: side walls, rear wall and front bar", "Gestell: Seitenwände, Rückwand und Vorderleiste"),
        "frame.base": ("Feet, wooden blocks and board", "Füße, Holzklötze und Brett"),
        "pi.window": ("Reading windows of the result register", "Ablesefenster des Resultatwerks"),
        "pm.carriage_panel": ("Front panel of the carriage", "Vorderwand des Schlittens"),
        "pm.carriage_cover": ("Cover plate of the carriage", "Deckplatte des Schlittens"),
        "pm.counter_plate": ("Revolution counter: numbers and stop", "Umdrehungszähler: Zahlen und Anschlag"),
        "pm.counter_pin_park": ("Revolution counter: the pin, put away", "Umdrehungszähler: Stift in der Ablage"),
    }
    for j in range(C):
        labels[f"pm.setting_plate.{j}"] = (f"Setting dial {j} (digits 0-9)", f"Einstellscheibe {j} (Ziffern 0-9)")
        labels[f"pm.setting_disc.{j}"] = (f"Digit disc {j}", f"Ziffernscheibe {j}")
        labels[f"pm.setting_stop.{j}"] = (f"Setting stop {j}", f"Anschlag des Stellknopfs {j}")
    for name, (en, de) in labels.items():
        bl.set_labels(bpy.data.objects[name], en, de)
    # exploded view: one offset per part group, matched by exact name or "prefix.*"
    for o in bpy.data.objects:
        if "motion" not in o:
            continue
        for pattern, off in p.v(M2 + "explode").items():
            if o.name == pattern or (pattern.endswith(".*") and o.name.startswith(pattern[:-1])):
                bl.set_explode(o, off)
                break

    root["machine"] = "leibniz-stepped-reckoner"
    root["milestone"] = "M2 full machine"
    root["register_digits"], root["carriage_digits"] = R, C
    root["params_version"] = p.raw.get("version", "")
    return root


def export(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_extras=True,
                              export_apply=True, export_cameras=False, export_lights=False, **bl.EXPORT_IMAGES)


if __name__ == "__main__":
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = argv[argv.index("--out") + 1] if "--out" in argv else DEFAULT_OUT
    build(params.load())
    export(out)
    if "--blend" in argv:
        bpy.ops.wm.save_as_mainfile(filepath=argv[argv.index("--blend") + 1])
    tris = sum(sum(len(f.vertices) - 2 for f in o.data.polygons) for o in bpy.data.objects if o.type == "MESH")
    print(f"M2_BUILD_OK out={out} objects={len(bpy.data.objects)} triangles~{tris} bytes={os.path.getsize(out)}")
