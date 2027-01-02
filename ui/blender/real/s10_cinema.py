# S10, picture house: a streamlined 1930s cinema. A rendered front with
# rounded corners and speed lines round a black glass dado; in the middle a
# ribbed tower that steps up to a crown, and standing out from it an enamel
# blade with CINEMA down both faces in neon, bulbs running up its edge. A
# wedge of a marquee over the pavement, its soffit studded with bulbs,
# carries the house's name and tonight's programme; under it a terrazzo lobby
# with a ticket booth, four pairs of doors and poster cases. Behind, the
# auditorium is a plain brick box under a bow roof, as they all were. The
# app picks the render, the speed lines, enamel, neon, name and programme.
#
# Pieces (base at the origin):
#   body  the front and the auditorium to the wall head, lobby, marquee
#   roof  the parapets, the tower's crown, the blade, the bow roof and plant
import math

from mathutils import Vector

from lib import Model, Side, Z, letters, neon, new_id, pane
from s3_diner import arc, sweep
from s4_factory import annulus, disc

ID = "s10"
HW = 6.8  # half the front
YF, YS, YB = -5.4, -3.2, 5.4  # the front, where the brick begins, the back
R = 1.3  # the front's rounded corners
E = 7.6  # the wall head: the roof piece's base
PAR = 8.5  # the front's parapet
LOB, LD, LH = 3.6, 1.7, 3.7  # the lobby: half-width, depth, height
TW, TD = 2.1, 0.4  # the tower: half-width, how far it stands out
YT = YF - TD
MZ0, MZ1 = 3.7, 4.95  # the marquee
MARQ = [(-5.0, YF), (-3.2, -8.1), (3.2, -8.1), (5.0, YF)]
BY0, BY1 = -7.35, YT  # the blade: its outer edge, the tower
BZ0, BZ1, BT = 5.75, 13.3, 0.24
PIL = [-2.9, -0.55, 1.8, 4.15]  # the brick piers' near edges


def build(out, bake=True):
    M = Model(ID, seed=10)
    M.sharp = math.radians(40)
    M.piece("body")
    front(M.m)
    lobby(M.m)
    marquee(M)
    hall(M)
    M.piece("roof", (0, 0, E))
    parapet(M.m)
    crown(M.m)
    blade(M.m)
    bow(M.m)
    M.export(out, bake)


def path():
    """The front in plan, left to right: the rounded corners, the lobby's and tower's edges as vertices."""
    c = HW - R
    n = Vector((0, -1, 0))
    pts = [(Vector((-HW, YS, 0)), Vector((-1, 0, 0)))]
    pts += arc(-c, YF + R, R, 180, 270, 8)
    pts += [(Vector((x, YF, 0)), n) for x in (-LOB, -TW, TW, LOB)]
    pts += arc(c, YF + R, R, 270, 360, 8)
    pts.append((Vector((HW, YS, 0)), Vector((1, 0, 0))))
    return pts


MID = 10  # the segment from -LOB to -TW; the tower and the other side follow
LOBBY = (MID, MID + 1, MID + 2)
TOWER = (MID + 1,)


def bulb(m, c, ax, r=0.036):
    """A lamp bulb on a sign, pointing along ax: a low six-sided dome."""
    c, ax = Vector(c), Vector(ax).normalized()
    a = ax.cross(Z) if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    a.normalize()
    b = ax.cross(a)
    ring = [(a * math.cos(i / 6 * math.tau) + b * math.sin(i / 6 * math.tau)) * r for i in range(6)]
    for p, q in zip(ring, ring[1:] + ring[:1]):
        m.poly("bulb", [c + p, c + q, c + ax * r + q * 0.85, c + ax * r + p * 0.85], out=p + q)
        m.poly("bulb", [c + ax * r + p * 0.85, c + ax * r + q * 0.85, c + ax * r * 1.8], out=p + q + ax * r)


def rect(m, role, F, u0, u1, z0, z1, w, r=0.016):
    """A rectangle of neon on facade F, on little stand-offs."""
    pts = [(u0, z0), (u1, z0), (u1, z1), (u0, z1)]
    m.tube(role, [F.p(u, z, w) for u, z in pts], r, F.n, seg=5)


# ---- the front ------------------------------------------------------------------------


def front(m):
    P = path()
    sweep(m, "jet", P, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.95), (0.0, 0.98)], closed=False, skip=LOBBY)
    sweep(m, "render", P, [(0.0, 0.98), (0.0, LH)], closed=False, skip=LOBBY)
    sweep(m, "render", P, [(0.0, LH), (0.0, E)], closed=False, skip=TOWER)
    for z in (0.98, 1.16):
        sweep(m, "stainless", P, [(0.0, z), (0.035, z), (0.035, z + 0.05), (0.0, z + 0.05)], closed=False, skip=LOBBY)
    for z in (5.35, 5.65, 5.95):
        sweep(m, "band", P, [(0.0, z), (0.07, z), (0.07, z + 0.13), (0.0, z + 0.13)], closed=False, skip=LOBBY)
    F = Side(m, (0, YF, 0), (1, 0, 0), (0, -1, 0))
    for s in (-1, 1):
        # Glass block up the tower's flanks, lit from the stairs behind.
        a, b = sorted((s * (TW + 0.45), s * (LOB - 0.25)))
        F.quad("glassblock", a, b, 5.3, 7.9, 0.05)
        for box in ((a - 0.09, a, 5.2, 8.0), (b, b + 0.09, 5.2, 8.0), (a, b, 5.2, 5.3), (a, b, 7.9, 8.0)):
            F.box("fin", *box, 0, 0.12)
        for z in (6.17, 7.03):
            F.box("fin", a, b, z - 0.03, z + 0.03, 0, 0.1)
        # A porthole over the speed lines.
        u = s * 4.75
        disc(F, "skyglass", u, 7.0, 0.42, 0.03, seg=20)
        annulus(F, "stainless", u, 7.0, 0.4, 0.52, 0.1, seg=20)
        F.box("stainless", u - 0.4, u + 0.4, 6.985, 7.015, 0.03, 0.06)
        F.box("stainless", u - 0.015, u + 0.015, 6.6, 7.4, 0.03, 0.06)
        poster(F, s * 4.75, 1.3, 1 if s > 0 else 0)
    # The tower to the wall head: three faces, ribs on the front.
    tower(m, MZ1 - 0.3, E)


def poster(F, u, z, cell, w=1.12, h=1.66):
    """A lit poster case: a steel frame, a hood with a strip lamp, the bill behind it."""
    a, b = u - w / 2, u + w / 2
    F.box("dark", a - 0.02, b + 0.02, z - 0.02, z + h + 0.02, 0, 0.04)
    F.quad("poster", a, b, z, z + h, 0.045, uvs=[(cell, 0), (cell + 1, 0), (cell + 1, 1), (cell, 1)])
    for box in ((a - 0.08, a, z - 0.08, z + h + 0.08), (b, b + 0.08, z - 0.08, z + h + 0.08), (a, b, z - 0.08, z), (a, b, z + h, z + h + 0.08)):
        F.box("stainless", *box, 0, 0.1)
    F.box("stainless", a, b, z + h + 0.08, z + h + 0.14, 0, 0.24)
    F.box("lamp", a + 0.1, b - 0.1, z + h + 0.05, z + h + 0.08, 0.13, 0.2, skip=("top",))


def ribs():
    """The tower's ribs: (x, top), the tallest in the middle."""
    return [(s * x, 10.3 + 0.42 * i) for i, x in enumerate((1.86, 1.5, 1.14, 0.78, 0.42)) for s in (-1, 1)]


def tower(m, z0, z1):
    F = Side(m, (0, YT, 0), (1, 0, 0), (0, -1, 0))
    F.quad("render", -TW, TW, z0, z1)
    for s in (-1, 1):
        S = Side(m, (s * TW, YT, 0), (0, s, 0), (s, 0, 0))
        u0, u1 = sorted((0, s * (TD if z1 <= PAR else YS - YT)))
        S.quad("render", u0, u1, z0, z1)
    for x, _ in ribs():
        F.box("fin", x - 0.08, x + 0.08, z0, z1, 0, 0.14, skip=("back", "top", "bottom"))


# ---- the lobby --------------------------------------------------------------------------


def lobby(m):
    yd = YF + LD
    F = Side(m, (0, yd, 0), (1, 0, 0), (0, -1, 0))
    m.poly("terrazzo", [(-LOB, YF - 0.05, 0.03), (LOB, YF - 0.05, 0.03), (LOB, yd, 0.03), (-LOB, yd, 0.03)], out=Z)
    m.poly("cream", [(-LOB, YF, LH), (LOB, YF, LH), (LOB, yd, LH), (-LOB, yd, LH)], out=-Z)
    for s in (-1, 1):
        S = Side(m, (s * LOB, (YF + yd) / 2, 0), (0, -s, 0), (-s, 0, 0))
        S.quad("jet", -LD / 2, LD / 2, 0, LH)
        poster(S, 0, 0.95, 2 if s < 0 else 3, w=1.0, h=1.5)
    for x in (-2.6, -0.9, 0.9, 2.6):
        for y in (YF + 0.45, YF + 1.15):
            m.cyl("stainless", x, y, 0.13, LH - 0.04, LH, seg=12, top=False)
            m.poly("lamp", [(x + math.cos(i / 12 * math.tau) * 0.1, y + math.sin(i / 12 * math.tau) * 0.1, LH - 0.03) for i in range(12)], out=-Z)
    # Four pairs of doors under a transom.
    t, e = 2.35, LH - 0.25
    F.box("enamel", -LOB, LOB, e, LH, 0, 0.1)
    F.box("stainless", -LOB, LOB, t, t + 0.1, 0, 0.08)
    w = 2 * LOB / 4
    for i in range(4):
        a, b = -LOB + i * w, -LOB + (i + 1) * w
        wid = new_id()
        for u in (a, b - 0.08):
            F.box("stainless", u, u + 0.08, 0, e, 0, 0.08)
        pane(F, "doorglass", a, b, 0, e, a + 0.08, b - 0.08, t + 0.1, e, 0.02, wid)
        mid = (a + b) / 2
        for l0, l1, h in ((a + 0.08, mid, 1), (mid, b - 0.08, -1)):
            pane(F, "doorglass", a, b, 0, e, l0 + 0.07, l1 - 0.07, 0.3, t - 0.08, 0.03, wid)
            for box in ((l0, l0 + 0.07, 0.03, t), (l1 - 0.07, l1, 0.03, t), (l0 + 0.07, l1 - 0.07, 0.03, 0.3), (l0 + 0.07, l1 - 0.07, t - 0.08, t)):
                F.box("brass", *box, 0.0, 0.055)
            u = l1 - 0.14 if h > 0 else l0 + 0.14
            m.tube("brass", [F.p(u, 0.85, 0.05), F.p(u, 0.85, 0.11), F.p(u, 1.45, 0.11), F.p(u, 1.45, 0.05)], 0.016, F.t, closed=False)
    booth(m)


def booth(m):
    """The ticket booth out on the terrazzo: an enamel drum, a bow of glass, a stepped steel cap ringed with bulbs."""
    cx, cy, r, n = 0.0, YF + 0.62, 0.72, 10
    at = lambda i, q: (cx + math.cos(i / n * math.tau) * q, cy + math.sin(i / n * math.tau) * q)  # noqa: E731
    m.cyl("jet", cx, cy, r - 0.03, 0.03, 0.18, seg=n, top=False)
    m.cyl("enamel", cx, cy, r, 0.18, 1.0, seg=n * 2, top=False)
    for z in (0.36, 0.56, 0.76):
        m.cyl("stainless", cx, cy, r + 0.02, z, z + 0.05, seg=n * 2, top=True, bottom=True)
    m.cyl("stainless", cx, cy, r + 0.12, 1.0, 1.06, seg=n * 2, bottom=True)
    wid = new_id()
    for i in range(n):
        (x0, y0), (x1, y1) = at(i, r - 0.04), at(i + 1, r - 0.04)
        t = Vector((x1 - x0, y1 - y0, 0))
        F = Side(m, ((x0 + x1) / 2, (y0 + y1) / 2, 0), t, (t.y, -t.x, 0))
        h = t.length / 2
        pane(F, "doorglass", -h * 4, h * 4, 1.06, 2.2, -h, h, 1.06, 2.2, 0, wid)
        m.strut("stainless", (x0, y0, 1.06), (x0, y0, 2.2), 0.045)
    for q, z0, z1 in ((r + 0.1, 2.2, 2.42), (r - 0.05, 2.42, 2.52), (r - 0.25, 2.52, 2.6)):
        m.cyl("enamel" if z0 == 2.2 else "stainless", cx, cy, q, z0, z1, seg=n * 2, bottom=True)
    for i in range(18):
        a = i / 18 * math.tau
        d = Vector((math.cos(a), math.sin(a), 0))
        bulb(m, Vector((cx, cy, 2.31)) + d * (r + 0.1), d, r=0.03)


# ---- the marquee ---------------------------------------------------------------------------


def marquee(M):
    m = M.m
    m.poly("roof", [(x, y, MZ1 - 0.06) for x, y in MARQ], out=Z)
    m.poly("cream", [(x, y, MZ0 + 0.04) for x, y in MARQ], out=-Z)
    for k, ((x0, y0), (x1, y1)) in enumerate(zip(MARQ, MARQ[1:])):
        t = Vector((x1 - x0, y1 - y0, 0))
        F = Side(m, ((x0 + x1) / 2, (y0 + y1) / 2, 0), t, (t.y, -t.x, 0))
        h = t.length / 2
        F.quad("enamel", -h, h, MZ0, MZ1)
        F.quad("enamel", -h, h, MZ0 + 0.04, MZ1, -0.12, out=-F.n)
        for z0, z1, w in ((MZ0 - 0.03, MZ0 + 0.13, 0.07), (MZ1 - 0.13, MZ1 + 0.03, 0.07)):
            F.box("stainless", -h - w * 0.5, h + w * 0.5, z0, z1, -0.12, w, skip=())
        for u in (-h, h):
            F.box("stainless", u - 0.05, u + 0.05, MZ0, MZ1, -0.05, 0.075)
        n = round(2 * h / 0.21)
        for i in range(n):
            u = -h + (i + 0.5) * 2 * h / n
            bulb(m, F.p(u, MZ0 + 0.05, 0.07), F.n)
            bulb(m, F.p(u, MZ1 - 0.05, 0.07), F.n)
        a, b = -h + 0.16, h - 0.16
        if k == 1:
            # The house's name over the programme.
            zm = MZ0 + 0.55
            F.quad("picturename", a + 0.1, b - 0.1, zm + 0.04, MZ1 - 0.15, 0.012, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], m=M.decal)
            F.box("lightbox", a, b, MZ0 + 0.17, zm, 0, 0.03, skip=("back", "front"))
            F.quad("programme", a, b, MZ0 + 0.17, zm, 0.03, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
            rect(m, "neon2", F, a + 0.03, b - 0.03, zm + 0.05, MZ1 - 0.17, 0.05)
        else:
            F.box("lightbox", a, b, MZ0 + 0.18, MZ1 - 0.18, 0, 0.03, skip=("back", "front"))
            F.quad("bill", a, b, MZ0 + 0.18, MZ1 - 0.18, 0.03, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    # The soffit: bulbs in rows, as deep as the wedge allows.
    for j in range(8):
        y = YF - 0.25 - j * 0.34
        half = 5.0 - (YF - y) * (1.8 / 2.7) - 0.3
        n = int(2 * half / 0.42)
        for i in range(n + 1):
            bulb(m, (-half + i * 2 * half / n, y, MZ0 + 0.04), -Z, r=0.042)
    # Hung from the front on rods.
    for s in (-1, 1):
        for x0, x1 in ((3.0, 2.9), (4.1, 3.95)):
            yy = -7.5 if x0 == 3.0 else -6.2
            m.strut("stainless", (s * x0, yy, MZ1 - 0.05), (s * x1, YF + 0.02, 6.55), 0.045)
        m.box("stainless", (s * 2.9 - 0.1, YF - 0.06, 6.45), (s * 2.9 + 0.1, YF, 6.65))
        m.box("stainless", (s * 3.95 - 0.1, YF - 0.06, 6.45), (s * 3.95 + 0.1, YF, 6.65))


# ---- the auditorium -------------------------------------------------------------------------


def hall(M):
    """The brick box behind: piers, a stone string, exits with their lamps, an escape stair, a wall sign."""
    m = M.m
    for s in (1, -1):
        F = Side(m, (s * HW, 0, 0), (0, s, 0), (s, 0, 0))
        y = lambda v: s * v  # a world y as this wall's u  # noqa: B023, E731
        exits = (1.0, 2.5) if s > 0 else (3.0, 4.0)
        hole = sorted((y(exits[0]), y(exits[1])))
        u0, u1 = sorted((y(YS), y(YB)))
        upper = [sorted((y(-1.55), y(-0.75)))] if s > 0 else []
        F.wall("brick", u0, u1, 0, E, [(*hole, 0.15, 2.4)] + [(a, b, 4.1, 6.1) for a, b in upper], depth=0.2, reveal="brick")
        F.box("concrete", u0, u1, 0, 0.35, 0, 0.05, skip=("back", "bottom"))
        for p in PIL if s > 0 else (PIL[0], PIL[-1]):
            a, b = sorted((y(p), y(p + 0.45)))
            F.box("brick", a, b, 0, E, 0, 0.14, skip=("back", "top", "bottom"))
        F.box("stone", u0, u1, 3.55, 3.7, 0, 0.17, skip=("back",))
        doors(F, *hole, 0.15, 2.4)
        for a, b in upper:
            doors(F, a, b, 4.1, 6.1, pairs=1)
    # The painted wall, a decal over the brick on the left.
    F = Side(m, (-HW, 0, 0), (0, -1, 0), (-1, 0, 0))
    F.quad("ghost", -3.9, 2.2, 4.7, 6.6, 0.006, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], m=M.decal)
    escape(M)
    # The back: the screen wall, blind, with a dock door and ducts.
    B = Side(m, (0, YB, 0), (-1, 0, 0), (0, 1, 0))
    B.wall("brick", -HW, HW, 0, E, [(-4.6, -2.6, 0.6, 3.4)], depth=0.2, reveal="brick")
    B.box("concrete", -HW, HW, 0, 0.35, 0, 0.05, skip=("back", "bottom"))
    B.quad("doors", -4.6, -2.6, 0.6, 3.4, -0.2)
    B.box("doors", -3.64, -3.56, 0.6, 3.4, -0.2, -0.15)
    B.box("concrete", -4.9, -2.3, 0, 0.6, 0, 0.9, skip=("back", "bottom"))
    for u in (-6.5, -0.3, 2.4, 6.05):
        B.box("brick", u, u + 0.45, 0, E, 0, 0.14, skip=("back", "top", "bottom"))
    B.box("galv", 3.6, 4.5, 1.2, E, 0.0, 0.55, skip=("back", "top"))
    B.box("galv", 3.5, 4.6, 0.35, 1.2, 0.0, 0.9, skip=("back",))
    for z in (2.6, 4.2, 5.8):
        B.box("galv", 3.55, 4.55, z, z + 0.05, 0, 0.6, skip=("back",))
    for z in (0.5, 0.64, 0.78, 0.92):
        B.box("dark", 3.62, 4.48, z, z + 0.06, 0.9, 0.905)
    m.box("gutter", (-HW + 0.5, YB, 0.1), (-HW + 0.62, YB + 0.12, E))


def doors(F, a, b, c, e, pairs=2):
    """Flush steel exit doors, a hood and a lamp over them."""
    F.quad("doors", a, b, c, e, -0.2)
    mid = (a + b) / 2
    if pairs == 2:
        F.box("dark", mid - 0.01, mid + 0.01, c, e, -0.2, -0.195)
    for l0, l1 in ((a, mid), (mid, b)) if pairs == 2 else ((a, b),):
        F.box("galv", l0 + 0.08, l1 - 0.08, c + 0.06, c + 0.35, -0.2, -0.19)
        F.box("doors", l0 + 0.1, l1 - 0.1, c + 0.95, c + 1.02, -0.2, -0.13)
    F.box("concrete", a - 0.1, b + 0.1, e, e + 0.15, 0, 0.03)
    F.box("iron", a - 0.15, b + 0.15, e + 0.35, e + 0.4, 0, 0.6)
    F.box("lamp", mid - 0.09, mid + 0.09, e + 0.18, e + 0.3, 0.0, 0.1)
    if c < 1:
        F.box("concrete", a - 0.15, b + 0.15, 0, c, 0, 0.5, skip=("back", "bottom"))


def escape(M):
    """The balcony exit's iron landing and stair, down the right wall toward the street."""
    m, cut = M.m, M.cut
    x0, x1 = HW + 0.14, HW + 0.95
    za, y0, y1 = 4.0, -1.75, -0.45
    m.box("iron", (x0 - 0.14, y0, za - 0.06), (x1, y1, za))
    for y in (y0 + 0.1, y1 - 0.1):
        m.strut("iron", (HW, y, za - 0.85), (x1 - 0.08, y, za - 0.06), 0.06)
    # The flight runs back along the wall, under the landing's far end.
    yb, n = 3.15, 17
    for x in (x0 + 0.03, x1 - 0.03):
        m.strut("iron", (x, y1, za - 0.1), (x, yb, 0.1), 0.05, 0.16)
    for i in range(1, n):
        t = i / n
        y = y1 + t * (yb - y1)
        m.box("iron", (x0 + 0.03, y - 0.1, za * (1 - t) - 0.02), (x1 - 0.03, y + 0.12, za * (1 - t) + 0.01), skip=())
    O = Side(m, (x1 - 0.02, 0, 0), (0, 1, 0), (1, 0, 0))  # noqa: E741
    h = 1.0
    O.box("iron", y0, y1, za + h - 0.04, za + h, -0.02, 0.02, skip=())
    O.quad("bars", y0, y1, za, za + h - 0.04, 0, uvs=[(0, 0), ((y1 - y0) / 1.2, 0), ((y1 - y0) / 1.2, 1), (0, 1)], m=cut)
    m.strut("iron", (x1 - 0.02, y1, za + h - 0.02), (x1 - 0.02, yb, h), 0.04)
    cut.poly("bars", [(x1 - 0.02, y1, za), (x1 - 0.02, yb, 0.05), (x1 - 0.02, yb, h), (x1 - 0.02, y1, za + h - 0.02)], out=(1, 0, 0), uvs=[(0, 0), ((yb - y1) / 1.2, 0), ((yb - y1) / 1.2, 1), (0, 1)])
    for y, z in ((y0, za), (y1, za), (yb, 0.0)):
        m.box("iron", (x1 - 0.045, y - 0.025, z), (x1 + 0.005, y + 0.025, z + h))
    m.box("iron", (x0 - 0.14, y0 - 0.02, za + h - 0.04), (x1, y0 + 0.02, za + h), skip=())


# ---- above the wall head -----------------------------------------------------------------------


def parapet(m):
    P = path()
    sweep(m, "render", P, [(0.0, E), (0.0, PAR)], closed=False, skip=TOWER)
    sweep(m, "band", P, [(0.0, PAR), (0.1, PAR), (0.1, PAR + 0.18), (-0.26, PAR + 0.18), (-0.26, E + 0.1)], closed=False, skip=TOWER)
    m.poly("render", [(-HW, YS, E), (HW, YS, E), (HW, YS, PAR + 0.1), (-HW, YS, PAR + 0.1)], out=(0, 1, 0))
    m.poly("roof", [(-HW + 0.2, YF + 0.2, E + 0.15), (HW - 0.2, YF + 0.2, E + 0.15), (HW - 0.2, YS, E + 0.15), (-HW + 0.2, YS, E + 0.15)], out=Z)
    # Neon along the coping, either side of the tower.
    for s in (-1, 1):
        q = [(p + n * 0.15 + Z * (PAR + 0.09)) for p, n in P if p.x * s > TW + 0.05]
        m.tube("neon2", q, 0.018, Z, closed=False, seg=5)


def crown(m):
    """The tower above the parapet: shoulders stepping in, the ribs running past them, neon up its edges."""
    tower(m, E, 10.1)
    F = Side(m, (0, YT, 0), (1, 0, 0), (0, -1, 0))
    back = -(YS - YT)
    m.poly("render", [(-TW, YS, E), (TW, YS, E), (TW, YS, 10.1), (-TW, YS, 10.1)], out=(0, 1, 0))
    F.box("band", -TW - 0.05, TW + 0.05, 10.1, 10.22, back - 0.05, 0.05, skip=())
    for h, z0, z1, w in ((1.66, 10.22, 10.9, 0.0), (1.22, 10.9, 11.5, 0.0), (0.8, 11.5, 12.1, 0.0)):
        F.box("render", -h, h, z0, z1, back * 0.72, w, skip=("bottom",))
        F.box("band", -h - 0.04, h + 0.04, z1, z1 + 0.08, back * 0.72 - 0.04, w + 0.04, skip=())
    for x, z in ribs():
        F.box("fin", x - 0.08, x + 0.08, E, z, -0.05, 0.14, skip=("back", "bottom"))
    for s in (-1, 1):
        x = s * (TW - 0.06)
        m.tube("neon2", [F.p(x, 5.1, 0.05), F.p(x, 10.0, 0.05)], 0.02, F.n, closed=False, seg=5)


def blade(m):
    """The blade sign: enamel between steel edges, CINEMA down each face, a border of neon, bulbs up the outer edge,
    a stepped steel cap with a lit globe."""
    yc, hw = (BY0 + BY1) / 2, (BY1 - BY0) / 2
    m.box("enamel", (-BT, BY0, BZ0), (BT, BY1, BZ1), skip=("y1",))
    for y0, y1, z0, z1 in ((BY0 - 0.04, BY0 + 0.06, BZ0, BZ1), (BY0 - 0.04, BY1, BZ1 - 0.06, BZ1 + 0.06), (BY0 - 0.04, BY1, BZ0 - 0.06, BZ0 + 0.06)):
        m.box("stainless", (-BT - 0.03, y0, z0), (BT + 0.03, y1, z1))
    # The foot tapers back to the tower.
    for i in range(3):
        m.box("stainless" if i % 2 else "enamel", (-BT + 0.03, BY0 + 0.3 + i * 0.35, BZ0 - 0.18 * (i + 1)), (BT - 0.03, BY1, BZ0 - 0.18 * i))
    size = 1.18
    step = (BZ1 - BZ0 - 0.5) / 6
    for sx in (1, -1):
        F = Side(m, (sx * BT, yc, 0), (0, sx, 0), (sx, 0, 0))
        for i, ch in enumerate("CINEMA"):
            z = BZ1 - 0.25 - (i + 0.5) * step
            letters(m, "cream", F, 0, z, 0, ch, size, depth=0.08, offset=0.018)
            neon(m, "neon", F, 0, z, 0.1, ch, size, r=0.015, inset=0.045, offset=0.018)
        rect(m, "neon2", F, -hw + 0.13, hw - 0.1, BZ0 + 0.14, BZ1 - 0.14, 0.05)
    for i in range(26):
        z = BZ0 + 0.18 + i * (BZ1 - BZ0 - 0.36) / 25
        for x in (-0.1, 0.1):
            bulb(m, (x, BY0 - 0.04, z), (0, -1, 0), r=0.04)
    for y in (BY0 + 0.3, yc + 0.1):
        m.box("stainless", (-BT + 0.06, y, BZ1 + 0.06), (BT - 0.06, BY1, BZ1 + 0.26 + (0.2 if y > yc else 0)))
    m.cyl("stainless", 0, yc + 0.35, 0.07, BZ1 + 0.4, BZ1 + 0.75, seg=8)
    zc, r = BZ1 + 1.05, 0.34
    n = 7
    for i in range(n):
        a0, a1 = -math.pi / 2 + i * math.pi / n, -math.pi / 2 + (i + 1) * math.pi / n
        m.cyl("lamp", 0, yc + 0.35, max(math.cos(a0) * r, 0.002), zc + math.sin(a0) * r, zc + math.sin(a1) * r, seg=14, r1=max(math.cos(a1) * r, 0.002), top=False)
    for z, q in ((zc, 0.62), (zc - 0.16, 0.5), (zc + 0.16, 0.5)):
        m.tube("neon", [(math.cos(i / 24 * math.tau) * q, yc + 0.35 + math.sin(i / 24 * math.tau) * q, z) for i in range(24)], 0.02, Z, seg=5)
    for a in (0.6, 2.2, 3.7, 5.3):
        m.strut("stainless", (math.cos(a) * 0.3, yc + 0.35 + math.sin(a) * 0.3, zc), (math.cos(a) * 0.62, yc + 0.35 + math.sin(a) * 0.62, zc), 0.025)
    # Stays back to the tower's shoulders.
    for s in (-1, 1):
        m.strut("iron", (s * BT, BY0 + 0.35, BZ1 - 0.9), (s * 1.0, YT + 0.1, 11.45), 0.04)


def bow(m):
    """The bow roof over the auditorium in felt, gables of brick to its curve, coping, and the plant."""
    n, rise, hw = 12, 1.7, HW - 0.25
    rb = (hw * hw + rise * rise) / (2 * rise)
    y0, y1 = YS, YB - 0.25
    at = lambda x: E + 0.1 + math.sqrt(rb * rb - x * x) - (rb - rise)  # noqa: E731
    xs = [-hw + i * 2 * hw / n for i in range(n + 1)]
    for a, b in zip(xs, xs[1:]):
        m.poly("roof", [(a, y0, at(a)), (b, y0, at(b)), (b, y1, at(b)), (a, y1, at(a))], out=Z, smooth=True)
    for x in xs[1:-1:2]:
        m.box("lead", (x - 0.03, y0, at(x) - 0.02), (x + 0.03, y1, at(x) + 0.035))
    # The brick gable at the back stands a foot over the felt.
    prof = [(x * HW / hw, max(E + 0.45, at(x) + 0.3)) for x in xs]
    for y, o in ((YB, 1), (YB - 0.25, -1)):
        m.poly("brick", [(-HW, y, E), *[(x, y, z) for x, z in prof], (HW, y, E)], out=(0, o, 0))
    for (xa, za), (xb, zb) in zip(prof, prof[1:]):
        m.poly("stone", [(xa, YB - 0.3, za), (xb, YB - 0.3, zb), (xb, YB + 0.05, zb), (xa, YB + 0.05, za)], out=Z)
        m.poly("stone", [(xa, YB + 0.05, za - 0.1), (xb, YB + 0.05, zb - 0.1), (xb, YB + 0.05, zb), (xa, YB + 0.05, za)], out=(0, 1, 0))
    for s in (-1, 1):
        x0, x1 = sorted((s * HW, s * (HW - 0.25)))
        m.box("brick", (x0, YS, E), (x1, YB, E + 0.4), skip=("z0",))
        m.box("stone", (x0 - 0.05, YS, E + 0.4), (x1 + 0.05, YB + 0.05, E + 0.5))
    # Extract cowls on the ridge, the air plant on a frame at the back.
    for y in (-1.4, 1.2):
        z = at(0)
        m.cyl("galv", 0, y, 0.34, z - 0.1, z + 0.5, seg=14)
        m.cyl("galv", 0, y, 0.55, z + 0.5, z + 0.62, seg=14, r1=0.5, bottom=True)
        m.cyl("galv", 0, y, 0.5, z + 0.62, z + 0.85, seg=14, r1=0.08)
    z = at(2.6) + 0.1
    m.box("iron", (1.5, 2.9, z - 0.35), (3.9, 4.5, z))
    m.box("ac", (1.7, 3.0, z), (3.7, 4.4, z + 1.15))
    for x in (2.2, 3.2):
        m.cyl("dark", x, 3.7, 0.36, z + 1.15, z + 1.18, seg=16)
    for i in range(7):
        zz = z + 0.15 + i * 0.13
        m.box("dark", (1.69, 3.15, zz), (1.7, 4.25, zz + 0.06))
