# C9, Queen Anne house: a painted lady of the 1890s. Two storeys of
# clapboard under a steep slate hip with an iron-crested deck; an octagonal
# turret at the right front corner that climbs past the eaves to a shingled
# belvedere and a bell-cast witch's hat; a gabled wing on the left with a
# canted bay; a second gable on the right side. A porch runs along the front
# and wraps the turret: turned posts, a spindle frieze, pierced brackets, a
# balustrade, and a little gable with a sunburst over the steps. Skirts of
# fish-scale shingles flare out between the storeys and fill the gables. The
# app paints it in one of a few period schemes of body, trim and accent.
#
# Pieces (base at the origin):
#   ground  the foundation, the ground storey, the porch with its roof
#   upper   the shingled skirt and the upper storey to the plate
#   roof    the hip and its gables, the turret's top and hat, the stack's top
import math

import numpy as np
from mathutils import Vector

from lib import Model, Side, Z, fbm, new_id, normals, pane, sash, srgb

ID = "c9"
BASE = 0.8  # floor level
G2 = 4.0  # the upper floor
E = 7.0  # the wall plate: the roof piece's base
X0, X1, Y0, Y1 = -5.0, 2.8, -2.0, 5.6  # the main block
K = 1.19  # the hip's slope
KG = 1.43  # the gables' slope
WX0, WX1, WY = -4.6, -1.5, -3.4  # the front wing
BX, BY0, BY1 = 3.7, 2.1, 5.1  # the side wing
TX, TY, TR = 2.5, -1.7, 1.7  # the turret: centre, apothem
TE = 9.2  # its plate
HAT = 4.5  # its roof's rise
T8 = math.tan(math.pi / 8)
DEPTH = 0.13
PY, PX = TY - 3.5, TX + 3.5  # the porch's front and right edges
PL, PB = -1.6, 1.7  # its left and back ends
PORCH = [(PL, PB), (PL, PY), (TX + 3.5 * T8, PY), (PX, TY - 3.5 * T8), (PX, PB)]
BEAM = 3.3  # underside of the porch's beam
DOOR = (-0.95, 0.05)
STEP = (-1.35, 0.45)  # the gap in the balustrade
TRIM, ACCENT, SASH = "ladytrim", "ladyaccent", "ladysash"


def scallop_tex(t, n=1024):
    """Fish-scale shingles, 0.15 m wide with 0.15 m to the weather: tile 1.2 m, near white for tinting."""
    k = 8
    y, x = np.mgrid[0:n, 0:n].astype(np.float32) / n * k  # in scales, y down the wall
    r0 = np.floor(y)

    def dx(r):
        u = x + 0.5 * (r % 2)
        return u - np.floor(u) - 0.5

    def butt(r):
        return r + 1 - (0.5 - np.sqrt(np.maximum(0.25 - dx(r) ** 2, 0)))

    own = y < butt(r0)
    r = np.where(own, r0, r0 + 1)
    edge = butt(r) - y  # distance up from the scale's lower edge
    col_id = np.floor(x + 0.5 * (r % 2))
    ids = ((r % k) * 31 + (col_id % k)).astype(int) % 256
    tone = np.random.default_rng(91).random(256)[ids]
    grain = fbm(n, 24, 3, 92, stretch=(1, 6))
    side = 0.5 - np.abs(dx(r))  # the slot between neighbours
    col = np.ones((n, n, 3), np.float32) * srgb(236, 236, 234)
    col *= (0.86 + 0.16 * tone)[..., None] * (0.92 + 0.1 * grain)[..., None]
    above = np.where(own, y - np.minimum(butt(r0 - 1), y), y - butt(r0))  # how far below the scale lying over it
    col *= (0.62 + 0.38 * np.clip(above / 0.22, 0, 1))[..., None]
    slot = (side < 0.03) & (edge > 0.3)
    col[slot] *= 0.6
    h = 0.35 + 0.6 * np.clip(1 - edge / 1.5, 0, 1) + 0.05 * tone + 0.04 * grain
    h[slot] = 0.2
    t.save("scallop_col", col)
    t.save("scallop_nrm", normals(h, 5.0))


TEXTURES = (scallop_tex,)


def build(out, bake=True):
    M = Model(ID, seed=9)
    M.sharp = math.radians(40)
    M.piece("ground")
    foundation(M.m)
    storey(M.m, 0)
    bay(M.m)
    porch(M)
    chimney(M.m, 0, G2)
    M.piece("upper", (0, 0, G2))
    storey(M.m, 1)
    chimney(M.m, G2, E)
    M.piece("roof", (0, 0, E))
    roof(M.m)
    turret_top(M.m)
    chimney(M.m, E, 11.5)
    M.export(out, bake)


# ---- frames -------------------------------------------------------------------------


def walls():
    """The straight walls: name -> (frame origin x, y, tangent, normal, u0, u1)."""
    return {
        "front": ((0, Y0), (1, 0), (0, -1), WX1, TX - TR),
        "wing": ((0, WY), (1, 0), (0, -1), WX0, WX1),
        "wing_r": ((WX1, 0), (0, 1), (1, 0), WY, Y0),
        "wing_l": ((WX0, 0), (0, -1), (-1, 0), -Y0, -WY),
        "left_f": ((0, Y0), (1, 0), (0, -1), X0, WX0),
        "left": ((X0, 0), (0, -1), (-1, 0), -Y1, -Y0),
        "back": ((0, Y1), (-1, 0), (0, 1), -X1, -X0),
        "right_f": ((X1, 0), (0, 1), (1, 0), TY + TR, BY0),
        "side": ((BX, 0), (0, 1), (1, 0), BY0, BY1),
        "side_f": ((0, BY0), (1, 0), (0, -1), X1, BX),
        "side_b": ((0, BY1), (-1, 0), (0, 1), -BX, -X1),
        "right_b": ((X1, 0), (0, 1), (1, 0), BY1, Y1),
    }


def frame(m, name):
    o, t, n, u0, u1 = walls()[name]
    return Side(m, (*o, 0), (*t, 0), (*n, 0)), u0, u1


def facet(m, k, r=TR):
    """Turret facet k (0 faces the street, then round to the right)."""
    a = math.radians(-90 + 45 * k)
    c, s = math.cos(a), math.sin(a)
    return Side(m, (TX + c * r, TY + s * r, 0), (-s, c, 0), (c, s, 0))


def octagon(r=TR):
    return [(TX + math.cos(a) * r / math.cos(math.pi / 8), TY + math.sin(a) * r / math.cos(math.pi / 8)) for a in (math.radians(-112.5 + 45 * i) for i in range(8))]


# ---- windows and doors --------------------------------------------------------------------


def window(F, a, b, c, e, head=True):
    """A one-over-one sash, a border of small lights round its upper pane, in a casing with a bracketed, crested head."""
    sash(F, a, b, c, e, D=DEPTH, lights=(1, 1), fr=SASH)
    w = -DEPTH + 0.1
    mid, top = (c + e) / 2 + 0.06, e - 0.12
    ia, ib = a + 0.12, b - 0.12
    if b - a > 0.7:
        for u in (ia + 0.13, ib - 0.13):
            F.box(SASH, u - 0.011, u + 0.011, mid, top, w - 0.02, w)
        for z in (mid + 0.13, top - 0.13):
            F.box(SASH, ia, ib, z - 0.011, z + 0.011, w - 0.02, w)
    F.box(TRIM, a - 0.12, a, c, e, 0, 0.035)
    F.box(TRIM, b, b + 0.12, c, e, 0, 0.035)
    F.box(TRIM, a - 0.16, b + 0.16, c - 0.07, c, -DEPTH + 0.02, 0.08)
    F.box(ACCENT, a - 0.1, b + 0.1, c - 0.17, c - 0.07, 0, 0.03)
    F.box(TRIM, a - 0.14, b + 0.14, e, e + 0.16, 0, 0.04)
    if head:
        F.box(ACCENT, a - 0.06, b + 0.06, e + 0.04, e + 0.12, 0.04, 0.055)
        F.box(TRIM, a - 0.2, b + 0.2, e + 0.16, e + 0.22, 0, 0.13)
        for u in (a - 0.12, b + 0.05):
            F.box(ACCENT, u, u + 0.07, e - 0.02, e + 0.16, 0.035, 0.1)


def front_door(F):
    """A pair of half-glazed leaves under a transom light."""
    a, b = DOOR
    c, t, e = BASE, BASE + 2.15, BASE + 2.6
    wid = new_id()
    d = -DEPTH
    F.box(TRIM, a, b, t, t + 0.07, d, d + 0.1)
    pane(F, "doorglass", a, b, c, e, a + 0.05, b - 0.05, t + 0.07, e - 0.05, d + 0.03, wid)
    for i in range(1, 5):
        u = a + i * (b - a) / 5
        F.box(SASH, u - 0.012, u + 0.012, t + 0.07, e, d + 0.03, d + 0.05)
    mid = (a + b) / 2
    for l0, l1 in ((a, mid), (mid, b)):
        F.quad("door", l0, l1, c, t, d)
        pane(F, "doorglass", a, b, c, e, l0 + 0.1, l1 - 0.1, c + 0.95, t - 0.14, d + 0.012, wid)
        for box in ((l0 + 0.07, l0 + 0.1, c + 0.92, t - 0.11), (l1 - 0.1, l1 - 0.07, c + 0.92, t - 0.11), (l0 + 0.07, l1 - 0.07, t - 0.14, t - 0.11), (l0 + 0.07, l1 - 0.07, c + 0.92, c + 0.95)):
            F.box("door", *box, d, d + 0.035)
        F.box("door", l0 + 0.09, l1 - 0.09, c + 0.16, c + 0.78, d, d + 0.025)
        F.box("door", l0 + 0.14, l1 - 0.14, c + 0.24, c + 0.7, d + 0.025, d + 0.04)
    F.box("door", mid - 0.02, mid + 0.02, c, t, d, d + 0.045)
    for s in (-1, 1):
        F.box("brass", mid + s * 0.07 - 0.015, mid + s * 0.07 + 0.015, c + 0.95, c + 1.12, d, d + 0.07)
    F.box(TRIM, a - 0.13, a, c, e, 0, 0.04)
    F.box(TRIM, b, b + 0.13, c, e, 0, 0.04)
    F.box(TRIM, a - 0.17, b + 0.17, e, e + 0.18, 0, 0.06)
    F.box("stone", a - 0.05, b + 0.05, c - 0.02, c + 0.03, d, 0.1)


# ---- walls --------------------------------------------------------------------------------


HI = 2.35  # the heads of the windows over each floor


def openings(floor):
    """Windows (u0, u1, sill, head) per wall, relative to the floor."""
    lo = 0.65 if floor == 0 else 0.75
    w = {
        "left": [(-4.9, -4.1, lo, HI), (-1.0, -0.2, lo, HI)],
        "back": [(-1.9, -1.0, lo, HI), (2.4, 3.3, lo, HI)],
        "side": [(2.7, 3.45, lo, HI), (3.75, 4.5, lo, HI)],
        "side_f": [(3.0, 3.5, lo, HI)],
        "right_f": [(0.55, 1.35, lo, HI)],
    }
    if floor:
        w["front"] = [(-0.9, 0.0, lo, HI)]
        w["wing"] = [(-4.05, -3.2, lo, HI), (-2.9, -2.05, lo, HI)]
        w["back"].append((0.3, 1.1, lo, HI))
    return w


def storey(m, floor):
    """One storey's walls: clapboard between corner boards, the windows, and over the ground storey the shingled skirt."""
    z0, z1 = (BASE, G2) if floor == 0 else (G2, E)
    f = BASE if floor == 0 else G2
    ws = openings(floor)
    for name in walls():
        F, u0, u1 = frame(m, name)
        holes = [(a, b, f + c, f + e) for a, b, c, e in ws.get(name, [])]
        wins = list(holes)
        if name == "front" and floor == 0:
            holes.append((*DOOR, BASE, BASE + 2.6))
        if name == "back" and floor == 0:
            holes.append((0.2, 1.1, BASE, BASE + 2.1))
        if name == "wing" and floor == 0:
            F.wall("siding", u0, u1, z0, z1, [])
        else:
            F.wall("siding", u0, u1, z0, z1, holes, depth=DEPTH, reveal=TRIM)
        for h in wins:
            window(F, *h)
        outer(F, name, u0, u1, z0, z1, floor)
    F, _, _ = frame(m, "front")
    if floor == 0:
        front_door(F)
        back_door(frame(m, "back")[0])
    # The turret: a window in each facet that is clear of the house.
    for k in range(-2, 4):
        F = facet(m, k)
        hw = TR * T8
        # Its back facets run into the walls behind them.
        win = k in (-1, 0, 1, 2)
        a, b = (-0.42, 0.42) if floor else (-0.44, 0.44)
        hole = [(a, b, f + (0.75 if floor else 0.65), f + HI)] if win else []
        F.wall("siding", -hw, hw, z0, z1, hole, depth=DEPTH, reveal=TRIM)
        for h in hole:
            window(F, *h)
        for s in (-1, 1):
            F.box(TRIM, s * hw, s * (hw - 0.09), z0, z1, 0, 0.03)
        bands(F, -hw, hw, floor, T8, z1)
    if floor:
        m.poly("dark", [(X0, Y0, E - 0.02), (X1, Y0, E - 0.02), (X1, Y1, E - 0.02), (X0, Y1, E - 0.02)], out=Z)


def outer(F, name, u0, u1, z0, z1, floor):
    """Corner boards at the ends that turn outward, and the bands along the wall."""
    ends = {"front": (0, 0), "wing": (1, 1), "wing_r": (1, 0), "wing_l": (0, 1), "left_f": (1, 0), "left": (1, 1), "back": (1, 1), "right_f": (0, 0), "side": (1, 1), "side_f": (0, 1), "side_b": (1, 0), "right_b": (0, 1)}[name]
    if ends[0]:
        F.box(TRIM, u0 - 0.03, u0 + 0.13, z0, z1, 0, 0.03)
    if ends[1]:
        F.box(TRIM, u1 - 0.13, u1 + 0.03, z0, z1, 0, 0.03)
    bands(F, u0, u1, floor, ends, z1)


def bands(F, u0, u1, floor, mitre, z1):
    """Water table and belt below, or the flared skirt and the frieze of the upper storey. `mitre`: how far
    each end of the skirt runs out per metre of flare."""
    m0, m1 = mitre if isinstance(mitre, tuple) else (mitre, mitre)
    if floor == 0:
        F.box(TRIM, u0 - 0.05 * m0, u1 + 0.05 * m1, BASE, BASE + 0.16, 0, 0.05)
        F.box(TRIM, u0 - 0.04 * m0, u1 + 0.04 * m1, G2 - 0.34, G2 - 0.1, 0, 0.04)
        return
    w = 0.17
    lo, hi = G2 - 0.06, G2 + 0.52
    F.m.slope("scallop", [F.p(u0 - w * m0, lo, w), F.p(u1 + w * m1, lo, w), F.p(u1, hi, 0.01), F.p(u0, hi, 0.01)], out=F.n)
    F.box(TRIM, u0 - w * m0, u1 + w * m1, lo - 0.05, lo, 0, w, skip=("back",))
    F.box(TRIM, u0, u1, hi, hi + 0.06, 0, 0.04)
    F.box(TRIM, u0 - 0.04 * m0, u1 + 0.04 * m1, z1 - 0.3, z1, 0, 0.04)
    F.box(ACCENT, u0, u1, z1 - 0.34, z1 - 0.3, 0, 0.055)


def back_door(F):
    a, b, c, t = 0.2, 1.1, BASE, BASE + 2.1
    F.quad("door", a, b, c, t, -DEPTH)
    for z0, z1 in ((c + 0.15, c + 0.8), (c + 1.0, c + 1.9)):
        F.box("door", a + 0.15, b - 0.15, z0, z1, -DEPTH, -DEPTH + 0.02)
    F.box("brass", b - 0.14, b - 0.09, c + 0.95, c + 1.08, -DEPTH, -DEPTH + 0.06)
    for u in (a - 0.12, b):
        F.box(TRIM, u, u + 0.12, c, t, 0, 0.035)
    F.box(TRIM, a - 0.16, b + 0.16, t, t + 0.18, 0, 0.05)
    for i in range(3):
        F.box("wood", a - 0.2, b + 0.2, 0, BASE - 0.03 - i * 0.26, 0, 0.35 + 0.28 * i, skip=("back", "bottom"))
    F.m.slope("slate", [F.p(a - 0.35, t + 0.3, 0.9), F.p(b + 0.35, t + 0.3, 0.9), F.p(b + 0.35, t + 0.62, 0), F.p(a - 0.35, t + 0.62, 0)], out=F.n + Z)
    F.box(TRIM, a - 0.35, b + 0.35, t + 0.2, t + 0.3, 0, 0.9, skip=("back",))
    for u in (a - 0.25, b + 0.17):
        F.m.strut(TRIM, F.p(u + 0.04, t - 0.4, 0.04), F.p(u + 0.04, t + 0.2, 0.75), 0.07)


def foundation(m):
    """Coursed stone to the floor, under every wall, with cellar lights at the back and the left."""
    for name in walls():
        F, u0, u1 = frame(m, name)
        F.box("fieldstone", u0 - 0.05, u1 + 0.05, 0, BASE, 0, 0.06, skip=("back", "bottom"))
    for name, us in (("left", (-4.5, -0.6)), ("back", (-1.4, 2.8))):
        F, _, _ = frame(m, name)
        for u in us:
            F.box(TRIM, u - 0.4, u + 0.4, 0.3, 0.68, 0.06, 0.09)
            F.quad("skyglass", u - 0.33, u + 0.33, 0.36, 0.62, 0.092)
    for k in range(-2, 4):
        F = facet(m, k)
        hw = TR * T8
        F.box("fieldstone", -hw - 0.03, hw + 0.03, 0, BASE, 0, 0.06, skip=("back", "bottom"))


def bay(m):
    """The wing's canted bay window: three lights over panels, a slate hood."""
    cx = (WX0 + WX1) / 2
    d, hw, hf = 0.8, 1.3, 0.72
    z0, z1 = 0.0, 3.45
    f = math.hypot(hw - hf, d)
    frames = [
        (Side(m, (cx, WY - d, 0), (1, 0, 0), (0, -1, 0)), hf),
        (Side(m, (cx + (hw + hf) / 2, WY - d / 2, 0), (hw - hf, d, 0), (d, -(hw - hf), 0)), f / 2),
        (Side(m, (cx - (hw + hf) / 2, WY - d / 2, 0), (hw - hf, -d, 0), (-d, -(hw - hf), 0)), f / 2),
    ]
    for F, h in frames:
        w = min(h - 0.13, 0.56)
        F.wall("siding", -h, h, BASE, z1, [(-w, w, BASE + 0.75, BASE + HI)], depth=DEPTH, reveal=TRIM)
        window(F, -w, w, BASE + 0.75, BASE + HI, head=False)
        F.box("fieldstone", -h - 0.04, h + 0.04, z0, BASE, 0, 0.05, skip=("back", "bottom"))
        F.box(TRIM, -h - 0.03, h + 0.03, BASE, BASE + 0.12, 0, 0.05)
        F.box(ACCENT, -w + 0.06, w - 0.06, BASE + 0.2, BASE + 0.52, 0, 0.03)
        F.box(TRIM, -h - 0.03, h + 0.03, z1 - 0.26, z1, 0, 0.05)
        for s in (-1, 1):
            F.box(TRIM, s * h, s * (h - 0.09), BASE, z1, 0, 0.035)
        # Dentils under the cornice.
        n = int(2 * h / 0.14)
        for i in range(n):
            u = -h + (i + 0.5) * 2 * h / n
            F.box(ACCENT, u - 0.035, u + 0.035, z1 - 0.07, z1, 0.05, 0.11)
    foot = [(cx - hw, WY), (cx - hf, WY - d), (cx + hf, WY - d), (cx + hw, WY), (cx + 0.3, WY + 0.9), (cx - 0.3, WY + 0.9)]
    m.psweep(TRIM, foot, [(0.05, z1), (0.2, z1), (0.24, z1 + 0.12), (0.2, z1 + 0.13)])
    m.proof("slate", foot, [(0.22, z1 + 0.12), (0.0, z1 + 0.22), (-0.62, z1 + 0.46)])


# ---- the porch -----------------------------------------------------------------------------


def turned(m, x, y, z0, z1, r=0.075, seg=8):
    """A turned post: square blocks at the foot and the head, between them a waisted shaft with rings."""
    for a, b in ((z0, z0 + 0.3), (z0 + 0.82, z0 + 1.0), (z1 - 0.52, z1)):
        m.box(TRIM, (x - r, y - r, a), (x + r, y + r, b), skip=())
    za = z0 + 1.0
    span = z1 - 0.52 - za
    pts = [(0.0, 0.95), (0.05, 0.95), (0.07, 0.6), (0.11, 0.6), (0.13, 0.95), (0.55, 0.7), (0.88, 0.55), (0.9, 0.95), (0.94, 0.95), (0.96, 0.6), (1.0, 0.6)]
    for (t0, r0), (t1, r1) in zip(pts, pts[1:]):
        m.cyl(ACCENT if abs(r0 - 0.95) < 1e-6 and r0 == r1 else TRIM, x, y, r * r0, za + t0 * span, za + t1 * span, seg=seg, r1=r * r1, top=False)
    m.cyl(TRIM, x, y, r * 0.8, z0 + 0.3, z0 + 0.82, seg=seg, top=False)


def baluster(F, u, z0, z1, w=0.0, r=0.022):
    """A square spindle with a bead: what reads as turned work from the street."""
    F.box(TRIM, u - r, u + r, z0, z1, w - r, w + r, skip=("top", "bottom"))
    zc = (z0 + z1) / 2
    F.box(ACCENT, u - r * 1.9, u + r * 1.9, zc - r * 1.6, zc + r * 1.6, w - r * 1.9, w + r * 1.9, skip=())


def bracket(F, u, z, s, w=0.0, r=0.42):
    """A pierced quarter-round bracket from post u (running to side s) up to the beam at z."""
    n = 6
    for off in (-0.02, 0.02):
        outer_ = [(u + s * (r - r * math.sin(i / n * math.pi / 2)), z - r + r * math.cos(i / n * math.pi / 2)) for i in range(n + 1)]
        o = F.n if off > 0 else -F.n
        # The web between the arc and the corner, as a fan from the corner with a hole's worth left out.
        cu, cz = u, z
        for (u0, v0), (u1, v1) in zip(outer_, outer_[1:]):
            a0, a1 = (cu + (u0 - cu) * 0.45, cz + (v0 - cz) * 0.45), (cu + (u1 - cu) * 0.45, cz + (v1 - cz) * 0.45)
            F.m.poly(TRIM, [F.p(a0[0], a0[1], w + off), F.p(u0, v0, w + off), F.p(u1, v1, w + off), F.p(a1[0], a1[1], w + off)], out=o)
    for (u0, v0), (u1, v1) in zip(outer_, outer_[1:]):
        F.m.poly(ACCENT, [F.p(u0, v0, w - 0.025), F.p(u1, v1, w - 0.025), F.p(u1, v1, w + 0.025), F.p(u0, v0, w + 0.025)], out=F.t * s - Z)
    c = F.p(u + s * 0.07, z - 0.07, w)
    F.m.box(ACCENT, c - Vector((0.05, 0.05, 0.05)), c + Vector((0.05, 0.05, 0.05)))


def span(m, p, q, rail=True):
    """Between two posts: the balustrade, and the spindle frieze with its brackets under the beam."""
    p, q = Vector((*p, 0)), Vector((*q, 0))
    t = (q - p).normalized()
    F = Side(m, (p + q) / 2, t, (t.y, -t.x, 0))
    h = (q - p).length / 2 - 0.07
    if rail:
        F.box(TRIM, -h, h, BASE + 0.12, BASE + 0.18, -0.03, 0.03, skip=())
        F.box(TRIM, -h, h, BASE + 0.86, BASE + 0.94, -0.05, 0.05, skip=())
        n = max(2, round(2 * h / 0.15))
        for i in range(n):
            baluster(F, -h + (i + 0.5) * 2 * h / n, BASE + 0.18, BASE + 0.86)
    F.box(TRIM, -h, h, BEAM - 0.3, BEAM - 0.26, -0.025, 0.025, skip=())
    n = max(2, round(2 * h / 0.11))
    for i in range(n):
        baluster(F, -h + (i + 0.5) * 2 * h / n, BEAM - 0.26, BEAM, r=0.016)
    for s in (-1, 1):
        bracket(F, -s * h, BEAM - 0.3, s)


def porch(M):
    m = M.m
    # The deck, its fascia, and lattice between brick piers below.
    m.poly("deck", [(x, y, BASE) for x, y in PORCH], out=Z)
    m.psweep(TRIM, PORCH, [(-0.06, BASE - 0.18), (0.0, BASE - 0.18), (0.0, BASE - 0.04), (0.05, BASE - 0.04), (0.05, BASE), (0.0, BASE)])
    for (x0, y0), (x1, y1) in zip(PORCH, PORCH[1:]):
        p, q = Vector((x0, y0, 0)), Vector((x1, y1, 0))
        t = (q - p).normalized()
        F = Side(m, p, t, (t.y, -t.x, 0))
        L = (q - p).length
        F.quad("dark", 0, L, 0, BASE - 0.18, -0.12)
        n = int(L / 0.13)
        for i in range(n):
            for s in (-1, 1):
                u = (i + 0.5) * L / n
                m.strut(TRIM, F.p(min(L, max(0, u - s * 0.28)), 0.04, -0.07 - 0.012 * s), F.p(min(L, max(0, u + s * 0.28)), BASE - 0.2, -0.07 - 0.012 * s), 0.035, 0.012)
        F.box(TRIM, 0, L, 0, 0.07, -0.1, -0.03, skip=("bottom",))
    # Posts round the edge, 0.2 m in.
    i_ = 0.2
    ex = 3.5 * T8 - i_ * T8
    y, x = PY + i_, PX - i_
    c0, c1 = (TX + ex, y), (x, TY - ex)
    line = [(PL + i_, y), (STEP[1], y), (TX - ex + 0.35, y), c0, c1, (x, TY + ex - 0.3), (x, PB - i_)]
    for px, py in line:
        m.box("brick", (px - 0.2, py - 0.2, 0), (px + 0.2, py + 0.2, BASE - 0.18), skip=("z0", "z1"))
        turned(m, px, py, BASE, BEAM)
    for k, (p, q) in enumerate(zip(line, line[1:])):
        span(m, p, q, rail=k != 0)
    # The returns to the house at either end.
    span(m, (PL + i_, WY + 0.02), line[0])
    span(m, line[-1], (X1 + 0.02, PB - i_))
    # The beam, the ceiling in sky blue, and the roof wrapping round the turret.
    m.psweep(TRIM, PORCH, [(-0.32, BEAM + 0.02), (-0.32, BEAM), (-0.08, BEAM), (-0.08, BEAM + 0.26), (0.24, BEAM + 0.26), (0.28, BEAM + 0.38)])
    m.psweep(ACCENT, PORCH, [(-0.08, BEAM + 0.06), (-0.06, BEAM + 0.06), (-0.06, BEAM + 0.1), (-0.08, BEAM + 0.1)])
    m.poly("ceiling", [(x + (0.3 if x < 0 else -0.3), y_ + (0.3 if y_ < 0 else -0.3), BEAM + 0.02) for x, y_ in PORCH], out=-Z)
    m.proof("slate", PORCH, [(0.29, BEAM + 0.38), (-0.2, BEAM + 0.5), (-3.25, 4.5)])
    porch_gable(m)
    steps(m)
    # A lantern by the door, a swing seat on the turret's side.
    F, _, _ = frame(m, "front")
    F.box("iron", DOOR[1] + 0.27, DOOR[1] + 0.37, 2.55, 2.62, 0, 0.14)
    F.box("lamp", DOOR[1] + 0.24, DOOR[1] + 0.4, 2.62, 2.88, 0.02, 0.18, skip=())
    sx, sy = 4.9, 0.55
    m.box("wood", (sx - 0.28, sy - 0.75, BASE + 0.42), (sx + 0.25, sy + 0.75, BASE + 0.47))
    m.box("wood", (sx - 0.3, sy - 0.75, BASE + 0.47), (sx - 0.25, sy + 0.75, BASE + 0.95))
    for dy in (-0.7, 0.7):
        m.box("iron", (sx - 0.01, sy + dy - 0.01, BASE + 0.47), (sx + 0.01, sy + dy + 0.01, BEAM))


def steps(m):
    a, b = STEP[0] + 0.1, STEP[1] - 0.1
    n = 4
    for i in range(n):
        y1 = PY - (n - 1 - i) * 0.3
        m.box("deck", (a, y1 - 0.32, (i + 1) * BASE / n - 0.045), (b, y1, (i + 1) * BASE / n), skip=())
        m.box(TRIM, (a + 0.03, y1 - 0.29, 0), (b - 0.03, y1, (i + 1) * BASE / n - 0.045), skip=("z0", "z1", "y1"))
    for x in (a - 0.1, b + 0.1):
        yb = PY - 1.22
        m.box(TRIM, (x - 0.08, yb - 0.08, 0), (x + 0.08, yb + 0.08, 1.12))
        m.box(ACCENT, (x - 0.1, yb - 0.1, 1.12), (x + 0.1, yb + 0.1, 1.17))
        m.cyl(ACCENT, x, yb, 0.05, 1.17, 1.24, seg=8, r1=0.085, top=False)
        m.cyl(ACCENT, x, yb, 0.085, 1.24, 1.34, seg=8, r1=0.03)
        m.strut(TRIM, (x, yb, 1.0), (x, PY + 0.2, BASE + 0.9), 0.09, 0.07)
        m.strut(TRIM, (x, yb, 0.22), (x, PY + 0.2, BASE + 0.14), 0.05, 0.06)
        for i in range(8):
            t = (i + 0.7) / 8.4
            y = yb + t * (PY + 0.2 - yb)
            z = 0.22 + t * (BASE + 0.14 - 0.22)
            m.box(TRIM, (x - 0.018, y - 0.018, z), (x + 0.018, y + 0.018, 1.0 + t * (BASE + 0.9 - 1.0)), skip=("z0", "z1"))


def sunburst(F, u, z, r, w, rays=9, a0=0.0, a1=math.pi):
    """A half sun: rays fanning from (u, z), alternately trim and accent, round a boss."""
    for i in range(rays):
        b0, b1 = a0 + (a1 - a0) * i / rays, a0 + (a1 - a0) * (i + 1) / rays
        lift = 0.03 if i % 2 == 0 else 0.015
        p = lambda a, q, ww: F.p(u + math.cos(a) * q, z + math.sin(a) * q, w + ww)  # noqa: E731
        mid = (b0 + b1) / 2
        F.m.poly(ACCENT if i % 2 == 0 else TRIM, [p(b0, r * 0.22, 0.005), p(b0, r, 0.005), p(mid, r, lift), p(mid, r * 0.22, lift)], out=F.n)
        F.m.poly(ACCENT if i % 2 == 0 else TRIM, [p(mid, r * 0.22, lift), p(mid, r, lift), p(b1, r, 0.005), p(b1, r * 0.22, 0.005)], out=F.n)
    boss = [(u + math.cos(a) * r * 0.24, z + math.sin(a) * r * 0.24) for a in (a0 + (a1 - a0) * i / 8 for i in range(9))]
    F.m.poly(TRIM, [F.p(a, b, w + 0.05) for a, b in boss], out=F.n)
    for (u0, v0), (u1, v1) in zip(boss, boss[1:]):
        F.m.poly(TRIM, [F.p(u0, v0, w), F.p(u1, v1, w), F.p(u1, v1, w + 0.05), F.p(u0, v0, w + 0.05)], out=F.t * ((u0 + u1) / 2 - u) + Z * ((v0 + v1) / 2 - z + 0.001))


def porch_gable(m):
    """The little gable over the steps, a sunburst in it."""
    cx = (STEP[0] + STEP[1]) / 2
    hw, k = 1.15, 0.85
    zp = BEAM + 0.36
    F = Side(m, (cx, PY - 0.14, 0), (1, 0, 0), (0, -1, 0))
    F.m.poly("scallop", [F.p(-hw, zp, 0), F.p(hw, zp, 0), F.p(0, zp + hw * k, 0)], out=F.n)
    sunburst(F, 0, zp + 0.08, 0.66, 0.02)
    F.box(TRIM, -hw - 0.1, hw + 0.1, zp - 0.08, zp + 0.05, -0.2, 0.1, skip=())
    gable_planes(m, F, 0, hw, zp, k, over=0.22, rake=0.2, back=2.4, t=0.09)


def gable_planes(m, F, u, hw, zp, k, over, rake, back, t=0.14):
    """A gable roof on facade F: two slate slopes running `back` metres in, soffits, barge boards and a ridge roll."""
    zr = zp + hw * k
    ze = zp - over * k
    for s in (-1, 1):
        ue = u + s * (hw + over)
        m.slope("slate", [F.p(ue, ze + t, rake), F.p(ue, ze + t, -back), F.p(u, zr + t, -back), F.p(u, zr + t, rake)], out=F.t * s * k + Z)
        m.poly(TRIM, [F.p(ue, ze, rake), F.p(ue, ze, -back), F.p(u, zr, -back), F.p(u, zr, rake)], out=-F.t * s * k - Z)
        m.poly(TRIM, [F.p(ue, ze, rake), F.p(ue, ze, -back), F.p(ue, ze + t, -back), F.p(ue, ze + t, rake)], out=F.t * s)
        # The barge board, deeper than the roof, an accent bead along its edge.
        for w0, w1, lo, hi, role in ((rake - 0.05, rake, 0.16, t + 0.02, TRIM), (rake, rake + 0.025, 0.02, t + 0.03, ACCENT)):
            a, b = (ue, ze), (u, zr)
            for w_, o in ((w1, F.n), (w0, -F.n)):
                m.poly(role, [F.p(a[0], a[1] - lo, w_), F.p(b[0], b[1] - lo, w_), F.p(b[0], b[1] + hi, w_), F.p(a[0], a[1] + hi, w_)], out=o)
            m.poly(role, [F.p(a[0], a[1] - lo, w0), F.p(b[0], b[1] - lo, w0), F.p(b[0], b[1] - lo, w1), F.p(a[0], a[1] - lo, w1)], out=-Z)
            m.poly(role, [F.p(a[0], a[1] - lo, w0), F.p(a[0], a[1] + hi, w0), F.p(a[0], a[1] + hi, w1), F.p(a[0], a[1] - lo, w1)], out=F.t * s)
    m.strut("lead", F.p(u, zr + t + 0.01, rake + 0.03), F.p(u, zr + t + 0.01, -back), 0.12, 0.08)
    return zr


# ---- the roof ------------------------------------------------------------------------------


def finial(m, x, y, z, h=0.9, r=0.05, role="iron"):
    m.cyl(role, x, y, r * 1.6, z - 0.05, z + 0.08, seg=8, r1=r * 0.7, top=False)
    m.cyl(role, x, y, r * 0.5, z + 0.08, z + h, seg=6, r1=0.006)
    for zc, q in ((z + h * 0.28, r * 1.5), (z + h * 0.5, r)):
        m.cyl(role, x, y, r * 0.5, zc - q, zc, seg=8, r1=q, top=False)
        m.cyl(role, x, y, q, zc, zc + q, seg=8, r1=r * 0.4, top=False)


def gable(m, F, u, hw, rake, back):
    """A big gable: fish-scale shingles over a belt, an arched pair of attic lights, a sunburst in the peak behind a collar."""
    zr = E + hw * KG
    a, b, c, e = u - 0.4, u + 0.4, E + 0.3, E + 1.1
    # The field round the window.
    k = KG
    at = lambda z: hw - (z - E) / k  # the half-width at height z  # noqa: E731
    for z0, z1, lo, hi in ((E, c, 0, 0), (c, e, 0.4, 0.4), (e, zr, 0, 0)):
        for s in (-1, 1):
            F.m.slope("scallop", [F.p(u + s * lo, z0, 0), F.p(u + s * at(z0), z0, 0), F.p(u + s * max(at(z1), 0.001), z1, 0), F.p(u + s * hi, z1, 0)] if at(z1) > 0.01 else [F.p(u, z0, 0), F.p(u + s * at(z0), z0, 0), F.p(u, z1, 0)], out=F.n)
    F.m.poly(TRIM, [F.p(a, e, 0), F.p(b, e, 0), F.p(b, e, -DEPTH), F.p(a, e, -DEPTH)], out=-Z)
    for uu, o in ((a, F.t), (b, -F.t)):
        F.m.poly(TRIM, [F.p(uu, c, 0), F.p(uu, c, -DEPTH), F.p(uu, e, -DEPTH), F.p(uu, e, 0)], out=o)
    window(F, a, b, c, e, head=False)
    F.box(TRIM, u - hw - 0.06, u + hw + 0.06, E - 0.05, E + 0.1, 0, 0.12, skip=())
    n = round(2 * hw / 0.2)
    for i in range(n):
        q = u - hw + (i + 0.5) * 2 * hw / n
        F.box(ACCENT, q - 0.045, q + 0.045, E - 0.14, E - 0.05, 0.03, 0.1)
    # The truss in the peak, standing out under the barge boards: a collar, a king post, the sun behind.
    zc = zr - 0.95
    hc = at(zc)
    sunburst(F, u, zc + 0.05, 0.56, rake - 0.16)
    F.m.poly(TRIM, [F.p(u - hc, zc, rake - 0.17), F.p(u + hc, zc, rake - 0.17), F.p(u, zr, rake - 0.17)], out=F.n)
    F.box(TRIM, u - hc - 0.1, u + hc + 0.1, zc - 0.1, zc + 0.05, rake - 0.18, rake - 0.04, skip=())
    n = 2 * round(hc / 0.16)
    for i in range(n + 1):
        q = u - hc + i * 2 * hc / n
        F.box(ACCENT, q - 0.02, q + 0.02, zc - 0.24, zc - 0.1, rake - 0.13, rake - 0.09, skip=("top",))
    for s in (-1, 1):
        # Carved brackets at the eaves.
        q = u + s * (hw - 0.06)
        F.box(TRIM, q - 0.06, q + 0.06, E - 0.55, E - 0.05, 0.03, 0.14)
        F.box(TRIM, q - 0.06, q + 0.06, E - 0.26, E - 0.05, 0.14, rake - 0.06, skip=())
    gable_planes(F.m, F, u, hw, E, KG, over=0.35, rake=rake, back=back)
    p = F.p(u, zr + 0.15, rake)
    finial(m, p.x, p.y, p.z, h=0.8)


def roof(m):
    cx, cy = (X0 + X1) / 2, (Y0 + Y1) / 2
    W, D = X1 - X0, Y1 - Y0
    block = [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)]
    ov, t, top = 0.45, 0.12, 2.7
    ze = E - ov * K
    # Boxed eaves with a gutter, the slopes, and the deck in lead behind iron cresting.
    m.psweep(TRIM, block, [(0.0, ze), (ov, ze), (ov, ze + t)])
    m.psweep("gutter", block, [(ov, ze + 0.02), (ov + 0.1, ze + 0.04), (ov + 0.1, ze + t + 0.01), (ov, ze + t + 0.01)])
    m.proof("slate", block, [(ov, ze + t), (-top, E + top * K + t)])
    zd = E + top * K + t
    m.psweep("lead", block, [(-top + 0.08, zd - 0.05), (-top + 0.08, zd + 0.06), (-top - 0.1, zd + 0.06)])
    m.poly("lead", [(x - math.copysign(top, x - cx), y - math.copysign(top, y - cy), zd + 0.05) for x, y in block], out=Z)
    hx, hy = W / 2 - top, D / 2 - top
    for sx, sy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
        m.strut("lead", (cx + sx * (W / 2 + ov), cy + sy * (D / 2 + ov), ze + t + 0.02), (cx + sx * hx, cy + sy * hy, zd + 0.02), 0.13, 0.08)
        finial(m, cx + sx * hx, cy + sy * hy, zd + 0.06, h=0.75, r=0.04)
    for F, h in ((Side(m, (cx, cy - hy, 0), (1, 0, 0), (0, -1, 0)), hx), (Side(m, (cx, cy + hy, 0), (-1, 0, 0), (0, 1, 0)), hx), (Side(m, (cx + hx, cy, 0), (0, 1, 0), (1, 0, 0)), hy), (Side(m, (cx - hx, cy, 0), (0, -1, 0), (-1, 0, 0)), hy)):
        z = zd + 0.06
        for dz in (0.06, 0.3):
            F.box("iron", -h, h, z + dz, z + dz + 0.025, -0.012, 0.012, skip=())
        n = round(2 * h / 0.17)
        for i in range(n):
            u = -h + (i + 0.5) * 2 * h / n
            F.box("iron", u - 0.011, u + 0.011, z, z + 0.42, -0.011, 0.011, skip=("bottom",))
            m.strut("iron", F.p(u - 0.06, z + 0.34, 0), F.p(u, z + 0.47, 0), 0.02)
            m.strut("iron", F.p(u + 0.06, z + 0.34, 0), F.p(u, z + 0.47, 0), 0.02)
    F, _, _ = frame(m, "wing")
    gable(m, F, (WX0 + WX1) / 2, (WX1 - WX0) / 2, 0.45, WY * -1 + 0.1)
    F, _, _ = frame(m, "side")
    gable(m, F, (BY0 + BY1) / 2, (BY1 - BY0) / 2, 0.45, BX - 0.8)


def turret_top(m):
    """The turret above the plate: shingled walls with a light in each open facet, a bracketed eave, the witch's hat."""
    hw = TR * T8
    for k in range(8):
        F = facet(m, k)
        win = k not in (4, 5)  # those face into the roof
        a, b, c, e = -0.38, 0.38, E + 0.72, E + 1.72
        F.wall("scallop", -hw, hw, E - 0.5, TE, [(a, b, c, e)] if win else [], depth=DEPTH, reveal=TRIM)
        if win:
            window(F, a, b, c, e, head=False)
        F.box(TRIM, -hw - 0.02, hw + 0.02, E + 0.3, E + 0.42, 0, 0.07)
        F.box(TRIM, -hw - 0.02, hw + 0.02, TE - 0.26, TE, 0, 0.05)
        for s in (-1, 1):
            F.box(TRIM, s * hw, s * (hw - 0.07), E, TE, 0, 0.03)
        for u in (-0.5, -0.17, 0.17, 0.5):
            F.box(ACCENT, u - 0.04, u + 0.04, TE - 0.3, TE - 0.02, 0.05, 0.16)
            F.box(ACCENT, u - 0.04, u + 0.04, TE - 0.14, TE - 0.02, 0.16, 0.36, skip=())
    o = octagon()
    m.psweep(TRIM, o, [(0.0, TE - 0.02), (0.46, TE - 0.02), (0.5, TE + 0.12)])
    hat = [(0.52, TE + 0.12), (0.28, TE + 0.24), (-0.02, TE + 0.58), (-0.25, TE + 1.05), (-TR + 0.05, TE + HAT)]
    rings = m.proof("slate", o, hat)
    for r0, r1 in zip(rings, rings[1:]):
        for p, q in zip(r0, r1):
            m.strut("lead", p, q, 0.07, 0.05)
    z = TE + HAT
    m.cyl("lead", TX, TY, 0.1, z - 0.12, z + 0.06, seg=10, r1=0.06)
    finial(m, TX, TY, z + 0.03, h=1.25, r=0.075)


def chimney(m, z0, z1):
    """The stack on the left wall: brick with sunk panels, a stone-capped, corbelled head above the ridge."""
    y, hy = 2.55, 0.62
    x0, x1 = X0 - 0.5, X0 + 0.25
    b = lambda role, d, a, c, **kw: m.box(role, (x0 - d, y - hy - d, a), (x1 + d, y + hy + d, c), **kw)  # noqa: E731
    if z0 == 0:
        b("fieldstone", 0.08, 0, BASE, skip=("z0", "x1"))
        b("stone", 0.05, BASE, BASE + 0.1, skip=("x1",))
        b("brick", 0.0, BASE + 0.1, z1, skip=("x1", "z0", "z1"))
        return
    if z0 < E:
        b("brick", 0.0, z0, z1, skip=("x1", "z0"))
        F = Side(m, (x0, y, 0), (0, -1, 0), (-1, 0, 0))
        for u0, u1, za, zb in ((-0.42, -0.34, z0 + 0.6, z1 - 0.5), (0.34, 0.42, z0 + 0.6, z1 - 0.5), (-0.04, 0.04, z0 + 0.6, z1 - 0.5), (-0.42, 0.42, z1 - 0.58, z1 - 0.5), (-0.42, 0.42, z0 + 0.52, z0 + 0.6)):
            F.box("brick", u0, u1, za, zb, 0, 0.05)
        return
    b("brick", 0.0, z0, z1 - 0.7, skip=("z0",))
    for i, d in enumerate((0.05, 0.1, 0.15)):
        b("brick", d, z1 - 0.7 + i * 0.14, z1 - 0.56 + i * 0.14)
    b("brick", 0.06, z1 - 0.28, z1 - 0.1)
    b("stone", 0.16, z1 - 0.1, z1)
    for dy in (-0.34, 0.0, 0.34):
        m.cyl("terracotta", (x0 + x1) / 2, y + dy, 0.13, z1, z1 + 0.42, seg=10, r1=0.1)
        m.cyl("terracotta", (x0 + x1) / 2, y + dy, 0.13, z1 + 0.42, z1 + 0.5, seg=10, r1=0.13)
