# blender -b --factory-startup --python-exit-code 1 -P make.py -- PLANFOLDER SHOT WIDE SAMPLES OUTFOLDER
# Builds the city from plan.bin as real geometry, lights it with its own windows and lamps, and writes what each kind of light does into files of its own.
import bpy, sys, json, time, math, os
import numpy as np

folder, shot, wide, spp, out = sys.argv[sys.argv.index("--") + 1 :]
wide, spp, high = int(wide), int(spp), int(wide) * 9 // 16
os.makedirs(out, exist_ok=True)
began = time.time()
say = lambda *a: print(f"[{time.time() - began:7.1f} s]", *a, flush=True)
plan = json.load(open(f"{folder}/plan.json"))
blob = open(f"{folder}/plan.bin", "rb").read()
KINDS_OF = dict(Float64Array="f8", Float32Array="f4", Int32Array="i4", Uint8Array="u1")
A = {k: np.frombuffer(blob, KINDS_OF[v["type"]], v["length"], v["at"]) for k, v in plan["arrays"].items()}
M, TAU, N = plan["metre"], 2 * math.pi, len(A["X"])
TOWER, METAL, LIGHT, TERRACE, PLATEAU, ROAD, HULL, PAD, LEAF, LAWN, WATER, FOLK, SIGN = range(13)
dice = np.random.default_rng(20270102)
up = np.array([0.0, 0.0, 1.0])
HUE = A["HUE"].reshape(-1, 3)

# ---- a bag of polygons for each material: corners, and for every face a colour, a number and places on a picture ----
bags = {}
def add(mat, corners, rgb=None, tone=None, uv=None):
    corners = np.asarray(corners, np.float32)
    if not len(corners):
        return
    m, k = corners.shape[:2]
    rgb = np.broadcast_to(np.asarray((0.5, 0.5, 0.5) if rgb is None else rgb, np.float32), (m, 3))
    tone = np.broadcast_to(np.asarray(0.5 if tone is None else tone, np.float32), (m,))
    uv = np.zeros((m, k, 2), np.float32) if uv is None else np.broadcast_to(np.asarray(uv, np.float32), (m, k, 2))
    bags.setdefault(mat, []).append((corners, rgb, tone, uv))

def world(b, lx, ly, z):
    """from the measures of a prism (along the ring, outwards, up) to the world"""
    ca, sa = A["CA"][b], A["SA"][b]
    return np.stack([A["X"][b] - sa * lx + ca * ly, A["Y"][b] + ca * lx + sa * ly, np.broadcast_to(z, np.shape(lx))], -1)

def outline(sides, cut):
    """the corners of the unit prism, counted against the clock; cut has one value for each prism"""
    if sides == 8:
        q, e = cut * math.sqrt(2) - 1, np.ones_like(cut)
        return np.stack([np.stack(p, -1) for p in [(e, q), (q, e), (-q, e), (-e, q), (-e, -q), (-q, -e), (q, -e), (e, -q)]], 1)
    n = sides if sides > 0 else -sides
    r, a = (1 / math.cos(math.pi / n), (np.arange(n) + 0.5) / n * TAU)
    return np.broadcast_to(np.stack([np.cos(a) * r, np.sin(a) * r], -1), (len(cut), n, 2))

def prisms(b, mat, rgb, tone=None, caps=True, walls=None, size=(1, 1, 1)):
    """whole prisms: b is a list of numbers of boxes. size: thinner or wider than in the plan"""
    b = np.asarray(b)
    if not len(b):
        return
    rgb = np.broadcast_to(np.asarray(rgb, np.float32), (len(b), 3))
    tone = dice.random(len(b)) if tone is None else np.broadcast_to(tone, len(b))
    size = [np.broadcast_to(s, len(b)) for s in size]
    round_ = np.where(A["HX"][b] > 20, 256, np.where(A["HX"][b] > 1, 48, np.where(A["HX"][b] > 0.2, 20, 8)))
    sides = np.where(A["SIDES"][b] == 0, -round_, A["SIDES"][b])
    for s in np.unique(sides):
        w = sides == s
        q = b[w]
        c = outline(int(s), A["CUT"][q])
        hx, hy, hz = A["HX"][q] * size[0][w], A["HY"][q] * size[1][w], A["HZ"][q] * size[2][w]
        top = np.maximum(1 - A["TAPER"][q], 1e-3)
        n = c.shape[1]
        lo = world(q[:, None], c[..., 0] * hx[:, None], c[..., 1] * hy[:, None], (A["Z"][q] - hz)[:, None])
        hi = world(q[:, None], c[..., 0] * (hx * top)[:, None], c[..., 1] * (hy * top)[:, None], (A["Z"][q] + hz)[:, None])
        nx = np.roll(np.arange(n), -1)
        quads = np.stack([lo[:, nx], lo, hi, hi[:, nx]], 2)  # the plan is mirrored against the world, so the order turns around
        if walls is not None:
            keep = walls(q, n)
            add(mat, quads[keep], np.repeat(rgb[w], n, 0).reshape(-1, n, 3)[keep], np.repeat(tone[w], n).reshape(-1, n)[keep])
        else:
            add(mat, quads.reshape(-1, 4, 3), np.repeat(rgb[w], n, 0), np.repeat(tone[w], n))
        if caps:
            add(mat, hi[:, ::-1], rgb[w], tone[w])
            add(mat, lo, rgb[w], tone[w])

def strip_of(r0, z0, r1, z1, a0, a1, n=720):
    """a band around the middle: from one radius and height to another"""
    a = a0 + (a1 - a0) * np.arange(n + 1) / n
    p = lambda r, z, a: np.stack([np.cos(a) * r, np.sin(a) * r, np.full_like(a, z)], -1)
    return np.stack([p(r0, z0, a[:-1]), p(r0, z0, a[1:]), p(r1, z1, a[1:]), p(r1, z1, a[:-1])], 1), (a[:-1] + a[1:]) / 2

# ---- lights: as few materials as possible, each with one strength, so that the tree of lights knows what it has ----
lamps = {}
KELVIN = np.array([(1, 0.62, 0.25), (1, 0.72, 0.40), (1, 0.87, 0.70), (1, 1, 1), (0.80, 1, 1.25), (0.62, 1, 1.55)])
KELVIN = KELVIN / (KELVIN @ [0.2126, 0.7152, 0.0722])[:, None]
def light(group, colour, strength):
    key = (group, *(round(float(c), 2) for c in colour), round(float(strength), 2))
    lamps[key] = key
    return key
def glow(corners, group, colour, strength):
    """corners with colours that differ: put into bins"""
    colour = np.round(np.broadcast_to(np.asarray(colour, float), (len(corners), 3)) * 8) / 8
    strength = 2 ** (np.round(np.log2(np.maximum(np.broadcast_to(np.asarray(strength, float), len(corners)), 1e-3)) * 2) / 2)
    rows, back = np.unique(np.column_stack([colour, strength]), axis=0, return_inverse=True)
    back = back.reshape(-1)
    for i, row in enumerate(rows):
        add(light(group, row[:3], row[3]), np.asarray(corners)[back == i])

kind = A["KINDS"]
# ---- towers: each window gets a cell with four corners, and everything in it is measured from there ----
cells = []
tower = np.flatnonzero(kind == TOWER)
for q in tower:
    sides = A["SIDES"][q]
    for f in range(max(1, sides)):
        n, rows = A["COLS"][A["FACES"][q] + f], A["ROWS"][q]
        if n:
            j, i = np.divmod(np.arange(n * rows), n)
            cells.append(np.column_stack([np.full(len(i), q), np.full(len(i), f), i, j, np.full(len(i), n), np.full(len(i), rows), A["FIRST"][A["FACES"][q] + f] + j * n + i]))
cells = np.concatenate(cells)
b, face, ci, cj, cn, rows, ident = cells.T
def on_face(u, v):
    s, cut, a = A["SIDES"][b], A["CUT"][b], np.where(A["SIDES"][b] > 0, face / np.maximum(1, A["SIDES"][b]) * TAU, u * math.pi)
    odd = (s == 8) & (face % 2 == 1)
    o = np.where(odd, cut, 1.0)
    h = np.where(s == 8, np.where(odd, math.sqrt(2) - cut, cut * math.sqrt(2) - 1), np.where(s == 6, math.tan(math.pi / 6), np.where(s == 4, 1.0, 0.0)))
    k = 1 - A["TAPER"][b] * (v + 1) / 2
    return world(b, (np.cos(a) * o - np.sin(a) * h * u) * A["HX"][b] * k, (np.sin(a) * o + np.cos(a) * h * u) * A["HY"][b] * k, A["Z"][b] + v * A["HZ"][b])
U = lambda i: (2 * i / cn - 1) * 0.96
V = lambda j: (2 * j / rows - 1) * 0.975
PA, PB, PC, PD = on_face(U(ci + 1), V(cj)), on_face(U(ci), V(cj)), on_face(U(ci + 1), V(cj + 1)), on_face(U(ci), V(cj + 1))  # left and right as seen from outside
norm = np.cross(PB - PA, PC - PA)
norm /= np.linalg.norm(norm, axis=1)[:, None]
WIDE, HIGH = np.linalg.norm(PB - PA, axis=1), np.linalg.norm(PC - PA, axis=1)
lit = A["windows"][ident] > 0
K = len(b)
say(K, "windows,", int(lit.sum()), "lit, glass", round(float(np.median(WIDE) * 0.8 / M), 2), "x", round(float(np.median(HIGH) * 0.74 / M), 2), "m")
def Q(points, w=slice(None)):
    """a polygon in the cells w: points are (across, up, inwards), from 0 to 1 and in the measure of the city"""
    got = []
    for x, y, d in points:
        x, y, d = (np.broadcast_to(np.asarray(v, float), K)[w][:, None] for v in (x, y, d))
        got.append(PA[w] + x * (PB - PA)[w] + y * (PC - PA)[w] + x * y * (PD - PC - PB + PA)[w] - norm[w] * d)
    return np.stack(got, 1)
def flat(x0, y0, x1, y1, d, w=slice(None)):
    return Q([(x0, y0, d), (x1, y0, d), (x1, y1, d), (x0, y1, d)], w)

# how every tower is clad. The same for a whole tower, and a little different from panel to panel
clad = np.array([(0.055, 0.057, 0.065), (0.10, 0.10, 0.105), (0.30, 0.29, 0.27), (0.20, 0.205, 0.215), (0.13, 0.095, 0.07), (0.42, 0.42, 0.41)])
day = A["DAY"]
by_day = dice.choice(6, 4000, p=[0.28, 0.24, 0.16, 0.16, 0.10, 0.06])
skin = lambda q: clad[by_day[np.maximum(day[q], 0)]]
panel = skin(b) * (0.86 + 0.28 * dice.random(K))[:, None]
G0, G1, H0, H1 = 0.1, 0.9, 0.14, 0.88
DEEP = 0.22 * M
add("clad", flat(0, 0, G0, 1, 0), panel); add("clad", flat(G1, 0, 1, 1, 0), panel)
add("clad", flat(G0, 0, G1, H0, 0), panel * 0.9); add("clad", flat(G0, H1, G1, 1, 0), panel)
add("trim", Q([(G0, H0, 0), (G1, H0, 0), (G1, H0, DEEP), (G0, H0, DEEP)]), panel * 1.2)
add("trim", Q([(G0, H1, DEEP), (G1, H1, DEEP), (G1, H1, 0), (G0, H1, 0)]), panel)
add("trim", Q([(G0, H0, 0), (G0, H0, DEEP), (G0, H1, DEEP), (G0, H1, 0)]), panel)
add("trim", Q([(G1, H0, DEEP), (G1, H0, 0), (G1, H1, 0), (G1, H1, DEEP)]), panel)
# the edge of each floor, and fins on some towers
p = 0.13 * M
for y0, y1 in [(0.0, 0.05)]:
    add("trim", flat(0, y0, 1, y1, -p), panel * 1.1)
    add("trim", Q([(0, y1, -p), (1, y1, -p), (1, y1, 0), (0, y1, 0)]), panel * 1.1)
    add("trim", Q([(0, y0, 0), (1, y0, 0), (1, y0, -p), (0, y0, -p)]), panel * 0.8)
fin = dice.random(4000)[np.maximum(day[b], 0)] < 0.4
fw, fo = 0.04 * M / WIDE, 0.3 * M
add("trim", Q([(0, 0.05, -fo), (2 * fw, 0.05, -fo), (2 * fw, 1, -fo), (0, 1, -fo)], fin), panel[fin] * 1.2)
add("trim", Q([(2 * fw, 0.05, -fo), (2 * fw, 0.05, 0), (2 * fw, 1, 0), (2 * fw, 1, -fo)], fin), panel[fin] * 1.2)
add("trim", Q([(0, 0.05, 0), (0, 0.05, -fo), (0, 1, -fo), (0, 1, 0)], fin), panel[fin] * 1.2)
# two panes with a post between them; no pane stands quite straight, so no two mirror the same piece of sky
mw = 0.035 * M / WIDE
for x0, x1 in [(G0, 0.5), (0.5, G1)]:
    t = (dice.random((4, K)) - 0.5) * 0.008 * WIDE * 0.4
    add("glass", Q([(x0, H0, DEEP + t[0]), (x1, H0, DEEP + t[1]), (x1, H1, DEEP + t[2]), (x0, H1, DEEP + t[3])]), tone=dice.random(K))
add("trim", flat(0.5 - mw, H0, 0.5 + mw, H1, DEEP - 0.06 * M), panel * 0.8)
add("trim", Q([(0.5 + mw, H0, DEEP - 0.06 * M), (0.5 + mw, H0, DEEP), (0.5 + mw, H1, DEEP), (0.5 + mw, H1, DEEP - 0.06 * M)]), panel * 0.8)
add("trim", Q([(0.5 - mw, H0, DEEP), (0.5 - mw, H0, DEEP - 0.06 * M), (0.5 - mw, H1, DEEP - 0.06 * M), (0.5 - mw, H1, DEEP)]), panel * 0.8)
bar = dice.random(4000)[np.maximum(day[b], 0)] < 0.35
add("trim", flat(G0, 0.36, G1, 0.36 + 0.05 * M / HIGH, DEEP - 0.05 * M, bar), panel[bar] * 0.8)

# ---- the walls of the towers where there are no windows: margins, narrow faces, roofs ----
def plain(q, n):
    keep = np.zeros((len(q), n), bool)
    s = A["SIDES"][q]
    if s[0]:
        # the corners begin half a face further than the faces do
        for k, x in enumerate(q):
            c = A["COLS"][A["FACES"][x] : A["FACES"][x] + s[0]]
            for f in range(s[0]):
                keep[k, (f - 1) % n] = c[f] == 0
    return keep
prisms(tower, "clad", skin(tower), caps=True, walls=plain)
first, final = cj == 0, cj == rows - 1
B0, B1, T0_, T1_ = on_face(U(ci + 1), -1.0), on_face(U(ci), -1.0), on_face(U(ci + 1), 1.0), on_face(U(ci), 1.0)
add("clad", np.stack([B0, B1, PB, PA], 1)[first], panel[first]); add("clad", np.stack([PC, PD, T1_, T0_], 1)[final], panel[final])
edge = (ci == 0) & first
for lo, hi in [(-1.0, -0.96), (0.96, 1.0)]:
    add("clad", np.stack([on_face(hi, -1.0), on_face(lo, -1.0), on_face(lo, 1.0), on_face(hi, 1.0)], 1)[edge], panel[edge])
# a wall around each roof
flat_top = tower[A["TAPER"][tower] < 0.3]
for s in np.unique(A["SIDES"][flat_top]):
    q = flat_top[A["SIDES"][flat_top] == s]
    c = outline(int(s) if s else -48, A["CUT"][q]); n = c.shape[1]; nx = np.roll(np.arange(n), -1)
    k, z0, z1 = 1 - A["TAPER"][q], A["Z"][q] + A["HZ"][q], A["Z"][q] + A["HZ"][q] + 1.15 * M
    ring = lambda inset, z: world(q[:, None], c[..., 0] * (A["HX"][q] * k - inset)[:, None], c[..., 1] * (A["HY"][q] * k - inset)[:, None], z[:, None])
    o0, o1, i0, i1 = ring(0, z0), ring(0, z1), ring(0.3 * M, z0), ring(0.3 * M, z1)
    for lo, hi in [(o0, o1), (o1, i1), (i1, i0)]:
        add("clad", np.stack([lo[:, nx], lo, hi, hi[:, nx]], 2).reshape(-1, 4, 3), np.repeat(skin(q), n, 0))
say("towers")

# ---- who owns the corners: two windows meet there, but only one room has space. Lit beats dark, then a coin for every corner and floor ----
S_, CUT_ = A["SIDES"][b], A["CUT"][b]
boxy = (S_ == 4) | ((S_ == 8) & (CUT_ > 1.15) & (face % 2 == 0))
g4 = np.where(S_ == 8, face // 2, face)
middle_v = (V(cj) + V(cj + 1)) / 2
shrink = 1 - A["TAPER"][b] * (middle_v + 1) / 2
part_of = np.where(S_ == 8, CUT_ * math.sqrt(2) - 1, 1.0)  # how much of a side is flat
half_in, half_to = np.where(g4 % 2 == 0, A["HX"][b], A["HY"][b]) * shrink, np.where(g4 % 2 == 0, A["HY"][b], A["HX"][b]) * shrink
def beside(turn_):
    f2 = np.where(S_ == 8, ((g4 + turn_) % 4) * 2, (g4 + turn_) % 4)
    at_ = A["FACES"][b] + np.where(boxy, f2, 0)
    m = np.where(boxy, A["COLS"][at_], 0)
    first_ = A["FIRST"][at_] + cj * m + np.where(turn_ > 0, 0, m - 1)
    return m, np.where(m > 0, first_, 0)
coin = dice.random((N, 4))
rank = lambda i_, w_: w_ * 2 + 10 * (i_ == plan["goal"]["id"])
mine = rank(ident, lit)
loses = np.zeros(K, bool)
deepest = np.full(K, 9.0)
for turn_, touch, corner in [(1, ci == cn - 1, g4 % 4), (-1, ci == 0, (g4 - 1) % 4)]:
    m, other_ = beside(turn_)
    theirs = rank(other_, A["windows"][other_] > 0)
    heads = (coin[b, corner] * 97 + cj * 0.618) % 1 < 0.5
    wins = (mine > theirs) | ((mine == theirs) & (heads == (turn_ > 0)))
    loses |= boxy & touch & (m > 0) & ~wins
    wide_ = 2 * half_in * part_of * 0.96 / np.maximum(1, m)  # of a window around the corner
    room_for = (half_in * (1 - part_of * 0.96) + 1.1 * wide_) / M - 0.35
    deepest = np.where(boxy & (m > 0), np.minimum(deepest, np.maximum(room_for, 0.5)), deepest)
flat_ = np.cos(math.pi * 0.96 / np.maximum(cn, 2))  # in a round tower the glass is a chord: nearer to the middle than the wall
inner = np.where(boxy, half_in, np.where(S_ == 0, A["HX"][b] * flat_, np.where(face % 2 == 1, CUT_, 1.0) * np.minimum(A["HX"][b], A["HY"][b])) * shrink) / M - (DEEP / M + 0.03)  # from the glass to the middle of the tower
corner_ = np.where(S_ == 8, math.tan(math.pi / 8), np.where(S_ == 6, math.tan(math.pi / 6), 0))  # at the corner of two walls a room ends where the next one begins
inner = np.where(boxy | (corner_ == 0), inner, np.minimum(inner, cn * WIDE / 1.92 / M / np.maximum(corner_, 0.1) - DEEP / M - 0.03))
inner = np.maximum(inner, 0.7)
deepest = np.minimum(deepest, np.where(boxy, 0.85, 0.6) * inner)
# a room that owns no corner stays on its own side of the diagonal, or it would meet the rooms of the next wall in the middle of the tower
reach_ = np.maximum(np.abs(U(ci)), np.abs(U(ci + 1))) * part_of + 0.25 * M / half_to
owns = boxy & ~loses & ((ci == 0) | (ci == cn - 1))
deepest = np.where(boxy & ~owns, np.minimum(deepest, np.maximum(inner * (1 - reach_), 0.45)), deepest)
# many towers have a shaft of metal in the middle: no room reaches into it
core = np.zeros(N)
shafts = np.flatnonzero((kind == METAL) & (A["HZ"] > 1.0) & (A["SIDES"] != 4))
for q in tower:
    near_ = shafts[(np.hypot(A["X"][shafts] - A["X"][q], A["Y"][shafts] - A["Y"][q]) < 0.3) & (np.abs(A["Z"][shafts] - A["Z"][q]) < A["HZ"][shafts] + A["HZ"][q])]
    if len(near_): core[q] = np.maximum(A["HX"][near_], A["HY"][near_]).max()
low_t = np.where((U(ci) < 0) & (U(ci + 1) > 0), 0.0, np.minimum(np.abs(U(ci)), np.abs(U(ci + 1)))) * half_to * part_of
in_the_way = np.sqrt(np.maximum(core[b] ** 2 - np.where(boxy, low_t, 0) ** 2, 0)) / M
deepest = np.where(in_the_way > 0, np.minimum(deepest, np.maximum(inner - in_the_way - 0.08, 0.45)), deepest)
gap_side = (half_to - half_to * part_of * 0.96) / M + 0.1 * WIDE / M - 0.36
say("corners:", int((loses & lit).sum()), "lit windows behind curtains")

# ---- rooms. Measured in metres from the lower left corner of the glass: across, up, inwards ----
for attempt in range(6):
    L = np.flatnonzero(lit & ~loses)
    n = len(L)
    right = (PB - PA)[L] / WIDE[L][:, None]
    inward = np.cross(up, right)  # level, even where the wall leans
    inward *= np.sign(-(inward * norm[L]).sum(1))[:, None]
    origin = Q([(G0, H0, DEEP + 0.02 * M)], L)[:, 0]
    rw, rh = WIDE[L] * (G1 - G0) / M, HIGH[L] * (H1 - H0) / M  # of the glass
    between = np.where(boxy[L], WIDE[L] * (1 - G1 + G0) / 2 / M, WIDE[L] / 2 / M * inner[L] / (inner[L] + DEEP / M + 0.03) - rw / 2) - 0.03  # half of the wall between two windows
    side, rd = np.clip(np.minimum(np.where(boxy[L] & ((ci[L] == 0) | (ci[L] == cn[L] - 1)), gap_side[L], 0.25), between), 0.02, 0.25), np.minimum(np.minimum(4.2, 1.35 * rh), deepest[L])
    wedge = ~boxy[L]  # rooms in round towers become narrower towards the middle
    axis = np.where(S_[L] == 0, rw / 2, rw / 2 + ((ci[L] + 0.5) / cn[L] - 0.5) * cn[L] * WIDE[L] / M)
    low, ceil_ = -0.12, rh + 0.1
    x0, x1 = -side, rw + side
    def overlaps(ask):
        """rooms of one floor that run into each other: their walls would cut off the lamps, and a contribution would look dark"""
        t = np.stack([x0 + 0.03, x1 - 0.03]); z_ = np.array([0.05, 0.35, 0.65, 0.95])[:, None] * rd
        pts_ = [(a + (e - a) * f, d_) for a, e in [(t[0], t[1])] for f in (0.0, 0.25, 0.5, 0.75, 1.0) for d_ in z_]
        place_ = lambda x, z: origin[:, :2] + right[:, :2] * (np.where(wedge, x + (axis - x) * np.clip(z / inner[L], 0, 0.95), x) * M)[:, None] + inward[:, :2] * (z * M)[:, None]
        P_ = np.stack([place_(x, z) for x, z in pts_], 1)
        C_ = np.stack([place_(x, z) for x, z in [(x0, 0 * rd), (x1, 0 * rd), (x1, rd), (x0, rd)]], 1)
        order = ask[np.argsort(floor_id[ask], kind="stable")]; cuts = np.flatnonzero(np.diff(floor_id[order])) + 1
        bad = np.zeros(n, bool)
        for who in np.split(order, cuts):
            if len(who) < 2: continue
            c_, q_ = C_[who], P_[who]; edge = np.roll(c_, -1, 1) - c_
            side_ = edge[:, None, None, :, 0] * (q_[None, :, :, None, 1] - c_[:, None, None, :, 1]) - edge[:, None, None, :, 1] * (q_[None, :, :, None, 0] - c_[:, None, None, :, 0])
            into = (side_ > 1e-9).all(-1) | (side_ < -1e-9).all(-1)
            into[np.arange(len(who)), np.arange(len(who))] = False
            hit = into.any(-1); bad[who] |= hit.any(0) | hit.any(1)
        return bad
    # towers have all kinds of shapes, so no formula: rooms that meet become less deep, until none meets another
    floor_id = b[L] * 1000 + cj[L]
    cut_off = overlaps(np.arange(n)); say("rooms that run into each other:", int(cut_off.sum()), "of", n)
    for _ in range(24):
        if not cut_off.any(): break
        rd = np.where(cut_off, np.maximum(rd * 0.86, 0.4), rd)
        cut_off = overlaps(np.flatnonzero(np.isin(floor_id, floor_id[cut_off])))
    say("after making them less deep:", int(cut_off.sum()), "; depth of rooms in m, 5/50/95 of 100:", *np.percentile(rd, [5, 50, 95]).round(2))
    if not cut_off.any(): break
    # no space even for a flat room: a slanted corner gives way first, then a coin decides, and a glowing curtain takes the place of the room
    left = L[cut_off]; slanted = (S_[left] == 8) & ~boxy[left]
    give = left[slanted] if slanted.any() and attempt < 3 else left[dice.random(len(left)) < 0.6]
    loses[give[ident[give] != plan["goal"]["id"]]] = True
say("curtains with a lamp behind:", int((loses & lit).sum()), "rooms:", n, "together", int((loses & lit).sum()) + n, "lit windows")
assert int((loses & lit).sum()) + n == int(lit.sum())
def R(points, w=slice(None)):
    got = []
    for x, y, z in points:
        x, y, z = (np.broadcast_to(np.asarray(v, float), n)[w] for v in (x, y, z))
        x = np.where(wedge[w], x + (axis[w] - x) * np.clip(z / inner[L][w], 0, 0.95), x)
        got.append(origin[w] + right[w] * (x * M)[:, None] + up * (y * M)[:, None] + inward[w] * (z * M)[:, None])
    return np.stack(got, 1)
def box(mat, x, y, z, hx, hy, hz, w=slice(None), rgb=None, turn=0.0, under=False, tone=None):
    """a box in the room: middle and half sizes, turned around the upright"""
    c, s = np.cos(turn), np.sin(turn)
    P = lambda u, v, t: (x + c * u * hx - s * t * hz, y + v * hy, z + s * u * hx + c * t * hz)
    for f in [[(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1)], [(1, -1, 1), (-1, -1, 1), (-1, 1, 1), (1, 1, 1)], [(-1, -1, 1), (-1, -1, -1), (-1, 1, -1), (-1, 1, 1)], [(1, -1, -1), (1, -1, 1), (1, 1, 1), (1, 1, -1)], [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)]] + ([[(-1, -1, 1), (1, -1, 1), (1, -1, -1), (-1, -1, -1)]] if under else []):
        add(mat, R([P(*p) for p in f], w), rgb, tone)
walls = np.array([(0.62, 0.60, 0.56), (0.60, 0.57, 0.50), (0.50, 0.53, 0.54), (0.55, 0.47, 0.40), (0.40, 0.45, 0.42), (0.58, 0.58, 0.60), (0.36, 0.22, 0.17), (0.30, 0.34, 0.42)])
wall = walls[dice.choice(8, n, p=[0.26, 0.2, 0.12, 0.1, 0.07, 0.15, 0.05, 0.05])] * (0.92 + 0.12 * dice.random(n))[:, None]
floor_ = np.array([(0.30, 0.18, 0.09), (0.20, 0.12, 0.065), (0.13, 0.13, 0.135), (0.24, 0.22, 0.20)])[dice.choice(4, n, p=[0.35, 0.2, 0.25, 0.2])]
add("floor", R([(x0, low, 0), (x1, low, 0), (x1, low, rd), (x0, low, rd)]), floor_)
add("paint", R([(x0, ceil_, rd), (x1, ceil_, rd), (x1, ceil_, 0), (x0, ceil_, 0)]), (0.78, 0.78, 0.77))
add("paint", R([(x0, low, rd), (x1, low, rd), (x1, ceil_, rd), (x0, ceil_, rd)]), wall)
add("paint", R([(x0, low, 0), (x0, low, rd), (x0, ceil_, rd), (x0, ceil_, 0)]), wall)
add("paint", R([(x1, low, rd), (x1, low, 0), (x1, ceil_, 0), (x1, ceil_, rd)]), wall)
box("paint", (x0 + x1) / 2, low + 0.05, rd - 0.01, (x1 - x0) / 2, 0.05, 0.012, rgb=(0.6, 0.6, 0.58))
# the lamp: how warm is a matter of the house, how bright a matter of the room
house = np.maximum(day[b[L]], 0)
warm_house = dice.choice(6, 4000, p=[0.34, 0.27, 0.16, 0.12, 0.07, 0.04])
warm = np.where(dice.random(n) < 0.68, warm_house[house], dice.choice(6, n, p=[0.36, 0.26, 0.16, 0.10, 0.07, 0.05]))
bright = np.clip(1.5 * np.exp(0.6 * dice.standard_normal(n)) * (0.7 * 2 ** dice.random(4000))[house], 0.35, 6)
step = np.round(np.log2(bright) * 1.5) / 1.5
what = dice.choice(4, n, p=[0.3, 0.34, 0.2, 0.16])  # a panel, a globe, a lamp that stands, two lamps
area = 2 * (x1 - x0) * rd + 2 * (ceil_ - low) * (x1 - x0 + rd)
lx, lz = (x0 + x1) / 2 + (dice.random(n) - 0.5) * 0.5, rd * (0.4 + 0.25 * dice.random(n))
sx = np.where(dice.random(n) < 0.5, x0 + 0.35, x1 - 0.35)
def lamp(w, x, y, z, hx, hy, hz, share):
    size = 8 * (hx * hy + hy * hz + hx * hz)
    for t in range(6):
        for s in np.unique(step[w]):
            v = w & (warm == t) & (step == s)
            if v.any():
                box(light("rooms", KELVIN[t], float(np.median(area[v])) / 1.1 / size * 2**s * share), x, y, z, hx, hy, hz, v, under=True)
lamp(what == 0, lx, ceil_ - 0.03, lz, 0.5, 0.015, 0.16, 1.0)
lamp(what == 1, lx, ceil_ - 0.62, lz, 0.12, 0.12, 0.12, 1.0)
box("dark", lx, ceil_ - 0.25, lz, 0.006, 0.25, 0.006, what == 1)
lamp(what == 2, sx, low + 1.55, rd - 0.5, 0.11, 0.13, 0.11, 0.9)
box("dark", sx, low + 0.72, rd - 0.5, 0.012, 0.72, 0.012, what == 2)
lamp(what == 3, lx, ceil_ - 0.03, lz, 0.14, 0.015, 0.14, 0.5); lamp(what == 3, sx, low + 1.0, rd - 0.6, 0.09, 0.11, 0.09, 0.5)
box("wood", sx, low + 0.42, rd - 0.6, 0.25, 0.42, 0.22, what == 3, (0.30, 0.18, 0.09))
# a desk with a screen, a chair
desk = (dice.random(n) < 0.8) & (rd > 1.7)
dx, dz = x0 + 0.95 + dice.random(n) * np.maximum(0.05, x1 - x0 - 1.9), np.minimum(0.9, rd * 0.45) + dice.random(n) * np.maximum(0, rd - 2.0)
turn = np.array([0, math.pi, math.pi / 2, -math.pi / 2])[dice.choice(4, n, p=[0.3, 0.2, 0.25, 0.25])] + (dice.random(n) - 0.5) * 0.06
ca, sa = np.cos(turn), np.sin(turn)
at = lambda u, t: (dx + ca * u - sa * t, dz + sa * u + ca * t)
wood = np.array([(0.36, 0.21, 0.10), (0.20, 0.11, 0.06), (0.62, 0.62, 0.60), (0.06, 0.06, 0.065)])[dice.choice(4, n, p=[0.4, 0.2, 0.25, 0.15])]
box("wood", dx, low + 0.74, dz, 0.72, 0.014, 0.36, desk, wood[desk], turn, True)
for e in (-0.69, 0.69):
    px, pz = at(e, 0); box("dark", px, low + 0.36, pz, 0.02, 0.36, 0.32, desk, turn=turn)
px, pz = at(0.0, 0.16); box("dark", px, low + 1.05, pz, 0.31, 0.18, 0.012, desk, turn=turn, under=True)
box("dark", px, low + 0.82, pz, 0.03, 0.08, 0.02, desk, turn=turn)
c, s = np.cos(turn), np.sin(turn)
show = desk & (dice.random(n) < 0.85)
pts = []
for u, v in [(1, -1), (-1, -1), (-1, 1), (1, 1)]:
    qx, qz = at(u * 0.298, 0.16 - 0.0135); pts.append((qx, low + 1.05 + v * 0.168, qz))
add(light("rooms", (0.72, 1.0, 1.42), 3.0), R([pts[1], pts[0], pts[3], pts[2]], show))
px, pz = at(0.05, -0.62); cturn = turn + (dice.random(n) - 0.5) * 1.2
box("cloth", px, low + 0.47, pz, 0.23, 0.035, 0.22, desk, (0.05, 0.05, 0.06), cturn, True)
box("cloth", px + np.sin(cturn) * 0.21, low + 0.80, pz - np.cos(cturn) * 0.21, 0.22, 0.27, 0.03, desk, (0.05, 0.05, 0.06), cturn, True)
box("dark", px, low + 0.22, pz, 0.025, 0.22, 0.025, desk)
px, pz = at(-0.02, -0.12); box("dark", px, low + 0.765, pz, 0.21, 0.010, 0.07, desk, turn=turn)
px, pz = at(0.5, -0.1); box("paint", px, low + 0.80, pz, 0.04, 0.045, 0.04, desk, (0.72, 0.72, 0.70), turn)
# shelves and pictures on the wall at the back
shelf = dice.random(n) < 0.42
sw, sh = np.minimum(1.6, (x1 - x0) * 0.42), np.minimum(2.2, ceil_ - low - 0.25)
qx = np.where(dx > (x0 + x1) / 2, x0 + sw + 0.05, x1 - sw - 0.05)
v = shelf
cu = np.array([(0, 0), (1, 0), (1, 1), (0, 1)])
add("books", R([(qx - sw, low + 0.08, rd - 0.05), (qx + sw, low + 0.08, rd - 0.05), (qx + sw, low + sh, rd - 0.05), (qx - sw, low + sh, rd - 0.05)], v), wood[v], dice.random(n)[v], np.stack([np.stack([2 * sw[v] * p[0], sh[v] * p[1]], -1) for p in cu], 1))
for k in range(7):
    y = low + 0.08 + (sh - 0.08) * k / 6
    box("wood", qx, y, rd - 0.16, sw, 0.011, 0.14, v, wood[v], under=True)
for e in (-1, 1): box("wood", qx + e * sw, low + sh / 2, rd - 0.16, 0.011, sh / 2, 0.14, v, wood[v])
art = ~shelf & (dice.random(n) < 0.6)
ax, aw, ah = x0 + (x1 - x0) * (0.3 + 0.4 * dice.random(n)), 0.25 + 0.3 * dice.random(n), 0.2 + 0.3 * dice.random(n)
box("dark", ax, low + 1.62, rd - 0.015, aw + 0.02, ah + 0.02, 0.014, art)
add("paint", R([(ax - aw, low + 1.62 - ah, rd - 0.031), (ax + aw, low + 1.62 - ah, rd - 0.031), (ax + aw, low + 1.62 + ah, rd - 0.031), (ax - aw, low + 1.62 + ah, rd - 0.031)], art), (0.15 + 0.6 * dice.random((n, 3)) ** 1.5)[art])
# plants: a pot and leaves that hang
green = np.flatnonzero(dice.random(n) < 0.22)
gx, gz = np.where(dice.random(n) < 0.5, x0 + 0.35, x1 - 0.35), np.minimum(0.5, rd * 0.4) + dice.random(n) * np.maximum(0, rd - 1.1)
box("paint", gx, low + 0.17, gz, 0.15, 0.17, 0.15, green, (0.5, 0.42, 0.36))
for k in range(46):
    t, e, l = dice.random(n) * TAU, 0.3 + 0.7 * dice.random(n), 0.16 + 0.18 * dice.random(n)
    h, r0, r1 = low + 0.45 + 1.0 * dice.random(n), 0.05 + 0.1 * dice.random(n), 0.0
    c, s, r1 = np.cos(t), np.sin(t), r0 + l * e
    w2, drop = 0.05 + 0.03 * dice.random(n), l * (0.9 - 1.3 * e)
    add("leaf", R([(gx + c * r0, h, gz + s * r0), (gx + c * (r0 + r1) / 2 - s * w2, h + drop * 0.7, gz + s * (r0 + r1) / 2 + c * w2), (gx + c * r1, h + drop, gz + s * r1), (gx + c * (r0 + r1) / 2 + s * w2, h + drop * 0.7, gz + s * (r0 + r1) / 2 - c * w2)], green), (0.05, 0.11, 0.03), dice.random(n)[green])
# blinds and curtains: three in ten come down a part of the way, one in ten is a drawn curtain
r = dice.random(n)
half = r < 0.3
y = np.maximum(rh * (1 - 0.2 - 0.5 * dice.random(n)), 0.2)
add("blind", R([(-0.02, y, 0.07), (rw + 0.02, y, 0.07), (rw + 0.02, rh + 0.03, 0.07), (-0.02, rh + 0.03, 0.07)], half), (0.62, 0.60, 0.55))
def drape(a, z, w, rgb):
    """cloth in folds from a[0] to a[1], as many strips as it takes"""
    k = 22
    for i in range(k):
        f = lambda i: (a[0] + (a[1] - a[0]) * i / k, 0.035 * math.sin(i * 2.1) + 0.02 * math.sin(i * 0.9))
        (xa, za), (xb, zb) = f(i), f(i + 1)
        add("curtain", R([(xa, low + 0.03, z + za), (xb, low + 0.03, z + zb), (xb, rh + 0.05, z + zb), (xa, rh + 0.05, z + za)], w), rgb)
tint = np.array([(0.62, 0.58, 0.50), (0.60, 0.60, 0.60), (0.45, 0.30, 0.24), (0.30, 0.36, 0.40), (0.55, 0.48, 0.36)])[dice.choice(5, n)]
full, part = (r >= 0.3) & (r < 0.4), (r >= 0.4) & (r < 0.62)
drape((np.full(n, -0.1), rw + 0.1), 0.14, full, tint[full])
drape((np.full(n, -0.15), rw * (0.10 + 0.16 * dice.random(n))), 0.14, part, tint[part]); drape((rw * (0.9 - 0.16 * dice.random(n)), rw + 0.15), 0.14, part, tint[part])
# the corner windows without a room of their own: a drawn curtain with the lamp behind it
C = np.flatnonzero(lit & loses)
if len(C):
    nc, day_c = len(C), np.maximum(day[b[C]], 0)
    warm_c = np.where(dice.random(nc) < 0.68, warm_house[day_c], dice.choice(6, nc, p=[0.36, 0.26, 0.16, 0.10, 0.07, 0.05]))
    glow_c = np.clip(0.9 * np.exp(0.5 * dice.standard_normal(nc)), 0.3, 2.5)[:, None] * KELVIN[warm_c] * np.array([(0.95, 0.90, 0.80), (0.95, 0.95, 0.95), (0.95, 0.72, 0.58), (0.72, 0.85, 0.95)])[dice.choice(4, nc, p=[0.4, 0.3, 0.15, 0.15])]
    near_lamp = 0.25 + 0.5 * dice.random(nc)
    k = 18
    for i in range(k):
        f = lambda i: DEEP + (0.055 + 0.018 * math.sin(i * 2.1) + 0.01 * math.sin(i * 0.9)) * M
        xa, xb = G0 + (G1 - G0) * i / k, G0 + (G1 - G0) * (i + 1) / k
        fold = 0.82 + 0.18 * math.sin(i * 2.1 + 0.8)
        add("glowcloth", Q([(xa, H0, f(i)), (xb, H0, f(i + 1)), (xb, H1, f(i + 1)), (xa, H1, f(i))], C), glow_c * fold, near_lamp, np.stack([np.stack([np.full(nc, (i + e) / k), np.full(nc, v_)], -1) for e, v_ in [(0, 0), (1, 0), (1, 1), (0, 1)]], 1))
# what is not lit: a dark room, sometimes with a blind
D = np.flatnonzero(~lit & loses)
add("dusk", flat(G0, H0, G1, H1, DEEP + 0.06 * M, D), (0.05, 0.05, 0.052))
D = np.flatnonzero(~lit & ~loses)
back_ = np.minimum(1.4, deepest - 0.25) * M
add("dusk", flat(G0, H0, G1, H1, DEEP + back_, D), (0.16, 0.15, 0.14))
for pts in ([(G0, H0, DEEP), (G1, H0, DEEP), (G1, H0, DEEP + back_), (G0, H0, DEEP + back_)], [(G0, H0, DEEP), (G0, H0, DEEP + back_), (G0, H1, DEEP + back_), (G0, H1, DEEP)], [(G1, H0, DEEP + back_), (G1, H0, DEEP), (G1, H1, DEEP), (G1, H1, DEEP + back_)]):
    add("dusk", Q(pts, D), (0.16, 0.15, 0.14))
q = ~lit & ~loses & (dice.random(K) < 0.45)
add("blind", flat(G0, H1 - (H1 - H0) * (0.15 + 0.85 * dice.random(K)), G1, H1, DEEP + 0.07 * M, q), (0.45, 0.44, 0.42))
say("rooms")

# ---- everything else that stands in the city ----
size = np.maximum(np.maximum(A["HX"], A["HY"]), A["HZ"])
q = np.flatnonzero(kind == METAL)
tone = dice.random(len(q))
grey = np.array([(0.07, 0.072, 0.08), (0.16, 0.16, 0.165), (0.30, 0.29, 0.275), (0.11, 0.085, 0.07)])[dice.choice(4, len(q), p=[0.4, 0.3, 0.2, 0.1])]
thin = np.minimum(np.minimum(A["HX"], A["HY"]), A["HZ"])[q] < 0.05
on_tower = (day[q] >= 0) & (size[q] > 0.5)
grey[on_tower] = skin(q[on_tower]) * 1.1
prisms(q[thin], "steel", grey[thin], tone[thin]); prisms(q[~thin], "clad", grey[~thin], tone[~thin])
for k, name, rgb in [(TERRACE, "street", (0.055, 0.056, 0.06)), (PLATEAU, "street", (0.05, 0.05, 0.055)), (ROAD, "street", (0.05, 0.05, 0.053)), (PAD, "clad", (0.13, 0.13, 0.135)), (LAWN, "grass", (0.03, 0.06, 0.02)), (WATER, "water", (0.01, 0.015, 0.018))]:
    prisms(np.flatnonzero(kind == k), name, rgb)
q = np.flatnonzero((kind == HULL) & (A["LEVEL"] > 0)); prisms(q, "hull", (0.10, 0.10, 0.105))
q = np.flatnonzero(kind == FOLK); prisms(q, "cloth", np.clip(HUE[q] * 0.45 + 0.03, 0.02, 0.5))
# strips of light are thinner than in the drawing and brighter for it
q = np.flatnonzero((kind == LIGHT) | ((kind == HULL) & (A["LEVEL"] == 0)))
flat_ = (A["HZ"][q] < 0.16) & (A["HX"][q] > 0.5)
small = size[q] < 0.35
power = np.where(kind[q] == HULL, 0.6, A["POWER"][q])
colour = np.where((kind[q] == HULL)[:, None], (0.12, 0.6, 1.0), HUE[q]) * 0.8 + 0.2
for w, group, sz, gain in [(flat_ & ~small, "neon", (1, 1, 0.28), 2.6), (~flat_ & ~small, "neon", (0.5, 0.5, 1), 2.2), (small, "lamps", (1, 1, 1), 5.0)]:
    keep = bags; bags = {}
    for c in np.unique(np.round(np.column_stack([colour[w] * 5, np.log2(power[w] * gain) * 2])), axis=0):
        v = w & (np.round(np.column_stack([colour * 5, np.log2(np.maximum(power, 1e-6) * gain) * 2])) == c).all(1)
        prisms(q[v], light(group, c[:3] / 5, 2 ** (c[3] / 2)), (1, 1, 1), size=sz)
    for k, v in bags.items(): keep.setdefault(k, []).extend(v)
    bags = keep
# the lips of the terraces and the rim: short lamps in a row, not one even line
turnover = A["around"].reshape(720, 7)
for q in np.flatnonzero(kind == TERRACE):
    r, z, m = A["HX"][q] + 0.02, A["Z"][q] + A["HZ"][q], int(A["HX"][q] * TAU / 1.1)
    c, a = strip_of(r, z - 0.16, r, z - 0.10, 0, TAU, m)
    c = c * 0.94 + c.mean(1, keepdims=True) * 0.06
    h = turnover[(a / TAU * 720).astype(int) % 720]
    on = dice.random(m) > 0.06
    glow(c[on], "neon", h[on, :3] * 0.85 + 0.15, 7 * (0.7 + 0.5 * dice.random(on.sum())))
c, a = strip_of(100.02, -0.16, 100.02, -0.06, 0, TAU, 560); on = dice.random(560) > 0.05
glow((c * 0.94 + c.mean(1, keepdims=True) * 0.06)[on], "neon", (0.45, 0.88, 1.0), 6 * (0.7 + 0.5 * dice.random(on.sum())))
c, a = strip_of(100.02, -4.97, 100.02, -4.92, 0, TAU, 560); glow(c[::2], "neon", (1.0, 0.35, 0.15), 3)
for r0, r1, s in [(27.5, 27.7, 5), (16.3, 16.5, 5), (0.01, 2.2, 7)]: glow(strip_of(r1, 24.03, r0, 24.03, 0, TAU, 240)[0], "neon", (0.4, 0.88, 1.0), s)
for q in np.flatnonzero(kind == PAD):
    for r0, r1, c, s in [(5.05, 5.2, (1, 0.66, 0.3), 3), (2.95, 3.05, (0.9, 0.95, 1), 2.5)]:
        g, _ = strip_of(r1, 0.01, r0, 0.01, 0, TAU, 72); glow(g + np.array([A["X"][q], A["Y"][q], A["Z"][q] + A["HZ"][q]]), "neon", c, s)
# painted lanes on the ring road
for k in range(7):
    c, a = strip_of(86.66 + 1.25 * k, 0.012, 86.6 + 1.25 * k, 0.012, 0, TAU, 900)
    add("line", c if k in (0, 6) else c[::2], (0.55, 0.55, 0.52))
# trees: every cone of the drawing becomes a cloud of leaves
q = np.flatnonzero(kind == LEAF)
many = np.clip((A["HX"][q] * A["HZ"][q] * 900).astype(int), 20, 150)
t = np.repeat(np.arange(len(q)), many); e = q[t]; m = len(t)
h = dice.random(m); rad = np.sqrt(0.25 + 0.75 * dice.random(m)) * (1 - np.clip(A["TAPER"][e], -1, 1) * h) * (0.85 + 0.4 * dice.random(len(q))[t])
a = dice.random(m) * TAU
mid = np.stack([A["X"][e] + np.cos(a) * rad * A["HX"][e], A["Y"][e] + np.sin(a) * rad * A["HY"][e], A["Z"][e] - A["HZ"][e] + 2 * A["HZ"][e] * h], -1)
v1 = dice.standard_normal((m, 3)); v1 /= np.linalg.norm(v1, axis=1)[:, None]
v2 = np.cross(v1, dice.standard_normal((m, 3))); v2 /= np.linalg.norm(v2, axis=1)[:, None]
g = (0.16 + 0.12 * dice.random(m))[:, None] * M
add("leaf", np.stack([mid - v1 * g, mid + v2 * g * 0.6, mid + v1 * g, mid - v2 * g * 0.6], 1), np.array([(0.035, 0.085, 0.022)]) * (0.7 + 0.7 * dice.random(len(q))[t])[:, None], dice.random(m))
# signs: each letter a small lit plate
at_, all_ = plan["atlas"], plan["atlas"]["all"]
q = np.flatnonzero((kind == SIGN) & (A["LEVEL"] == 1))
one = lambda b_, f, u, v, off: world(b_, *((lambda a: ((np.cos(a) - np.sin(a) * u) * (A["HX"][b_] + off * abs(math.cos(f * math.pi / 2))), (np.sin(a) + np.cos(a) * u) * (A["HY"][b_] + off * abs(math.sin(f * math.pi / 2)))))(f * math.pi / 2)), A["Z"][b_] + v * A["HZ"][b_])
prisms(np.flatnonzero(kind == SIGN), "dark", (0.03, 0.03, 0.035))
def letters(b_, f, row, count):
    c = A["marks"][A["SIGN"][b_] + row].astype(float)
    v1_, v0_ = 1 - 2 * row / count, 1 - 2 * (row + 1) / count
    U0, U1 = c * at_["wide"] / all_, (c + 1) * at_["wide"] / all_
    add("letters", np.stack([one(b_, f, 1, v0_, 0.006), one(b_, f, -1, v0_, 0.006), one(b_, f, -1, v1_, 0.006), one(b_, f, 1, v1_, 0.006)], 1), HUE[b_] * 0.6 + 0.4, uv=np.stack([np.stack([U0, 0 * c], -1), np.stack([U1, 0 * c], -1), np.stack([U1, 0 * c + 1], -1), np.stack([U0, 0 * c + 1], -1)], 1))
letters(q, 1, np.zeros(len(q), int), 1)
q = np.flatnonzero((kind == SIGN) & (A["LEVEL"] == 0))
for q_, n_ in [(x, A["ROWS"][x]) for x in q]:
    r_ = np.arange(n_)
    for f in (0, 2): letters(np.full(n_, q_), f, r_, n_)
ring = lambda c, a, v0, v1: (c, np.stack([np.stack([a0 / TAU, np.full_like(a0, v)], -1) for a0, v in [(a - TAU / 1440, v0), (a + TAU / 1440, v0), (a + TAU / 1440, v1), (a - TAU / 1440, v1)]], 1))
c, a = strip_of(100.05, -4.9, 100.05, 0.1 - 0.3, 0, TAU); c, uv = ring(c, a, 0.0, 4.7 / 5); add("names", c, (0.8, 0.95, 1), uv=uv)
c, a = strip_of(99.2, 0.015, 95.2, 0.015, 0, TAU); c, uv = ring(c, a, 0.0, 1.0); add("months", c, turnover[(a / TAU * 720).astype(int) % 720, :3] * 0.5 + 0.5, uv=uv)
say("city,", len(lamps), "kinds of light")

# ---- materials ----
def material(name, build):
    mat = bpy.data.materials.new(name if isinstance(name, str) else "light")
    mat.use_nodes = True
    t = mat.node_tree; t.nodes.clear()
    end = t.nodes.new("ShaderNodeOutputMaterial")
    def node(kind_, **set_):
        x = t.nodes.new("ShaderNode" + kind_)
        for k, v in set_.items():
            if k.startswith("in_"):
                key = k[3:].replace("_", " ")
                sock = x.inputs[int(key)] if key.isdigit() else x.inputs[key]
                if hasattr(v, "is_output"): t.links.new(v, sock)
                else: sock.default_value = v
            else: setattr(x, k, v)
        return x
    math_ = lambda op, a_, b_=0.0, c_=0.0: node("Math", operation=op, in_0=a_, in_1=b_, in_2=c_).outputs[0]
    t.links.new(build(node, math_, mat), end.inputs["Surface"])
    return mat
attr = lambda node, name, what="Color": node("Attribute", attribute_name=name).outputs[what]
def solid(rough, metal=0.0, grain=3.0, dirt=0.5, bump=0.0, spec=0.5, sheen=0.0, wet=False):
    def build(node, math_, mat):
        where = node("NewGeometry").outputs["Position"]
        big = node("TexNoise", in_Vector=where, in_Scale=grain, in_Detail=6.0, in_Roughness=0.62).outputs["Fac"]
        run = node("TexNoise", in_Vector=node("Mapping", in_Vector=where, in_Scale=(9.0, 9.0, 0.5)).outputs[0], in_Scale=1.0, in_Detail=4.0).outputs["Fac"]
        tone_ = attr(node, "tone", "Fac")
        k = math_("MULTIPLY", math_("ADD", 1 - dirt / 2, math_("MULTIPLY", math_("SUBTRACT", math_("ADD", big, run), 1.0), dirt * 2.2)), math_("ADD", 0.9, math_("MULTIPLY", tone_, 0.2)))
        col = node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=math_("MAXIMUM", k, 0.15)).outputs[0]
        if wet:
            r_ = node("MapRange", in_Value=node("TexNoise", in_Vector=where, in_Scale=0.35, in_Detail=5.0, in_Roughness=0.6).outputs["Fac"], in_From_Min=0.42, in_From_Max=0.62, in_To_Min=0.05, in_To_Max=rough).outputs[0]
        else: r_ = math_("MULTIPLY", rough, math_("ADD", 0.7, math_("MULTIPLY", big, 0.6)))
        p_ = node("BsdfPrincipled", in_Base_Color=col, in_Roughness=r_, in_Metallic=metal, in_Specular_IOR_Level=spec, in_Sheen_Weight=sheen)
        if bump: t_ = node("Bump", in_Strength=bump, in_Distance=0.01, in_Height=node("TexNoise", in_Vector=where, in_Scale=grain * 9, in_Detail=5.0).outputs["Fac"]); p_.id_data.links.new(t_.outputs[0], p_.inputs["Normal"])
        return p_.outputs[0]
    return build
def glass(node, math_, mat):
    fres = node("Fresnel", in_IOR=1.52).outputs[0]
    two = math_("MINIMUM", math_("ADD", 0.03, math_("MULTIPLY", fres, 2.1)), 0.9)  # two panes, four faces
    clear = node("BsdfTransparent", in_Color=(0.86, 0.90, 0.89, 1)).outputs[0]
    shine = node("BsdfGlossy", in_Roughness=0.015, in_Color=(0.95, 0.97, 1, 1)).outputs[0]
    return node("MixShader", in_0=two, in_1=clear, in_2=shine).outputs[0]
def leaf(node, math_, mat):
    c = node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=math_("ADD", 0.6, math_("MULTIPLY", attr(node, "tone", "Fac"), 0.9))).outputs[0]
    return node("MixShader", in_0=0.35, in_1=node("BsdfPrincipled", in_Base_Color=c, in_Roughness=0.45).outputs[0], in_2=node("BsdfTranslucent", in_Color=c).outputs[0]).outputs[0]
def cloth(through):
    def build(node, math_, mat):
        c = attr(node, "rgb")
        return node("MixShader", in_0=through, in_1=node("BsdfDiffuse", in_Color=c).outputs[0], in_2=node("BsdfTranslucent", in_Color=c).outputs[0]).outputs[0]
    return build
def blind(node, math_, mat):
    z = node("SeparateXYZ", in_Vector=node("NewGeometry").outputs["Position"]).outputs[2]
    gap = math_("GREATER_THAN", math_("FRACT", math_("DIVIDE", z, 0.05 * M)), 0.86)
    return node("MixShader", in_0=gap, in_1=cloth(0.3)(node, math_, mat), in_2=node("BsdfTransparent").outputs[0]).outputs[0]
def glowcloth(node, math_, mat):
    uv_ = node("SeparateXYZ", in_Vector=node("UVMap").outputs[0])
    dx_, dy_ = math_("SUBTRACT", uv_.outputs[0], attr(node, "tone", "Fac")), math_("SUBTRACT", uv_.outputs[1], 0.72)
    far_ = math_("ADD", math_("MULTIPLY", dx_, math_("MULTIPLY", dx_, 2.0)), math_("MULTIPLY", dy_, math_("MULTIPLY", dy_, 1.6)))
    mat.cycles.emission_sampling = "NONE"
    shine = node("Emission", in_Color=attr(node, "rgb"), in_Strength=math_("ADD", 0.45, math_("DIVIDE", 0.9, math_("ADD", 1.0, math_("MULTIPLY", far_, 9.0))))).outputs[0]
    return node("AddShader", in_0=shine, in_1=node("BsdfDiffuse", in_Color=(0.4, 0.38, 0.35, 1)).outputs[0]).outputs[0]
def books(node, math_, mat):
    xyz = node("SeparateXYZ", in_Vector=node("UVMap").outputs[0])
    u, v_ = xyz.outputs[0], math_("MULTIPLY", xyz.outputs[1], 1 / 0.353)
    row, tone_ = math_("FLOOR", v_), attr(node, "tone", "Fac")
    wob = math_("ADD", math_("MULTIPLY", u, 31.0), math_("MULTIPLY", node("TexNoise", in_Scale=7.0, in_Vector=node("CombineXYZ", in_0=u, in_1=row, in_2=tone_).outputs[0]).outputs["Fac"], 2.5))
    seed = node("CombineXYZ", in_0=math_("FLOOR", wob), in_1=row, in_2=math_("MULTIPLY", tone_, 977.0)).outputs[0]
    rnd = node("TexWhiteNoise", in_Vector=seed)
    there = math_("LESS_THAN", math_("FRACT", v_), math_("ADD", 0.55, math_("MULTIPLY", rnd.outputs["Value"], 0.33)))
    slit = math_("GREATER_THAN", math_("FRACT", wob), 0.07)
    hsv = node("HueSaturation", in_Color=rnd.outputs["Color"], in_Saturation=0.75, in_Value=0.55).outputs[0]
    dark = node("MixRGB", in_0=math_("MULTIPLY", there, slit), in_1=(0.03, 0.02, 0.015, 1), in_2=hsv).outputs[0]
    return node("BsdfPrincipled", in_Base_Color=dark, in_Roughness=0.6).outputs[0]
def picture(name, wide_, high_, strength):
    img = bpy.data.images.new(name, wide_, high_, float_buffer=True, is_data=True)
    px = np.ones((wide_ * high_, 4), np.float32); px[:, :3] = (A[name].astype(np.float32) / 255)[:, None]
    img.pixels.foreach_set(px.ravel()); img.pack()
    def build(node, math_, mat):
        ink = node("TexImage", image=img, in_Vector=node("UVMap").outputs[0]).outputs["Color"]
        bw = node("SeparateColor", in_Color=ink).outputs[0]
        back = node("BsdfPrincipled", in_Base_Color=(0.03, 0.03, 0.035, 1), in_Roughness=0.3).outputs[0]
        if name == "months" or name == "names": back = node("BsdfTransparent").outputs[0]
        return node("MixShader", in_0=bw, in_1=back, in_2=node("Emission", in_Color=attr(node, "rgb"), in_Strength=strength).outputs[0]).outputs[0]
    return build
made = {
    "clad": solid(0.45, grain=2.2, dirt=0.55, bump=0.06), "trim": solid(0.35, 0.6, grain=3.0, dirt=0.4), "steel": solid(0.4, 0.7, dirt=0.5), "hull": solid(0.55, grain=0.8, dirt=0.8, bump=0.1),
    "street": solid(0.55, grain=0.6, dirt=0.6, bump=0.05, wet=True), "paint": solid(0.85, grain=4.0, dirt=0.12), "floor": solid(0.4, grain=5.0, dirt=0.4), "wood": solid(0.4, grain=6.0, dirt=0.4), "dark": solid(0.4, grain=5.0, dirt=0.3),
    "cloth": solid(0.9, dirt=0.3, sheen=0.2), "grass": solid(0.9, grain=9.0, dirt=1.2, bump=0.5), "water": solid(0.04, dirt=0.1), "line": solid(0.7, grain=5.0, dirt=1.2), "dusk": solid(0.9, dirt=0.3),
    "glass": glass, "glowcloth": glowcloth, "leaf": leaf, "curtain": cloth(0.45), "blind": blind, "books": books,
    "letters": picture("atlas", plan["atlas"]["all"], plan["atlas"]["high"], 3.0), "names": picture("names", plan["strips"]["names"]["wide"], plan["strips"]["names"]["high"], 3.5), "months": picture("months", plan["strips"]["months"]["wide"], plan["strips"]["months"]["high"], 2.5),
}
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
GROUPS = ["rooms", "neon", "lamps", "signs", "key", "sky"]
view = scene.view_layers[0]
for g in GROUPS: view.lightgroups.add(name=g)
faces = 0
for name, bag in bags.items():
    mesh = bpy.data.meshes.new(str(name))
    V_ = np.concatenate([c.reshape(-1, 3) for c, *_ in bag]); many = np.concatenate([np.full(len(c), c.shape[1], np.int32) for c, *_ in bag])
    mesh.vertices.add(len(V_)); mesh.vertices.foreach_set("co", V_.ravel())
    mesh.loops.add(len(V_)); mesh.loops.foreach_set("vertex_index", np.arange(len(V_), dtype=np.int32))
    mesh.polygons.add(len(many)); mesh.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(many)[:-1]]).astype(np.int32))
    rgb = np.ones((len(many), 4), np.float32); rgb[:, :3] = np.concatenate([x for _, x, _, _ in bag])
    mesh.attributes.new("rgb", "FLOAT_COLOR", "FACE").data.foreach_set("color", rgb.ravel())
    mesh.attributes.new("tone", "FLOAT", "FACE").data.foreach_set("value", np.concatenate([x for _, _, x, _ in bag]).astype(np.float32))
    if name in ("books", "letters", "names", "months", "glowcloth"): mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate([x.reshape(-1, 2) for *_, x in bag]).ravel())
    mesh.update(calc_edges=True)
    if isinstance(name, tuple):
        g, r_, g_, b_, s_ = name
        mat = material(name, lambda node, math_, mat: node("Emission", in_Color=(r_, g_, b_, 1), in_Strength=s_).outputs[0])
    else: mat = material(name, made[name])
    mesh.materials.append(mat)
    o = bpy.data.objects.new(str(name), mesh); scene.collection.objects.link(o)
    o.lightgroup = name[0] if isinstance(name, tuple) else "rooms" if name == "glowcloth" else "signs"
    faces += len(many)
bags.clear()
say(faces, "polygons,", len(bpy.data.objects), "objects")

# ---- the light from outside: the sky as we draw it, and the light of the planet ----
env_w, env_h = plan["env"]
img = bpy.data.images.new("env", env_w, env_h, float_buffer=True, is_data=True)
px = np.ones((env_w * env_h, 4), np.float32); px[:, :3] = A["env"].reshape(-1, 3); img.pixels.foreach_set(px.ravel()); img.pack()
scene.world = bpy.data.worlds.new("sky"); scene.world.use_nodes = True
t = scene.world.node_tree
e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = img
t.links.new(e.outputs[0], next(x for x in t.nodes if x.type == "BACKGROUND").inputs[0])
scene.world.lightgroup = "sky"
sun = bpy.data.lights.new("key", "SUN"); sun.energy, sun.color, sun.angle = math.pi * 0.25, (0.5, 0.62, 1.0), math.radians(5)
o = bpy.data.objects.new("key", sun); o.lightgroup = "key"; scene.collection.objects.link(o)
from mathutils import Vector, Matrix
o.rotation_mode = "QUATERNION"; o.rotation_quaternion = Vector(plan["key"]).to_track_quat("Z", "Y")

# ---- the camera of our own tracer ----
c = plan["cameras"][shot]
cam = bpy.data.cameras.new("eye"); eye = bpy.data.objects.new("eye", cam); scene.collection.objects.link(eye); scene.camera = eye
cam.sensor_fit, cam.sensor_width, cam.lens = "HORIZONTAL", 36, c["k"] / c["wide"] * 36
cam.shift_x, cam.shift_y = 0.5 - c["cx"] / c["wide"], (c["cy"] - c["high"] / 2) / c["wide"]
cam.clip_start, cam.clip_end = 0.01, 5000
m = Matrix.Identity(4)
for i in range(3): m[i][0], m[i][1], m[i][2], m[i][3] = c["right"][i], c["over"][i], c["back"][i], c["eye"][i]
eye.matrix_world = m

# ---- how it is taken ----
r = scene.render; r.engine = "CYCLES"; r.resolution_x, r.resolution_y, r.resolution_percentage, r.film_transparent = wide, high, 100, True
y = scene.cycles; y.device, y.samples, y.use_adaptive_sampling, y.adaptive_threshold, y.use_light_tree = "CPU", spp, True, 0.015, True
y.max_bounces, y.diffuse_bounces, y.glossy_bounces, y.transmission_bounces, y.transparent_max_bounces = 8, 3, 3, 4, 12
y.caustics_reflective = y.caustics_refractive = False; y.sample_clamp_indirect, y.sample_clamp_direct, y.use_denoising, y.seed = 6.0, 0.0, False, 1
scene.view_settings.view_transform = "Raw" if "Raw" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else scene.view_settings.view_transform
view.use_pass_position = True; view.cycles.denoising_store_passes = True
scene.use_nodes = True
t = scene.node_tree; t.nodes.clear()
layers = t.nodes.new("CompositorNodeRLayers"); files = t.nodes.new("CompositorNodeOutputFile"); files.base_path = out; files.format.file_format, files.format.color_depth, files.format.color_mode = "OPEN_EXR", "32", "RGBA"
say("outputs:", [s.name for s in layers.outputs if s.enabled])
files.file_slots.clear()
def keep(name, socket):
    files.file_slots.new(name); t.links.new(socket, files.inputs[-1])
for g in GROUPS:
    d = t.nodes.new("CompositorNodeDenoise"); t.links.new(layers.outputs["Combined_" + g], d.inputs["Image"]); t.links.new(layers.outputs["Denoising Normal"], d.inputs["Normal"]); t.links.new(layers.outputs["Denoising Albedo"], d.inputs["Albedo"])
    keep(g, d.outputs["Image"])
keep("position", layers.outputs["Position"]); keep("alpha", layers.outputs["Alpha"])
r.filepath = f"{out}/all.png"
say("drawing", wide, "x", high, "with", spp, "samples")
bpy.ops.render.render(write_still=False)
say("drawn")
for name in GROUPS + ["position", "alpha"]:
    img = bpy.data.images.load(os.path.abspath(f"{out}/{name}{scene.frame_current:04d}.exr")); img.colorspace_settings.name = "Non-Color"
    px = np.empty(wide * high * 4, np.float32); img.pixels.foreach_get(px)
    px = px.reshape(high, wide, 4)[::-1]
    px[..., : 1 if name == "alpha" else 3].astype(np.float32 if name == "position" else np.float16).tofile(f"{out}/{name}.raw")
    os.remove(f"{out}/{name}{scene.frame_current:04d}.exr")
json.dump(dict(wide=wide, high=high, shot=shot, samples=spp, groups=GROUPS, seconds=time.time() - began, camera=c), open(f"{out}/shot.json", "w"))
say("done")
