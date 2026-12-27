# L10, the cathedral: French Gothic of about 1250, cruciform, on its whole
# block with its west front to the Green. Twin towers under crocketed stone
# spires; between them the great portal of four orders in a gabled porch, the
# rose, and an open gallery of kings before the nave's gable. The nave and
# choir are the classic section: aisles under lean-to roofs, flying
# buttresses leaping them from pinnacled piers to a tall clerestory; the
# transepts end in a rose over a portal between stair turrets, the choir in a
# five-sided apse whose flyers stand round it like spokes. A lead flèche rides
# the crossing with copper apostles stepping down the roofs to it.
#
# Every window is bar tracery (window()): lancets under a foiled circle,
# solved so the circle touches the arches round it. The glass is drawn here
# too (stained_tex, rose_tex): dark by day, lit from inside at night.
#
# Laid out like every model, its front toward -y; the app turns it a quarter
# round to face the Green across its site (DEFS.l10 in real.ts).
#
# Pieces (base at the origin, stacked by the app):
#   ground  aisles, portals, the towers' first stage, to 8.6 m
#   upper   clerestory, aisle roofs, flying buttresses, the roses, to 18.4 m
#   crown   parapets, gables, the gallery of kings, the belfries, to 29.6 m
#   roof    the slate roofs, the spires and the flèche
#   ruin    what stands in the crown's place when the city has wrecked it:
#           broken towers, two gables, the last of the roof's charred trusses
import math
import random

import numpy as np
from mathutils import Vector

from civic import _ellipsoid, lathe
from l8_museum import face_x, face_y
from lib import Model, Side, Z, fbm, fpoly, lattice, normals, srgb

ID = "l10"
G = 8.6  # the towers' first string, the aisles' parapet
UP = 18.4  # the nave's cornice
BEL = 29.6  # the towers' cornice
RIDGE = 27.0
APEX = 52.0  # the spires
FL = 0.6  # the doors' threshold
NX = 4.9  # the clerestory's walls, half the vessel's width
AX = 9.9  # the aisles' walls
AW = 7.8  # their height, under the parapet
LEAN = 10.9  # where the aisle roofs meet the clerestory
TX, THW, THD = 7.9, 3.4, 3.5  # the towers: centre x, half width, half depth (front at y = 0)
BAY = 4.4
NAVE = 7.0  # the nave starts at the towers' back
YT0 = NAVE + 4 * BAY  # the transept's west wall
YC = YT0 + NX  # the crossing
YT1 = YC + NX
APSE = YT1 + 2 * BAY  # the apse's centre
TE = 13.5  # the transepts' end walls
WF = 0.5  # the nave's west wall, between the towers
STEP = 0.35
SHIFT = -((WF - 1.9 - 0.5 - 3 * STEP) + (APSE + AX + 1.5)) / 2
ST = "minster"  # coursed walling
CV = "carved"  # tracery, shafts, everything the mason cut


# ---- the glass ------------------------------------------------------------------------

BLUES = [srgb(18, 44, 150), srgb(30, 74, 190), srgb(12, 30, 110), srgb(48, 110, 205)]
REDS = [srgb(168, 16, 26), srgb(196, 30, 30), srgb(130, 8, 30)]
GOLDS = [srgb(236, 172, 48), srgb(214, 140, 30), srgb(244, 200, 96)]
WHITES = [srgb(214, 224, 210), srgb(196, 212, 206)]
GREENS = [srgb(26, 118, 70), srgb(60, 140, 60)]
VIOLETS = [srgb(96, 40, 124), srgb(124, 58, 130)]
SKIN = [srgb(222, 184, 150)]
PALETTE = [BLUES, REDS, GOLDS, WHITES, GREENS, VIOLETS, SKIN]
BLU, RED, GLD, WHT, GRN, VIO, SKN = range(7)


def leaded(part, colour, cells, seed, lead=2):
    """Coloured glass from a map of parts: each part is cut into pieces along
    `cells`, every piece its own tone, black lead wherever two pieces meet."""
    rng = np.random.default_rng(seed)
    _, ids = np.unique(part.astype(np.int64) * 100003 + cells, return_inverse=True)
    ids = ids.reshape(part.shape)
    n = ids.max() + 1
    tone, which = rng.random(n)[ids], rng.random(n)[ids]
    out = np.zeros((*part.shape, 3), np.float32)
    for c, shades in enumerate(PALETTE):
        k = np.stack(shades)[(which * len(shades) * 0.9999).astype(int)]
        out = np.where((colour == c)[..., None], k, out)
    out = out * (0.7 + 0.5 * tone)[..., None]
    edge = np.zeros(part.shape, bool)
    for d in range(1, lead + 1):
        edge |= (ids != np.roll(ids, d, 0)) | (ids != np.roll(ids, d, 1))
    out[edge] = srgb(10, 10, 12)
    return out


def voronoi(x, y, nx, ny, seed):
    """The nearest seed of a jittered nx x ny grid, periodic over the unit square."""
    p = np.random.default_rng(seed).random((ny, nx, 2)) * 0.7 + 0.15
    gx, gy = x * nx, y * ny
    ix, iy = np.floor(gx).astype(int), np.floor(gy).astype(int)
    best, bid = np.full(x.shape, 9.0), np.zeros(x.shape, int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            cx, cy = (ix + dx) % nx, (iy + dy) % ny
            d = (gx - ix - dx - p[cy, cx, 0]) ** 2 + (gy - iy - dy - p[cy, cx, 1]) ** 2
            near = d < best
            best[near], bid[near] = d[near], (cy * nx + cx)[near]
    return bid


def stained_tex(t, n=1024):
    """Four strips of leaded glass side by side, each one light wide and four
    light-widths tall: medallions of figures on blue, the same on ruby, tall
    saints under canopies, and a jewelled diaper for the tracery above."""
    w = n // 4
    y, x = np.mgrid[0:n, 0:w].astype(np.float32)
    f, g = (x + 0.5) / w, 4 * (1 - (y + 0.5) / n)  # across 0..1, up 0..4
    small = voronoi(f, g / 4, 9, 36, 5)
    strips = []

    def figure(part, col, cu, cv, s, robe, mantle, tag):
        """A robed figure s tall standing at (cu, cv): halo, head, mantle over a robe."""
        u, v = (f - cu) / s, (g - cv) / s
        half = 0.14 + 0.1 * np.clip(0.75 - v, 0, 1)
        for test, c, k in (
            ((np.abs(u) < half) & (v > 0) & (v < 0.76), robe, 1),
            ((np.abs(u) < half) & (v > 0) & (v < 0.76) & (u + 0.25 * v > 0.12), mantle, 2),
            (np.hypot(u, v - 0.86) < 0.16, GLD, 3),
            (np.hypot(u, v - 0.86) < 0.085, SKN, 4),
        ):
            part[test], col[test] = tag * 10 + k, c

    def border(part, col, a, b):
        e = np.minimum(f, 1 - f)
        k = np.floor(g * 8).astype(int)
        side = e < 0.1
        part[side], col[side] = 9000 + k[side] * 2 + (f[side] > 0.5), np.where(k % 2, a, b)[side]
        line = (e >= 0.1) & (e < 0.13)
        part[line], col[line] = 8999, WHT

    for ground, inner, a, b, seed in ((BLU, RED, RED, GLD, 11), (RED, BLU, BLU, WHT, 12)):
        part, col = np.zeros((n, w), int), np.full((n, w), ground)
        lat = (np.floor((f + g) * 9) + np.floor((f - g) * 9)).astype(int) % 5 == 0
        part[lat], col[lat] = 1, GRN if ground == RED else VIO
        for i in range(4):
            r = np.hypot(f - 0.5, g - i - 0.5)
            for rr, c, k in ((0.37, GLD, 2), (0.335, inner, 3)):
                part[r < rr], col[r < rr] = 100 * i + k, c
            keep = r < 0.335
            p2, c2 = part.copy(), col.copy()
            figure(p2, c2, 0.4, i + 0.22, 0.52, WHT if i % 2 else GRN, VIO, 20 + i)
            figure(p2, c2, 0.62, i + 0.2, 0.46, GLD if i % 2 else WHT, GRN if i % 2 else BLU if ground == RED else RED, 30 + i)
            part[keep], col[keep] = p2[keep], c2[keep]
        border(part, col, a, b)
        strips.append(leaded(part, col, small, seed))
    part, col = np.zeros((n, w), int), np.full((n, w), BLU)
    for i in range(2):
        z0 = i * 2.0
        niche = (np.abs(f - 0.5) < 0.36) & (g > z0 + 0.12) & (g < z0 + 1.62)
        part[niche], col[niche] = 50 + i, RED if i else GRN
        figure(part, col, 0.5, z0 + 0.2, 1.3, WHT if i else VIO, BLU if i else GLD, 40 + i)
        gable = (g > z0 + 1.45) & (g < z0 + 1.95 - 1.3 * np.abs(f - 0.5)) & (np.abs(f - 0.5) < 0.37)
        part[gable], col[gable] = 60 + i, GLD
        foot = (np.abs(f - 0.5) < 0.37) & (g > z0) & (g < z0 + 0.13)
        part[foot], col[foot] = 70 + i, WHT
    border(part, col, BLU, WHT)
    strips.append(leaded(part, col, small, 13))
    # The diaper: ruby and gold bosses where the quarries of blue meet.
    a, b = (f + g) * 4, (f - g) * 4
    part = np.floor(a).astype(int) % 32 * 64 + np.floor(b).astype(int) % 32
    col = np.where((np.floor(a) + np.floor(b)).astype(int) % 3 == 0, VIO, BLU)
    boss = np.hypot(a - np.round(a), b - np.round(b))
    part, col = np.where(boss < 0.32, 5000 + np.round(a).astype(int) % 32 * 64 + np.round(b).astype(int) % 32, part), np.where(boss < 0.32, RED, col)
    part, col = np.where(boss < 0.14, part + 5000, part), np.where(boss < 0.14, GLD, col)
    strips.append(leaded(part, col, np.zeros((n, w), int), 14))
    img = np.concatenate(strips, 1)
    t.save("stained_col", img * (0.8 + 0.4 * lattice(n, 128, 128, np.random.default_rng(15)))[..., None])


def rose_tex(t, n=1024):
    """A rose window's glass over the unit square: a gold hub, twelve petals
    blue and ruby by turns with a medallion each, twelve roundels round the rim."""
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    u, v = (x + 0.5) / n * 2 - 1, 1 - (y + 0.5) / n * 2
    r, th = np.hypot(u, v), (np.arctan2(v, u) / math.tau) % 1
    k = np.floor(th * 12 + 0.5).astype(int) % 12  # the petal
    part, col = k + 1, np.where(k % 2, RED, BLU)
    a = (th * 12 + 0.5) % 1 - 0.5
    edge = np.abs(a) > 0.38
    part, col = np.where(edge, 20 + k, part), np.where(edge, GLD, col)
    for rr, rad, c, tag in ((0.52, 0.085, WHT, 40), (0.52, 0.055, GRN, 60)):
        m = np.hypot(r - rr, a / 12 * math.tau * r) < rad
        part, col = np.where(m, tag + k, part), np.where(m, c, col)
    rim = r > 0.68
    part, col = np.where(rim, 80, part), np.where(rim, BLU, col)
    k2 = np.floor(th * 12).astype(int) % 12
    a2 = th * 12 % 1 - 0.5
    for rad, c, tag in ((0.13, GLD, 100), (0.1, RED, 120), (0.05, WHT, 140)):
        m = np.hypot(r - 0.83, a2 / 12 * math.tau * r) < rad
        part, col = np.where(m, tag + k2, part), np.where(m, np.where(k2 % 2, c, VIO if c == RED else c), col)
    for rr, c, tag in ((0.2, GLD, 200), (0.165, RED, 201), (0.09, WHT, 202)):
        part, col = np.where(r < rr, tag, part), np.where(r < rr, c, col)
    cells = np.where(r < 0.2, 5000 + np.floor(th * 12).astype(int), voronoi(th, np.clip(r, 0, 0.999), 72, 14, 21))
    t.save("rose_col", leaded(part, col, cells, 22) * (0.8 + 0.4 * lattice(n, 128, 128, np.random.default_rng(23)))[..., None])


def minster_tex(t, n=1024):
    """Cathedral masonry: squared limestone in courses of 0.28 to 0.36 m, the
    blocks as long as the quarry gave them, each its own tone and bed, thin
    lime joints, arrises worn round; tile 3 x 2.56 m."""
    W, courses = 3.0, [0.30, 0.34, 0.28, 0.36, 0.32, 0.30, 0.34, 0.32]
    y, x = np.mgrid[0:n, 0:n].astype(np.float32)
    u, v = x / n * W, y / n * sum(courses)
    tops = np.concatenate([[0], np.cumsum(courses)])
    row = np.clip(np.searchsorted(tops, v, side="right") - 1, 0, 7)
    ey = np.minimum(v - tops[row], tops[row + 1] - v)
    rng = np.random.default_rng(301)
    ids, ex = np.zeros((n, n), int), np.zeros((n, n), np.float32)
    for c in range(8):
        w = rng.uniform(0.42, 0.95, 5)
        e = np.concatenate([[0], np.cumsum(w / w.sum() * W)])
        sel = row == c
        q = (u[sel] + rng.random() * W) % W
        k = np.clip(np.searchsorted(e, q, side="right") - 1, 0, 4)
        ids[sel], ex[sel] = c * 5 + k, np.minimum(q - e[k], e[k + 1] - q)
    edge = np.minimum(ex, ey)
    joint = edge < 0.0045
    tone, warm = rng.random(40)[ids], rng.random(40)[ids]
    off = (rng.random(40)[ids] * n).astype(int)
    bed = fbm(n, 6, 6, 302, stretch=(1, 4))[(y.astype(int) + off) % n, (x.astype(int) + off * 3) % n]
    grain, blot = fbm(n, 128, 3, 303), fbm(n, 5, 5, 304)
    col = np.ones((n, n, 3), np.float32) * srgb(226, 211, 182)
    col *= (0.8 + 0.2 * tone + 0.16 * (bed - 0.5) + 0.12 * (blot - 0.5) + 0.08 * (grain - 0.5))[..., None]
    col *= 1 + 0.1 * (warm - 0.5)[..., None] * np.array([0.6, 0.0, -1.0], np.float32)
    col *= (0.8 + 0.2 * np.clip(edge / 0.02, 0, 1))[..., None]
    col[joint] = srgb(158, 146, 124)
    h = np.clip((edge - 0.003) / 0.014, 0, 1) ** 0.5 + 0.1 * bed + 0.06 * grain
    t.save("minster_col", col)
    t.save("minster_nrm", normals(h, 3.5))


TEXTURES = (stained_tex, rose_tex, minster_tex)


# ---- the model ------------------------------------------------------------------------


def build(out, bake=True):
    M = Model(ID, seed=83)
    M.sharp = math.radians(40)
    m = M.m
    M.piece("ground")
    west_steps(m)
    west_front(m)
    for s in (-1, 1):
        tower_foot(m, s)
        transept_foot(m, s)
    aisles(m)
    M.piece("upper", (0, 0, G))
    west_rose(m)
    clerestory(m)
    for s in (-1, 1):
        tower_middle(m, s)
        transept_rose(m, s)
    M.piece("crown", (0, 0, UP))
    kings(m)
    parapets(m)
    for s in (-1, 1):
        belfry(m, s)
        transept_gable(m, s)
    M.piece("roof", (0, 0, BEL))
    roofs(m)
    for s in (-1, 1):
        spire(m, s)
    fleche(m)
    # Built aside, so the crown it stands in for doesn't shade it in the bake.
    M.piece("ruin", (0, 200, UP))
    n = len(m.bm.verts)
    ruin(m)
    for v in list(m.bm.verts)[n:]:
        v.co.y += 200
    planar_uvs(m)
    for mesh in (M.m, M.cut, M.decal):
        for v in mesh.bm.verts:
            v.co.y += SHIFT
    M.export(out, bake)


def planar_uvs(m):
    """UVs in metres on each face's own plane, v up the slope: finish() maps by
    the nearest axis, which stretches the courses on the apse and the spires."""
    for f in m.bm.faces:
        if f[m.fixed]:
            continue
        n = f.normal
        if abs(n.z) > 0.95:
            t, s = Vector((1, 0, 0)), Vector((0, 1, 0))
        else:
            t = Vector((-n.y, n.x, 0)).normalized()
            s = n.cross(t)
        for loop in f.loops:
            loop[m.uv].uv = (loop.vert.co.dot(t), loop.vert.co.dot(s))
        f[m.fixed] = 1


# ---- arches, openings and tracery ------------------------------------------------------


class Slope(Side):
    """A facade that leans: z runs up the slope `s` rather than straight up."""

    def __init__(self, m, o, t, s):
        t, s = Vector(t).normalized(), Vector(s).normalized()
        super().__init__(m, o, t, t.cross(s))
        self.s = s
        self.square = False

    def p(self, u, z, w=0.0):
        return self.o + self.t * u + self.s * z + self.n * w


def arch(a, b, spring, k=1.0, d=0.0, n=6):
    """A pointed arch over a..b from its left foot to its right, struck with a
    radius of k spans; `d` moves it out (concentric orders of one arch)."""
    s = b - a
    r = k * s
    th = math.acos((r - s / 2) / (r + d))
    left = [(a + r - (r + d) * math.cos(th * i / n), spring + (r + d) * math.sin(th * i / n)) for i in range(n + 1)]
    return left + [(a + b - u, z) for u, z in reversed(left[:-1])]


def rise(span, k=1.0):
    return span * math.sqrt(k - 0.25)


def circle(u, z, r, n=16, a0=0.0):
    return [(u + r * math.cos(a0 + i / n * math.tau), z + r * math.sin(a0 + i / n * math.tau)) for i in range(n)]


def foil(u, z, r, n=4, seg=4, a0=math.pi / 2):
    """The outline of an n-foil (a quatrefoil, a trefoil) inside a circle of radius r."""
    a = math.pi / n
    f = 1.2 * r * math.sin(a) / (1 + math.sin(a))
    R = r - f  # the lobes' centres; they overlap, so the cusps stay blunt
    t = R * math.cos(a) + math.sqrt(f * f - (R * math.sin(a)) ** 2)
    h = math.atan2(t * math.sin(a), t * math.cos(a) - R)
    out = []
    for i in range(n):
        c = a0 + i / n * math.tau
        out += [(u + (r - f) * math.cos(c) + f * math.cos(c - h + 2 * h * j / seg), z + (r - f) * math.sin(c) + f * math.sin(c - h + 2 * h * j / seg)) for j in range(seg)]
    return out


def ribbon(F, role, pts, t, w0, w1, closed=False, ch=0.0, skip=None):
    """A moulded bar along a line of (u, z) points on facade F: t wide where it
    leaves the wall at w0, chamfered to ch * t at its face w1 (0: to an
    arris, two faces instead of three). `skip` drops the side on its left (0)
    or right (2) where a wall hides it."""
    P = [Vector(p) for p in pts]
    n = len(P)
    rows = []
    for i in range(n):
        d0 = P[i] - P[i - 1] if i or closed else P[1] - P[0]
        d1 = P[(i + 1) % n] - P[i] if i < n - 1 or closed else d0
        n0, n1 = Vector((-d0.y, d0.x)).normalized(), Vector((-d1.y, d1.x)).normalized()
        b = (n0 + n1).normalized()
        b = b / max(0.5, b.dot(n0))
        h = t / 2
        rows.append([F.p(*(P[i] + b * h), w0), F.p(*(P[i] + b * h * ch), w1), F.p(*(P[i] - b * h * ch), w1), F.p(*(P[i] - b * h), w0)])
    for i in range(n if closed else n - 1):
        A, B = rows[i], rows[(i + 1) % n]
        side = (A[0] - A[3]) + (B[0] - B[3])
        for j, out in ((0, side), (1, F.n), (2, -side)):
            if j == skip or (j == 1 and ch == 0):
                continue
            F.m.poly(role, [A[j], B[j], B[j + 1], A[j + 1]], out=out)


def bar(F, role, u, z0, z1, t, w0, w1, ch=0.4):
    ribbon(F, role, [(u, z0), (u, z1)], t, w0, w1, ch=ch)


class Op:
    """A pointed opening: a..b, from its sill to its springing, k its arch, D its depth."""

    def __init__(self, uc, h, sill, spring, k=1.0, D=0.5):
        self.uc, self.h, self.a, self.b = uc, h, uc - h, uc + h
        self.sill, self.spring, self.k, self.D = sill, spring, k, D
        self.apex = spring + rise(2 * h, k)


def gwall(F, u0, u1, z0, z1, ops=(), role=ST, n=4, reveal=CV):
    """A wall with pointed openings: one face between, below and above each, and
    the reveals; the sills are weathered."""
    u = u0
    for o in sorted(ops, key=lambda o: o.a):
        if o.a > u + 1e-6:
            F.quad(role, u, o.a, z0, z1)
        if o.sill > z0 + 1e-6:
            F.quad(role, o.a, o.b, z0, o.sill)
        pts = arch(o.a, o.b, o.spring, o.k, n=n)
        fpoly(F, role, pts + [(o.b, z1), (o.a, z1)])
        u = o.b
        if not o.D:
            continue  # a porch stands in it
        m = F.m
        for e, out in ((o.a, F.t), (o.b, -F.t)):
            m.poly(reveal, [F.p(e, o.sill), F.p(e, o.sill, -o.D), F.p(e, o.spring, -o.D), F.p(e, o.spring)], out=out)
        for (p, q), (p1, q1) in zip(pts, pts[1:]):
            m.poly(reveal, [F.p(p, q), F.p(p1, q1), F.p(p1, q1, -o.D), F.p(p, q, -o.D)], out=F.t * (o.uc - (p + p1) / 2) - Z * 0.4)
        m.poly(reveal, [F.p(o.a, o.sill), F.p(o.b, o.sill), F.p(o.b, o.sill + o.D * 0.6, -o.D), F.p(o.a, o.sill + o.D * 0.6, -o.D)], out=F.n + Z)
    if u1 > u + 1e-6:
        F.quad(role, u, u1, z0, z1)


def seat(R, h, spring, s2, R2):
    """The circle over a pair of lancets: centred on the window's axis, it
    touches the main arch (radius R over half-span h) and the lancets' arches
    (radius R2, springing at s2 from the mullion). Returns (z, r)."""
    main = lambda z: R - math.hypot(R - h, z - spring)  # noqa: E731
    lo, hi = s2, spring + math.sqrt(R * R - (R - h) ** 2)
    for _ in range(40):
        z = (lo + hi) / 2
        if math.hypot(R2, z - s2) - R2 < main(z):
            lo = z
        else:
            hi = z
    return lo, main(lo)


def window(F, o, lights=2, col=0, t=0.13, hood=True, n=4):
    """Bar tracery and stained glass in the opening `o`: `lights` lancets under
    a foiled circle, a hood mould over it on shafts either side."""
    a, b, h = o.a, o.b, o.h
    g, w1 = -o.D + 0.04, -o.D + 0.3
    R = 2 * h * o.k
    lw = 2 * h / lights
    s2 = o.spring - 0.12 * h if lights == 2 else o.spring - 0.5 * h
    # The tracery's field: the diaper, over the lancets' heads.
    head = [(a, s2)] + arch(a, b, o.spring, o.k, n=n) + [(b, s2)]
    uv = lambda u, z: ((3.02 + 0.96 * (u - a) / (2 * h)) / 4, (z - s2) / (8 * h))  # noqa: E731
    F.m.poly("stained", [F.p(u, z, g) for u, z in head], out=F.n, uvs=[uv(u, z) for u, z in head])
    sill = o.sill
    for i in range(lights):
        la = a + i * lw
        c = (col + (i if lights == 3 else 0)) % 3
        top = arch(la, la + lw, s2, o.k, n=3)
        pts = [(la, sill)] + top + [(la + lw, sill)]
        uv = lambda u, z: ((c + 0.02 + 0.96 * (u - la) / lw) / 4, (z - sill) / (4 * lw))  # noqa: E731,B023
        F.m.poly("stained", [F.p(u, z, g + 0.012) for u, z in pts], out=F.n, uvs=[uv(u, z) for u, z in pts])
        ribbon(F, CV, top, t, g, w1 - 0.05)
        if i:
            bar(F, CV, la, sill, s2, t * 1.15, g, w1)
        # Iron saddle bars across each light.
        for k in range(1, 3):
            z = sill + (s2 - sill) * k / 3
            F.quad("iron", la, la + lw, z - 0.02, z + 0.02, g + 0.05)
    if lights == 2:
        z, r = seat(R, h, o.spring, s2, h * o.k)
        r -= 0.02
        ribbon(F, CV, circle(o.uc, z, r - t * 0.3, 12), t * 1.1, g, w1 - 0.03, closed=True)
        ribbon(F, CV, foil(o.uc, z, r - t * 0.6, 4, 3, math.pi / 4), t * 0.55, g, w1 - 0.12, closed=True)
    else:
        # A big circle on the middle light's point.
        z0 = s2 + rise(lw, o.k) + t * 0.5
        lo, hi = z0, o.apex
        for _ in range(40):
            z = (lo + hi) / 2
            if R - math.hypot(R - h, z - o.spring) > z - z0:
                lo = z
            else:
                hi = z
        r = lo - z0
        ribbon(F, CV, circle(o.uc, lo, r - t * 0.2, 16), t, g, w1 - 0.02, closed=True, ch=0.4)
        ribbon(F, CV, foil(o.uc, lo, r - t * 0.7, 5, 3), t * 0.55, g, w1 - 0.12, closed=True)
    # The arch's inner moulding, and the hood with its stops.
    ribbon(F, CV, [(a + 0.03, sill)] + arch(a + 0.03, b - 0.03, o.spring, o.k, n=n) + [(b - 0.03, sill)], t * 1.3, g, w1 + 0.04, skip=0)
    if hood:
        ribbon(F, CV, arch(a, b, o.spring, o.k, 0.12, n=n), 0.17, 0, 0.13)
        for u in (a - 0.12, b + 0.12):
            F.box(CV, u - 0.1, u + 0.1, o.spring - 0.2, o.spring, 0, 0.15)
    F.box(CV, a - 0.12, b + 0.12, sill - 0.14, sill, 0, 0.12)


def rose(F, z, r, col=0):
    """A rose window: a cusped hub, twelve spokes on shafts carrying pointed
    petals, a ring of quatrefoiled roundels, all under moulded rims."""
    D = 0.55
    g, w1 = -D + 0.04, -D + 0.36
    pts = circle(0, z, r, 32)
    F.m.poly("rose", [F.p(u, q, g) for u, q in pts], out=F.n, uvs=[(0.5 + u / r / 2, 0.5 + (q - z) / r / 2) for u, q in pts])
    ribbon(F, CV, circle(0, z, r * 0.185, 12), 0.16, g, w1, closed=True)
    ribbon(F, CV, foil(0, z, r * 0.15, 6, 3), 0.06, g, w1 - 0.1, closed=True)
    ribbon(F, CV, circle(0, z, r * 0.685, 24), 0.13, g, w1 - 0.02, closed=True)
    for i in range(12):
        a = (i + 0.5) / 12 * math.tau
        c, s = math.cos(a), math.sin(a)
        ribbon(F, CV, [(c * r * 0.2, z + s * r * 0.2), (c * r * 0.56, z + s * r * 0.56)], 0.12, g, w1)
        # The petal between this spoke and the next: a pointed head.
        half = math.pi / 12
        b = a + half
        ribbon(F, CV, [(math.cos(b + e * half) * q * r, z + math.sin(b + e * half) * q * r) for e, q in ((-1, 0.54), (-0.8, 0.61), (-0.4, 0.655), (0, 0.675), (0.4, 0.655), (0.8, 0.61), (1, 0.54))], 0.1, g, w1 - 0.05)
        ribbon(F, CV, foil(c * r * 0.83, z + s * r * 0.83, r * 0.135, 4, 3, a), 0.07, g, w1 - 0.08, closed=True)
        ribbon(F, CV, circle(c * r * 0.83, z + s * r * 0.83, r * 0.142, 10, a), 0.09, g, w1 - 0.04, closed=True)
    ribbon(F, CV, circle(0, z, r - 0.05, 32), 0.22, g, w1 + 0.08, closed=True)
    ribbon(F, CV, circle(0, z, r + 0.14, 32), 0.26, 0, 0.16, closed=True)
    ribbon(F, CV, circle(0, z, r + 0.42, 24), 0.12, 0, 0.1, closed=True)


def rose_wall(F, hw, z0, z1, z, r, n=32):
    """The wall round a rose: four corner faces and the round reveal."""
    D = 0.55
    q = n // 4
    pts = circle(0, z, r, n)
    corners = [(hw, z1), (-hw, z1), (-hw, z0), (hw, z0)]
    mids = [(hw, z), (0, z1), (-hw, z), (0, z0)]
    for i in range(4):
        ring = [pts[(i * q + j) % n] for j in range(q + 1)]
        fpoly(F, ST, ring + [mids[(i + 1) % 4], corners[i], mids[i]])
    for i in range(n):
        (u0, q0), (u1, q1) = pts[i], pts[(i + 1) % n]
        F.m.poly(CV, [F.p(u0, q0), F.p(u1, q1), F.p(u1, q1, -D), F.p(u0, q0, -D)], out=-F.t * (u0 + u1) - Z * (q0 + q1 - 2 * z))


def blind(F, uc, h, z0, spring, w=0.1, k=1.0, n=3, t=0.12):
    """A blind lancet: its moulding on the wall."""
    n = min(n, 2) if h < 0.4 else n
    ribbon(F, CV, [(uc - h, z0)] + arch(uc - h, uc + h, spring, k, n=n) + [(uc + h, z0)], t, 0, w)


def course(F, u0, u1, z, h=0.28, w=0.18):
    """A string course: a face, a weathered top, a hollow under it."""
    m = F.m
    m.poly(CV, [F.p(u0, z, w), F.p(u1, z, w), F.p(u1, z + h * 0.45, w), F.p(u0, z + h * 0.45, w)], out=F.n)
    m.poly(CV, [F.p(u0, z + h * 0.45, w), F.p(u1, z + h * 0.45, w), F.p(u1, z + h, 0), F.p(u0, z + h, 0)], out=F.n + Z)
    m.poly(CV, [F.p(u0, z, w), F.p(u1, z, w), F.p(u1, z - h * 0.4, 0), F.p(u0, z - h * 0.4, 0)], out=F.n - Z)


def plinth(F, u0, u1, h=0.9, w=0.16):
    F.quad("granite", u0, u1, 0, h * 0.35, w + 0.08)
    F.m.poly("granite", [F.p(u0, h * 0.35, w + 0.08), F.p(u1, h * 0.35, w + 0.08), F.p(u1, h * 0.45, w), F.p(u0, h * 0.45, w)], out=F.n + Z)
    F.quad(CV, u0, u1, h * 0.45, h * 0.85, w)
    F.m.poly(CV, [F.p(u0, h * 0.85, w), F.p(u1, h * 0.85, w), F.p(u1, h, 0), F.p(u0, h, 0)], out=F.n + Z)


def parapet(F, u0, u1, z, h=0.95, w=0.12, step=0.62, inside=True):
    """A pierced parapet: a moulded base and coping, pointed openings between;
    `inside` False leaves out their heads on the roof's side, where no one sees them."""
    T = 0.2
    F.box(CV, u0, u1, z, z + 0.16, w - T, w + 0.05, skip=("left", "right", "bottom"))
    F.box(CV, u0, u1, z + h - 0.16, z + h, w - T - 0.04, w + 0.05, skip=("left", "right"))
    n = max(1, round((u1 - u0) / step))
    s = (u1 - u0) / n
    for i in range(n + 1):
        u = u0 + i * s
        F.box(CV, max(u0, u - 0.055), min(u1, u + 0.055), z + 0.16, z + h - 0.16, w - T + 0.03, w - 0.02, skip=("top", "bottom"))
    # The openings' heads, as one face each on both sides of the wall.
    top = z + h - 0.16
    for i in range(n):
        a, b = u0 + i * s + 0.055, u0 + (i + 1) * s - 0.055
        q = 0.26
        for face, out in ((w - 0.02, F.n), (w - T + 0.03, -F.n))[: 2 if inside else 1]:
            fpoly(F, CV, [(a, top), (a, top - q), ((a * 3 + b) / 4, top - q * 0.35), ((a + b) / 2, top - 0.02), ((a + b * 3) / 4, top - q * 0.35), (b, top - q), (b, top)], face, out=out)


# ---- solids: buttresses, pinnacles, statues ---------------------------------------------


def plate(m, role, o, d, pts, t):
    """A slab t thick in the upright plane through o along d: `pts` is its
    outline as (distance along d, height), counter-clockwise."""
    o, d = Vector((*o, 0)), Vector((*d, 0)).normalized()
    side = Z.cross(d) * (t / 2)
    P = [o + d * r + Z * z for r, z in pts]
    m.poly(role, [p + side for p in P], out=side)
    m.poly(role, [p - side for p in P], out=-side)
    for i in range(len(P)):
        (r0, z0), (r1, z1) = pts[i], pts[(i + 1) % len(P)]
        p, q = P[i], P[(i + 1) % len(P)]
        m.poly(role, [p + side, q + side, q - side, p - side], out=d * (z1 - z0) - Z * (r1 - r0))


def crocket(m, p, out, up, s, role=CV):
    """A leaf curling off an edge."""
    p, out, up = Vector(p), Vector(out).normalized(), Vector(up).normalized()
    side = out.cross(up).normalized() * s * 0.4
    a, b = p - up * s * 0.4, p + up * s * 0.35 + out * s * 0.1
    tip = p + out * s * 0.8 + up * s * 0.55
    mid = p + out * s * 0.6 + up * s * 0.1
    for q, sg in ((side, 1), (-side, -1)):
        m.poly(role, [a, mid + q, tip], out=side * sg - up * s * 0.4 + out * s * 0.3)
        m.poly(role, [mid + q, b, tip], out=side * sg + up * s * 0.4 - out * s * 0.2)


def bud(m, x, y, z, s, role=CV):
    """A finial: a stem, four leaves in a cross, a bud."""
    big = s > 0.5
    prof = [(s * 0.16, z), (s * 0.12, z + s * 0.5), (s * 0.34, z + s * 0.8), (s * 0.1, z + s * 1.05), (s * 0.2, z + s * 1.35), (0.0, z + s * 1.75)]
    lathe(m, role, prof if big else [prof[0], prof[3], prof[4], prof[5]], seg=6 if big else 4, c=(x, y), uv=False)
    for i in range(4):
        a = i / 4 * math.tau
        crocket(m, (x + math.cos(a) * s * 0.2, y + math.sin(a) * s * 0.2, z + s * 0.72), (math.cos(a), math.sin(a), 0), Z, s * 0.42, role)


def cross(m, x, y, z, h, along_x=True, role="gilt"):
    """A gilt cross with budded ends on a ball."""
    lathe(m, role, [(h * 0.03, z), (h * 0.1, z + h * 0.08), (h * 0.03, z + h * 0.16)], seg=8, c=(x, y), uv=False)
    d = Vector((1, 0, 0)) if along_x else Vector((0, 1, 0))
    c = Vector((x, y, z + h * 0.66))
    t = h * 0.075
    m.strut(role, (x, y, z + h * 0.1), (x, y, z + h), t)
    m.strut(role, c - d * h * 0.27, c + d * h * 0.27, t)
    for q in (Vector((x, y, z + h)), c - d * h * 0.27, c + d * h * 0.27):
        _ellipsoid(m, role, q, t * 0.9, t * 0.9, t * 0.9, seg=6, rings=3)


def pinnacle(m, x, y, z, w, shaft, spire, dirs=((1, 0), (0, 1)), leaves=2, role=CV, foot=0.0):
    """A square pinnacle, w wide: a panelled shaft, a gablet on each face, a
    crocketed spirelet and a finial. `dirs` turns it with its buttress."""
    h = w / 2
    ax = [Vector((*dirs[0], 0)).normalized(), Vector((*dirs[1], 0)).normalized()]
    c = Vector((x, y, z))
    zs = shaft
    for n in (ax[0], ax[1], -ax[0], -ax[1]):
        F = Side(m, c + n * h, Z.cross(n), n)
        F.quad(role, -h, h, -foot, zs)
        if shaft > 1.0 and w > 0.5:
            blind(F, 0, h * 0.5, 0.15, zs - h * 1.1, w=0.05, n=2, t=0.09)
        # The gablet: its face, its two little roofs running into the spirelet.
        g = w * 0.95
        e = 0.07
        m.poly(role, [F.p(-h - e, zs - 0.08, e), F.p(h + e, zs - 0.08, e), F.p(0, zs + g, e)], out=n)
        for s in (-1, 1):
            m.poly(role, [F.p(s * (h + e), zs - 0.08, e), F.p(0, zs + g, e), F.p(0, zs + g, -h * 0.75)], out=F.t * s + Z)
        crocket(m, F.p(0, zs + g, e * 0.5), n, Z, w * 0.28, role)
    r = h * 0.86
    top = c + Z * (zs + spire)
    corners = [c + ax[0] * r * i + ax[1] * r * j + Z * zs for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    for i in range(4):
        p, q = corners[i], corners[(i + 1) % 4]
        m.poly(role, [p, q, top], out=(p + q) / 2 - c - Z * zs)
        o = p - c
        o.z = 0
        for k in range(leaves):
            f = 0.36 + 0.5 * k / max(1, leaves - 1)
            crocket(m, p.lerp(top, f), o, top - p, w * (0.34 - 0.1 * f), role)
    bud(m, x, y, z + zs + spire - w * 0.25, w * 0.42, role)


def gargoyle(m, p, d, L=0.95):
    """A beast leaning out to spit the rain clear: a body, wings, a gaping head."""
    p, d = Vector(p), Vector(d).normalized()
    s = Z.cross(d)
    body = [(0.0, 0.0, 0.17), (0.45, 0.05, 0.14), (0.75, 0.14, 0.1), (0.95, 0.2, 0.15), (1.2, 0.14, 0.05)]
    rings = [[p + d * r * L + Z * z * L + (s * i + Z * j) * q * L for i, j in ((1, 1), (-1, 1), (-1, -1), (1, -1))] for r, z, q in body]
    for A, B in zip(rings, rings[1:]):
        c = (sum(A, Vector()) + sum(B, Vector())) / 8
        for i in range(4):
            k = (i + 1) % 4
            m.poly(CV, [A[i], A[k], B[k], B[i]], out=(A[i] + A[k] + B[i] + B[k]) / 4 - c)
    m.poly(CV, rings[-1], out=d)
    for i in (-1, 1):
        q = p + d * 0.3 * L + s * i * 0.12 * L + Z * 0.12 * L
        for o in (Vector(s * i), Vector(-s * i)):
            m.poly(CV, [q, q + d * 0.34 * L, q + s * i * 0.2 * L + Z * 0.36 * L - d * 0.1 * L], out=o + Z * 0.2)
        e = p + d * 0.95 * L + s * i * 0.1 * L + Z * 0.32 * L
        crocket(m, e, Z - d * 0.4, s * i, 0.14 * L)


def saint(F, u, z, w, h, k=0, role=CV):
    """A column figure h tall on facade F: the robe in folds to the hem, a mantle
    off the shoulders, a book or staff held before it, a crown, mitre or halo."""
    m = F.m
    prof = [(0.0, 0.165, 0.13), (0.06, 0.16, 0.13), (0.42, 0.13, 0.105), (0.6, 0.15, 0.115), (0.74, 0.185, 0.115), (0.8, 0.15, 0.09), (0.835, 0.06, 0.06)]
    seg = 8 if h > 0.6 else 6
    rows = []
    for q, a, b in prof:
        fold = 0.13 * max(0.0, 1 - q / 0.7)
        rows.append([F.p(u + math.cos(i / seg * math.tau) * a * h * (1 + fold * (-1) ** i), z + q * h, w + math.sin(i / seg * math.tau) * b * h * (1 + fold * (-1) ** i)) for i in range(seg)])
    for A, B in zip(rows, rows[1:]):
        c = (sum(A, Vector()) + sum(B, Vector())) / (2 * seg)
        for i in range(seg):
            j = (i + 1) % seg
            mid = (A[i] + A[j] + B[i] + B[j]) / 4
            if (mid - F.p(u, 0, w)).dot(F.n) < -0.05 * h:
                continue  # the back, against the wall
            m.poly(role, [A[i], A[j], B[j], B[i]], out=mid - c, smooth=True)
    hd = F.p(u, z + 0.9 * h, w + 0.012 * h)
    _ellipsoid(m, role, hd, 0.062 * h, 0.066 * h, 0.08 * h, seg=7, rings=4)
    if h < 0.6:
        return
    # Forearms to what it holds.
    q = F.p(u + 0.03 * h, z + 0.6 * h, w + 0.17 * h)
    for s in (-1, 1):
        m.strut(role, F.p(u + s * 0.165 * h, z + 0.62 * h, w + 0.05 * h), q, 0.06 * h)
    if k % 3 == 0:  # a book
        F.box(role, u - 0.05 * h, u + 0.09 * h, z + 0.55 * h, z + 0.72 * h, w + 0.14 * h, w + 0.19 * h, skip=())
    elif k % 3 == 1:  # a staff
        m.strut(role, F.p(u - 0.13 * h, z, w + 0.17 * h), F.p(u - 0.1 * h, z + 1.05 * h, w + 0.12 * h), 0.025 * h)
        crocket(m, F.p(u - 0.1 * h, z + 1.04 * h, w + 0.12 * h), F.t, Z, 0.09 * h, role)
    else:  # a sword or scroll
        m.strut(role, F.p(u + 0.03 * h, z + 0.2 * h, w + 0.18 * h), F.p(u + 0.03 * h, z + 0.72 * h, w + 0.19 * h), 0.03 * h, 0.05 * h)
    top = F.p(u, z + 0.945 * h, w + 0.01 * h)
    if k % 2:  # a crown
        m.cyl(role, top.x, top.y, 0.062 * h, top.z, top.z + 0.055 * h, seg=6, r1=0.078 * h)
    else:  # a halo
        fpoly(F, role, circle(u, z + 0.91 * h, 0.115 * h, 10), w - 0.02 * h)


def niche_statue(F, u, z, w, h, k=0):
    """A saint on a corbel under a gabled canopy."""
    m = F.m
    p = F.p(u, z, w)
    m.cyl(CV, p.x, p.y, 0.07, z - 0.5, z - 0.12, seg=6, top=False, r1=0.2)
    m.cyl(CV, p.x, p.y, 0.22, z - 0.12, z, seg=6)
    saint(F, u, z, w, h, k)
    c = z + h * 1.09
    m.cyl(CV, p.x, p.y, 0.23, c, c + 0.2, seg=6, bottom=True, top=False)
    m.cyl(CV, p.x, p.y, 0.25, c + 0.2, c + 0.85, seg=6, r1=0.03)


def buttress(m, o, d, r0, stages, t, z0, end=0.0):
    """A stepped buttress along d from the wall at r0: `stages` is (top, how far
    it stands out), each weathered back to the next under a gablet, the last
    to `end` (where the next piece carries it on)."""
    pts = [(r0 - 0.05, z0), (r0 + stages[0][1], z0)]
    for (z, w), nxt in zip(stages, stages[1:] + [(0, end)]):
        drop = (w - nxt[1]) * 1.5
        pts += [(r0 + w, z - drop), (r0 + nxt[1], z)]
    pts.append((r0 - 0.05, stages[-1][0]))
    plate(m, ST, o, d, pts, t)
    dv = Vector((*d, 0)).normalized()
    for (z, w), nxt in zip(stages, stages[1:] + [(0, end)]):
        F = Side(m, Vector((*o, 0)) + dv * (r0 + w), Z.cross(dv), dv)
        drop = (w - nxt[1]) * 1.5
        h, zb = t / 2 + 0.05, z - drop - 0.1
        ap = zb + t * 1.05
        deep = -(w - nxt[1])
        m.poly(CV, [F.p(-h, zb, 0.06), F.p(h, zb, 0.06), F.p(0, ap, 0.06)], out=dv)
        for s in (-1, 1):
            m.poly(CV, [F.p(s * h, zb, 0.06), F.p(0, ap, 0.06), F.p(0, ap, deep), F.p(s * h, zb, deep)], out=F.t * s + Z)
        crocket(m, F.p(0, ap, 0.02), dv, Z, 0.24)


def gable_edge(F, u0, z0, u1, z1, w0, w1, n=6, s=0.3, t=0.22):
    """A raking coping up a gable from (u0, z0) to (u1, z1) with crockets on it."""
    a, b = F.p(u0, z0, (w0 + w1) / 2), F.p(u1, z1, (w0 + w1) / 2)
    F.m.strut(CV, a, b, t, abs(w1 - w0))
    # The kneeler it springs from.
    e = 1 if u0 > u1 else -1
    F.box(CV, *sorted((u0 + e * t * 0.7, u0 - e * t * 0.9)), z0 - t * 1.1, z0 + t * 0.35, w0, w1 + 0.02)
    up = (b - a).normalized()
    out = up.cross(F.n)
    if out.z < 0:
        out = -out
    for i in range(n):
        p = a.lerp(b, (i + 0.6) / n) + out * t * 0.4
        crocket(F.m, p, out, up, s)


# ---- portals ---------------------------------------------------------------------------


def portal(F, uc, h, spring, orders, dr, proj, gw, ge, gt, statues=0, base=FL, hs=1.7, pins=True):
    """A gabled porch standing `proj` out from the wall, its arch cut back in
    `orders` to a pair of oak doors: shafts and rolls in the angles, saints
    between them, a carved tympanum, crockets up the gable."""
    m = F.m
    P = lambda pts: [(uc + u, z) for u, z in pts]  # noqa: E731
    st = (proj + 0.35) / orders if proj < 1.2 else (proj + 0.2) / orders
    ring = lambda d: arch(-h, h, spring, 1.0, d, n=6)  # noqa: E731
    d0 = orders * dr
    front = [(-gw, base - FL), (-gw, ge), (0, gt), (gw, ge), (gw, base - FL), (h + d0, base - FL)] + ring(d0)[::-1] + [(-h - d0, base - FL)]
    fpoly(F, ST, P(front), proj)
    # The porch's flanks and its steep roof, back to the wall.
    for s in (-1, 1):
        m.poly(ST, [F.p(uc + s * gw, 0, 0), F.p(uc + s * gw, 0, proj), F.p(uc + s * gw, ge, proj), F.p(uc + s * gw, ge, 0)], out=F.t * s)
        m.poly("leadroof", [F.p(uc + s * gw, ge, proj), F.p(uc, gt, proj), F.p(uc, gt, 0), F.p(uc + s * gw, ge, 0)], out=F.t * s + Z)
        gable_edge(F, uc + s * (gw + 0.1), ge, uc, gt + 0.1, proj - 0.28, proj + 0.14, n=7 if gw > 3 else 5, s=0.36 if gw > 3 else 0.28)
    for i in range(orders):
        d, d1 = (orders - i) * dr, (orders - i - 1) * dr
        w, w1 = proj - i * st, proj - (i + 1) * st
        A, B = ring(d), ring(d1)
        for (u0, z0), (u1, z1) in zip(A, A[1:]):
            m.poly(CV, [F.p(uc + u0, z0, w), F.p(uc + u1, z1, w), F.p(uc + u1, z1, w1), F.p(uc + u0, z0, w1)], out=-F.t * (u0 + u1) - Z * 0.5)
        for j in range(len(A) - 1):
            fpoly(F, CV, P([A[j], A[j + 1], B[j + 1], B[j]]), w1)
        for s in (-1, 1):
            e, e1 = uc + s * (h + d), uc + s * (h + d1)
            m.poly(CV, [F.p(e, 0, w), F.p(e, 0, w1), F.p(e, spring, w1), F.p(e, spring, w)], out=-F.t * s)
            fpoly(F, CV, [(e, 0), (e1, 0), (e1, spring), (e, spring)], w1)
            # A shaft in the angle, its base and capital.
            r = min(0.085, dr * 0.24)
            c = F.p(e - s * r * 1.1, 0, w1 + r * 1.1)
            m.cyl(CV, c.x, c.y, r, base, spring - 0.3, seg=6, top=False)
            m.cyl(CV, c.x, c.y, r * 1.1, spring - 0.32, spring - 0.05, seg=6, top=False, r1=r * 2.1)
            m.cyl(CV, c.x, c.y, r * 1.9, base, base + 0.22, seg=6, r1=r * 1.3)
            if statues and i < statues:
                niche_statue(F, (e + e1) / 2, base + 1.35, w1 + 0.24, hs, k=i * 2 + (s > 0))
        roll = arch(-h, h, spring, 1.0, d - 0.1, n=6)
        m.tube(CV, [F.p(uc + u, z, w1 + 0.1) for u, z in roll], min(0.085, dr * 0.24), F.n, closed=False, seg=4)
        # Leaves round the order's edge.
        if i % 2 == 0:
            ribbon(F, CV, P(arch(-h, h, spring, 1.0, d + 0.02, n=6)), 0.13, w, w + 0.07)
    # The doors, the lintel and the tympanum.
    w = proj - orders * st
    D = 0.3
    for s in (-1, 1):
        m.poly(CV, [F.p(uc + s * h, 0, w), F.p(uc + s * h, 0, w - D), F.p(uc + s * h, spring, w - D), F.p(uc + s * h, spring, w)], out=-F.t * s)
    A = ring(0)
    for (u0, z0), (u1, z1) in zip(A, A[1:]):
        m.poly(CV, [F.p(uc + u0, z0, w), F.p(uc + u1, z1, w), F.p(uc + u1, z1, w - D), F.p(uc + u0, z0, w - D)], out=-F.t * (u0 + u1) - Z * 0.5)
    fpoly(F, CV, P(A), w - D)
    F.box(CV, uc - h, uc + h, spring - 0.45, spring, w - D, w - D + 0.2)
    F.quad("churchoak", uc - h, uc + h, base, spring - 0.45, w - D)
    tw = 0.17 if h > 1.4 else 0.06
    F.box(CV if h > 1.4 else "churchoak", uc - tw, uc + tw, base, spring - 0.45, w - D, w - D + 0.2)
    zt = spring - 0.45
    for s in (-1, 1):
        x0, x1 = uc + s * (h - 0.03), uc + s * tw
        for z in (base + 0.45, base + (zt - base) * 0.5, zt - 0.4):
            # A strap hinge, scrolled.
            F.quad("iron", *sorted((x0, x0 + (x1 - x0) * 0.82)), z - 0.035, z + 0.035, w - D + 0.02)
            for q in (0.35, 0.62):
                x = x0 + (x1 - x0) * q
                ribbon(F, "iron", [(x - 0.12 * s, z + 0.03), (x - 0.02 * s, z + 0.17), (x + 0.1 * s, z + 0.12)], 0.04, w - D + 0.01, w - D + 0.03)
                ribbon(F, "iron", [(x - 0.12 * s, z - 0.03), (x - 0.02 * s, z - 0.17), (x + 0.1 * s, z - 0.12)], 0.04, w - D + 0.01, w - D + 0.03)
    T = Side(m, F.p(uc, 0, w - D), F.t, F.n)
    if h > 1.4:
        # Christ in a mandorla between angels, a frieze of the apostles under them.
        saint(T, 0, base + 1.2, 0.36, 1.75, k=0)
        T.box(CV, -0.25, 0.25, base, base + 1.2, 0.18, 0.55)
        ap = rise(2 * h)
        c = spring + ap * 0.42
        ribbon(T, CV, [(math.sin(q / 14 * math.tau) * 0.52, c + math.cos(q / 14 * math.tau) * 0.82) for q in range(14)], 0.12, 0.0, 0.16, closed=True)
        saint(T, 0, c - 0.62, 0.1, 1.2, k=2)
        for s in (-1, 1):
            saint(T, s * 0.92, spring + 0.12, 0.08, 1.05, k=1)
        for i in range(8):
            saint(T, (i - 3.5) * 0.4, spring - 0.43, 0.24, 0.42, k=i)
    else:
        ribbon(T, CV, circle(0, spring + rise(2 * h) * 0.4, h * 0.42, 12), 0.1, 0.0, 0.12, closed=True)
        ribbon(T, CV, foil(0, spring + rise(2 * h) * 0.4, h * 0.36, 4, 4), 0.08, 0.0, 0.1, closed=True)
    # The gable's roundel, its finial and the pinnacles either side.
    apex = spring + math.sqrt((2 * h + d0) ** 2 - h * h)
    zc = apex + (gt - apex) * 0.42
    slope = (gt - ge) / gw
    rc = min(0.95, (gt - zc) / math.hypot(1, slope) - 0.2, zc - apex - 0.12)
    if rc > 0.2:
        F1 = Side(m, F.p(uc, 0, proj), F.t, F.n)
        ribbon(F1, CV, circle(0, zc, rc, 14), 0.14, 0, 0.1, closed=True)
        fpoly(F1, "dark", foil(0, zc, rc - 0.1, 3, 4), 0.012)
        ribbon(F1, CV, foil(0, zc, rc - 0.08, 3, 4), 0.09, 0, 0.08, closed=True)
    p = F.p(uc, 0, proj - 0.05)
    bud(m, p.x, p.y, gt + 0.05, 0.62 if gw > 3 else 0.42)
    if pins:
        for s in (-1, 1):
            p = F.p(uc + s * (gw + 0.02), 0, proj - 0.32)
            q = 0.66 if gw > 3 else 0.5
            pinnacle(m, p.x, p.y, ge - 0.9, q, 1.5, 2.6 if gw > 3 else 1.9, dirs=(F.t.xy, F.n.xy), foot=ge - 0.9)


def porch(uc, h, spring, orders, dr):
    """The opening a portal() of these measures needs in the wall behind it."""
    d = orders * dr
    return Op(uc, h + d, 0, spring, (2 * h + d) / (2 * h + 2 * d), 0)


# ---- the west front ---------------------------------------------------------------------


def west_steps(m):
    """Three steps up to a landing before the three doors."""
    y = WF - 1.9 - 0.5
    for i in range(4):
        z = FL * (4 - i) / 4
        w = 11.6 + i * STEP
        m.box("pave", (-w, y - i * STEP, 0), (w, 1.4, z), skip=("z0", "y1"))


def west_front(m):
    F = face_y(m, WF, -1)
    gwall(F, -4.5, 4.5, 0, G + 0.4, [porch(0, 1.7, 4.2, 4, 0.4)])
    portal(F, 0, 1.7, 4.2, 4, 0.4, 1.9, 3.75, 6.1, 10.5, statues=4)
    returns(m, 0, G)


def returns(m, z0, z1):
    """The towers' inner cheeks, where they stand forward of the wall between."""
    for s in (-1, 1):
        face_x(m, s * 4.5, -s).quad(ST, *sorted((0, -s * WF)), z0, z1)


def west_rose(m):
    returns(m, G, UP)
    F = face_y(m, WF, -1)
    z, r = 14.45, 3.2
    rose_wall(F, 4.5, G + 0.4, UP, z, r)
    rose(F, z, r)
    # Foiled roundels in the corners round it.
    for u in (-1, 1):
        for q in (-1, 1):
            c = (u * 3.62, z + q * 3.05)
            ribbon(F, CV, circle(*c, 0.62, 12), 0.13, 0, 0.1, closed=True)
            fpoly(F, "dark", foil(*c, 0.5, 3, 4), 0.012)
            ribbon(F, CV, foil(*c, 0.52, 3, 4), 0.09, 0, 0.08, closed=True)
    course(F, -4.5, 4.5, UP - 0.3, 0.3, 0.3)


def kings(m):
    """The gallery between the towers: seven open arches, a king in each,
    before the nave's gable with its own small rose."""
    y, h = WF - 0.1, 3.3
    ops = [Op((i - 3) * 1.26, 0.48, 0.35, 2.05, 1.0, 0.45) for i in range(7)]
    F = Side(m, (0, y, UP), (1, 0, 0), (0, -1, 0))
    gwall(F, -4.5, 4.5, 0, h, ops, role=CV, n=4)
    B = Side(m, (0, y + 0.45, UP), (-1, 0, 0), (0, 1, 0))
    u = -4.5
    for o in ops:
        B.quad(CV, u, o.a, 0, h)
        fpoly(B, CV, arch(o.a, o.b, o.spring, 1.0, n=4) + [(o.b, h), (o.a, h)])
        B.quad(CV, o.a, o.b, 0, o.sill + 0.27)
        u = o.b
    B.quad(CV, u, 4.5, 0, h)
    for i, o in enumerate(ops):
        ribbon(F, CV, arch(o.a, o.b, o.spring, 1.0, 0.07, n=4), 0.1, 0, 0.08)
        S = Side(m, (0, y, 0), (1, 0, 0), (0, -1, 0))
        saint(S, o.uc, UP + 0.5, -0.2, 1.75, k=2 * i + 1)
    for i in range(8):
        u = (i - 3.5) * 1.26
        m.cyl(CV, u, y - 0.05, 0.075, UP, UP + 2.0, seg=6, top=False)
        m.cyl(CV, u, y - 0.05, 0.08, UP + 1.9, UP + 2.1, seg=6, r1=0.14)
    course(F, -4.5, 4.5, h - 0.25, 0.25, 0.2)
    m.poly(CV, [(-4.5, y, UP + h), (4.5, y, UP + h), (4.5, y + 0.45, UP + h), (-4.5, y + 0.45, UP + h)], out=Z)
    parapet(face_y(m, y, -1), -4.5, 4.5, UP + h, 0.9)
    m.poly("leadroof", [(-4.5, y, UP + 0.02), (4.5, y, UP + 0.02), (4.5, 3.2, UP + 0.02), (-4.5, 3.2, UP + 0.02)], out=Z)
    gable(m, face_y(m, 3.0, -1), 4.75, cross_x=True, r=1.2)


def gable(m, F, hw, cross_x, r=1.2, turrets=False):
    """A steep gable at the end of a roof: a foiled roundel, crocketed copings, a cross."""
    fpoly(F, ST, [(-hw, UP), (hw, UP), (0, RIDGE)])
    z = UP + 3.0
    pts = circle(0, z, r, 18)
    m.poly("rose", [F.p(u, q, 0.012) for u, q in pts], out=F.n, uvs=[(0.5 + u / r * 0.34, 0.5 + (q - z) / r * 0.34) for u, q in pts])
    ribbon(F, CV, circle(0, z, r, 18), 0.22, 0, 0.16, closed=True)
    ribbon(F, CV, foil(0, z, r - 0.08, 6, 3), 0.12, 0, 0.1, closed=True)
    for s in (-1, 1):
        gable_edge(F, s * (hw + 0.05), UP + 0.15, 0, RIDGE + 0.35, -0.3, 0.16, n=9, s=0.34, t=0.3)
        blind(F, s * 2.35, 0.34, UP + 0.5, UP + 2.0, w=0.08, n=3)
    blind(F, 0, 0.3, z + r + 0.35, z + r + 1.3, w=0.08, n=3)
    p = F.p(0, 0, -0.07)
    lathe(m, CV, [(0.34, RIDGE + 0.2), (0.2, RIDGE + 0.6), (0.3, RIDGE + 0.75), (0.12, RIDGE + 0.95)], seg=8, c=(p.x, p.y), uv=False)
    cross(m, p.x, p.y, RIDGE + 0.9, 1.7, along_x=cross_x)


# ---- the towers -------------------------------------------------------------------------


def tower_sides(m, s, which):
    """The tower's walls named by where they face: front, back, out (the side street), in (the nave)."""
    cx = s * TX
    all_ = {
        "front": Side(m, (cx, 0, 0), (1, 0, 0), (0, -1, 0)),
        "back": Side(m, (cx, 2 * THD, 0), (-1, 0, 0), (0, 1, 0)),
        "out": Side(m, (cx + s * THW, THD, 0), (0, s, 0), (s, 0, 0)),
        "in": Side(m, (cx - s * THW, THD, 0), (0, -s, 0), (-s, 0, 0)),
    }
    return {k: all_[k] for k in which}


def tower_buttresses(m, s, z0, stages, faces, end=0.0):
    """A pair of buttresses to each face, at its corners."""
    for name, F in tower_sides(m, s, faces).items():
        hw = THW if name in ("front", "back") else THD
        for e in (-1, 1):
            p = F.p(e * (hw - 0.45), 0, 0)
            buttress(m, (p.x, p.y), F.n.xy, 0, stages, 0.9, z0, end)


def tower_foot(m, s):
    S = tower_sides(m, s, ("front", "out", "back"))
    F = S["front"]
    gwall(F, -THW, THW, 0, G, [porch(0, 1.05, 3.5, 3, 0.3)])
    portal(F, 0, 1.05, 3.5, 3, 0.3, 0.9, 2.35, 4.7, 8.1, statues=0, pins=False)
    O = S["out"]
    o = Op(0, 1.15, 2.2, 5.0, 1.0, 0.5)
    gwall(O, -THD, THD, 0, G, [o])
    window(O, o, 2, col=2)
    for u in (-1.95, 1.95):
        blind(O, u, 0.36, 2.2, 5.6, n=3)
    plinth(O, -THD, THD)
    S["back"].quad(ST, -THW, THW, 0, G)
    for F in (S["front"], O):
        course(F, -THD if F is O else -THW, THD if F is O else THW, G - 0.3, 0.3, 0.2)
    tower_buttresses(m, s, 0.0, [(4.6, 1.35), (G, 1.15)], ("front", "out", "back"), end=0.95)


def tower_middle(m, s):
    S = tower_sides(m, s, ("front", "out", "back"))
    for name, F in S.items():
        hw = THD if name == "out" else THW
        if name == "back":
            F.quad(ST, -hw, hw, G, UP)
            continue
        o = Op(0, 1.3, 10.2, 13.9, 1.0, 0.55)
        gwall(F, -hw, hw, G, UP, [o])
        window(F, o, 2, col=0 if name == "front" else 1, t=0.16)
        for u in (-1.95, 1.95):
            blind(F, u, 0.33, 10.2, 13.2, n=3)
            niche_statue(F, u, 11.2, 0.2, 1.45, k=int(u > 0) + (name == "out"))
        for i in range(8):
            blind(F, (i - 3.5) * 0.6, 0.24, 16.75, 17.4, w=0.08, n=2, t=0.09)
        course(F, -hw, hw, 9.5, 0.2, 0.12)
        course(F, -hw, hw, UP - 0.3, 0.32, 0.24)
    # The wall seen over the aisle's roof at the back carries on up.
    tower_buttresses(m, s, G, [(13.2, 0.95), (UP, 0.8)], ("front", "out", "back"), end=0.65)
    m.poly("dark", [(s * TX + x, y, UP - 0.05) for x, y in ((-THW, 0), (THW, 0), (THW, 2 * THD), (-THW, 2 * THD))], out=Z)


def louvres(F, o, n=9):
    """Slatted oak in a belfry opening, black behind."""
    g = -o.D
    pts = [(o.a, o.sill)] + arch(o.a, o.b, o.spring, o.k, n=5) + [(o.b, o.sill)]
    fpoly(F, "dark", pts, g)
    H = o.apex - o.sill - 0.25
    for i in range(n):
        z = o.sill + 0.15 + i * H / n
        half = o.h
        if z + 0.3 > o.spring:
            R = 2 * o.h * o.k
            half = max(0.12, math.sqrt(max(0.0, R * R - (z + 0.3 - o.spring) ** 2)) - (R - o.h))
        F.m.poly("louvreoak", [F.p(o.uc - half, z, g + 0.32), F.p(o.uc + half, z, g + 0.32), F.p(o.uc + half, z + 0.36, g + 0.04), F.p(o.uc - half, z + 0.36, g + 0.04)], out=F.n + Z)


def belfry(m, s):
    cx, cy = s * TX, THD
    for name, F in tower_sides(m, s, ("front", "out", "back", "in")).items():
        hw = THW if name in ("front", "back") else THD
        ops = [Op(u, 0.72, 20.3, 25.0, 1.15, 0.6) for u in (-1.02, 1.02)]
        gwall(F, -hw, hw, UP, BEL, ops)
        for o in ops:
            louvres(F, o)
            bar(F, CV, o.uc, o.sill, o.spring, 0.12, -0.4, -0.12)
            ribbon(F, CV, arch(o.a, o.uc, o.spring - 0.3, 1.0, n=3), 0.1, -0.4, -0.16)
            ribbon(F, CV, arch(o.uc, o.b, o.spring - 0.3, 1.0, n=3), 0.1, -0.4, -0.16)
            ribbon(F, CV, foil(o.uc, o.spring + 0.62, 0.3, 4, 3), 0.08, -0.4, -0.2, closed=True)
            ribbon(F, CV, [(o.a, o.sill)] + arch(o.a, o.b, o.spring, o.k, n=5) + [(o.b, o.sill)], 0.16, -0.05, 0.1)
            for u in (o.a - 0.12, o.b + 0.12):
                p = F.p(u, 0, 0.1)
                m.cyl(CV, p.x, p.y, 0.08, o.sill, o.spring, seg=6, top=False)
        course(F, -hw, hw, 19.6, 0.25, 0.14)
        # A crocketed gable over the pair, breaking the cornice.
        gz, gt = 25.9, 31.4
        course(F, -hw, hw, BEL - 0.35, 0.4, 0.3)
        T = Side(m, F.p(0, 0, 0.12), F.t, F.n)
        outer = arch(-2.0, 2.0, 25.0, 0.8, 0.0, n=6)
        fpoly(T, CV, [(-2.15, gz), (0, gt), (2.15, gz)] + outer[1:-1][::-1], 0.0)
        ribbon(T, CV, outer, 0.18, -0.1, 0.1)
        fpoly(T, CV, [(-1.06, 28.7), (0, gt), (1.06, 28.7)], -0.24, out=-F.n)
        zc = 28.0
        ribbon(T, CV, circle(0, zc, 0.62, 12), 0.12, 0, 0.1, closed=True)
        fpoly(T, "dark", foil(0, zc, 0.5, 4, 4), 0.012)
        ribbon(T, CV, foil(0, zc, 0.52, 4, 4), 0.08, 0, 0.08, closed=True)
        for e in (-1, 1):
            gable_edge(T, e * 2.25, gz, 0, gt + 0.1, -0.24, 0.12, n=7, s=0.3)
        p = T.p(0, 0, -0.05)
        bud(m, p.x, p.y, gt, 0.6)
        for e in (-1, 1):
            parapet(F, *sorted((e * 1.15, e * (hw - 0.75))), BEL, 1.05, w=0.2, inside=False)
    tower_buttresses(m, s, UP, [(23.6, 0.65), (27.6, 0.5)], ("front", "out", "back", "in"))
    m.poly("leadroof", [(cx - THW, 0, BEL), (cx + THW, 0, BEL), (cx + THW, 2 * THD, BEL), (cx - THW, 2 * THD, BEL)], out=Z)
    for ex in (-1, 1):
        for ey in (-1, 1):
            x, y = cx + ex * (THW - 0.42), cy + ey * (THD - 0.42)
            pinnacle(m, x, y, BEL - 0.4, 1.15, 3.0, 4.6, leaves=5, foot=0.8)
            p = Vector((x + ex * 0.6, y + ey * 0.6, BEL - 0.2))
            gargoyle(m, p, (ex, ey, 0), 0.85)


def spire(m, s):
    """An octagonal stone spire: rolls and crockets on its ribs, tiers of pierced
    lancets between bands, gabled lucarnes at its foot, a gilt cross."""
    cx, cy = s * TX, THD
    R, z0, top = 3.15, BEL + 0.02, APEX
    ang = [(i + 0.5) / 8 * math.tau for i in range(8)]
    at = lambda a, z, k=0.0: Vector((cx + math.cos(a) * (R * (top - z) / (top - z0) + k), cy + math.sin(a) * (R * (top - z) / (top - z0) + k), z))  # noqa: E731
    zt = top - 0.9
    bands = [z0, 35.6, 40.4, 44.6, 48.0, zt]
    for i in range(8):
        a, b = ang[i], ang[(i + 1) % 8]
        mid = (a + b) / 2 if b > a else (a + b + math.tau) / 2
        out = Vector((math.cos(mid), math.sin(mid), R / (top - z0)))
        m.poly("spirestone", [at(a, z0), at(b, z0), at(b, zt), at(a, zt)], out=out)
        d = Vector((math.cos(a), math.sin(a), 0))
        m.tube("spirestone", [at(a, z0, 0.02), at(a, zt, 0.02)], 0.1, d, closed=False, seg=5)
        up = (at(a, zt) - at(a, z0)).normalized()
        n = 12
        for k in range(n):
            z = z0 + 1.0 + (zt - z0 - 1.4) * k / (n - 1)
            crocket(m, at(a, z, 0.08), d, up, 0.44 - 0.24 * k / n, "spirestone")
        # The pierced tiers: a trefoiled lancet, then a quatrefoil, in each face.
        half = math.sin(math.pi / 8)
        for j, (za, zb) in enumerate(zip(bands[1:], bands[2:])):
            foot = (at(a, za) + at(b, za)) / 2
            head = (at(a, zb) + at(b, zb)) / 2
            F = Slope(m, foot, at(b, za) - at(a, za), head - foot)
            w = R * (top - za) / (top - z0) * half
            H = (head - foot).length
            lh = w * 0.42
            sp = H * 0.62
            fpoly(F, "dark", [(-lh, H * 0.14)] + arch(-lh, lh, sp, 1.2, n=3) + [(lh, H * 0.14)], 0.02)
            ribbon(F, "spirestone", [(-lh, H * 0.14)] + arch(-lh, lh, sp, 1.2, n=3) + [(lh, H * 0.14)], 0.1, 0.0, 0.09)
    for z in bands[1:-1]:
        poly = [(at(a, z).x, at(a, z).y) for a in ang]
        m.psweep("spirestone", poly, [(-0.02, z - 0.16), (0.11, z - 0.05), (0.11, z + 0.06), (-0.05, z + 0.2)])
    # Lucarnes on the four faces square to the tower, smaller ones above on the others.
    for i in range(8):
        a = i / 8 * math.tau
        big = i % 2 == 0
        zb = z0 + (0.1 if big else 6.6)
        r = R * math.cos(math.pi / 8) * (top - zb) / (top - z0)
        d = Vector((math.cos(a), math.sin(a), 0))
        lucarne(m, Side(m, (cx + d.x * (r - 0.05), cy + d.y * (r - 0.05), zb), Z.cross(d), d), *((0.62, 2.5, 1.7, 1.0) if big else (0.36, 1.2, 1.1, 0.6)))
    lathe(m, "spirestone", [(0.2, zt - 0.1), (0.42, zt + 0.05), (0.42, zt + 0.2), (0.18, zt + 0.4), (0.12, zt + 0.7)], seg=8, c=(cx, cy), uv=False)
    for i in range(8):
        d = Vector((math.cos(ang[i]), math.sin(ang[i]), 0))
        crocket(m, Vector((cx, cy, zt + 0.35)) + d * 0.2, d, Z, 0.45, "spirestone")
    cross(m, cx, cy, zt + 0.6, 2.2)


def lucarne(m, F, h, e, g, deep, role="spirestone"):
    """A gabled dormer on a spire: a louvred lancet, crockets up its gable."""
    front = [(-h, 0), (h, 0), (h, e), (0, e + g), (-h, e)]
    fpoly(F, role, front, 0.12)
    for s in (-1, 1):
        m.poly(role, [F.p(s * h, 0, 0.12), F.p(s * h, 0, -deep), F.p(s * h, e, -deep), F.p(s * h, e, 0.12)], out=F.t * s)
        m.poly(role, [F.p(s * h, e, 0.12), F.p(0, e + g, 0.12), F.p(0, e + g, -deep - 0.6), F.p(s * h, e, -deep)], out=F.t * s + Z)
        gable_edge(F, s * (h + 0.08), e - 0.08, 0, e + g + 0.05, 0.02, 0.2, n=3, s=0.22 * h / 0.5, t=0.13)
    lh = h * 0.62
    pts = [(-lh, 0.25)] + arch(-lh, lh, e - 0.35, 1.0, n=4) + [(lh, 0.25)]
    fpoly(F, "dark", pts, 0.13)
    ribbon(F, role, pts, 0.11, 0.12, 0.22)
    if h > 0.5:
        bar(F, role, 0, 0.25, e + 0.1, 0.09, 0.12, 0.2)
    p = F.p(0, 0, 0.1)
    bud(m, p.x, p.y, F.o.z + e + g, 0.5 * h / 0.5, role)


# ---- the nave, choir and apse -------------------------------------------------------------


BAYS = [NAVE + (i + 0.5) * BAY for i in range(4)] + [YT1 + (i + 0.5) * BAY for i in range(2)]
PIERS = [NAVE + i * BAY for i in range(1, 4)] + [YT1 + BAY]
FAN = [i / 5 * math.pi for i in range(6)]  # the apse's corners


def rim(r, i):
    return Vector((math.cos(FAN[i]) * r, APSE + math.sin(FAN[i]) * r, 0))


def facet(m, r, i):
    """The apse's i-th side at radius r (to its corners), and its half width."""
    a, b = rim(r, i), rim(r, i + 1)
    n = (a + b) / 2 - Vector((0, APSE, 0))
    return Side(m, (a + b) / 2, Z.cross(n), n), (b - a).length / 2


def piers():
    """Where the flying buttresses stand: (origin, direction) from the vessel's centre line."""
    out = [((0, y), (s, 0)) for y in PIERS + [APSE] for s in (-1, 1)]
    return out + [((0, APSE), (math.cos(a), math.sin(a))) for a in FAN[1:-1]]


def aisles(m):
    for s in (-1, 1):
        S = face_x(m, s * AX, s)
        for run, ys in (((NAVE, YT0), BAYS[:4]), ((YT1, APSE), BAYS[4:])):
            ops = [Op(s * y, 1.12, 2.3, 4.6, 1.0, 0.5) for y in ys]
            u0, u1 = sorted((s * run[0], s * run[1]))
            gwall(S, u0, u1, 0, AW, ops)
            for i, o in enumerate(ops):
                window(S, o, 2, col=i)
            plinth(S, u0, u1)
            course(S, u0, u1, 1.95, 0.2, 0.12)
            course(S, u0, u1, AW - 0.3, 0.34, 0.24)
            parapet(S, u0, u1, AW, 0.85, inside=False)
    for i in range(5):
        F, h = facet(m, AX, i)
        o = Op(0, 1.7, 2.3, 4.0, 1.0, 0.5)
        gwall(F, -h, h, 0, AW, [o])
        window(F, o, 3, col=i, t=0.15)
        for u in (-2.35, 2.35):
            blind(F, u, 0.3, 2.3, 4.6, n=3)
        plinth(F, -h, h)
        course(F, -h, h, 1.95, 0.2, 0.12)
        course(F, -h, h, AW - 0.3, 0.34, 0.24)
        parapet(F, -h, h, AW, 0.85, inside=False)
    for o, d in piers():
        buttress(m, o, d, AX, [(3.6, 1.55), (AW, 1.3)], 0.85, 0.0, end=1.1)
        v = Vector((*d, 0))
        gargoyle(m, Vector((*o, 0)) + v * (AX + 1.0) + Z * (AW - 0.1), v)


def clerestory(m):
    # The lean-to roofs over the aisles, up to the triforium's string.
    e, z0 = AX - 0.1, AW + 0.12
    for s in (-1, 1):
        for y0, y1 in ((NAVE, YT0), (YT1, APSE)):
            m.poly("leadroof", [(s * e, y0, z0), (s * e, y1, z0), (s * NX, y1, LEAN), (s * NX, y0, LEAN)], out=(s * 0.5, 0, 1))
        S = face_x(m, s * NX, s)
        for run, ys in (((NAVE - 4.0, YT0), BAYS[:4]), ((YT1, APSE), BAYS[4:])):
            ops = [Op(s * y, 1.5, 11.7, 14.7, 1.0, 0.45) for y in ys]
            u0, u1 = sorted((s * run[0], s * run[1]))
            gwall(S, u0, u1, LEAN - 0.4, UP, ops)
            for i, o in enumerate(ops):
                window(S, o, 3, col=i + 1)
            course(S, u0, u1, LEAN + 0.05, 0.22, 0.14)
            course(S, u0, u1, UP - 0.32, 0.36, 0.26)
    for i in range(5):
        a, b, c, d = rim(e, i), rim(e, i + 1), rim(NX, i + 1), rim(NX, i)
        n = (a + b) / 2 - Vector((0, APSE, 0))
        m.poly("leadroof", [a + Z * z0, b + Z * z0, c + Z * LEAN, d + Z * LEAN], out=n * 0.05 + Z)
        F, h = facet(m, NX, i)
        o = Op(0, 0.92, 11.7, 15.0, 1.15, 0.45)
        gwall(F, -h, h, LEAN - 0.4, UP, [o])
        window(F, o, 2, col=i)
        course(F, -h, h, LEAN + 0.05, 0.22, 0.14)
        course(F, -h, h, UP - 0.32, 0.36, 0.26)
    for o, d in piers():
        flyer(m, o, d)
    # Over the vaults: what shows when the roofs are gone.
    v = UP - 0.5
    ring = [(NX, NAVE - 4.0), (NX, APSE)] + [(p.x, p.y) for p in (rim(NX, i) for i in range(1, 5))] + [(-NX, APSE), (-NX, NAVE - 4.0)]
    m.poly("concrete", [(x, y, v) for x, y in ring], out=Z)
    for s in (-1, 1):
        m.poly("concrete", [(s * NX, YT0, v), (s * TE, YT0, v), (s * TE, YT1, v), (s * NX, YT1, v)], out=Z)


def flyer(m, o, d):
    """A flying buttress: the pier over the aisle's wall with its pinnacle, a
    raking arch from it to the clerestory, a shaft to take it there."""
    r1 = AX - 0.25
    z = 12.9
    v = Vector((*d, 0)).normalized()
    # The pier over the aisle wall, weathered to the outside.
    plate(m, ST, o, d, [(r1, AW), (AX + 1.1, AW), (AX + 1.1, 11.2), (AX + 0.85, 11.6), (AX + 0.85, z), (r1, z)], 0.85)
    # The arch: a straight coping over a quarter curve.
    n = 7
    zi, zo = 16.6, z - 0.15
    p, q = Vector((r1, 9.7)), Vector((NX, 15.6))
    bow = Vector((q.y - p.y, p.x - q.x)).normalized() * 1.02
    under = [p.lerp(q, i / n) + bow * (1 - (2 * i / n - 1) ** 2) for i in range(n + 1)]
    plate(m, CV, o, d, [tuple(c) for c in under[::-1]] + [(r1, zo), (NX, zi)], 0.42)
    A = Vector((*o, 0)) + v * (r1 + 0.05) + Z * (zo + 0.02)
    B = Vector((*o, 0)) + v * NX + Z * (zi + 0.02)
    m.strut(CV, A, B, 0.6, 0.16)
    up = (B - A).normalized()
    for i in range(5):
        crocket(m, A.lerp(B, (i + 0.7) / 5.4) + Z * 0.08, Z, up, 0.26)
    # The shaft on the clerestory wall, up through the cornice.
    plate(m, CV, o, d, [(NX - 0.05, LEAN), (NX + 0.42, LEAN), (NX + 0.42, 15.0), (NX + 0.34, 15.3), (NX + 0.34, UP + 0.9), (NX - 0.05, UP + 0.9)], 0.55)
    c = Vector((*o, 0)) + v * (AX + 0.3)
    side = Z.cross(v)
    pinnacle(m, c.x, c.y, z, 1.0, 1.5, 3.4, dirs=(v.xy, side.xy), leaves=4)
    c = Vector((*o, 0)) + v * (NX + 0.12)
    pinnacle(m, c.x, c.y, UP + 0.9, 0.5, 0.5, 1.6, dirs=(v.xy, side.xy), leaves=2)
    gargoyle(m, Vector((*o, 0)) + v * (NX + 0.36) + Z * (UP - 0.15), v, 0.9)


def parapets(m):
    for s in (-1, 1):
        S = face_x(m, s * NX, s)
        for y0, y1 in ((NAVE, YT0), (YT1, APSE)):
            cuts = [y0] + [p for p in PIERS if y0 < p < y1] + [y1]
            for a, b in zip(cuts, cuts[1:]):
                parapet(S, *sorted((s * (a + (0.28 if a in PIERS else 0)), s * (b - (0.28 if b in PIERS or b == APSE else 0)))), UP, 0.95, w=0.2)
    for i in range(5):
        F, h = facet(m, NX + 0.1, i)
        parapet(F, -h + 0.28, h - 0.28, UP, 0.95, w=0.1)
    for s in (-1, 1):
        for y, q in ((YT0, -1), (YT1, 1)):
            F = face_y(m, y, q)
            parapet(F, *sorted((-q * s * (NX + 0.3), -q * s * (TE - 1.2))), UP, 0.95, w=0.2)


# ---- the transepts ------------------------------------------------------------------------


def transept_foot(m, s):
    F = Side(m, (s * TE, YC, 0), (0, s, 0), (s, 0, 0))
    gwall(F, -NX, NX, 0, G, [porch(0, 1.2, 3.6, 3, 0.3)])
    portal(F, 0, 1.2, 3.6, 3, 0.3, 0.9, 2.6, 4.9, 8.6, base=0.3, statues=0)
    for u in (-3.4, 3.4):
        blind(F, u, 0.42, 1.2, 4.6, n=3)
        niche_statue(F, u, 2.3, 0.22, 1.7, k=int(u > 0))
    m.box("pave", (s * (TE - 0.2), YC - 2.7, 0), (s * (TE + 1.35), YC + 2.7, 0.3), skip=("z0",))
    m.box("pave", (s * (TE - 0.2), YC - 3.05, 0), (s * (TE + 1.7), YC + 3.05, 0.15), skip=("z0",))
    for y, q in ((YT0, -1), (YT1, 1)):
        S = face_y(m, y, q)
        a, b = sorted((-q * s * AX, -q * s * TE))
        o = Op((a + b) / 2, 0.62, 2.3, 5.2, 1.15, 0.4)
        gwall(S, a, b, 0, G, [o])
        window(S, o, 2, col=1, t=0.1)
        plinth(S, a, b)
        course(S, a, b, G - 0.3, 0.3, 0.18)
        turret(m, s, q, 0.0, G)


def turret(m, s, q, z0, z1, top=False):
    """The stair turret on a transept's corner, eight-sided."""
    x, y = s * (TE - 0.15), YC + q * (NX - 0.15)
    r = 1.0 / math.cos(math.pi / 8)
    pts = [(x + math.cos((i + 0.5) / 8 * math.tau) * r, y + math.sin((i + 0.5) / 8 * math.tau) * r) for i in range(8)]
    for i in range(8):
        a, b = Vector((*pts[i], 0)), Vector((*pts[(i + 1) % 8], 0))
        n = (a + b) / 2 - Vector((x, y, 0))
        F = Side(m, (a + b) / 2, b - a, n)
        F.quad(ST, -0.414, 0.414, z0, z1)
        if top:
            blind(F, 0, 0.26, z0 + 1.0, z1 - 1.0, w=0.07, n=3, t=0.1)
            lh = 0.14
            fpoly(F, "dark", [(-lh, z0 + 1.3)] + arch(-lh, lh, z1 - 1.3, 1.2, n=2) + [(lh, z0 + 1.3)], 0.012)
            m.poly(CV, [F.p(-0.46, z1 + 0.15, 0.1), F.p(0.46, z1 + 0.15, 0.1), F.p(0, z1 + 1.15, 0.1)], out=n)
            for e in (-1, 1):
                m.poly(CV, [F.p(e * 0.46, z1 + 0.15, 0.1), F.p(0, z1 + 1.15, 0.1), F.p(0, z1 + 1.15, -0.4)], out=F.t * e + Z)
            crocket(m, F.p(0, z1 + 1.15, 0.05), n, Z, 0.24)
    for z in ([z1 - 0.2] if not top else [z0 + 0.16, z1 - 0.05]):
        m.psweep(CV, pts, [(0.0, z - 0.14), (0.14, z), (0.14, z + 0.08), (0.0, z + 0.24)])
    if z0 == 0:
        m.psweep("granite", pts, [(0.2, 0.0), (0.2, 0.32), (0.14, 0.4)])
        m.psweep(CV, pts, [(0.14, 0.4), (0.14, 0.76), (0.0, 0.9)])
    if top:
        zt = z1 + 5.4
        for i in range(8):
            a, b = Vector((*pts[i], z1)), Vector((*pts[(i + 1) % 8], z1))
            c = Vector((x, y, zt))
            m.poly("spirestone", [a, b, c], out=(a + b) / 2 - Vector((x, y, z1 - 1)))
            for k in range(5):
                f = 0.3 + 0.14 * k
                crocket(m, a.lerp(c, f), a - Vector((x, y, z1)), c - a, 0.27 - 0.13 * f, "spirestone")
        bud(m, x, y, zt - 0.3, 0.55, "spirestone")


def transept_rose(m, s):
    F = Side(m, (s * TE, YC, 0), (0, s, 0), (s, 0, 0))
    z, r = 14.3, 2.75
    zg = 11.0
    F.quad(ST, -NX, NX, G, zg)
    rose_wall(F, NX, zg, UP, z, r)
    rose(F, z, r)
    # A blind arcade under the rose, either side of the porch's gable.
    for i in range(12):
        blind(F, (i - 5.5) * 0.62, 0.25, 9.15, 10.15, w=0.09, n=3, t=0.1)
    course(F, -NX, NX, 10.75, 0.2, 0.14)
    course(F, -NX, NX, G + 0.2, 0.2, 0.14)
    course(F, -NX, NX, UP - 0.3, 0.32, 0.24)
    for y, q in ((YT0, -1), (YT1, 1)):
        S = face_y(m, y, q)
        # Over the aisle's roof, then the open corner beside it.
        a, b = sorted((-q * s * NX, -q * s * TE))
        c = -q * s
        ops = [Op(c * 7.3, 1.25, 11.9, 15.0, 1.0, 0.45), Op(c * 11.0, 0.72, 11.0, 14.9, 1.15, 0.45)]
        gwall(S, *sorted((c * NX, c * AX)), G - 0.8, UP, ops[:1])
        gwall(S, *sorted((c * AX, c * TE)), G, UP, ops[1:])
        window(S, ops[0], 2, col=2)
        window(S, ops[1], 2, col=0, t=0.1)
        course(S, a, b, UP - 0.32, 0.36, 0.26)
        turret(m, s, q, G, UP)


def transept_gable(m, s):
    F = Side(m, (s * (TE - 0.3), YC, 0), (0, s, 0), (s, 0, 0))
    gable(m, F, NX - 0.15, cross_x=False, r=1.25)
    m.poly(CV, [(s * TE, YT0, UP), (s * (TE - 0.35), YT0, UP), (s * (TE - 0.35), YT1, UP), (s * TE, YT1, UP)], out=Z)
    for q in (-1, 1):
        turret(m, s, q, UP, UP + 4.0, top=True)


# ---- the roofs ------------------------------------------------------------------------------


def roofs(m):
    e, z0 = NX - 0.15, UP + 0.05
    A = lambda x, y, z: (x, y, z)  # noqa: E731
    for s in (-1, 1):
        for y0, y1, v0, v1 in ((3.0, YC, 3.0, YC - e), (YC, APSE, YC + e, APSE)):
            m.poly("slate", [A(s * e, v0, z0), A(s * e, v1, z0), A(0, y1, RIDGE), A(0, y0, RIDGE)], out=(s, 0, 0.5))
        for q in (-1, 1):
            m.poly("slate", [A(s * (TE - 0.3), YC + q * e, z0), A(s * e, YC + q * e, z0), A(0, YC, RIDGE), A(s * (TE - 0.3), YC, RIDGE)], out=(0, q, 0.5))
            # Lead in the valleys.
            m.strut("lead", (s * e, YC + q * e, z0 + 0.03), (0, YC, RIDGE + 0.03), 0.3, 0.06)
    top = Vector((0, APSE, RIDGE))
    for i in range(5):
        a, b = rim(e, i) + Z * z0, rim(e, i + 1) + Z * z0
        m.poly("slate", [a, b, top], out=(a + b) / 2 - Vector((0, APSE, z0 - 2)))
    for i in range(6):
        m.strut("lead", rim(e, i) + Z * (z0 + 0.02), top + Z * 0.02, 0.16, 0.1)
    # Ridge rolls, and a cresting of lead fleurs along them.
    for a, b, n in (((0, 3.0), (0, APSE), 62), ((-TE + 0.3, YC), (TE - 0.3, YC), 40)):
        a, b = Vector((*a, RIDGE + 0.05)), Vector((*b, RIDGE + 0.05))
        m.strut("lead", a, b, 0.2, 0.16)
        d = (b - a).normalized()
        side = d.cross(Z)
        for i in range(n):
            p = a.lerp(b, (i + 0.5) / n)
            if (p - Vector((0, YC, p.z))).length < 1.7:
                continue
            for o in (side, -side):
                m.poly("lead", [p - d * 0.05, p + d * 0.05, p + d * 0.17 + Z * 0.3, p + Z * 0.56, p - d * 0.17 + Z * 0.3], out=o)
    # Slate-roofed dormers for the vaults' air, two a side on the nave.
    for s in (-1, 1):
        for y in (NAVE + 1.0 * BAY, NAVE + 3.0 * BAY, YT1 + 1.0 * BAY):
            zb = UP + 3.0
            x = e * (RIDGE - zb) / (RIDGE - z0)
            lucarne(m, Side(m, (s * (x + 0.05), y, zb), (0, s, 0), (s, 0, 0)), 0.42, 0.8, 0.9, 0.35, role="lead")
    bud(m, 0, APSE, RIDGE + 0.1, 0.9, "lead")


def fleche(m):
    """The flèche: a leaded timber spire astride the crossing, open at its bell
    stage, apostles in green copper stepping up the valleys to it."""
    c = Vector((0, YC, 0))
    R = "lead"
    seg = 8
    P = lambda r, z, i: c + Vector((math.cos((i + 0.5) / seg * math.tau) * r, math.sin((i + 0.5) / seg * math.tau) * r, z))  # noqa: E731
    z0, z1, z2, zt = RIDGE - 2.2, 29.0, 32.6, 45.0
    r1, r2 = 1.35, 1.25
    prof = [(1.75, z0), (1.6, 27.6), (1.55, 28.4), (1.72, 28.6), (1.72, z1)]
    for (ra, za), (rb, zb) in zip(prof, prof[1:]):
        for i in range(seg):
            mid = (P(1, 0, i) + P(1, 0, i + 1)) / 2 - c
            m.poly(R, [P(ra, za, i), P(ra, za, i + 1), P(rb, zb, i + 1), P(rb, zb, i)], out=mid * (zb - za) - Z * (rb - ra))
    m.poly(R, [P(1.72, z1, i) for i in range(seg)], out=Z)
    for i in range(seg):
        a, b = P(r1, z1, i), P(r1, z1, i + 1)
        n = (a + b) / 2 - c - Z * z1
        F = Side(m, Vector(((a + b) / 2).xy.to_3d()), Z.cross(n), n)
        h = (b - a).length / 2
        m.strut(R, a, P(r2, z2, i), 0.17)
        # A traceried opening on each side under its own gable.
        ribbon(F, R, arch(-h + 0.08, h - 0.08, z1 + 1.9, 1.1, n=3), 0.1, -0.08, 0.05)
        bar(F, R, 0, z1, z1 + 2.3, 0.08, -0.06, 0.02)
        F.box(R, -h, h, z1 + 0.65, z1 + 0.75, -0.06, 0.04)
        fpoly(F, R, [(-h, z2 - 0.5), (h, z2 - 0.5), (h, z2 - 0.3), (0, z2 + 1.3), (-h, z2 - 0.3)], 0.04)
        fpoly(F, "dark", foil(0, z2 + 0.05, 0.2, 3, 3), 0.05)
        for s in (-1, 1):
            m.poly(R, [F.p(s * h, z2 - 0.3, 0.04), F.p(0, z2 + 1.3, 0.04), F.p(0, z2 + 1.3, -0.5)], out=F.t * s + Z)
        crocket(m, F.p(0, z2 + 1.3, 0), n, Z, 0.3, R)
        # A pinnacle on each corner.
        q = P(r1 + 0.18, 0, i)
        m.cyl(R, q.x, q.y, 0.1, z1, z2 - 0.1, seg=4, top=False)
        m.cyl(R, q.x, q.y, 0.17, z2 - 0.1, z2 + 1.7, seg=4, r1=0.01)
        # The spire, crockets up its hips.
        a, b, t = P(r2, z2, i), P(r2, z2, i + 1), c + Z * zt
        m.poly(R, [a, b, t], out=n)
        for k in range(9):
            f = 0.14 + 0.085 * k
            crocket(m, a.lerp(t, f), a - c - Z * z2, t - a, 0.3 - 0.16 * f, R)
    # The bell inside, and a floor over it.
    lathe(m, "bronze", [(0.52, z1 + 1.0), (0.42, z1 + 1.25), (0.3, z1 + 1.7), (0.16, z1 + 1.95), (0.0, z1 + 2.0)], seg=10, c=(0, YC), uv=False)
    m.strut("oak", (-1.1, YC, z1 + 2.1), (1.1, YC, z1 + 2.1), 0.18)
    m.poly("dark", [P(r2, z2 - 0.4, i) for i in range(seg)], out=-Z)
    lathe(m, "gilt", [(0.05, zt - 0.7), (0.2, zt - 0.5), (0.2, zt - 0.35), (0.06, zt - 0.1)], seg=8, c=(0, YC), uv=False)
    cross(m, 0, YC, zt - 0.3, 1.9)
    # Three apostles up each valley, each on a leaded step.
    e = NX - 0.15
    for i, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        for k in range(3):
            f = 0.62 - 0.17 * k
            z = RIDGE - (RIDGE - UP) * f
            p = Vector((sx * e * f, YC + sy * e * f, 0))
            n = Vector((sx, sy, 0)).normalized()
            q = p + n * 0.1
            m.cyl(R, q.x, q.y, 0.36, z - 0.7, z + 0.45, seg=6, r1=0.3)
            F = Side(m, q, Z.cross(n), n)
            saint(F, 0, z + 0.45, 0, 1.75, k=i * 3 + k, role="copper")


# ---- the ruin ----------------------------------------------------------------------------


def ragged(F, u0, u1, z0, top, r, t=0.75, corners=False):
    """A broken wall: its top steps down in fallen courses round the line
    top(k), k from 0 to 1 along it. Walls that meet at `corners` end level
    there and hide each other's ends."""
    n = max(2, round((u1 - u0) / 0.62))
    hs = [max(0.0, round((top((i + 0.5) / n) + r.uniform(-0.55, 0.55)) / 0.43) * 0.43) for i in range(n)]
    if corners:
        hs[0], hs[-1] = (round(top(k) / 0.43) * 0.43 for k in (0, 1))
    m = F.m
    for i, h in enumerate(hs):
        a, b = u0 + (u1 - u0) * i / n, u0 + (u1 - u0) * (i + 1) / n
        if h:
            F.quad(ST, a, b, z0, z0 + h)
            m.poly(CV, [F.p(a, z0, -t), F.p(b, z0, -t), F.p(b, z0 + h, -t), F.p(a, z0 + h, -t)], out=-F.n)
            m.poly(CV, [F.p(a, z0 + h, 0), F.p(b, z0 + h, 0), F.p(b, z0 + h, -t), F.p(a, z0 + h, -t)], out=Z)
        # The end of each course that sticks out past its neighbour.
        for u, k, out in ((a, i - 1, -F.t), (b, i + 1, F.t)):
            g = hs[k] if 0 <= k < n else h if corners else 0.0
            if h > g:
                m.poly(CV, [F.p(u, z0 + g, 0), F.p(u, z0 + h, 0), F.p(u, z0 + h, -t), F.p(u, z0 + g, -t)], out=out)


def ruin(m):
    r = random.Random(1944)
    # The towers' corners stand higher than their walls, one tower than the other.
    for s, tall in ((-1, 9.0), (1, 4.2)):
        for name, F in tower_sides(m, s, ("front", "out", "back", "in")).items():
            hw = THW if name in ("front", "back") else THD
            lo = tall * (0.3 if name in ("front", "in") else 0.5)
            ragged(F, -hw, hw, UP, lambda k, lo=lo: lo + (tall - lo) * abs(2 * k - 1) ** 1.6, r, corners=True)
    # The nave's west gable and one transept's, the sky behind them.
    F = face_y(m, 3.0, -1)
    gable(m, F, 4.75, cross_x=True, r=1.2)
    fpoly(Side(m, (0, 3.5, 0), (-1, 0, 0), (0, 1, 0)), CV, [(-4.75, UP), (4.75, UP), (0, RIDGE)])
    T = Side(m, (TE - 0.3, YC, 0), (0, 1, 0), (1, 0, 0))
    gable(m, T, NX - 0.15, cross_x=False, r=1.25)
    fpoly(Side(m, (TE - 0.8, YC, 0), (0, -1, 0), (-1, 0, 0)), CV, [(-NX + 0.15, UP), (NX - 0.15, UP), (0, RIDGE)])
    ragged(Side(m, (-TE + 0.3, YC, 0), (0, -1, 0), (-1, 0, 0)), -NX, NX, UP, lambda k: 3.4 * (1 - k) ** 1.5, r, 0.5)
    for q, h in ((-1, 3.4), (1, 1.8)):
        turret(m, 1, q, UP, UP + h)
        turret(m, -1, q, UP, UP + h * 0.5)
    # What the fall left of the parapets.
    for s in (-1, 1):
        S = face_x(m, s * NX, s)
        for y0, y1 in ((NAVE, YT0), (YT1, APSE)):
            ragged(S, *sorted((s * y0, s * y1)), UP, lambda k: 0.45, r, 0.4)
    for i in range(5):
        G5, h = facet(m, NX, i)
        ragged(G5, -h, h, UP, lambda k: 0.4, r, 0.4)
    # The roof's trusses, charred: a few whole, some snapped, some down.
    e = NX - 0.6
    top = RIDGE - 0.4
    y = 5.2
    while y < APSE:
        if abs(y - YC) > NX:
            whole = r.random()
            for s in (-1, 1):
                k = 1.0 if whole > 0.55 else r.uniform(0.15, 0.75)
                foot, head = Vector((s * e, y, UP)), Vector((0, y, top))
                m.strut("dark", foot, foot.lerp(head, k), 0.24, 0.3)
            if whole > 0.55:
                z = UP + 4.6
                x = e * (top - z) / (top - UP)
                m.strut("dark", (-x, y, z), (x, y, z), 0.2, 0.24)
            elif whole < 0.3:
                a = Vector((r.uniform(-e, e), y, UP + 0.15))
                m.strut("dark", a, a + Vector((r.uniform(-3, 3), r.uniform(-3, 3), r.uniform(0.3, 2.0))), 0.22, 0.26)
        y += 1.75
