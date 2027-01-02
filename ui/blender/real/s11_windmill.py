# S11, windmill: a working tower mill and its granary. Five storeys of tarred
# or limewashed brick, round and battered, a stage of oak on raking struts
# round the second floor, and a white ogee cap that a fantail of eight
# blades keeps into the wind. The four sails are patents: a stock through the
# canister, a whip, a lattice of bars with shutters between. Beside it a
# brick granary under plain tiles, with a sack hoist in a lucam over the cart
# doors and the miller's name painted across it; sacks and a pair of old
# millstones by the door. The app picks the tower's coat and the name, and
# turns the sails.
#
# Pieces (base at the origin):
#   body   the tower to the curb, the stage, the granary to its eaves
#   roof   the cap with its fantail, the granary's roof and lucam
#   sails  the sails round the windshaft (origin at the hub, +y out of glTF's
#          front); real.ts places and turns them
import math

from mathutils import Vector

from lib import Model, Side, Z, new_id, pane, sash, sides, sill

ID = "s11"
CX, CY = -1.9, 0.0  # the tower's axis
R0, R1, H = 3.5, 2.25, 11.6  # its radius at the foot and the curb, its height
STAGE, SR = 4.3, 5.0  # the stage: floor height, radius
SEG = 32
GX0, GX1, GY0, GY1 = 0.6, 7.0, -3.1, 3.7  # the granary
GE = 4.6  # its eaves: the roof piece's base
GK = 1.15  # its roof's slope
HUB = (CX, CY - 3.55, 12.75)  # the sails' centre
TILT = math.radians(8)  # the windshaft leans back
SAIL = 6.4  # hub to tip


def build(out, bake=True):
    M = Model(ID, seed=11)
    M.sharp = math.radians(35)
    M.piece("body")
    tower(M.m)
    stage(M)
    granary(M)
    yard(M.m)
    M.piece("roof", (0, 0, GE))
    cap(M.m)
    fantail(M.m)
    granary_roof(M.m)
    M.piece("sails", HUB)
    sails(M.m)
    M.export(out, bake)


def rad(z):
    return R0 + (R1 - R0) * z / H


def round_(m, role, prof, seg=SEG, cx=CX, cy=CY, uv=True):
    """A surface of revolution: (r, z) points swept round the tower's axis, UVs in metres round and up."""
    for (r0, z0), (r1, z1) in zip(prof, prof[1:]):
        s0 = math.hypot(r1 - r0, z1 - z0)
        for i in range(seg):
            a0, a1 = i / seg * math.tau, (i + 1) / seg * math.tau
            p = lambda a, r, z: (cx + math.cos(a) * r, cy + math.sin(a) * r, z)  # noqa: E731
            mid = (a0 + a1) / 2
            n = Vector((math.cos(mid) * (z1 - z0), math.sin(mid) * (z1 - z0), r0 - r1))
            k = 3.011  # one scale all the way up; whole bricks meet at the seam
            uvs = [(a0 * k, z0), (a1 * k, z0), (a1 * k, z0 + s0), (a0 * k, z0 + s0)] if uv else None
            pts = [p(a0, r0, z0), p(a1, r0, z0), p(a1, r1, z1), p(a0, r1, z1)]
            if r1 < 0.01:
                pts, uvs = pts[:3], uvs and uvs[:3]
            m.poly(role, pts, out=n, uvs=uvs, smooth=True)


def face(m, deg, z, out=0.0):
    """A facade frame tangent to the tower at compass angle deg (-90: the street), leaning with the batter at height z."""
    a = math.radians(deg)
    n = Vector((math.cos(a), math.sin(a), 0))
    r = rad(z) * math.cos(math.pi / SEG) + out
    return Side(m, (CX + n.x * r, CY + n.y * r, 0), (-n.y, n.x, 0), n)


# ---- the tower ------------------------------------------------------------------------


def opening(m, deg, c, e, w, door=False):
    """A window or door in a brick surround that stands out from the batter, under a segmental head."""
    F = face(m, deg, (c + e) / 2)
    lean = (rad(c) - rad(e)) / 2
    d0, d1 = -0.45, lean + 0.22  # the glass and the doors clear of the wall bulging behind them
    a, b = -w / 2, w / 2
    # The surround: jambs and a stepped arch, deep enough to meet the curving wall.
    for u0, u1 in ((a - 0.2, a), (b, b + 0.2)):
        F.box("rubbed", u0, u1, c, e, d0, d1)
    n = 7
    for i in range(n):
        u0, u1 = a - 0.2 + i * (w + 0.4) / n, a - 0.2 + (i + 1) * (w + 0.4) / n
        x = ((u0 + u1) / 2) / (w / 2 + 0.2)
        F.box("rubbed", u0 + 0.006, u1 - 0.006, e - 0.1 * x * x, e + 0.26 - 0.1 * x * x, d0, d1 + 0.02)
    if door:
        F.quad("doors", a, b, c, e, d1 - 0.15)
        k = max(3, round(w / 0.2))
        for i in range(1, k):
            u = a + i * w / k
            F.box("dark", u - 0.008, u + 0.008, c, e, d1 - 0.15, d1 - 0.145)
        for z in (c + 0.35, e - 0.45):
            F.box("iron", a + 0.04, b - 0.12, z - 0.035, z + 0.035, d1 - 0.15, d1 - 0.12)
        F.box("iron", b - 0.16, b - 0.1, (c + e) / 2 - 0.1, (c + e) / 2 + 0.1, d1 - 0.15, d1 - 0.09)
        F.box("stone", a - 0.25, b + 0.25, c - 0.14, c, d0, d1 + 0.16, skip=("back",))
        return
    # The sash sits near the surround's face.
    G = Side(m, F.o + F.n * (d1 - 0.02), F.t, F.n)
    sash(G, a, b, c, e, D=0.16, lights=(2, 2))
    sill(G, a, b, c, D=0.16)


def tower(m):
    round_(m, "tar", [(R0 + 0.12, 0.0), (R0 + 0.12, 0.55), (rad(0.62), 0.68)])
    zs = [0.68, 3.0, 5.4, 7.7, 9.9, H - 0.5]
    round_(m, "millcoat", [(rad(z), z) for z in zs])
    # A corbelled curb for the cap to turn on.
    round_(m, "millcoat", [(rad(H - 0.5), H - 0.5), (rad(H) + 0.1, H - 0.42), (rad(H) + 0.1, H - 0.3), (rad(H) + 0.2, H - 0.22), (rad(H) + 0.2, H), (0.005, H)])
    # Iron bands where the brick was tied.
    for z in (2.9, 7.2, 9.5):
        round_(m, "iron", [(rad(z) + 0.0, z), (rad(z) + 0.03, z), (rad(z + 0.1) + 0.03, z + 0.1), (rad(z + 0.1), z + 0.1)], uv=False)
    opening(m, -90, 0.35, 2.55, 1.15, door=True)
    opening(m, -148, 1.25, 2.45, 0.75)
    opening(m, 160, 1.25, 2.45, 0.75)
    opening(m, 90, 1.25, 2.45, 0.75)
    opening(m, -125, STAGE, STAGE + 2.0, 0.9, door=True)
    opening(m, 125, STAGE, STAGE + 2.0, 0.9, door=True)
    for deg in (-60, 175, 85):
        opening(m, deg, STAGE + 0.95, STAGE + 2.0, 0.7)
    for deg in (-90, 0, 90, 180):
        opening(m, deg, 7.75, 8.75, 0.68)
    for deg in (-45, 45, 135, -135):
        opening(m, deg, 10.0, 10.75, 0.58)
    F = face(m, -90, 0.2)
    F.box("stone", -0.95, 0.95, 0, 0.17, 0, 0.85, skip=("back", "bottom"))
    # A lantern over the door.
    F = face(m, -90, 2.9)
    F.box("iron", -0.03, 0.03, 3.1, 3.16, 0, 0.4)
    F.box("lamp", -0.09, 0.09, 2.86, 3.08, 0.28, 0.46, skip=())


def stage(M):
    """The stage: boards on joists, raking struts to the wall, a railing with a cross in every bay."""
    m = M.m
    n = 20
    at = lambda i, r, z: Vector((CX + math.cos((i + 0.5) / n * math.tau) * r, CY + math.sin((i + 0.5) / n * math.tau) * r, z))  # noqa: E731
    # It stops where the granary's roof comes up against the tower.
    bays = [i for i in range(n) if max(at(i, SR, 0).x, at(i + 1, SR, 0).x) < GX0]
    for i in bays:
        o0, o1 = at(i, SR, STAGE), at(i + 1, SR, STAGE)
        i0, i1 = at(i, rad(STAGE) - 0.15, STAGE), at(i + 1, rad(STAGE) - 0.15, STAGE)
        # Boards run round the tower; a gap of shadow between each.
        for j in range(6):
            t0, t1 = j / 6, (j + 0.93) / 6
            quad = [i0.lerp(o0, t0), i1.lerp(o1, t0), i1.lerp(o1, t1), i0.lerp(o0, t1)]
            L, w = (quad[2] - quad[3]).length, (quad[3] - quad[0]).length
            m.poly("deck", quad, out=Z, uvs=[(i * 0.37, j * 0.2), (i * 0.37 + L, j * 0.2), (i * 0.37 + L, j * 0.2 + w), (i * 0.37, j * 0.2 + w)])
        dz = Z * 0.05
        m.poly("oak", [p - dz for p in (i0, i1, o1, o0)], out=-Z)
        m.poly("oak", [o0 - Z * 0.2, o1 - Z * 0.2, o1 + Z * 0.02, o0 + Z * 0.02], out=at(i + 0.5, 1, 0) - Vector((CX, CY, 0)))
        rp = SR - 0.1
        p0, p1 = at(i, rp, STAGE), at(i + 1, rp, STAGE)
        rails(m, p0, p1)
    rp = SR - 0.1
    for i in bays:
        joist(m, at, i, rp)
    # The open ends are railed back to the wall.
    ends = [i for i in {j for b in bays for j in (b, b + 1)} if (i in bays) != (i - 1 in bays)]
    for i in ends:
        rails(m, at(i, rad(STAGE) + 0.05, STAGE), at(i, rp, STAGE))
        if i not in bays:
            joist(m, at, i, rp)


def joist(m, at, i, rp):
    """A joist, its strut down to the wall, the railing's post over it."""
    m.strut("oak", at(i, rad(STAGE) - 0.1, STAGE - 0.14), at(i, SR - 0.02, STAGE - 0.14), 0.12, 0.16)
    m.strut("oak", at(i, rad(2.5) - 0.05, 2.5), at(i, SR - 0.45, STAGE - 0.2), 0.13)
    m.strut("millwhite", at(i, rp, STAGE - 0.1), at(i, rp, STAGE + 1.12), 0.09)


def rails(m, p0, p1):
    for z, t in ((1.1, 0.08), (0.14, 0.05)):
        m.strut("millwhite", p0 + Z * z, p1 + Z * z, t, 0.05)
    m.strut("millwhite", p0 + Z * 0.16, p1 + Z * 1.06, 0.045, 0.03)
    m.strut("millwhite", p0 + Z * 1.06, p1 + Z * 0.16, 0.045, 0.03)


# ---- the cap, its fantail and the sails ------------------------------------------------------


def cap(m):
    """An ogee cap in white boards, battened at the joints, swelling over the curb and drawn up to a ball."""
    n = 28
    rc = R1 + 0.42
    z0 = H + 0.28
    hc = 3.1
    prof = [(0.0, 1.0), (0.07, 1.025), (0.16, 1.03), (0.27, 1.0), (0.38, 0.92), (0.49, 0.79), (0.59, 0.63), (0.68, 0.47), (0.77, 0.33), (0.86, 0.22), (0.94, 0.14), (1.0, 0.085)]
    shell = [(rc * w, z0 + hc * t) for t, w in prof]
    round_(m, "millwhite", shell, seg=n, uv=False)
    at = lambda i, r, z: Vector((CX + math.cos(i / n * math.tau) * r, CY + math.sin(i / n * math.tau) * r, z))  # noqa: E731
    for i in range(n):
        for (r_a, za), (r_b, zb) in zip(shell[:-2], shell[1:-1]):
            m.strut("millwhite", at(i, r_a + 0.008, za), at(i, r_b + 0.008, zb), 0.035, 0.03)
    # The petticoat: vertical boards round the curb.
    round_(m, "millwhite", [(rc - 0.1, H - 0.2), (rc + 0.02, H - 0.2), (rc + 0.02, z0 + 0.02), (rc - 0.1, z0 + 0.06)], seg=n)
    round_(m, "oak", [(R1, H - 0.19), (rc, H - 0.19)], seg=n, uv=False)
    for i in range(n * 2):
        a = i / (n * 2) * math.tau
        d = Vector((math.cos(a), math.sin(a), 0))
        c = Vector((CX, CY, 0)) + d * (rc * math.cos(math.pi / n * (i % 2)) + 0.02)
        m.strut("millwhite", c + Z * (H - 0.2), c + Z * (z0 + 0.02), 0.03, 0.05)
    # A ball finial on the ridge.
    zt = z0 + hc + 0.02
    m.cyl("millwhite", CX, CY, 0.16, zt - 0.05, zt + 0.22, seg=12, r1=0.07)
    for k in range(6):
        a0, a1 = -math.pi / 2 + k * math.pi / 6, -math.pi / 2 + (k + 1) * math.pi / 6
        m.cyl("brass", CX, CY, max(0.17 * math.cos(a0), 0.003), zt + 0.36 + 0.17 * math.sin(a0), zt + 0.36 + 0.17 * math.sin(a1), seg=12, r1=max(0.17 * math.cos(a1), 0.003), top=False)
    # The storm hatch round the windshaft, and the shaft's neck.
    F = Side(m, (CX, CY - 2.3, 0), (1, 0, 0), (0, -1, 0))
    F.box("millwhite", -0.62, 0.62, H + 0.3, H + 1.75, -0.9, 0.12, skip=("back",))
    F.box("oak", -0.72, 0.72, H + 1.75, H + 1.83, -0.9, 0.24, skip=())
    F.box("dark", -0.42, 0.42, H + 0.62, H + 1.5, 0.12, 0.125)
    hub = Vector(HUB)
    m.strut("iron", hub + axis() * -1.6, hub + axis() * -0.1, 0.3)


def axis():
    """The windshaft's direction, out of the cap and up a little."""
    return Vector((0, -math.cos(TILT), math.sin(TILT)))


def fantail(m):
    """The fantail on its frame behind the cap: eight blades square to the sails, and the gear down to the curb."""
    yb = CY + 4.15
    c = Vector((CX, yb, H + 2.35))
    for s in (-1, 1):
        x = CX + s * 0.55
        m.strut("millwhite", (x, CY + R1 - 0.2, H + 0.1), (x, yb + 0.12, H + 0.1), 0.16)
        m.strut("millwhite", (x, CY + R1 + 0.25, H + 0.15), (x, yb, c.z + 0.05), 0.12)
        m.strut("millwhite", (x, yb, H + 0.1), (x, yb, c.z + 0.12), 0.12)
        m.strut("millwhite", (x, yb - 0.1, H + 1.25), (x, CY + R1 + 0.55, H + 1.25), 0.07)
    m.box("deck", (CX - 0.75, CY + R1 + 0.15, H + 0.18), (CX + 0.75, yb + 0.3, H + 0.24), skip=())
    for x in (CX - 0.72, CX + 0.72):
        for y in (CY + R1 + 0.3, yb + 0.26):
            m.strut("millwhite", (x, y, H + 0.2), (x, y, H + 1.1), 0.05)
        m.strut("millwhite", (x, CY + R1 + 0.3, H + 1.08), (x, yb + 0.26, H + 1.08), 0.05)
    m.strut("iron", c - Vector((0.72, 0, 0)), c + Vector((0.72, 0, 0)), 0.07)
    # The fan turns in the plane square to the sails' (y, z).
    for i in range(8):
        a = i / 8 * math.tau + 0.2
        d = Vector((0, math.cos(a), math.sin(a)))
        t = Vector((0, -math.sin(a), math.cos(a)))
        m.strut("millwhite", c + d * 0.1, c + d * 1.5, 0.04)
        tw = Vector((0.16, 0, 0))
        quad = [c + d * 0.5 - t * 0.1 - tw * 0.6, c + d * 0.5 + t * 0.1 + tw * 0.6, c + d * 1.55 + t * 0.27 + tw, c + d * 1.55 - t * 0.27 - tw]
        for o in (1, -1):
            n = (quad[1] - quad[0]).cross(quad[3] - quad[0]).normalized() * o
            m.poly("millwhite" if i % 2 else "fanpaint", [p + n * 0.01 for p in quad], out=n)
    m.strut("iron", c, (CX, CY + R1 + 0.4, H + 0.4), 0.05)


def sails(m):
    """Four patent sails on two stocks, drawn in a St Andrew's cross: the leading boards, the whip, bars and uplongs, and
    shutters set a little open. Each twists toward its tip, as they do."""
    hub, out = Vector(HUB), axis()
    right = Vector((1, 0, 0))
    up = right.cross(out) * -1
    if up.z < 0:
        up = -up
    for k in range(4):
        a = math.radians(45 + 90 * k)
        d = right * math.cos(a) + up * math.sin(a)  # along the sail
        t = right * -math.sin(a) + up * math.cos(a)  # the way it turns: the trailing side

        def p(r, w, o=0.0, d=d, t=t):
            """r along the whip, w across it, o out of it; the weather angle eases from heel to tip."""
            q = math.radians(20 - 14 * r / SAIL)
            return hub + out * (0.12 + o * math.cos(q) - w * math.sin(q)) + d * r + t * (w * math.cos(q) + o * math.sin(q))

        # The stock, tapering, right through the canister; the whip bolted to its face.
        for r0, r1, th in ((0.0, 2.4, 0.3), (2.4, 4.6, 0.24)):
            m.strut("millwhite", hub + d * r0, hub + d * r1, th)
        m.strut("millwhite", p(0.5, 0, 0.16), p(SAIL, 0, 0.1), 0.16)
        for r in (0.9, 1.7, 2.5, 3.4):
            for o in (-0.16, 0.27):
                m.strut("iron", hub + d * r + out * o - t * 0.2, hub + d * r + out * o + t * 0.2, 0.05)
        heel, n = 1.35, 15
        bay = (SAIL - 0.1 - heel) / n
        lead, trail = -0.42, 1.45
        for i in range(n + 1):
            r = heel + i * bay
            m.strut("millwhite", p(r, lead if i % 3 == 0 else 0), p(r, trail), 0.055, 0.05)
        for w, th in ((trail, 0.06), (trail * 0.5, 0.045)):
            for i in range(0, n, 5):
                m.strut("millwhite", p(heel + i * bay, w), p(heel + (i + 5) * bay, w), th)
        for i in range(n):
            r0, r1 = heel + i * bay + 0.05, heel + (i + 1) * bay - 0.05
            # A shutter: canvas on a frame, hinged open along its heel edge.
            for w0, w1 in ((0.09, trail * 0.5 - 0.03), (trail * 0.5 + 0.03, trail - 0.04)):
                q = [p(r0, w0, 0.11), p(r0, w1, 0.11), p(r1, w1, -0.03), p(r1, w0, -0.03)]
                nrm = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
                if nrm.dot(out) < 0:
                    nrm = -nrm
                m.poly("canvas", q, out=nrm)
                m.poly("canvas", [v - nrm * 0.02 for v in q], out=-nrm)
            # The leading board, whole.
            if i % 3 == 0 and i + 3 <= n:
                q = [p(heel + i * bay, lead), p(heel + i * bay, -0.06), p(heel + (i + 3) * bay, -0.06), p(heel + (i + 3) * bay, lead)]
                nrm = (q[1] - q[0]).cross(q[3] - q[0]).normalized()
                nrm = nrm if nrm.dot(out) > 0 else -nrm
                m.poly("millwhite", q, out=nrm)
                m.poly("millwhite", [v - nrm * 0.025 for v in q], out=-nrm)
    # The canister, the spider and its rods.
    for o0, o1, r in ((-0.35, 0.32, 0.36), (0.32, 0.46, 0.2), (0.46, 0.75, 0.05)):
        ring = [(right * math.cos(i / 12 * math.tau) + up * math.sin(i / 12 * math.tau)) * r for i in range(12)]
        for u, v in zip(ring, ring[1:] + ring[:1]):
            m.poly("iron", [hub + out * o0 + u, hub + out * o0 + v, hub + out * o1 + v, hub + out * o1 + u], out=u + v)
        m.poly("iron", [hub + out * o1 + u for u in ring], out=out)
    for k in range(4):
        a = math.radians(45 + 90 * k)
        d = right * math.cos(a) + up * math.sin(a)
        t = right * -math.sin(a) + up * math.cos(a)
        m.strut("iron", hub + out * 0.7, hub + out * 0.5 + d * 0.95 + t * 0.15, 0.045)
        m.strut("iron", hub + out * 0.5 + d * 0.95 + t * 0.15, hub + out * 0.28 + d * 1.5 + t * 0.2, 0.04)


# ---- the granary -----------------------------------------------------------------------------


def granary(M):
    m = M.m
    W, D = GX1 - GX0, GY1 - GY0
    cx, cy = (GX0 + GX1) / 2, (GY0 + GY1) / 2
    S = sides(m, W, D, cx, cy)
    F = S["front"]
    arch = (0.0, 2.3, 0.0, 2.75)
    wins = {
        "front": [(-1.55, -0.65, 1.1, 2.4)],
        "right": [(-2.5, -1.6, 1.1, 2.4), (-0.45, 0.45, 1.1, 2.4), (1.6, 2.5, 1.1, 2.4)],
        "back": [(-1.9, -1.0, 1.1, 2.4), (0.6, 1.5, 1.1, 2.4)],
        "left": [],
    }
    for name, S_ in S.items():
        h = W / 2 if name in ("front", "back") else D / 2
        holes = list(wins[name]) + ([arch] if name == "front" else [])
        S_.wall("brick", -h, h, 0, GE, holes, depth=0.25, reveal="brick")
        for a, b in ([(-h, h)] if name != "front" else [(-h, arch[0]), (arch[1], h)]):
            S_.box("tar", a - (0.04 if a == -h else 0), b + (0.04 if b == h else 0), 0, 0.5, 0, 0.06, skip=("back", "bottom"))
        for a, b, c, e in wins[name]:
            sash(S_, a, b, c, e, D=0.2, lights=(2, 2))
            sill(S_, a, b, c, D=0.2)
            soldier(S_, a, b, e)
        # A dentilled course under the eaves, where there are eaves.
        if name in ("left", "right"):
            S_.box("brick", -h, h, GE - 0.15, GE, 0, 0.1)
            for i in range(round(2 * h / 0.24)):
                u = -h + 0.12 + i * 0.24
                S_.box("brick", u - 0.055, u + 0.055, GE - 0.27, GE - 0.15, 0, 0.1)
    # The cart doors, ledged.
    a, b, c, e = arch
    F.quad("doors", a, b, c, e, -0.2)
    for i in range(1, 12):
        u = a + i * (b - a) / 12
        F.box("dark", u - 0.007, u + 0.007, c, e, -0.2, -0.196)
    mid = (a + b) / 2
    F.box("doors", mid - 0.03, mid + 0.03, c, e, -0.2, -0.15)
    for l0, l1 in ((a + 0.06, mid - 0.15), (mid + 0.15, b - 0.06)):
        for z in (0.5, 2.2):
            F.box("iron", l0, l1, z - 0.04, z + 0.04, -0.2, -0.17)
    F.box("oak", a - 0.25, b + 0.25, e, e + 0.28, -0.1, 0.03)
    F.box("concrete", a, b, 0, 0.06, -0.2, 0.3, skip=("back", "bottom"))
    F.box("iron", a - 0.45, a - 0.39, 2.55, 2.61, 0, 0.3)
    F.box("lamp", a - 0.5, a - 0.34, 2.32, 2.54, 0.2, 0.36, skip=())
    # The name across the front, over the doors.
    F.quad("millname", -3.0, 3.0, 3.24, 3.99, 0.006, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)], m=M.decal)
    m.poly("dark", [(GX0, GY0, GE - 0.02), (GX1, GY0, GE - 0.02), (GX1, GY1, GE - 0.02), (GX0, GY1, GE - 0.02)], out=Z)


def soldier(F, a, b, e):
    """A flat arch of bricks on end."""
    n = round((b - a + 0.2) / 0.12)
    for i in range(n):
        u0, u1 = a - 0.1 + i * (b - a + 0.2) / n, a - 0.1 + (i + 1) * (b - a + 0.2) / n
        F.box("rubbed", u0 + 0.005, u1 - 0.005, e, e + 0.23, 0, 0.02)


def granary_roof(m):
    """Plain tiles, gables to the street and the yard, and the lucam: a boarded hoist house out over the cart doors."""
    cx, hw = (GX0 + GX1) / 2, (GX1 - GX0) / 2
    zr = GE + hw * GK
    ov, t, rk = 0.3, 0.13, 0.22
    ze = GE - ov * GK
    y0, y1 = GY0 - rk, GY1 + rk
    for s in (-1, 1):
        xe = cx + s * (hw + ov)
        m.slope("plaintile", [(xe, y0, ze + t), (xe, y1, ze + t), (cx, y1, zr + t), (cx, y0, zr + t)], out=(s * GK, 0, 1))
        m.poly("oak", [(xe, y0, ze), (xe, y1, ze), (cx, y1, zr), (cx, y0, zr)], out=(-s * GK, 0, -1))
        m.poly("oak", [(xe, y0, ze), (xe, y1, ze), (xe, y1, ze + t), (xe, y0, ze + t)], out=(s, 0, 0))
        m.box("gutter", (xe, y0 + 0.1, ze - 0.02), (xe + s * 0.11, y1 - 0.1, ze + 0.08))
        for y, o in ((y0, -1), (y1, 1)):
            for w in (0.0, 0.05):
                m.poly("millwhite", [(xe, y - o * w, ze - 0.08), (cx, y - o * w, zr - 0.08), (cx, y - o * w, zr + t + 0.02), (xe, y - o * w, ze + t + 0.02)], out=(0, o if w == 0 else -o, 0))
            m.poly("millwhite", [(xe, y, ze - 0.08), (cx, y, zr - 0.08), (cx, y - o * 0.05, zr - 0.08), (xe, y - o * 0.05, ze - 0.08)], out=-Z)
    for i in range(round((y1 - y0) / 0.33)):
        y = y0 + i * 0.33
        for s in (-1, 1):
            m.poly("ridge", [(cx + s * 0.15, y, zr + t - 0.1), (cx + s * 0.15, y + 0.315, zr + t - 0.1), (cx, y + 0.315, zr + t + 0.09), (cx, y, zr + t + 0.09)], out=(s, 0, 1))
    for y, o in ((GY0, -1), (GY1, 1)):
        m.poly("brick", [(GX0, y, GE), (GX1, y, GE), (cx, y, zr)], out=(0, o, 0))
    B = Side(m, (cx, GY1, 0), (-1, 0, 0), (0, 1, 0))
    B.box("rubbed", -0.45, 0.45, GE + 0.9, GE + 2.0, 0, 0.03)
    wid = new_id()
    pane(B, "glass", -0.33, 0.33, GE + 1.0, GE + 1.85, -0.33, 0.33, GE + 1.0, GE + 1.85, 0.035, wid)
    B.box("millwhite", -0.02, 0.02, GE + 1.0, GE + 1.85, 0.03, 0.06)
    B.box("millwhite", -0.33, 0.33, GE + 1.4, GE + 1.44, 0.03, 0.06)
    # The lucam, over the doors' centre, its own little gable under the big one.
    lx, lw, ld = cx, 0.95, 1.25
    L = Side(m, (lx, GY0, 0), (1, 0, 0), (0, -1, 0))
    z0, z1, k = GE + 0.5, GE + 2.35, 0.95
    zg = z1 + lw * k
    L.box("tarboard", -lw, lw, z0, z1, 0, ld, skip=("back", "top", "bottom"))
    L.box("oak", -lw, lw, z0 - 0.1, z0, 0, ld + 0.04, skip=("back",))
    L.m.poly("tarboard", [L.p(-lw, z1, ld), L.p(lw, z1, ld), L.p(0, zg, ld)], out=L.n)
    for s in (-1, 1):
        ue, zu = s * (lw + 0.2), z1 - 0.2 * k
        m.slope("plaintile", [L.p(ue, zu + 0.1, ld + 0.18), L.p(ue, zu + 0.1, -2.0), L.p(0, zg + 0.1, -2.0), L.p(0, zg + 0.1, ld + 0.18)], out=L.t * s * k + Z)
        m.poly("oak", [L.p(ue, zu, ld + 0.18), L.p(ue, zu, 0), L.p(0, zg, 0), L.p(0, zg, ld + 0.18)], out=-L.t * s * k - Z)
        m.poly("millwhite", [L.p(ue, zu - 0.06, ld + 0.18), L.p(0, zg - 0.06, ld + 0.18), L.p(0, zg + 0.12, ld + 0.18), L.p(ue, zu + 0.12, ld + 0.18)], out=L.n)
        m.poly("millwhite", [L.p(ue, zu - 0.06, ld + 0.18), L.p(ue, zu + 0.12, ld + 0.18), L.p(ue, zu + 0.12, -0.2), L.p(ue, zu - 0.06, -0.2)], out=L.t * s)
        # Struts back to the wall.
        m.strut("oak", L.p(s * (lw - 0.1), GE - 0.5, 0.05), L.p(s * (lw - 0.1), z0 - 0.06, ld - 0.15), 0.12)
    m.strut("ridge", L.p(0, zg + 0.13, ld + 0.18), L.p(0, zg + 0.13, -1.7), 0.14, 0.1)
    # Its hatch, and the sack on its chain.
    for s in (-1, 1):
        L.box("doors", s * 0.03, s * 0.5, z0 + 0.12, z1 - 0.15, ld, ld + 0.04)
        for z in (z0 + 0.35, z1 - 0.4):
            L.box("iron", s * 0.1, s * 0.5, z - 0.025, z + 0.025, ld + 0.04, ld + 0.055)
    hook = L.p(0, zg - 0.28, ld + 0.62)
    m.strut("oak", L.p(0, zg - 0.22, ld - 0.1), L.p(0, zg - 0.22, ld + 0.75), 0.13)
    m.strut("iron", hook, hook - Z * 2.1, 0.025)
    sack(m, hook.x, hook.y, hook.z - 2.95, lean=0.0)


def sack(m, x, y, z, lean=0.0, r=0.27, h=0.85):
    """A full sack of flour, tied at the neck."""
    prof = [(0.7, 0.0), (1.0, 0.12), (1.04, 0.4), (0.92, 0.68), (0.45, 0.84), (0.2, 0.88), (0.38, 1.0)]
    for (r0, t0), (r1, t1) in zip(prof, prof[1:]):
        m.cyl("sack", x + lean * t0, y, r * r0, z + h * t0, z + h * t1, seg=10, r1=r * r1, top=t1 == 1.0)


def yard(m):
    """By the granary doors: sacks on a pallet, and a pair of worn millstones against the tower."""
    px, py = 6.3, GY0 - 0.75
    for i in range(5):
        m.box("wood", (px - 0.6, py - 0.45 + i * 0.2, 0.1), (px + 0.6, py - 0.32 + i * 0.2, 0.14))
    for x in (px - 0.5, px, px + 0.5):
        m.box("wood", (x - 0.05, py - 0.45, 0), (x + 0.05, py + 0.48, 0.1), skip=("z0",))
    for dx, dy, dz in ((-0.3, -0.15, 0.14), (0.28, -0.15, 0.14), (-0.28, 0.3, 0.14), (0.3, 0.3, 0.14)):
        sack(m, px + dx, py + dy, dz)
    # The stones lean on the tower's foot, their dressing facing out.
    for deg, r in ((-62, 0.62), (-120, 0.66)):
        F = face(m, deg, 0.5, out=0.16)
        tilt = 0.28
        c = lambda a, q, w: F.p(math.cos(a) * q, r + 0.02 + math.sin(a) * q, w + tilt * (1 - (math.sin(a) * q + r) / (2 * r)))  # noqa: B023, E731
        n = 20
        ring = [i / n * math.tau for i in range(n)]
        for a0, a1 in zip(ring, ring[1:] + [math.tau]):
            m.poly("stone", [c(a0, r, 0.0), c(a1, r, 0.0), c(a1, r, 0.2), c(a0, r, 0.2)], out=F.t * math.cos(a0) + Z * math.sin(a0))
            m.poly("stone", [c(a0, 0.12, 0.2), c(a0, r, 0.2), c(a1, r, 0.2), c(a1, 0.12, 0.2)], out=F.n)
        m.poly("dark", [c(a, 0.12, 0.19) for a in ring], out=F.n)
        for i in range(10):
            a = i / 10 * math.tau
            m.strut("concrete", c(a, 0.14, 0.2), c(a + 0.25, r * 0.97, 0.2), 0.025, 0.012)
