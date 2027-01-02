# blender -b --factory-startup --python-exit-code 1 -P make.py -- PLANFOLDER SHOT WIDE SAMPLES OUTFOLDER [PART PARTS]
# PART of PARTS: only this strip of the picture, counted from the top; join.py puts them together
# Builds the city from plan.bin as real geometry, lights it with its own windows and lamps, and writes what each kind of light does into files of its own.
import bpy, sys, json, time, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
folder, shot, wide, spp, out, *strip_ = sys.argv[sys.argv.index("--") + 1 :]
PART, PARTS = map(int, strip_) if len(strip_) == 2 else (0, 1)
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

smooth = {}
def skin_of(mat, points, faces_, rgb=None, tone=None):
    """things with a round skin: points (things, points of each, 3), faces_ the same for all of them"""
    points = np.asarray(points, np.float32); k, m = points.shape[:2]
    if not k:
        return
    f = np.asarray(faces_, np.int32)
    rgb = np.broadcast_to(np.asarray((0.5, 0.5, 0.5) if rgb is None else rgb, np.float32), (k, 3))
    tone = np.broadcast_to(np.asarray(0.5 if tone is None else tone, np.float32), (k,))
    smooth.setdefault(mat, []).append((points.reshape(-1, 3), (f[None] + np.arange(k, dtype=np.int32)[:, None, None] * m).reshape(-1, 4), np.repeat(rgb, len(f), 0), np.repeat(tone, len(f))))
def grid(rows_, n, closed=True):
    """the faces between rows of n points each"""
    i, j = np.meshgrid(np.arange(rows_ - 1), np.arange(n if closed else n - 1), indexing="ij"); i, j = i.ravel(), j.ravel()
    return np.stack([i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j], 1)
def rods(mat, a, b_, r0, r1=None, rgb=None, n=6, tone=None):
    """round bars from a to b_"""
    a, b_ = np.asarray(a, float).reshape(-1, 3), np.asarray(b_, float).reshape(-1, 3)
    if not len(a):
        return
    r0 = np.broadcast_to(r0, len(a)); r1 = r0 if r1 is None else np.broadcast_to(r1, len(a))
    d = b_ - a; d = d / np.maximum(np.linalg.norm(d, axis=1), 1e-9)[:, None]
    u = np.cross(d, np.where(np.abs(d[:, 2:]) > 0.9, (1.0, 0, 0), (0, 0, 1.0))); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(d, u)
    t = np.arange(n) / n * TAU; c = u[:, None] * np.cos(t)[None, :, None] + v[:, None] * np.sin(t)[None, :, None]
    skin_of(mat, np.concatenate([a[:, None] + c * r0[:, None, None], b_[:, None] + c * r1[:, None, None]], 1), grid(2, n), rgb, tone)

# what this camera sees: where it does not look, a room keeps its walls and its lamp, so its light is the same, but not its furniture
cam_ = plan["cameras"][shot]
EYE_, BACK_, RIGHT_, OVER_ = (np.array(cam_[x]) for x in ("eye", "back", "right", "over"))
def detail(p, size=1.5):
    """how many pixels one metre gets at the places p; 0 outside of the picture"""
    q = p - EYE_; d = -(q @ BACK_); s_ = wide / cam_["wide"]; px = cam_["k"] * s_ / np.maximum(d, 0.05)
    x, y_ = q @ RIGHT_ * px + cam_["cx"] * s_, cam_["cy"] * s_ - q @ OVER_ * px; pad = size * px
    return np.where((d > -size) & (x > -pad) & (x < wide + pad) & (y_ > -pad) & (y_ < high + pad), px * M, 0.0)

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
    round_ = np.where(A["HX"][b] > 20, 256, np.where(A["HX"][b] > 1, 48, np.where(A["HX"][b] > 0.2, 40, 10)))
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
def light(group, colour, strength, beam=0):
    """beam: how narrow the lamp shines, 0 to all sides alike; the sum of its light stays the same"""
    key = (group, *(round(float(c), 2) for c in colour), round(float(strength), 2), *([beam] if beam else []))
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

# ---- how every tower is built and clad: the same for a whole tower, and a little different from panel to panel ----
day = A["DAY"]
of_day = lambda q: np.maximum(day[q], 0)
OFFICE = dice.random(4000) < 0.5
#          left  right  low   high  recess posts bar  ledge fins   share: offices, homes
WALLS = np.array([
    (0.10, 0.90, 0.14, 0.88, 0.22, 1, 0, 0.13, 0.00, 0.10, 0.26),  # holes in a wall
    (0.014, 0.986, 0.055, 0.945, 0.05, 2, 1, 0.02, 0.07, 0.34, 0.06),  # a curtain of glass with thin posts
    (0.014, 0.986, 0.24, 0.87, 0.14, 3, 0, 0.10, 0.00, 0.18, 0.08),  # bands from corner to corner
    (0.17, 0.83, 0.07, 0.92, 0.34, 1, 0, 0.03, 0.34, 0.22, 0.10),  # tall glass between piers
    (0.07, 0.93, 0.10, 0.90, 0.16, 2, 0, 0.16, 0.00, 0.10, 0.18),  # a frame of concrete
    (0.13, 0.87, 0.07, 0.86, 0.18, 1, 0, 0.06, 0.00, 0.06, 0.32),  # doors to a balcony
])
share = np.where(OFFICE[:, None], WALLS[:, 9], WALLS[:, 10]); share = np.cumsum(share / share.sum(1, keepdims=True), 1)
STYLE = np.minimum((dice.random(4000)[:, None] > share).sum(1), len(WALLS) - 1)
MATS = ["clad", "gloss", "brick", "concrete"]
SKIN = np.array([dice.choice(4, p=p_) for p_ in np.array([(0.35, 0, 0.40, 0.25), (0.35, 0.65, 0, 0), (0.45, 0.1, 0.15, 0.30), (0.50, 0, 0.15, 0.35), (0.1, 0, 0.1, 0.8), (0.3, 0, 0.3, 0.4)])[STYLE]])
TINTS = dict(clad=[(0.055, 0.057, 0.065), (0.10, 0.10, 0.105), (0.33, 0.32, 0.30), (0.20, 0.205, 0.215), (0.13, 0.095, 0.07)], gloss=[(0.012, 0.017, 0.02), (0.02, 0.022, 0.028), (0.015, 0.028, 0.027), (0.035, 0.028, 0.02), (0.05, 0.052, 0.056)], brick=[(0.17, 0.092, 0.066), (0.125, 0.072, 0.055), (0.27, 0.20, 0.145), (0.10, 0.08, 0.07), (0.33, 0.29, 0.235)], concrete=[(0.30, 0.29, 0.27), (0.42, 0.41, 0.39), (0.22, 0.22, 0.22), (0.36, 0.33, 0.28), (0.27, 0.28, 0.29)])
COAT = np.array([TINTS[MATS[m_]][int(r_ * 5)] for m_, r_ in zip(SKIN, dice.random(4000))])
skin = lambda q: COAT[of_day(q)]
def walls_of(points, rgb, q, w=None):
    """a wall in the material of its tower; q is the tower of each polygon"""
    for i_, name_ in enumerate(MATS):
        v = SKIN[of_day(q)] == i_
        if w is not None: v = v & w
        if v.any(): add(name_, points[v], np.broadcast_to(rgb, (len(v), 3))[v])
hd = of_day(b)
G0, G1, H0, H1, DEEP_, POSTS, BAR, LEDGE, FINS = WALLS[STYLE[hd], :9].T
DEEP = DEEP_ * M
MID = (PA + PB + PC + PD) / 4
FINE = detail(MID)  # pixels for a metre
FACING = ((EYE_ - MID) * norm).sum(1) > 0
panel = skin(b) * (0.90 + 0.20 * dice.random(K))[:, None]
cased = SKIN[hd] == 1
for pts, k_ in [(flat(0, 0, G0, 1, 0), 1.0), (flat(G1, 0, 1, 1, 0), 1.0), (flat(G0, 0, G1, H0, 0), 0.94), (flat(G0, H1, G1, 1, 0), 1.0)]: walls_of(pts, panel * k_, b)
frame_ = np.where(cased[:, None], (0.10, 0.10, 0.105), panel)
add("trim", Q([(G0, H0, 0), (G1, H0, 0), (G1, H0, DEEP), (G0, H0, DEEP)]), frame_ * 1.2)
add("trim", Q([(G0, H1, DEEP), (G1, H1, DEEP), (G1, H1, 0), (G0, H1, 0)]), frame_)
add("trim", Q([(G0, H0, 0), (G0, H0, DEEP), (G0, H1, DEEP), (G0, H1, 0)]), frame_)
add("trim", Q([(G1, H0, DEEP), (G1, H0, 0), (G1, H1, 0), (G1, H1, DEEP)]), frame_)
def brick_(mat, xa, xb, ya, yb, da, db, w, rgb):
    """a bar on the wall: from xa to xb, ya to yb, and from depth da (outside) to db"""
    i_ = np.flatnonzero(w)
    if not len(i_): return
    for f in [[(xa, ya, da), (xb, ya, da), (xb, yb, da), (xa, yb, da)], [(xa, yb, da), (xb, yb, da), (xb, yb, db), (xa, yb, db)], [(xa, ya, db), (xb, ya, db), (xb, ya, da), (xa, ya, da)], [(xa, ya, db), (xa, ya, da), (xa, yb, da), (xa, yb, db)], [(xb, ya, da), (xb, ya, db), (xb, yb, db), (xb, yb, da)]]: add(mat, Q(f, i_), rgb[i_])
all_ = np.ones(K, bool)
mx, my = M / WIDE, M / HIGH  # one metre across and up, in a cell
# the edge of each floor; every tenth one is a belt with slats, as where the machines of a tower are
belt = (rows > 13) & (cj % 11 == 9)
brick_("trim", 0, 1, 0, 0.05, -LEDGE * M, 0, all_ & ~belt, frame_ * 1.05)
brick_("trim", 0, 1, -0.06, H0 - 0.02, -0.34 * M, 0, belt, frame_ * 0.9)
slats = belt & (FINE > 3)
for k_ in range(5): brick_("dark", 0, 1, -0.04 + (H0 + 0.01) * k_ / 5, -0.04 + (H0 + 0.01) * k_ / 5 + 0.25 * (H0 + 0.02) / 5, -0.37 * M, -0.34 * M, slats, np.full((K, 3), 0.05))
fin = (FINS > 0) & (dice.random(4000)[hd] < 0.85)
fw = np.where(FINS > 0.2, 0.17, 0.03) * mx
brick_("trim", -fw, fw, 0, 1, -FINS * M, 0, fin & (FINS < 0.2), frame_ * 1.15)
for i_, name_ in enumerate(MATS): brick_(name_, -fw, fw, 0, 1, -FINS * M, 0, fin & (FINS > 0.2) & (SKIN[hd] == i_), panel)  # piers are of the same stone as the wall
# the glass: panes between posts, and no pane stands quite straight, so no two mirror the same piece of sky
for c_ in range(1, 4):
    w = np.flatnonzero(POSTS == c_)
    for k_ in range(c_ + 1):
        xa, xb = G0 + (G1 - G0) * k_ / (c_ + 1), G0 + (G1 - G0) * (k_ + 1) / (c_ + 1)
        t = (dice.random((4, K)) - 0.5) * 0.004 * WIDE
        add("glass", Q([(xa, H0, DEEP + t[0]), (xb, H0, DEEP + t[1]), (xb, H1, DEEP + t[2]), (xa, H1, DEEP + t[3])], w), tone=dice.random(len(w)))
        if k_: brick_("trim", xa - 0.03 * mx, xa + 0.03 * mx, H0, H1, DEEP - 0.05 * M, DEEP + 0.03 * M, POSTS == c_, frame_ * 0.8)
bar = (BAR > 0) | (dice.random(4000)[hd] < 0.25)
brick_("trim", G0, G1, 0.34, 0.34 + 0.05 * my, DEEP - 0.04 * M, DEEP + 0.02 * M, bar, frame_ * 0.8)
close_ = FINE > 5
for xa, xb, ya, yb in [(G0, G0 + 0.05 * mx, H0, H1), (G1 - 0.05 * mx, G1, H0, H1), (G0, G1, H0, H0 + 0.05 * my), (G0, G1, H1 - 0.05 * my, H1)]: brick_("trim", xa, xb, ya, yb, DEEP - 0.045 * M, DEEP + 0.02 * M, close_, frame_ * 0.75)
sill = (STYLE[hd] == 0) | (STYLE[hd] == 4)
brick_("trim", G0 - 0.05 * mx, G1 + 0.05 * mx, H0 - 0.05 * my, H0, -0.05 * M, DEEP - 0.04 * M, sill & close_, frame_ * 1.25)
# balconies: a slab, a rail, and here and there something that somebody left outside
balcony = (STYLE[hd] == 5) & ((ci + hd) % 3 != 0) & (cj > 0)
out_ = 1.15 * M
brick_("concrete", 0.04, 0.96, -0.02, 0.035, -out_, 0, balcony, np.full((K, 3), 0.3))
def on_cells(x, y, d, w):
    return Q([(x, y, d)], w)[:, 0]
i_ = np.flatnonzero(balcony & (FINE > 2)); rail = 0.035 + 1.08 * my
for a_, b__ in [((0.05, -out_ * 0.97), (0.95, -out_ * 0.97)), ((0.05, -out_ * 0.97), (0.05, 0)), ((0.95, -out_ * 0.97), (0.95, 0))]: rods("dark", on_cells(a_[0], rail, a_[1], i_), on_cells(b__[0], rail, b__[1], i_), 0.022 * M, rgb=(0.06, 0.06, 0.065))
i_ = np.flatnonzero(balcony & (FINE > 7))
for k_ in range(25):
    x_ = 0.05 + 0.9 * k_ / 24; rods("dark", on_cells(x_, 0.03, -out_ * 0.97, i_), on_cells(x_, rail, -out_ * 0.97, i_), 0.007 * M, rgb=(0.06, 0.06, 0.065), n=4)
for x_ in (0.05, 0.95):
    for k_ in range(1, 9): rods("dark", on_cells(x_, 0.03, -out_ * k_ / 9, i_), on_cells(x_, rail, -out_ * k_ / 9, i_), 0.007 * M, rgb=(0.06, 0.06, 0.065), n=4)
far_rail = balcony & (FINE <= 7)
add("dark", Q([(0.05, 0.03, -out_ * 0.97), (0.95, 0.03, -out_ * 0.97), (0.95, 0.03 + 0.5 * my, -out_ * 0.97), (0.05, 0.03 + 0.5 * my, -out_ * 0.97)], far_rail), (0.05, 0.05, 0.055))
# pipes down the wall, and the boxes that cool a room
pipe = (STYLE[hd] != 1) & (ci == cn - 1) & (FINE > 3) & (SKIN[hd] >= 2)
i_ = np.flatnonzero(pipe); rods("steel", on_cells(0.985, 0, -0.09 * M, i_), on_cells(0.985, 1, -0.09 * M, i_), 0.055 * M, rgb=(0.16, 0.16, 0.165), n=8)
rods("steel", on_cells(0.985, 0.48, -0.09 * M, i_), on_cells(0.985, 0.50, -0.09 * M, i_), 0.075 * M, rgb=(0.12, 0.12, 0.125), n=8)
cool = ~OFFICE[hd] & (STYLE[hd] != 1) & ~balcony & (dice.random(K) < 0.10) & (FINE > 2) & (cj > 0)
cx_ = G0 + 0.3 * mx + dice.random(K) * 0.3
brick_("paint", cx_, cx_ + 0.82 * mx, H0 - 0.02 - 0.58 * my, H0 - 0.02, -0.34 * M, -0.03 * M, cool, np.full((K, 3), 0.52))
i_ = np.flatnonzero(cool & (FINE > 6)); mid_ = on_cells(cx_ + 0.33 * mx, H0 - 0.02 - 0.29 * my, -0.342 * M, i_); rods("dark", mid_, mid_ + norm[i_] * 0.012 * M, 0.23 * M, rgb=(0.03, 0.03, 0.03), n=20)
disc = on_cells(cx_ + 0.33 * mx, H0 - 0.02 - 0.29 * my, -0.35 * M, i_); rods("dark", disc, disc + norm[i_] * 0.004 * M, 0.23 * M, 0.0, rgb=(0.05, 0.05, 0.05), n=20)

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
for i_, name_ in enumerate(MATS):
    w = tower[SKIN[of_day(tower)] == i_]; prisms(w, name_, skin(w), caps=True, walls=plain)
first, final = cj == 0, cj == rows - 1
B0, B1, T0_, T1_ = on_face(U(ci + 1), -1.0), on_face(U(ci), -1.0), on_face(U(ci + 1), 1.0), on_face(U(ci), 1.0)
walls_of(np.stack([B0, B1, PB, PA], 1), panel, b, first); walls_of(np.stack([PC, PD, T1_, T0_], 1), panel, b, final)
edge = (ci == 0) & first
for lo, hi in [(-1.0, -0.96), (0.96, 1.0)]:
    walls_of(np.stack([on_face(hi, -1.0), on_face(lo, -1.0), on_face(lo, 1.0), on_face(hi, 1.0)], 1), panel, b, edge)
# a wall around each roof
flat_top = tower[A["TAPER"][tower] < 0.3]
for s in np.unique(A["SIDES"][flat_top]):
    q = flat_top[A["SIDES"][flat_top] == s]
    c = outline(int(s) if s else -48, A["CUT"][q]); n = c.shape[1]; nx = np.roll(np.arange(n), -1)
    k, z0, z1 = 1 - A["TAPER"][q], A["Z"][q] + A["HZ"][q], A["Z"][q] + A["HZ"][q] + 1.15 * M
    ring = lambda inset, z: world(q[:, None], c[..., 0] * (A["HX"][q] * k - inset)[:, None], c[..., 1] * (A["HY"][q] * k - inset)[:, None], z[:, None])
    o0, o1, i0, i1 = ring(0, z0), ring(0, z1), ring(0.3 * M, z0), ring(0.3 * M, z1)
    for lo, hi in [(o0, o1), (o1, i1), (i1, i0)]:
        walls_of(np.stack([lo[:, nx], lo, hi, hi[:, nx]], 2).reshape(-1, 4, 3), np.repeat(skin(q), n, 0), np.repeat(q, n))
say("towers")

# ---- what stands on the roofs ----
SLIM = (kind == METAL) & (A["SIDES"] == 0) & (day >= 0) & (((np.abs(A["HX"] - 0.12) < 1e-5) & (np.abs(A["TAPER"] - 0.6) < 1e-5)) | ((np.abs(A["HX"] - 0.34) < 1e-5) & (np.abs(A["TAPER"] - 0.5) < 1e-5)))  # the two cones of the drawing where a mast belongs
spires = np.flatnonzero(SLIM & (A["HX"] < 0.2))
top_z, low_z = A["Z"] + A["HZ"], A["Z"] - A["HZ"]
def lump(q, lx, ly, z0, hx, hy, h, mat, rgb=None, w=None):
    """a box on the roof of q: middle in the measures of the tower, where it stands, half sizes and height"""
    q = np.asarray(q); lx, ly, z0, hx, hy, h = (np.broadcast_to(np.asarray(v, float), len(q)) for v in (lx, ly, z0, hx, hy, h))
    rgb = np.broadcast_to(np.asarray((0.2, 0.2, 0.2) if rgb is None else rgb, float), (len(q), 3))
    if w is not None: q, lx, ly, z0, hx, hy, h, rgb = (v[w] for v in (q, lx, ly, z0, hx, hy, h, rgb))
    if not len(q): return
    C = lambda a, b__, c: world(q, lx + a * hx, ly + b__ * hy, z0 + c * h)
    for f in [[(-1, -1, 0), (1, -1, 0), (1, -1, 1), (-1, -1, 1)], [(1, -1, 0), (1, 1, 0), (1, 1, 1), (1, -1, 1)], [(1, 1, 0), (-1, 1, 0), (-1, 1, 1), (1, 1, 1)], [(-1, 1, 0), (-1, -1, 0), (-1, -1, 1), (-1, 1, 1)], [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]]: add(mat, np.stack([C(*p_) for p_ in f], 1), rgb)
roofs = []
for q in tower:
    k_ = 1 - A["TAPER"][q]
    if A["TAPER"][q] < 0.3 and min(A["HX"][q], A["HY"][q]) * k_ > 0.75:
        over_ = tower[(day[tower] == day[q]) & (np.abs(low_z[tower] - top_z[q]) < 0.4)]
        if not (np.hypot(A["X"][over_] - A["X"][q], A["Y"][over_] - A["Y"][q]) < 0.6).any(): roofs.append(q)
q = np.array(roofs); nq = len(q)
ex, ey, z0 = A["HX"][q] * (1 - A["TAPER"][q]) - 1.0 * M, A["HY"][q] * (1 - A["TAPER"][q]) - 1.0 * M, top_z[q]
near_q = detail(np.stack([A["X"][q], A["Y"][q], z0], -1), 8.0)
office_q, rnd = OFFICE[of_day(q)], dice.random((nq, 40))
turned_ = np.where(rnd[:, 0] < 0.5, 1, -1), np.where(rnd[:, 1] < 0.5, 1, -1)
square = A["SIDES"][q] != 0
fit = np.where(square, 1.0, 0.72); ex, ey = ex * fit, ey * fit
grey_q = (0.14 + 0.16 * rnd[:, 2])[:, None] * np.array([(1, 1, 1.03)])
# the house over the lifts and the machines, with slats around it
px_, py_, phx, phy, ph = turned_[0] * ex * 0.52, turned_[1] * ey * 0.5, ex * (0.34 + 0.1 * rnd[:, 3]), ey * (0.32 + 0.12 * rnd[:, 4]), (2.6 + 1.9 * rnd[:, 5]) * M
lump(q, px_, py_, z0, phx, phy, ph, "clad", grey_q)
for k_ in range(9): lump(q, px_, py_, z0 + ph * (0.24 + 0.072 * k_), phx + 0.05 * M, phy + 0.05 * M, 0.045 * M, "trim", grey_q * 0.8, near_q > 2.5)
lump(q, px_, py_, z0 + ph, phx + 0.12 * M, phy + 0.12 * M, 0.14 * M, "trim", grey_q)
lump(q, px_ + phx * 0.3, py_, z0 + ph, 0.5 * M, 0.5 * M, 0.6 * M, "paint", (0.4, 0.4, 0.4))
# a lamp over its door
lamp_at = world(q, px_ - turned_[0] * (phx + 0.07 * M), py_, z0 + 2.2 * M)
side_ = world(q, px_ - turned_[0] * (phx + 1.0 * M), py_, z0 + 2.2 * M) - lamp_at; side_ /= np.linalg.norm(side_, axis=1)[:, None]; across_ = np.cross(up, side_)
glow(np.stack([lamp_at - across_ * 0.11 * M - up * 0.05 * M, lamp_at + across_ * 0.11 * M - up * 0.05 * M, lamp_at + across_ * 0.11 * M + up * 0.05 * M, lamp_at - across_ * 0.11 * M + up * 0.05 * M], 1)[rnd[:, 6] < 0.7], "lamps", (1.0, 0.72, 0.42), 11)
# machines that cool: boxes with a fan on top
for k_ in range(3):
    ux, uy = -turned_[0] * ex * 0.5 + (k_ - 1) * 1.5 * M, turned_[1] * ey * 0.55
    w = (np.abs(ux) + 0.6 * M < ex) & (rnd[:, 7 + k_] < 0.8)
    lump(q, ux, uy, z0 + 0.25 * M, 0.62 * M, 0.72 * M, 1.5 * M, "paint", (0.42, 0.43, 0.43), w)
    for g_ in range(6): lump(q, ux, uy, z0 + (0.45 + 0.19 * g_) * M, 0.635 * M, 0.735 * M, 0.05 * M, "dark", (0.06, 0.06, 0.06), w & (near_q > 5))
    c_ = world(q, ux, uy, z0 + 1.75 * M)[w]; rods("steel", c_, c_ + up * 0.28 * M, 0.52 * M, rgb=(0.3, 0.3, 0.3), n=20); rods("dark", c_ + up * 0.2 * M, c_ + up * 0.22 * M, 0.5 * M, 0.0, rgb=(0.02, 0.02, 0.02), n=20)
# a duct from the machines to the house
lump(q, (px_ - turned_[0] * ex * 0.5) / 2, turned_[1] * ey * 0.5, z0 + 0.45 * M, ex * 0.3, 0.24 * M, 0.45 * M, "steel", (0.34, 0.34, 0.35), rnd[:, 11] < 0.7)
# a tank of wood on legs for the homes, a crane for those who clean the glass on the offices
w = ~office_q & (rnd[:, 12] < 0.45) & (np.minimum(ex, ey) > 1.6 * M); i_ = np.flatnonzero(w)
tx, ty = -turned_[0] * ex * 0.5, -turned_[1] * ey * 0.48
if len(i_):
    c_ = world(q[i_], tx[i_], ty[i_], z0[i_]); leg = 1.9 * M
    for a_ in range(4):
        d_ = np.array([math.cos(a_ * math.pi / 2 + 0.8), math.sin(a_ * math.pi / 2 + 0.8), 0]) * 0.95 * M; rods("steel", c_ + d_, c_ + d_ + up * leg, 0.06 * M, rgb=(0.1, 0.1, 0.1)); d2 = np.array([math.cos(a_ * math.pi / 2 + 0.8 + math.pi / 2), math.sin(a_ * math.pi / 2 + 0.8 + math.pi / 2), 0]) * 0.95 * M; rods("steel", c_ + d_, c_ + d2 + up * leg, 0.025 * M, rgb=(0.1, 0.1, 0.1))
    rods("dark", c_ + up * leg, c_ + up * (leg + 0.12 * M), 1.3 * M, rgb=(0.1, 0.09, 0.08), n=28); rods("wood", c_ + up * (leg + 0.1 * M), c_ + up * (leg + 2.9 * M), 1.18 * M, 1.12 * M, rgb=(0.17, 0.115, 0.075), n=28)
    for k_ in range(6): rods("dark", c_ + up * (leg + (0.35 + 0.45 * k_) * M), c_ + up * (leg + (0.39 + 0.45 * k_) * M), 1.19 * M, rgb=(0.07, 0.07, 0.07), n=28)
    rods("dark", c_ + up * (leg + 2.88 * M), c_ + up * (leg + 3.75 * M), 1.3 * M, 0.06 * M, rgb=(0.09, 0.085, 0.08), n=28)
i_ = np.flatnonzero(office_q & (rnd[:, 13] < 0.45) & (np.minimum(ex, ey) > 1.5 * M))
if len(i_):
    lump(q[i_], tx[i_], ty[i_], z0[i_] + 0.3 * M, 0.8 * M, 0.8 * M, 1.7 * M, "paint", (0.5, 0.44, 0.3))
    c_ = world(q[i_], tx[i_], ty[i_], z0[i_]); rods("steel", c_, c_ + up * 3.4 * M, 0.25 * M, rgb=(0.4, 0.36, 0.26), n=12)
    way = world(q[i_], tx[i_] * 2.2, ty[i_] * 2.2, z0[i_]) - c_; way /= np.linalg.norm(way, axis=1)[:, None]; side2 = np.cross(up, way); far_ = 7.5 * M
    tip = c_ + up * 4.1 * M + way * far_; base_ = c_ + up * 3.3 * M - way * 1.6 * M
    for d_ in (side2 * 0.3 * M, -side2 * 0.3 * M, up * 0.55 * M): rods("steel", base_ + d_, tip + d_ * 0.4, 0.05 * M, rgb=(0.4, 0.36, 0.26))
    for k_ in range(10):
        t0, t1 = k_ / 10, (k_ + 1) / 10; e0, e1 = base_ + (tip - base_) * t0, base_ + (tip - base_) * t1; s0, s1 = 1 - 0.6 * t0, 1 - 0.6 * t1
        for a_, b__ in [(side2 * 0.3 * M, up * 0.55 * M), (up * 0.55 * M, -side2 * 0.3 * M), (-side2 * 0.3 * M, side2 * 0.3 * M)]: rods("steel", e0 + a_ * s0, e1 + b__ * s1, 0.022 * M, rgb=(0.4, 0.36, 0.26), n=4)
    lump(q[i_], tx[i_] * 0.75, ty[i_] * 0.75, z0[i_] + 2.0 * M, 0.5 * M, 0.5 * M, 0.9 * M, "dark", (0.1, 0.1, 0.1))
# small things: hatches, pipes that breathe, rods at the edge
for k_ in range(7):
    w = rnd[:, 14 + k_] < 0.6; rx, ry = (rnd[:, 21 + k_] * 2 - 1) * ex, (rnd[:, 28 + k_] * 2 - 1) * ey
    if k_ < 3: lump(q, rx, ry, z0, (0.25 + 0.3 * rnd[:, 14 + k_]) * M, 0.35 * M, (0.35 + 0.5 * rnd[:, 15 + k_]) * M, "paint", (0.35, 0.35, 0.34), w)
    else: c_ = world(q, rx, ry, z0)[w]; rods("steel", c_, c_ + up * 0.95 * M, 0.08 * M, rgb=(0.3, 0.3, 0.3), n=10); rods("steel", c_ + up * 0.9 * M, c_ + up * 1.02 * M, 0.15 * M, 0.11 * M, rgb=(0.24, 0.24, 0.24), n=10)
for k_ in range(3):
    w = rnd[:, 35 + k_] < 0.35; c_ = world(q, turned_[0] * (ex + 0.5 * M) * (1 if k_ < 2 else -1), (ey + 0.5 * M) * (k_ - 1), z0)[w]
    rods("steel", c_, c_ + up * (3 + 4 * rnd[w, 36])[:, None] * M, 0.035 * M, 0.012 * M, rgb=(0.3, 0.3, 0.3), n=6)
say(nq, "roofs")

# ---- masts: lattices, poles in red and white, bunches of rods. The red lamps at their tips are the ones of the drawing ----
bars = {}
def bar_(mat, rgb, a_, b__, r_, n_=6): bars.setdefault((mat, rgb, n_), []).append((np.asarray(a_, float).reshape(-1, 3), np.asarray(b__, float).reshape(-1, 3), r_))
red_at = []
square4 = np.array([(1, 1, 0), (-1, 1, 0), (-1, -1, 0), (1, -1, 0)], float)
for m_ in spires:
    c_, z_, tall = np.array([A["X"][m_], A["Y"][m_], 0]), low_z[m_], 2 * A["HZ"][m_]
    luck, sort = dice.random(8), dice.random()
    turn_ = np.array([(A["CA"][m_], A["SA"][m_], 0), (-A["SA"][m_], A["CA"][m_], 0), (0, 0, 1)])
    at3 = lambda p_, z: c_ + np.asarray(p_) @ turn_ + up * (z_ + z)
    steel_ = [(0.34, 0.34, 0.34), (0.22, 0.22, 0.23), (0.40, 0.10, 0.06)][int(luck[0] * 3)]
    if sort < 0.55:
        a0 = min(0.50, max(0.20, 0.045 * tall)); a1, zt, lv = 0.32 * a0, 0.74 * tall, [0.0]
        while lv[-1] < zt - 1e-6: lv.append(min(zt, lv[-1] + 2.1 * (a0 + (a1 - a0) * lv[-1] / zt)))
        if len(lv) > 2 and lv[-1] - lv[-2] < 0.5 * (lv[-2] - lv[-3]): lv.pop(-2)
        lv = np.array(lv); wide_at = a0 + (a1 - a0) * lv / zt
        ring_ = np.stack([at3(square4 * w_, z) for w_, z in zip(wide_at, lv)])
        for j_ in range(4):
            n2 = (j_ + 1) % 4
            bar_("steel", steel_, ring_[:-1, j_], ring_[1:, j_], 0.085 * M); bar_("steel", steel_, ring_[:, j_], ring_[:, n2], 0.04 * M)
            bar_("steel", steel_, ring_[:-1, j_], ring_[1:, n2], 0.032 * M, 4); bar_("steel", steel_, ring_[:-1, n2], ring_[1:, j_], 0.032 * M, 4)
        bar_("steel", (0.3, 0.3, 0.3), at3((-0.14 * M, 0, 0), 0), at3((-0.14 * M, 0, 0), zt), 0.03 * M, 4); bar_("steel", (0.3, 0.3, 0.3), at3((0.14 * M, 0, 0), 0), at3((0.14 * M, 0, 0), zt), 0.03 * M, 4)
        bar_("steel", (0.55, 0.55, 0.54), at3((0, 0, 0), zt), at3((0, 0, 0), zt + 0.62 * (tall - zt)), 0.16 * M, 12); bar_("steel", (0.5, 0.5, 0.5), at3((0, 0, 0), zt + 0.6 * (tall - zt)), at3((0, 0, 0), tall), 0.05 * M)
        for z in (0.40 * tall, zt):
            w_ = a0 + (a1 - a0) * min(1, z / zt) + 0.45 * M
            deck = at3(square4 * w_, z); add("steel", deck[None], (0.2, 0.2, 0.2))
            for j_ in range(4): bar_("steel", steel_, deck[j_] + up * 1.0 * M, deck[(j_ + 1) % 4] + up * 1.0 * M, 0.025 * M, 4); bar_("steel", steel_, deck[j_], deck[j_] + up * 1.0 * M, 0.025 * M, 4)
            red_at += [deck[0] + up * 1.1 * M, deck[2] + up * 1.1 * M]
        for j_ in range(6):  # flat antennas around the top, drums that look at other drums further down
            a_ = j_ * math.pi / 3 + luck[1]; d_ = np.array([math.cos(a_), math.sin(a_), 0]) * (a1 + 0.5 * M); bar_("paint", (0.55, 0.55, 0.55), at3(d_, zt - 2.6 * M), at3(d_, zt - 0.5 * M), 0.13 * M, 4)
        for j_ in range(1 + int(luck[2] * 3)):
            a_, z = luck[3] * 6 + j_ * 2.2, (0.2 + 0.13 * j_ + 0.1 * luck[4]) * tall; d_ = np.array([math.cos(a_), math.sin(a_), 0]); r_ = a0 + (a1 - a0) * z / zt
            bar_("paint", (0.62, 0.62, 0.60), at3(d_ * (r_ + 0.1 * M), z), at3(d_ * (r_ + 0.55 * M), z), (0.45 + 0.35 * luck[5]) * M, 22)
        if luck[6] < 0.5:
            for p_ in square4: bar_("dark", (0.1, 0.1, 0.1), at3(p_ * wide_at[len(lv) * 2 // 3], lv[len(lv) * 2 // 3]), at3(p_ * 1.5, 0.3 * M), 0.016 * M, 4)
    elif sort < 0.85:
        n_, r0_ = 5 + int(luck[1] * 3), min(0.22, max(0.10, 0.018 * tall)); ends = tall * (1 - (1 - np.arange(n_ + 1) / n_) ** 1.25)
        striped = luck[2] < 0.55
        for j_ in range(n_):
            r_ = r0_ * (1 - 0.78 * j_ / n_); rgb_ = ((0.50, 0.055, 0.03) if j_ % 2 == 0 else (0.62, 0.62, 0.60)) if striped else (0.30, 0.30, 0.31)
            bar_("paint" if striped else "steel", rgb_, at3((0, 0, 0), ends[j_]), at3((0, 0, 0), ends[j_ + 1]), r_, 20); bar_("steel", (0.2, 0.2, 0.2), at3((0, 0, 0), ends[j_] - 0.04 * M), at3((0, 0, 0), ends[j_] + 0.10 * M), r_ * 1.28, 20)
            if 0 < j_ < n_ - 1:
                for a_ in range(3): d_ = np.array([math.cos(a_ * 2.1 + j_), math.sin(a_ * 2.1 + j_), 0]) * (r_ + 0.28 * M); bar_("paint", (0.5, 0.5, 0.5), at3(d_, ends[j_] + 0.3 * M), at3(d_, ends[j_] + 1.9 * M), 0.10 * M, 4)
        red_at += [at3((r0_ * 0.7, 0, 0), ends[n_ // 2]), at3((-r0_ * 0.7, 0, 0), ends[n_ // 2])]
        for a_ in (-0.16, 0.16): bar_("steel", (0.3, 0.3, 0.3), at3((a_ * M, r0_ + 0.12 * M, 0), 0), at3((a_ * M, 0.3 * r0_ + 0.12 * M, 0), ends[n_ - 1]), 0.02 * M, 4)
    else:
        base = min(0.42, 0.25 + 0.01 * tall)
        for z in (0.0, 1.5 * M, 3.0 * M):
            p4 = at3(square4 * base, z)
            for j_ in range(4): bar_("steel", steel_, p4[j_], p4[(j_ + 1) % 4], 0.05 * M)
        for j_ in range(4): bar_("steel", steel_, at3(square4[j_] * base, 0), at3(square4[j_] * base, 3.0 * M), 0.06 * M); bar_("steel", steel_, at3(square4[j_] * base, 0), at3(square4[(j_ + 1) % 4] * base, 3.0 * M), 0.035 * M, 4)
        bar_("steel", (0.45, 0.45, 0.45), at3((0, 0, 0), 0), at3((0, 0, 0), 0.55 * tall), 0.13 * M, 12); bar_("steel", (0.5, 0.5, 0.5), at3((0, 0, 0), 0.54 * tall), at3((0, 0, 0), tall), 0.05 * M)
        for j_ in range(4): h_ = tall * (0.3 + 0.4 * luck[j_]); bar_("steel", (0.5, 0.5, 0.5), at3(square4[j_] * base, 0), at3(square4[j_] * base, h_), 0.045 * M)
        for j_ in range(5): z = tall * (0.16 + 0.07 * j_); bar_("steel", (0.5, 0.5, 0.5), at3((-0.9 * M, 0, 0), z), at3((0.9 * M, 0, 0), z), 0.03 * M, 4)
        red_at.append(at3((0, 0.1 * M, 0), 0.55 * tall))
for (mat_, rgb_, n_), v in bars.items():
    rods(mat_, np.concatenate([a_ for a_, *_ in v]), np.concatenate([b__ for _, b__, _ in v]), np.concatenate([np.full(len(a_), r_) for a_, _, r_ in v]), rgb=rgb_, n=n_)
if red_at:
    r_ = np.array(red_at); e_ = 0.065 * M
    for f in [[(-1, -1), (1, -1), (1, 1), (-1, 1)]]:
        for ax_ in range(3):
            for s_ in (-1, 1):
                o_ = np.insert(np.array(f, float), ax_, s_, axis=1) * e_; glow(r_[:, None] + o_[None], "lamps", (1.0, 0.06, 0.03), 8)
say(len(spires), "masts")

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
gap_side = (half_to - half_to * part_of * 0.96) / M + G0 * WIDE / M - 0.36
say("corners:", int((loses & lit).sum()), "lit windows behind curtains")

# ---- rooms. Measured in metres from the lower left corner of the glass: across, up, inwards ----
for attempt in range(6):
    L = np.flatnonzero(lit & ~loses)
    n = len(L)
    right = (PB - PA)[L] / WIDE[L][:, None]
    inward = np.cross(up, right)  # level, even where the wall leans
    inward *= np.sign(-(inward * norm[L]).sum(1))[:, None]
    origin = Q([(G0, H0, DEEP + 0.02 * M)], L)[:, 0]
    rw, rh = (WIDE * (G1 - G0))[L] / M, (HIGH * (H1 - H0))[L] / M  # of the glass
    between = np.where(boxy[L], (WIDE * (1 - G1 + G0))[L] / 2 / M, WIDE[L] / 2 / M * inner[L] / (inner[L] + DEEP[L] / M + 0.03) - rw / 2) - 0.03  # half of the wall between two windows
    side, rd = np.clip(np.minimum(np.where(boxy[L] & ((ci[L] == 0) | (ci[L] == cn[L] - 1)), gap_side[L], 0.25), between), 0.02, 0.25), np.minimum(np.minimum(4.2, 1.35 * rh), deepest[L])
    wedge = ~boxy[L]  # rooms in round towers become narrower towards the middle
    axis = np.where(S_[L] == 0, rw / 2, rw / 2 + ((ci[L] + 0.5) / cn[L] - 0.5) * cn[L] * WIDE[L] / M)
    low, ceil_ = np.minimum(0.15 - (H0 * HIGH)[L] / M, -0.04), rh + np.maximum(((1 - H1) * HIGH)[L] / M - 0.17, 0.03)  # the floor lies where the next storey begins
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
innerL = inner[L]
near_ = np.where(FACING, FINE, 0.0)[L]  # pixels for a metre of this room
see, fine_, best_ = near_ > 1.5, near_ > 9, near_ > 26
def in_room(i_, x, y, z):
    """places in the rooms i_, in metres; x, y, z have a row for each of them"""
    x = np.where(wedge[i_][:, None], x + (axis[i_][:, None] - x) * np.clip(z / innerL[i_][:, None], 0, 0.95), x)
    return origin[i_][:, None] + right[i_][:, None] * (x * M)[..., None] + up * (y * M)[..., None] + inward[i_][:, None] * (z * M)[..., None]
def luck(i_, *where):
    """a number from 0 to 1 that hangs on the room and the place in it, never on what this camera sees: dice thrown only for rooms in view would change everything that comes after"""
    h_ = np.asarray(i_).astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)
    for w_ in where:
        h_ = h_ ^ np.rint(np.broadcast_to(np.asarray(w_, float).ravel(), len(h_)) * 1000).astype(np.int64).astype(np.uint64)
        for shift_, by_ in ((30, 0xBF58476D1CE4E5B9), (27, 0x94D049BB133111EB)): h_ = (h_ ^ (h_ >> np.uint64(shift_))) * np.uint64(by_)
        h_ = h_ ^ (h_ >> np.uint64(31))
    return (h_ >> np.uint64(11)).astype(float) / 2.0**53
def of(v, i_): return np.broadcast_to(np.asarray(v, float), n)[i_][:, None]
def colour_of(rgb, i_): return np.broadcast_to(np.asarray((0.5, 0.5, 0.5) if rgb is None else rgb, float), (n, 3))[i_]
def things(mat, i_, x, y, z, hx, hy, hz, rgb, turn=0.0, lean=0.0):
    """boxes, any number in a room: i_ says in which one"""
    i_ = np.asarray(i_)
    if not len(i_): return
    x, y, z, hx, hy, hz, turn, lean = (np.broadcast_to(np.asarray(v, float), len(i_))[:, None] for v in (x, y, z, hx, hy, hz, turn, lean))
    k_ = np.array([(a_, b__, c_) for a_ in (-1, 1) for b__ in (-1, 1) for c_ in (-1, 1)], float).T
    u, v, t = k_[0] * hx, k_[1] * hy, k_[2] * hz; u, v = u * np.cos(lean) - v * np.sin(lean), u * np.sin(lean) + v * np.cos(lean); c_, s_ = np.cos(turn), np.sin(turn)
    p_ = in_room(i_, x + c_ * u - s_ * t, y + v, z + s_ * u + c_ * t)
    f_ = np.array([(0, 4, 6, 2), (5, 1, 3, 7), (1, 0, 2, 3), (4, 5, 7, 6), (2, 6, 7, 3), (1, 5, 4, 0)])
    add(mat, p_[:, f_].reshape(-1, 4, 3), np.repeat(np.broadcast_to(rgb, (len(i_), 3)), 6, 0), np.repeat(luck(i_, x, y, z), 6))
def soft(mat, x, y, z, hx, hy, hz, w, rgb=None, turn=0.0, round_=0.35, rows_=9, n_=20):
    """a cushion: a box with round edges; 1 is an egg. Far away a box does"""
    w = np.broadcast_to(w, n) & see; far_ = w & ~fine_; i_ = np.flatnonzero(w & fine_)
    if far_.any() and not isinstance(mat, tuple): box(mat, *(np.broadcast_to(np.asarray(v, float), n) for v in (x, y, z, hx, hy, hz)), far_, np.broadcast_to(np.asarray((0.5, 0.5, 0.5) if rgb is None else rgb, float), (n, 3))[far_], np.broadcast_to(turn, n), True)
    if not len(i_): return
    la, lo = np.meshgrid(np.linspace(-math.pi / 2, math.pi / 2, rows_), np.arange(n_) / n_ * TAU, indexing="ij"); f_ = lambda c_: np.sign(c_) * np.abs(c_) ** round_
    u, v, t = (f_(np.cos(la)) * f_(np.cos(lo))).ravel() * of(hx, i_), f_(np.sin(la)).ravel() * of(hy, i_), (f_(np.cos(la)) * f_(np.sin(lo))).ravel() * of(hz, i_)
    c_, s_ = np.cos(of(turn, i_)), np.sin(of(turn, i_))
    skin_of(mat, in_room(i_, of(x, i_) + c_ * u - s_ * t, of(y, i_) + v, of(z, i_) + s_ * u + c_ * t), grid(rows_, n_), colour_of(rgb, i_), luck(i_, of(x, i_), of(y, i_), of(z, i_)))
def turned(mat, x, y, z, shape, w, rgb=None, n_=20, size=1.0):
    """something from a lathe: shape is a list of (radius, height)"""
    i_ = np.flatnonzero(np.broadcast_to(w, n) & see)
    if not len(i_): return
    r_, h_ = np.array(shape, float).T; a_ = np.arange(n_) / n_ * TAU; z_ = of(size, i_)
    skin_of(mat, in_room(i_, of(x, i_) + np.outer(r_, np.cos(a_)).ravel() * z_, of(y, i_) + np.repeat(h_, n_) * z_, of(z, i_) + np.outer(r_, np.sin(a_)).ravel() * z_), grid(len(r_), n_), colour_of(rgb, i_), luck(i_, of(x, i_), of(y, i_), of(z, i_)))
def stick(mat, x0_, y0_, z0_, x1_, y1_, z1_, r_, w, rgb=None, n_=8):
    i_ = np.flatnonzero(np.broadcast_to(w, n) & see)
    if len(i_): rods(mat, in_room(i_, of(x0_, i_), of(y0_, i_), of(z0_, i_))[:, 0], in_room(i_, of(x1_, i_), of(y1_, i_), of(z1_, i_))[:, 0], r_ * M, rgb=colour_of(rgb, i_), n=n_)
walls = np.array([(0.62, 0.60, 0.56), (0.60, 0.57, 0.50), (0.50, 0.53, 0.54), (0.55, 0.47, 0.40), (0.40, 0.45, 0.42), (0.58, 0.58, 0.60), (0.36, 0.22, 0.17), (0.30, 0.34, 0.42)])
wall = walls[dice.choice(8, n, p=[0.26, 0.2, 0.12, 0.1, 0.07, 0.15, 0.05, 0.05])] * (0.92 + 0.12 * dice.random(n))[:, None]
floor_ = np.array([(0.30, 0.18, 0.09), (0.20, 0.12, 0.065), (0.13, 0.13, 0.135), (0.24, 0.22, 0.20)])[dice.choice(4, n, p=[0.35, 0.2, 0.25, 0.2])]
add("floor", R([(x0, low, 0), (x1, low, 0), (x1, low, rd), (x0, low, rd)]), floor_)
add("paint", R([(x0, ceil_, rd), (x1, ceil_, rd), (x1, ceil_, 0), (x0, ceil_, 0)]), (0.78, 0.78, 0.77))
add("paint", R([(x0, low, rd), (x1, low, rd), (x1, ceil_, rd), (x0, ceil_, rd)]), wall)
add("paint", R([(x0, low, 0), (x0, low, rd), (x0, ceil_, rd), (x0, ceil_, 0)]), wall)
add("paint", R([(x1, low, rd), (x1, low, 0), (x1, ceil_, 0), (x1, ceil_, rd)]), wall)
box("paint", (x0 + x1) / 2, low + 0.05, rd - 0.01, (x1 - x0) / 2, 0.05, 0.012, see, (0.6, 0.6, 0.58))
for e in (-1, 1): box("paint", np.where(e < 0, x0 + 0.01, x1 - 0.01), low + 0.05, rd / 2, 0.012, 0.05, rd / 2, see, (0.6, 0.6, 0.58))
# the lamp: how warm is a matter of the house, how bright a matter of the room
house = np.maximum(day[b[L]], 0)
warm_house = np.where(OFFICE, dice.choice(6, 4000, p=[0.10, 0.22, 0.34, 0.26, 0.07, 0.01]), dice.choice(6, 4000, p=[0.40, 0.36, 0.15, 0.06, 0.02, 0.01]))
warm = np.where(dice.random(n) < 0.68, warm_house[house], dice.choice(6, n, p=[0.36, 0.30, 0.18, 0.10, 0.045, 0.015]))
bright = np.clip(1.5 * np.exp(0.6 * dice.standard_normal(n)) * (0.7 * 2 ** dice.random(4000))[house], 0.35, 3.4)
step = np.round(np.log2(bright) * 1.5) / 1.5
office = OFFICE[house]
what = np.where(office, dice.choice(4, n, p=[0.74, 0.16, 0.04, 0.06]), dice.choice(4, n, p=[0.08, 0.44, 0.30, 0.18]))  # panels, a globe, a lamp that stands, two lamps
area = 2 * (x1 - x0) * rd + 2 * (ceil_ - low) * (x1 - x0 + rd)
lx, lz = (x0 + x1) / 2 + (dice.random(n) - 0.5) * 0.5, rd * (0.4 + 0.25 * dice.random(n))
sx = np.where(dice.random(n) < 0.5, x0 + 0.35, x1 - 0.35)
def lamp(w, x, y, z, hx, hy, hz, share, shape=None):
    """a lamp as bright as its room needs: a box, or a shape from the lathe where one can see it"""
    size = 8 * (hx * hy + hy * hz + hx * hz)
    if shape: r_, h_ = np.array(shape, float).T; round_size = float((np.pi * (r_[1:] + r_[:-1]) * np.hypot(np.diff(r_), np.diff(h_))).sum())
    for t in range(6):
        for s in np.unique(step[w]):
            v = w & (warm == t) & (step == s)
            if not v.any(): continue
            power_ = float(np.median(area[v])) / 1.1 * 2**s * share; v1 = v & ~(fine_ if shape else np.zeros(n, bool)); v2 = v & ~v1
            if v1.any(): box(light("rooms", KELVIN[t], power_ / size), x, y, z, hx, hy, hz, v1, under=True)
            if v2.any(): turned(light("rooms", KELVIN[t], power_ / round_size), x, y, z, shape, v2)
ball = [(0.135 * math.sin(a_), -0.135 * math.cos(a_)) for a_ in np.linspace(0.02, math.pi - 0.02, 13)]
shade = [(0.01, 0.115), (0.11, 0.12), (0.165, -0.115), (0.155, -0.12), (0.01, -0.10)]
for e in (-0.62, 0.0, 0.62):  # offices have rows of panels that lie in the ceiling
    wide_enough = (x1 - x0 > 2.3) | (e == 0)
    lamp((what == 0) & wide_enough, (x0 + x1) / 2 + e * (x1 - x0) * 0.42, ceil_ - 0.012, lz, 0.29, 0.008, 0.16, 0.45)
    box("dark", (x0 + x1) / 2 + e * (x1 - x0) * 0.42, ceil_ - 0.006, lz, 0.31, 0.006, 0.18, (what == 0) & wide_enough & fine_, (0.3, 0.3, 0.3))
lamp(what == 1, lx, ceil_ - 0.62, lz, 0.12, 0.12, 0.12, 1.0, ball)
stick("dark", lx, ceil_ - 0.5, lz, lx, ceil_, lz, 0.004, what == 1); turned("dark", lx, ceil_ - 0.03, lz, [(0.0, 0.0), (0.05, 0.0), (0.05, 0.03)], what == 1, (0.1, 0.1, 0.1))
lamp(what == 2, sx, low + 1.55, rd - np.minimum(0.5, rd * 0.4), 0.11, 0.13, 0.11, 0.9, shade)
stick("dark", sx, low, rd - np.minimum(0.5, rd * 0.4), sx, low + 1.5, rd - np.minimum(0.5, rd * 0.4), 0.011, what == 2); turned("dark", sx, low, rd - np.minimum(0.5, rd * 0.4), [(0.0, 0.03), (0.13, 0.02), (0.14, 0.0)], what == 2, (0.1, 0.1, 0.1))
lamp(what == 3, lx, ceil_ - 0.05, lz, 0.14, 0.03, 0.14, 0.5, [(0.15, 0.05), (0.16, 0.0), (0.11, -0.035), (0.01, -0.05)]); lamp(what == 3, sx, low + 1.0, rd - np.minimum(0.45, rd * 0.4), 0.09, 0.11, 0.09, 0.5, [(r_ * 0.8, h_ * 0.85) for r_, h_ in shade])
box("wood", sx, low + 0.42, rd - np.minimum(0.45, rd * 0.4), 0.25, 0.42, 0.2, (what == 3) & see, (0.30, 0.18, 0.09)); turned("paint", sx, low + 0.84, rd - np.minimum(0.45, rd * 0.4), [(0.0, 0.0), (0.06, 0.0), (0.075, 0.05), (0.03, 0.12), (0.012, 0.13)], (what == 3), (0.4, 0.38, 0.34))

exec(compile(open(f"{HERE}/people.py").read(), "people.py", "exec"))
# ---- what a room is for ----
sort = np.where(office, dice.choice(5, n, p=[0.92, 0.08, 0, 0, 0]), dice.choice(5, n, p=[0.20, 0.10, 0.34, 0.20, 0.16]))  # a desk, a table, a sofa, a bed, a kitchen
sort = np.where((sort == 3) & (rd < 1.9) | (sort == 2) & (rd < 1.5) | (sort == 4) & (rd < 1.2), 0, sort)
wood = np.array([(0.36, 0.21, 0.10), (0.20, 0.11, 0.06), (0.62, 0.62, 0.60), (0.06, 0.06, 0.065), (0.42, 0.29, 0.17)])[dice.choice(5, n, p=[0.3, 0.2, 0.22, 0.1, 0.18])]
stuff = np.array([(0.20, 0.21, 0.23), (0.35, 0.33, 0.30), (0.10, 0.16, 0.22), (0.28, 0.13, 0.08), (0.14, 0.17, 0.11), (0.45, 0.40, 0.33), (0.06, 0.06, 0.07)])[dice.choice(7, n)]
bright_ = np.array([(0.55, 0.16, 0.08), (0.60, 0.38, 0.08), (0.07, 0.22, 0.27), (0.55, 0.52, 0.47), (0.25, 0.30, 0.14), (0.35, 0.10, 0.14)])
mid_x, W_ = (x0 + x1) / 2, x1 - x0
# a desk: top, legs, drawers, one or two screens, keyboard, mouse, cup, paper, and a chair that somebody has pushed back
desk = (sort == 0) & (rd > 1.35) & see
dx, dz = x0 + 0.95 + dice.random(n) * np.maximum(0.05, x1 - x0 - 1.9), np.minimum(0.9, rd * 0.45) + dice.random(n) * np.maximum(0, rd - 2.0)
turn = np.array([0, math.pi, math.pi / 2, -math.pi / 2])[dice.choice(4, n, p=[0.3, 0.2, 0.25, 0.25])] + (dice.random(n) - 0.5) * 0.06
ca, sa = np.cos(turn), np.sin(turn)
at = lambda u, t: (dx + ca * u - sa * t, dz + sa * u + ca * t)
box("wood", dx, low + 0.74, dz, 0.72, 0.014, 0.36, desk, wood[desk], turn, True)
for e in (-0.66, 0.66):
    for g in (-0.3, 0.3): px, pz = at(e, g); stick("dark", px, low, pz, px, low + 0.73, pz, 0.02, desk, (0.08, 0.08, 0.085))
    pa, pb = at(e, -0.3), at(e, 0.3); stick("dark", pa[0], low + 0.05, pa[1], pb[0], low + 0.05, pb[1], 0.016, desk & fine_, (0.08, 0.08, 0.085))
px, pz = at(0.46, 0.04); drawers = desk & (dice.random(n) < 0.6); box("paint", px, low + 0.30, pz, 0.19, 0.28, 0.27, drawers, (0.42, 0.42, 0.42), turn)
for k in range(3): px, pz = at(0.46, -0.235); box("paint", px, low + 0.12 + 0.18 * k, pz, 0.18, 0.082, 0.012, drawers & fine_, (0.46, 0.46, 0.46), turn)
two = desk & (dice.random(n) < np.where(office, 0.5, 0.15)); on_ = desk & (dice.random(n) < 0.85)
cu = np.array([(0, 0), (1, 0), (1, 1), (0, 1)])
def screen(x, y, z, hx, hy, turn_, w, lit_, foot=True):
    """a flat screen that looks towards -z of its own"""
    c_, s_ = np.cos(turn_), np.sin(turn_)
    soft("dark", x, y, z, hx + 0.01, hy + 0.01, 0.014, w, (0.03, 0.03, 0.032), turn_, 0.12, 7, 16)
    p_ = [(x + c_ * u * hx + s_ * 0.0155, y + v * hy, z + s_ * u * hx - c_ * 0.0155) for u, v in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]; v_ = w & lit_
    if v_.any(): add("screen", R([p_[1], p_[0], p_[3], p_[2]], v_), (1, 1, 1), dice.random(n)[v_], np.stack([np.stack([np.broadcast_to(a_ * hx / 0.3, n)[v_], np.broadcast_to(b__ * hy / 0.3, n)[v_]], -1) for a_, b__ in [(1, 0), (0, 0), (0, 1), (1, 1)]], 1))
    if foot: stick("dark", x - s_ * -0.02, y - hy - 0.12, z + c_ * 0.03, x - s_ * -0.02, y, z + c_ * 0.03, 0.018, w, (0.05, 0.05, 0.05)); soft("dark", x, y - hy - 0.125, z + c_ * 0.02, 0.13, 0.008, 0.09, w & fine_, (0.05, 0.05, 0.05), turn_, 0.3, 5, 16)
off_ = np.where(two, -0.31, 0.0); px, pz = at(off_, 0.17); screen(px, low + 1.06, pz, 0.30, 0.17, turn + np.where(two, 0.12, 0), desk, on_)
px, pz = at(0.33, 0.17); screen(px, low + 1.06, pz, 0.30, 0.17, turn - 0.16, two, on_)
px, pz = at(-0.02, -0.14); box("dark", px, low + 0.765, pz, 0.21, 0.009, 0.065, desk, (0.05, 0.05, 0.055), turn)
for k in range(5):
    for g in range(14): qx_, qz_ = at(-0.02 - 0.195 + 0.03 * g, -0.14 - 0.05 + 0.025 * k); box("paint", qx_, low + 0.777, qz_, 0.012, 0.004, 0.0098, desk & best_, (0.09, 0.09, 0.095), turn)
px, pz = at(0.28, -0.13); soft("dark", px, low + 0.768, pz, 0.03, 0.017, 0.05, desk & fine_, (0.05, 0.05, 0.05), turn, 0.8)
cup = [(0.0, 0.0), (0.036, 0.0), (0.04, 0.01), (0.041, 0.092), (0.037, 0.092), (0.035, 0.012), (0.0, 0.012)]
px, pz = at(0.5, -0.12); turned("paint", px, low + 0.754, pz, cup, desk & fine_ & (dice.random(n) < 0.7), bright_[dice.choice(6, n)])
for k in range(4): px, pz = at(-0.5 + 0.04 * dice.random(n), -0.1 + 0.05 * dice.random(n)); box("paint", px, low + 0.7555 + 0.0025 * k, pz, 0.105, 0.001, 0.148, desk & fine_ & (dice.random(n) < 0.6), (0.72, 0.72, 0.70), turn + (dice.random(n) - 0.5) * 0.5)
def office_chair(x, z, turn_, w, rgb):
    c_, s_ = np.cos(turn_), np.sin(turn_); w = w & see
    soft("cloth", x, low + 0.47, z, 0.24, 0.045, 0.23, w, rgb, turn_, 0.45)
    soft("cloth", x + s_ * 0.22, low + 0.86, z - c_ * 0.22, 0.215, 0.27, 0.035, w, rgb, turn_, 0.5)
    stick("dark", x + s_ * 0.24, low + 0.45, z - c_ * 0.24, x + s_ * 0.25, low + 0.75, z - c_ * 0.25, 0.018, w & fine_); stick("dark", x, low + 0.1, z, x, low + 0.44, z, 0.024, w)
    for k in range(5):
        a_ = turn_ + k * TAU / 5; ex_, ez_ = x + np.cos(a_) * 0.29, z + np.sin(a_) * 0.29
        stick("dark", x, low + 0.12, z, ex_, low + 0.075, ez_, 0.016, w & fine_); soft("dark", ex_, low + 0.03, ez_, 0.03, 0.03, 0.02, w & fine_, (0.02, 0.02, 0.02), a_, 0.9, 7, 12)
    for e in (-1, 1): soft("dark", x + c_ * e * 0.27, low + 0.67, z + s_ * e * 0.27, 0.03, 0.014, 0.13, w & fine_, (0.05, 0.05, 0.05), turn_, 0.5, 7, 14); stick("dark", x + c_ * e * 0.27, low + 0.46, z + s_ * e * 0.27, x + c_ * e * 0.27, low + 0.66, z + s_ * e * 0.27, 0.014, w & fine_)
busy = desk & (crowd.random(n) < np.where(office, 0.5, 0.55)) & (FIGURES is not None)  # somebody sits there, so the chair stands straight
chair_x, chair_z = at(0.05 + 0.2 * (dice.random(n) - 0.5), np.where(busy, -0.66, -0.62)); office_chair(chair_x, chair_z, turn + np.where(busy, 0.06, 1.6) * (dice.random(n) - 0.5), desk, np.where((dice.random(n) < 0.75)[:, None], (0.045, 0.045, 0.05), stuff))
# a table with chairs
def chair(x, z, turn_, w, rgb):
    c_, s_ = np.cos(turn_), np.sin(turn_); w = w & see
    soft("wood", x, low + 0.45, z, 0.20, 0.018, 0.20, w, rgb, turn_, 0.4, 7, 16); soft("wood", x + s_ * 0.19, low + 0.74, z - c_ * 0.19, 0.19, 0.12, 0.012, w, rgb, turn_, 0.4, 7, 16)
    for a_, b__ in [(-1, -1), (1, -1), (1, 1), (-1, 1)]: qx_, qz_ = x + c_ * a_ * 0.17 - s_ * b__ * 0.17, z + s_ * a_ * 0.17 + c_ * b__ * 0.17; stick("wood", qx_, low, qz_, qx_, low + np.where(b__ < 0, 0.78, 0.45), qz_, 0.014, w, rgb)
table = ((sort == 1) | (sort == 4) & (rd > 2.5)) & see; tx_, tz_ = mid_x + (dice.random(n) - 0.5) * 0.3, np.where(sort == 4, 0.85, rd * 0.5)
turned("wood", tx_, low, tz_, [(0.0, 0.745), (0.52, 0.745), (0.53, 0.735), (0.52, 0.715), (0.05, 0.70), (0.035, 0.6), (0.035, 0.06), (0.22, 0.03), (0.24, 0.0)], table, wood, 32, np.minimum(1.0, rd / 1.9))
for k in range(4): a_ = k * math.pi / 2 + 0.5 + 0.3 * dice.random(n); chair(tx_ + np.cos(a_) * 0.66, tz_ + np.sin(a_) * np.minimum(0.66, rd * 0.38), a_ + math.pi / 2 + math.pi, table & (dice.random(n) < 0.8), wood)
turned("paint", tx_ + 0.1, low + 0.745, tz_, [(0.0, 0.01), (0.08, 0.01), (0.15, 0.06), (0.155, 0.06), (0.09, 0.0)], table & fine_, bright_[dice.choice(6, n)])
# a sofa at the wall, or a cupboard with a television opposite of it
sofa = (sort == 2) & see; tv = sofa & (dice.random(n) < 0.35); sofa &= ~tv
sl = np.minimum(1.0, W_ / 2 - 0.2); cx2 = mid_x + (dice.random(n) - 0.5) * np.maximum(0, W_ - 2 * sl - 0.3); cz2 = rd - 0.47
soft("cloth", cx2, low + 0.24, cz2, sl, 0.12, 0.42, sofa, stuff, 0.0, 0.16); soft("cloth", cx2, low + 0.58, cz2 + 0.34, sl, 0.24, 0.10, sofa, stuff, 0.0, 0.22)
for e in (-1, 1): soft("cloth", cx2 + e * (sl - 0.09), low + 0.42, cz2, 0.09, 0.19, 0.42, sofa, stuff, 0.0, 0.25); soft("cloth", cx2 + e * (sl - 0.2) / 2, low + 0.42, cz2 - 0.06, (sl - 0.19) / 2, 0.075, 0.33, sofa, stuff * 1.06, 0.0, 0.3); soft("cloth", cx2 + e * (sl - 0.2) / 2, low + 0.66, cz2 + 0.2, (sl - 0.2) / 2, 0.18, 0.08, sofa, stuff * 1.04, 0.0, 0.42)
for e in (-1, 1): soft("cloth", cx2 + e * (sl - 0.34), low + 0.62, cz2 + 0.07, 0.19, 0.19, 0.07, sofa & fine_ & (dice.random(n) < 0.7), bright_[dice.choice(6, n)], e * 0.35, 0.5)
low_table = sofa & (rd > 2.3); soft("wood", cx2, low + 0.36, cz2 - 0.95, 0.45, 0.016, 0.26, low_table, wood, 0.0, 0.2, 7, 24)
for e, g in [(-1, -1), (1, -1), (1, 1), (-1, 1)]: stick("dark", cx2 + e * 0.38, low, cz2 - 0.95 + g * 0.2, cx2 + e * 0.38, low + 0.35, cz2 - 0.95 + g * 0.2, 0.014, low_table)
turned("paint", cx2 + 0.2, low + 0.376, cz2 - 0.95, cup, low_table & fine_, (0.6, 0.58, 0.54)); box("paint", cx2 - 0.15, low + 0.385, cz2 - 0.92, 0.11, 0.009, 0.15, low_table & fine_, bright_[dice.choice(6, n)][low_table & fine_], 0.3)
rug = (sofa | (sort == 3) & see) & (dice.random(n) < 0.75); box("cloth", mid_x, low + 0.008, rd * 0.5, W_ * 0.38, 0.008, rd * 0.34, rug, (bright_ * 0.6 + 0.1)[dice.choice(6, n)][rug])
box("wood", mid_x, low + 0.26, rd - 0.22, np.minimum(0.85, W_ * 0.4), 0.2, 0.2, tv, wood[tv], 0.0, True); screen(mid_x, low + 0.98, rd - 0.1, np.minimum(0.62, W_ * 0.3), np.minimum(0.35, W_ * 0.17), 0.0, tv, dice.random(n) < 0.6, False)
turned("paint", mid_x + np.minimum(0.72, W_ * 0.34), low + 0.46, rd - 0.22, [(0.0, 0.0), (0.06, 0.0), (0.085, 0.09), (0.05, 0.2), (0.03, 0.26), (0.04, 0.28)], tv, bright_[dice.choice(6, n)])
# a bed, seen from its side
bed = (sort == 3) & see; bl = np.minimum(1.02, W_ / 2 - 0.12); hd_ = np.where(dice.random(n) < 0.5, -1, 1); bz = rd - 0.78; white_ = np.where((dice.random(n) < 0.6)[:, None], (0.66, 0.65, 0.63), stuff * 1.2)
soft("wood", mid_x, low + 0.2, bz, bl, 0.1, 0.72, bed, wood, 0.0, 0.1); soft("cloth", mid_x, low + 0.40, bz, bl - 0.02, 0.11, 0.70, bed, (0.68, 0.67, 0.65), 0.0, 0.2); soft("cloth", mid_x - hd_ * 0.22, low + 0.49, bz, bl - 0.24, 0.075, 0.74, bed, white_, 0.0, 0.3)
box("wood", mid_x + hd_ * (bl + 0.02), low + 0.55, bz, 0.025, 0.45, 0.74, bed, wood[bed])
for e in (-1, 1): soft("cloth", mid_x + hd_ * (bl - 0.24), low + 0.57, bz + e * 0.35, 0.19, 0.075, 0.29, bed, (0.70, 0.69, 0.67), 0.0, 0.5)
# a kitchen: cupboards below and above, with a light between them, a fridge
cook = (sort == 4) & see; front_ = np.where((dice.random(n) < 0.6)[:, None], (0.60, 0.60, 0.58), np.array([(0.10, 0.16, 0.17), (0.30, 0.19, 0.10), (0.16, 0.20, 0.14), (0.05, 0.05, 0.055)])[dice.choice(4, n)]); fs = np.where(dice.random(n) < 0.5, -1, 1)
kw, kx = W_ / 2 - 0.34, mid_x - fs * 0.34
box("paint", kx, low + 0.47, rd - 0.3, kw, 0.40, 0.29, cook, front_[cook]); box("wood", kx, low + 0.89, rd - 0.31, kw, 0.02, 0.31, cook, wood[cook]); box("paint", kx, low + 1.78, rd - 0.17, kw, 0.34, 0.17, cook, front_[cook], under=True)
for k in range(1, 6): w = cook & fine_ & (2 * kw > 0.45 * k); box("dark", kx - kw + 0.45 * k, low + 0.47, rd - 0.593, 0.0025, 0.39, 0.002, w, (0.05, 0.05, 0.05)); box("dark", kx - kw + 0.45 * k, low + 1.78, rd - 0.343, 0.0025, 0.33, 0.002, w, (0.05, 0.05, 0.05)); box("steel", kx - kw + 0.45 * k - 0.05, low + 0.80, rd - 0.605, 0.006, 0.05, 0.006, w, (0.6, 0.6, 0.6))
add(light("rooms", KELVIN[1], 5.0), R([(kx - kw * 0.9, low + 1.435, rd - 0.10), (kx + kw * 0.9, low + 1.435, rd - 0.10), (kx + kw * 0.9, low + 1.435, rd - 0.13), (kx - kw * 0.9, low + 1.435, rd - 0.13)], cook))
soft("paint", mid_x + fs * (W_ / 2 - 0.33), low + 0.95, rd - 0.32, 0.30, 0.94, 0.31, cook, np.where((dice.random(n) < 0.6)[:, None], (0.66, 0.66, 0.66), (0.34, 0.35, 0.36)), 0.0, 0.07); box("dark", mid_x + fs * (W_ / 2 - 0.33), low + 1.22, rd - 0.632, 0.295, 0.004, 0.004, cook & fine_, (0.1, 0.1, 0.1))
for k in range(5): turned("paint" if k % 2 else "steel", kx - kw + 0.15 + (2 * kw - 0.3) * dice.random(n), low + 0.91, rd - 0.18 - 0.15 * dice.random(n), [cup, [(0.0, 0.0), (0.035, 0.0), (0.037, 0.16), (0.014, 0.22), (0.014, 0.28)], [(0.0, 0.0), (0.09, 0.0), (0.1, 0.02), (0.1, 0.13), (0.02, 0.15), (0.02, 0.17)], [(0.0, 0.0), (0.05, 0.0), (0.055, 0.16), (0.045, 0.17)], [(0.0, 0.0), (0.08, 0.0), (0.085, 0.2), (0.03, 0.22)]][k], cook & fine_ & (dice.random(n) < 0.6), bright_[dice.choice(6, n)] * 0.8 + 0.15)
# shelves: near the camera every book is a thing of its own, further away a picture of books
shelf = (np.isin(sort, (0, 1)) & (dice.random(n) < 0.45)) & see
sw, sh = np.minimum(1.6, (x1 - x0) * np.where(dice.random(n) < 0.4, 0.46, 0.27)), np.minimum(2.2, ceil_ - low - 0.25)
qx = np.where(dx > (x0 + x1) / 2, x0 + sw + 0.05, x1 - sw - 0.05)
v = shelf & ~best_
add("books", R([(qx - sw, low + 0.08, rd - 0.05), (qx + sw, low + 0.08, rd - 0.05), (qx + sw, low + sh, rd - 0.05), (qx - sw, low + sh, rd - 0.05)], v), wood[v], dice.random(n)[v], np.stack([np.stack([2 * sw[v] * p[0], sh[v] * p[1]], -1) for p in cu], 1))
for k in range(7):
    y = low + 0.08 + (sh - 0.08) * k / 6
    box("wood", qx, y, rd - 0.16, sw, 0.011, 0.14, shelf, wood[shelf], under=True)
for e in (-1, 1): box("wood", qx + e * sw, low + sh / 2, rd - 0.16, 0.011, sh / 2, 0.14, shelf, wood[shelf])
box("wood", qx, low + sh / 2, rd - 0.025, sw, sh / 2, 0.005, shelf & best_, (wood * 0.8)[shelf & best_])
made_ = []
covers = np.array([(0.45, 0.06, 0.04), (0.05, 0.12, 0.25), (0.50, 0.42, 0.30), (0.06, 0.16, 0.10), (0.03, 0.03, 0.035), (0.62, 0.60, 0.55), (0.55, 0.28, 0.05), (0.20, 0.09, 0.16), (0.10, 0.25, 0.30), (0.28, 0.16, 0.08)])
for i_ in np.flatnonzero(shelf & best_):
    own_ = np.random.default_rng(int(ident[L[i_]]) + 5); tall_ = (sh[i_] - 0.08) / 6
    for k in range(6):
        x_, y_ = qx[i_] - sw[i_] + 0.02, low[i_] + 0.08 + tall_ * k + 0.011; end_ = qx[i_] + sw[i_] - 0.02
        while x_ < end_ - 0.06:
            if own_.random() < 0.12:  # a gap, a pile that lies, or nothing at all
                gap_ = 0.1 + 0.22 * own_.random()
                if own_.random() < 0.55 and gap_ > 0.2 and x_ + gap_ < end_:
                    h_ = 0.0
                    for _ in range(own_.integers(2, 6)): t_ = 0.015 + 0.03 * own_.random(); made_.append((i_, x_ + gap_ / 2, y_ + h_ + t_ / 2, rd[i_] - 0.17, 0.10, t_ / 2, 0.075, own_.integers(10), 0.0, own_.random() * 0.3 - 0.15)); h_ += t_
                x_ += gap_; continue
            run_, t_, h_, c_ = own_.integers(1, 7), 0.014 + 0.036 * own_.random() ** 1.5, tall_ * (0.58 + 0.32 * own_.random()), own_.integers(10)
            same_ = own_.random() < 0.3
            for g in range(run_):
                if not same_: t_, h_, c_ = 0.014 + 0.036 * own_.random() ** 1.5, tall_ * (0.55 + 0.35 * own_.random()), own_.integers(10)
                if x_ + t_ > end_: break
                d_ = 0.07 + 0.045 * own_.random(); last_ = g == run_ - 1 and own_.random() < 0.3
                made_.append((i_, x_ + t_ / 2 + (0.02 if last_ else 0), y_ + h_ / 2, rd[i_] - 0.04 - d_, t_ / 2 - 0.0006, h_ / 2, d_, c_, -0.13 if last_ else (own_.random() - 0.5) * 0.02, 0.0)); x_ += t_ + (0.045 if last_ else 0)
if made_:
    m_ = np.array(made_); c_ = covers[m_[:, 7].astype(int)] * (0.7 + 0.6 * luck(m_[:, 0], *m_[:, 1:4].T))[:, None]
    things("cover", m_[:, 0].astype(int), *m_[:, 1:7].T, c_, m_[:, 9], m_[:, 8])
    page_ = m_.copy(); page_[:, 4] *= 0.86; page_[:, 5] *= 0.965; page_[:, 6] *= 0.97; things("paint", page_[:, 0].astype(int), page_[:, 1], page_[:, 2] + 0.006, page_[:, 3], *page_[:, 4:7].T, (0.6, 0.56, 0.47), page_[:, 9], page_[:, 8])
# pictures, a door, a clock
free_ = see & ~shelf & ~cook & ~tv
art = free_ & (dice.random(n) < 0.6)
ax, aw, ah = x0 + (x1 - x0) * (0.3 + 0.4 * dice.random(n)), 0.25 + 0.3 * dice.random(n), 0.2 + 0.3 * dice.random(n)
box("dark", ax, low + 1.62, rd - 0.015, aw + 0.02, ah + 0.02, 0.014, art); box("paint", ax, low + 1.62, rd - 0.0295, aw, ah, 0.0008, art, (0.66, 0.65, 0.62))
add("print", R([(ax - aw * 0.8, low + 1.62 - ah * 0.8, rd - 0.0315), (ax + aw * 0.8, low + 1.62 - ah * 0.8, rd - 0.0315), (ax + aw * 0.8, low + 1.62 + ah * 0.8, rd - 0.0315), (ax - aw * 0.8, low + 1.62 + ah * 0.8, rd - 0.0315)], art), (0.15 + 0.6 * dice.random((n, 3)) ** 1.5)[art], dice.random(n)[art], np.stack([np.stack([aw[art] * p[0] * 2, ah[art] * p[1] * 2], -1) for p in cu], 1))
door = free_ & ~bed & ~sofa & (dice.random(n) < 0.35); ox = np.where(ax > mid_x, x0 + 0.55, x1 - 0.55)
box("paint", ox, low + 1.04, rd - 0.012, 0.50, 1.07, 0.012, door, (0.55, 0.55, 0.53)); box("wood", ox, low + 1.02, rd - 0.03, 0.43, 1.02, 0.012, door, wood[door]); soft("steel", ox + 0.36, low + 1.0, rd - 0.075, 0.055, 0.01, 0.01, door & fine_, (0.5, 0.5, 0.5), 0.0, 0.6, 7, 12)
rooms_with_people()
# plants: a pot, stems, and leaves that bend under their own weight
green = see & (dice.random(n) < 0.24)
gx, gz = np.where(dice.random(n) < 0.5, x0 + 0.33, x1 - 0.33), np.minimum(0.4, rd * 0.4) + dice.random(n) * np.maximum(0, rd - 1.1)
on_sill = see & (H0[L] > 0.1) & (dice.random(n) < 0.14)
def plant(x, y, z, w, size, seed_):
    turned("paint", x, y, z, [(0.0, 0.0), (0.10, 0.0), (0.14, 0.24), (0.15, 0.25), (0.135, 0.26), (0.125, 0.22), (0.0, 0.22)], w, np.array([(0.5, 0.42, 0.36), (0.6, 0.6, 0.58), (0.35, 0.17, 0.10), (0.07, 0.07, 0.075)])[dice.choice(4, n)], 20, size)
    palm = dice.random(n) < 0.45; i_ = np.flatnonzero(w)
    if not len(i_): return
    many_ = 64 if fine_[i_].any() else 24
    t_ = np.linspace(0, 1, 5); width_ = np.array([0.12, 0.85, 1.0, 0.62, 0.03])
    for k in range(many_):
        a_, up_, l_ = luck(i_, seed_, k, 1) * TAU, luck(i_, seed_, k, 2), (0.22 + 0.2 * luck(i_, seed_, k, 3))
        p_ = palm[i_]; h_ = np.where(p_, 0.95 + 0.35 * up_, 0.30 + 0.95 * up_ ** 0.8); l_ = np.where(p_, l_ * 1.9, l_); wide_ = np.where(p_, 0.016, 0.055 + 0.05 * luck(i_, seed_, k, 4)); e_ = np.where(p_, 1.25 - 1.5 * luck(i_, seed_, k, 5), 0.5 - 1.1 * luck(i_, seed_, k, 6)); reach2 = np.where(p_, 0.03, 0.05 + 0.10 * luck(i_, seed_, k, 7))
        out2 = reach2[:, None] + l_[:, None] * t_ * np.cos(e_)[:, None]; rise = h_[:, None] + l_[:, None] * (np.sin(e_)[:, None] * t_ - 0.62 * t_**2)
        c_, s_ = np.cos(a_)[:, None], np.sin(a_)[:, None]; side2 = wide_[:, None] * width_; z2 = of(size, i_)
        X_ = np.concatenate([c_ * out2 - s_ * side2, c_ * out2, c_ * out2 + s_ * side2], 1) * z2; Y_ = np.concatenate([rise + 0.25 * side2, rise - 0.1 * side2, rise + 0.25 * side2], 1) * z2; Z_ = np.concatenate([s_ * out2 + c_ * side2, s_ * out2, s_ * out2 - c_ * side2], 1) * z2
        f_ = np.concatenate([[(j, j + 1, j + 6, j + 5), (j + 5, j + 6, j + 11, j + 10)] for j in range(4)])
        skin_of("leaf", in_room(i_, of(x, i_) + X_, of(y, i_) + Y_, of(z, i_) + Z_), f_, np.array([(0.045, 0.12, 0.03)]) * (0.7 + 0.6 * luck(i_, seed_, k, 8))[:, None], luck(i_, seed_, k, 9))
        if k % 8 == 0: stick("leaf", x, y + 0.2 * size, z, x + np.zeros(n), y + np.where(palm, 1.0, 0.9) * size, z + 0.02, 0.008, w, (0.10, 0.07, 0.03), 5)
plant(gx, low, gz, green, 0.8 + 0.35 * dice.random(n), 0); plant(x0 + 0.4 + (W_ - 0.8) * dice.random(n), np.zeros(n) + 0.01, np.full(n, 0.16), on_sill & fine_, np.full(n, 0.34), 1)
# blinds and curtains: three in ten come down a part of the way, one in ten is a drawn curtain
r = dice.random(n)
r = np.where(see, r, 1.0)
half = r < 0.3
y = np.maximum(rh * (1 - 0.2 - 0.5 * dice.random(n)), 0.2)
add("blind", R([(-0.02, y, 0.07), (rw + 0.02, y, 0.07), (rw + 0.02, rh + 0.03, 0.07), (-0.02, rh + 0.03, 0.07)], half), (0.62, 0.60, 0.55))
def drape(a, z, w, rgb):
    """cloth in folds from a[0] to a[1]: flat strips far away, and near the camera one soft sheet whose folds open towards the floor"""
    k = 40; wave = dice.random((3, n)) * TAU  # no two curtains fall the same way
    w = np.broadcast_to(w, n); far_, i_ = w & ~fine_, np.flatnonzero(w & fine_); rgb = np.broadcast_to(rgb, (int(w.sum()), 3)); which = np.cumsum(w) - 1
    for i in range(k) if far_.any() else []:
        f = lambda i: (a[0] + (a[1] - a[0]) * i / k, 0.045 * np.sin(i * 1.55 + 1.3 * np.sin(i * 0.31 + wave[0]) + wave[1]) + 0.02 * np.sin(i * 0.47 + wave[2]))
        (xa, za), (xb, zb) = f(i), f(i + 1)
        add("curtain", R([(xa, low + 0.03, z + za), (xb, low + 0.03, z + zb), (xb, rh + 0.05, z + zb), (xa, rh + 0.05, z + za)], far_), rgb[which[far_]])
    for group in np.array_split(i_, max(1, len(i_) // 64 + 1)) if len(i_) else []:
        rows_, cols_ = 12, 200; t_, s_ = (v_.ravel()[None] for v_ in np.meshgrid(np.linspace(0, 1, rows_), np.linspace(0, 1, cols_), indexing="ij")); w0, w1, w2 = (wave[e][group][:, None] for e in range(3))
        open_, turn_ = 0.55 + 0.6 * t_, s_ * k * 1.25 + 1.3 * np.sin(s_ * k * 0.31 + w0) + w1 + 0.55 * t_ * np.sin(s_ * 9 + w2)  # t: 0 at the rail, 1 at the floor
        wide_ = of(a[1], group) - of(a[0], group); x_ = of(a[0], group) + wide_ * s_ + 0.012 * open_ * np.sin(2 * turn_)
        y_ = of(rh, group) + 0.05 - t_ * (of(rh, group) + 0.02 - of(low, group)); z_ = z + open_ * (0.042 * np.sin(turn_) + 0.010 * np.sin(2.7 * turn_ + w2)) + 0.018 * np.sin(s_ * k * 0.47 + w2)
        skin_of("curtain", in_room(group, x_, y_, z_), grid(rows_, cols_, closed=False), rgb[which[group]], luck(group, of(a[0], group), z))
tint = np.array([(0.66, 0.62, 0.54), (0.64, 0.64, 0.64), (0.56, 0.38, 0.30), (0.42, 0.49, 0.54), (0.60, 0.53, 0.41)])[dice.choice(5, n)]  # seen from the side light comes through three folds of it, so the cloth is light and thin: a curtain in a lit window has to glow
full, part = (r >= 0.3) & (r < 0.4), (r >= 0.4) & (r < 0.62)
drape((np.full(n, -0.1), rw + 0.1), 0.14, full, tint[full])
drape((np.full(n, -0.15), rw * (0.10 + 0.16 * dice.random(n))), 0.14, part, tint[part]); drape((rw * (0.9 - 0.16 * dice.random(n)), rw + 0.15), 0.14, part, tint[part])
# the corner windows without a room of their own: a drawn curtain with the lamp behind it
C = np.flatnonzero(lit & loses)
if len(C):
    nc, day_c = len(C), np.maximum(day[b[C]], 0)
    warm_c = np.where(dice.random(nc) < 0.68, warm_house[day_c], dice.choice(6, nc, p=[0.36, 0.30, 0.18, 0.10, 0.045, 0.015]))
    glow_c = np.clip(0.9 * np.exp(0.5 * dice.standard_normal(nc)), 0.3, 2.5)[:, None] * KELVIN[warm_c] * np.array([(0.95, 0.90, 0.80), (0.95, 0.95, 0.95), (0.95, 0.72, 0.58), (0.72, 0.85, 0.95)])[dice.choice(4, nc, p=[0.4, 0.3, 0.15, 0.15])]
    near_lamp = 0.25 + 0.5 * dice.random(nc); wave = dice.random((3, nc)) * TAU; of_k = np.zeros((3, K)); of_k[:, C] = wave
    close_ = np.where(FACING, FINE, 0.0)[C] > 9; tint_c = glow_c
    for who, k in [(~close_, 44), (close_, 264)]:
        if not who.any(): continue
        Cw = C[who]; phase = lambda i, w_: i * 1.25 + 1.5 * np.sin(i * 0.23 + w_[0]) + w_[1]
        deep = lambda i, w_: 0.075 + 0.03 * np.sin(phase(i, w_)) + 0.015 * np.sin(i * 0.41 + w_[2])
        for j in range(k):
            i0, i1 = j * 44 / k, (j + 1) * 44 / k; xa, xb = G0 + (G1 - G0) * j / k, G0 + (G1 - G0) * (j + 1) / k; f = lambda i: DEEP + deep(i, of_k) * M
            wave_w = wave[:, who]; lean = (deep(i1, wave_w) - deep(i0, wave_w)) / (2.4 / k); edge_on = np.exp(-1.9 * (np.sqrt(1 + lean**2) - 1))  # the way through the cloth gets longer
            middle = 1 - 0.3 * np.exp(-(((i0 + i1) / 2 - 22) / 0.45) ** 2)  # two halves that meet in the middle
            fold = ((0.30 + 0.70 * edge_on) * (1 + 0.16 * np.tanh(lean * 1.5)) * middle * (0.97 + 0.03 * np.sin(i0 * 7.1 + wave_w[2])))[:, None]
            add("glowcloth", Q([(xa, H0, f(i0)), (xb, H0, f(i1)), (xb, H1, f(i1)), (xa, H1, f(i0))], Cw), tint_c[who] * fold, near_lamp[who], np.stack([np.stack([np.full(len(Cw), (j + e) / k), np.full(len(Cw), v_)], -1) for e, v_ in [(0, 0), (1, 0), (1, 1), (0, 1)]], 1))
# what is not lit: a dark room, sometimes with a blind
D = np.flatnonzero(~lit & loses)
add("dusk", flat(G0, H0, G1, H1, DEEP + 0.06 * M, D), (0.05, 0.05, 0.052))
D = np.flatnonzero(~lit & ~loses)
back_ = np.minimum(1.4, deepest - 0.25)
# an unlit room gives way to every lit one of its floor: its back would stand in the light of a contribution
by_floor = np.argsort(floor_id, kind="stable"); floor_d = b[D] * 1000 + cj[D]; from_, to_ = (np.searchsorted(floor_id[by_floor], floor_d, side_) for side_ in ("left", "right")); many_ = to_ - from_
pair_d = np.repeat(np.arange(len(D)), many_); pair_l = by_floor[np.repeat(from_ - np.concatenate([[0], np.cumsum(many_)[:-1]]), many_) + np.arange(many_.sum())]
spots_ = [(x_, z_) for x_ in (0.02, 0.26, 0.5, 0.74, 0.98) for z_ in (0.03, 0.35, 0.65, 0.98)]; round_it = [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]
lit_at = lambda where: R([(x0 + (x1 - x0) * x_, low, rd * z_) for x_, z_ in where])[..., :2]
dark_at = lambda where: Q([(G0 + (G1 - G0) * x_, 0.5, DEEP + back_ * M * z_) for x_, z_ in where], D)[..., :2]
def within(quads, points):
    """is one of the points inside its four corners"""
    e_ = np.roll(quads, -1, 1) - quads; t_ = e_[:, None, :, 0] * (points[:, :, None, 1] - quads[:, None, :, 1]) - e_[:, None, :, 1] * (points[:, :, None, 0] - quads[:, None, :, 0])
    return ((t_ > 1e-9).all(-1) | (t_ < -1e-9).all(-1)).any(-1)
lit_round, lit_spots = lit_at(round_it), lit_at(spots_); first_bad = None
mid_l, mid_d = lit_round.mean(1), dark_at(round_it).mean(1); wide_l, wide_d = np.linalg.norm(lit_round - mid_l[:, None], axis=2).max(1), np.linalg.norm(dark_at(round_it) - mid_d[:, None], axis=2).max(1)
close_by = np.linalg.norm(mid_l[pair_l] - mid_d[pair_d], axis=1) < wide_l[pair_l] + wide_d[pair_d] + 1e-6; pair_d, pair_l = pair_d[close_by], pair_l[close_by]
for _ in range(16):
    dark_round, dark_spots = dark_at(round_it), dark_at(spots_)
    bad_ = np.concatenate([within(lit_round[pair_l[i_ : i_ + 200000]], dark_spots[pair_d[i_ : i_ + 200000]]) | within(dark_round[pair_d[i_ : i_ + 200000]], lit_spots[pair_l[i_ : i_ + 200000]]) for i_ in range(0, len(pair_d), 200000)]) if len(pair_d) else np.zeros(0, bool)
    if first_bad is None: first_bad = len(np.unique(pair_d[bad_]))
    if not bad_.any(): break
    who_ = D[np.unique(pair_d[bad_])]; back_[who_] = np.where(back_[who_] * 0.72 < 0.07, 0.03, back_[who_] * 0.72); again = np.isin(pair_d, np.unique(pair_d[bad_])); pair_d, pair_l = pair_d[again], pair_l[again]
say("unlit rooms that stood in lit ones:", first_bad, "of", len(D), "; still:", int(bad_.sum()), "; now flat:", int((back_[D] < 0.05).sum()))
back_ = back_ * M
add("dusk", flat(G0, H0, G1, H1, DEEP + back_, D), (0.16, 0.15, 0.14))
for pts in ([(G0, H0, DEEP), (G1, H0, DEEP), (G1, H0, DEEP + back_), (G0, H0, DEEP + back_)], [(G0, H0, DEEP), (G0, H0, DEEP + back_), (G0, H1, DEEP + back_), (G0, H1, DEEP)], [(G1, H0, DEEP + back_), (G1, H0, DEEP), (G1, H1, DEEP), (G1, H1, DEEP + back_)]):
    add("dusk", Q(pts, D), (0.16, 0.15, 0.14))
q = ~lit & ~loses & (dice.random(K) < 0.45)
add("blind", flat(G0, H1 - (H1 - H0) * (0.15 + 0.85 * dice.random(K)), G1, H1, DEEP + 0.07 * M, q), (0.45, 0.44, 0.42))
say("rooms")

# ---- everything else that stands in the city ----
exec(compile(open(f"{HERE}/ground.py").read(), "ground.py", "exec"))
exec(compile(open(f"{HERE}/rim.py").read(), "rim.py", "exec"))
exec(compile(open(f"{HERE}/walls.py").read(), "walls.py", "exec"))
exec(compile(open(f"{HERE}/hull.py").read(), "hull.py", "exec"))
exec(compile(open(f"{HERE}/gates.py").read(), "gates.py", "exec"))
exec(compile(open(f"{HERE}/crane.py").read(), "crane.py", "exec"))
exec(compile(open(f"{HERE}/deck.py").read(), "deck.py", "exec"))
exec(compile(open(f"{HERE}/pads.py").read(), "pads.py", "exec"))
exec(compile(open(f"{HERE}/street.py").read(), "street.py", "exec"))
exec(compile(open(f"{HERE}/garden.py").read(), "garden.py", "exec"))
size = np.maximum(np.maximum(A["HX"], A["HY"]), A["HZ"])
q = np.flatnonzero((kind == METAL) & ~SLIM & ~OURS)
tone = dice.random(len(q))
grey = np.array([(0.07, 0.072, 0.08), (0.16, 0.16, 0.165), (0.30, 0.29, 0.275), (0.11, 0.085, 0.07)])[dice.choice(4, len(q), p=[0.4, 0.3, 0.2, 0.1])]
thin = np.minimum(np.minimum(A["HX"], A["HY"]), A["HZ"])[q] < 0.05
on_tower = (day[q] >= 0) & (size[q] > 0.5)
grey[on_tower] = skin(q[on_tower]) * 1.1
prisms(q[thin], "steel", grey[thin], tone[thin]); plant_ = ~thin & (day[q] < 0) & (size[q] < 12)  # tanks, ducts and boxes of the works below are welded, not built from slabs
prisms(q[plant_], "welded", grey[plant_], tone[plant_]); prisms(q[~thin & ~plant_], "clad", grey[~thin & ~plant_], tone[~thin & ~plant_])
for k, name, rgb in [(LAWN, "grass", (0.03, 0.06, 0.02)), (WATER, "water", (0.01, 0.015, 0.018))]:
    prisms(np.flatnonzero(kind == k), name, rgb)
q = np.flatnonzero((kind == HULL) & (A["LEVEL"] > 0) & ~OURS); prisms(q, "hull", (0.10, 0.10, 0.105))
streets_with_people()
q = np.flatnonzero((kind == FOLK) & ~OURS & ~(WHOLE & (FIGURES is not None))); prisms(q, "cloth", np.clip(HUE[q] * 0.45 + 0.03, 0.02, 0.5))
# strips of light are thinner than in the drawing and brighter for it
q = np.flatnonzero((kind == LIGHT) & ~OURS | ((kind == HULL) & (A["LEVEL"] == 0)))
flat_ = (A["HZ"][q] < 0.16) & (A["HX"][q] > 0.5)
small = size[q] < 0.35
power = np.where(kind[q] == HULL, 0.6, A["POWER"][q])
colour = np.where((kind[q] == HULL)[:, None], (0.12, 0.6, 1.0), HUE[q]) * 0.8 + 0.2
for w, group, sz, gain in [(flat_ & ~small, "neon", (1, 1, 0.28), 2.6), (~flat_ & ~small, "neon", (0.5, 0.5, 1), 2.2), (small, "lamps", (1, 1, 1), 1.8)]:
    keep = bags; bags = {}
    for c in np.unique(np.round(np.column_stack([colour[w] * 5, np.log2(power[w] * gain) * 2])), axis=0):
        v = w & (np.round(np.column_stack([colour * 5, np.log2(np.maximum(power, 1e-6) * gain) * 2])) == c).all(1)
        prisms(q[v], light(group, c[:3] / 5, 2 ** (c[3] / 2)), (1, 1, 1), size=sz, caps=group != "neon" or sz[0] < 1)
    for k, v in bags.items(): keep.setdefault(k, []).extend(v)
    bags = keep
prisms(q[flat_ & ~small], "clad", (0.10, 0.10, 0.105), size=(0.985, 0.985, 0.9))  # the light runs around the edge, the plate itself is dark
# the lips of the terraces and the rim: under the edge runs a channel with short lamps in it. One sees a thin line; most of the light goes down along the wall
def washed(r, z, n, on, colour, power):
    a = TAU * np.arange(n + 1) / n; gap_ = TAU / n * 0.03; a0, a1 = a[:-1] + gap_, a[1:] - gap_; q_ = lambda *c_: np.stack([at_ring(np.full(n, r_), a_, z_) for r_, a_, z_ in c_], 1)[on]
    glow(q_((r + 0.049, a0, z - 0.066), (r + 0.049, a1, z - 0.066), (r + 0.049, a1, z - 0.052), (r + 0.049, a0, z - 0.052)), "neon", colour, power * 1.1)
    glow(q_((r + 0.012, a0, z - 0.067), (r + 0.012, a1, z - 0.067), (r + 0.046, a1, z - 0.067), (r + 0.046, a0, z - 0.067)), "neon", colour, power * 1.5)
    add("steel", strip_of(r + 0.0485, z - 0.070, r + 0.0485, z - 0.030, 0, TAU, 720)[0][dry(r, (np.arange(720) + 0.5) / 720 * TAU, 1.3)], (0.10, 0.10, 0.105)); add("steel", strip_of(r, z - 0.050, r + 0.0485, z - 0.050, 0, TAU, 720)[0][dry(r, (np.arange(720) + 0.5) / 720 * TAU, 1.3)], (0.30, 0.30, 0.30))
turnover = A["around"].reshape(720, 7)
for q in np.flatnonzero(kind == TERRACE):
    r, z, m = A["HX"][q] + 0.02, A["Z"][q] + A["HZ"][q], int(A["HX"][q] * TAU / 1.1)
    a = (np.arange(m) + 0.5) / m * TAU
    h = turnover[(a / TAU * 720).astype(int) % 720]
    on = (dice.random(m) > 0.06) & dry(r, a, 1.3)
    washed(A["HX"][q], z, m, on, h[on, :3] * 0.85 + 0.15, 7 * (0.7 + 0.5 * dice.random(on.sum())))
a = (np.arange(560) + 0.5) / 560 * TAU; on = (dice.random(560) > 0.05) & dry(100.0, a, 1.3)
washed(100.0, 0.0, 560, on, np.broadcast_to((0.45, 0.88, 1.0), (int(on.sum()), 3)), 8 * (0.7 + 0.5 * dice.random(on.sum())))
c, a = strip_of(100.02, -4.955, 100.02, -4.932, 0, TAU, 560); glow(c[::2], "neon", (1.0, 0.35, 0.15), 3.5)
for r0, r1, s in [(27.5, 27.7, 5), (16.3, 16.5, 5), (0.01, 2.2, 7)]: glow(strip_of(r1, 24.03, r0, 24.03, 0, TAU, 240)[0], "neon", (0.4, 0.88, 1.0), s)
for q in np.flatnonzero(kind == PAD):
    for r0, r1, c, s in [(5.17, 5.20, (1, 0.66, 0.3), 9), (2.95, 2.97, (0.9, 0.95, 1), 7)]:
        g = strip_of(r1, 0.006, r0, 0.006, 0, TAU, 144)[0][np.arange(144) % 6 < 5]; glow(g + np.array([A["X"][q], A["Y"][q], A["Z"][q] + A["HZ"][q]]), "neon", c, s)
# ---- the stream, where one year ends and the other begins: water that runs over the terraces and falls over the edge, with lamps behind it ----
GATE = -math.pi / 2 - 3 * TAU / 54 / 7
along_, across2 = np.array([math.cos(GATE), math.sin(GATE), 0.0]), np.array([-math.sin(GATE), math.cos(GATE), 0.0])
flow = lambda r, side, z: np.asarray(r, float)[..., None] * along_ + np.asarray(side, float)[..., None] * across2 + np.asarray(z, float)[..., None] * up
def waves(x, y, seed_, n_=9):
    """a height that rolls: sines in many directions, the small ones small"""
    own_ = np.random.default_rng(seed_); h = np.zeros(np.broadcast(x, y).shape)
    for k_ in range(n_):
        f_, a_ = 1.4 * 1.55**k_, own_.random() * 2.4 - 1.2; h += np.sin(x * f_ * math.cos(a_) * 0.55 + y * f_ * math.sin(a_) * 1.6 + own_.random() * 9 + 1.2 * np.sin(y * f_ * 0.6 + k_)) / 1.45**k_
    return h / 2.4
GRAVITY = 9.81 / 2.9
def falls(r0, z0, deep, many, wide_, blur, spread, seed_, far_out=1.0):
    """drops that fall from a lip: each a short stroke, as long as it gets while the shutter is open"""
    own_ = np.random.default_rng(seed_)
    bundle = max(12, many // 90); bs, bt, bw, bv = (own_.random(bundle) * 2 - 1) * wide_, own_.random(bundle), 0.03 + 0.11 * own_.random(bundle) ** 2, 0.7 + 0.5 * own_.random(bundle)  # water falls in bundles, not drop by drop
    i_ = own_.integers(bundle, size=many); long_ = math.sqrt(2 * deep / GRAVITY)
    loose = own_.random(many) < 0.22; t_ = np.where(loose, own_.random(many), np.clip(bt[i_] + 0.11 * own_.standard_normal(many), 0, 1)) * long_
    u_ = t_ / long_; fan = 1 + spread * u_**1.3
    s_ = np.where(loose, (own_.random(many) * 2 - 1) * wide_ * 1.02, bs[i_] + bw[i_] * own_.standard_normal(many)) * fan
    drag = 1 / (1 + 0.16 * t_)  # the air holds the small ones back
    r_ = r0 + far_out * bv[i_] * 0.75 * t_ * drag + 0.10 * far_out * own_.standard_normal(many) * (0.3 + u_ * (1 + spread)); z_ = z0 - 0.5 * GRAVITY * t_**2 * drag ** 0.7
    speed = GRAVITY * t_ * drag + 0.25
    a_ = flow(r_, s_, z_); b__ = a_ + up * (speed * blur * (0.6 + 0.8 * own_.random(many)))[:, None] - along_ * 0.02
    thick_ = (0.0016 + 0.0065 * own_.random(many) ** 4) * (1 + 0.5 * u_)
    keep_ = z_ > z0 - deep - 1
    rods("drops", a_[keep_], b__[keep_], thick_[keep_] * 0.35, thick_[keep_], rgb=(0.86, 0.90, 0.92), n=5, tone=own_.random(int(keep_.sum())))
def veils(r0, z0, deep, wide_, spread, layers_, seed_, far_out=1.0):
    """falling water as a camera sees it: thin sheets one behind the other, each torn into fine streaks by its material"""
    own_ = np.random.default_rng(seed_); long_ = math.sqrt(2 * deep / GRAVITY); rows_, cols_ = 80, 40; u_, v_ = np.meshgrid(np.linspace(0, 1, rows_), np.linspace(-1, 1, cols_), indexing="ij"); f_ = grid(rows_, cols_, closed=False)
    for k_ in range(layers_):
        t_ = u_ * long_; drag = 1 / (1 + 0.16 * t_); a_ = own_.random(4); wave_ = 0.050 * np.sin(v_ * (3 + 4 * a_[0]) + 6 * a_[1]) + 0.028 * np.sin(v_ * (9 + 8 * a_[2]) + 6 * a_[3] + 2 * u_)
        r_ = r0 + far_out * (0.70 + 0.45 * (k_ + own_.random()) / layers_) * 0.75 * t_ * drag + far_out * wave_ * (0.25 + 1.5 * u_); s_ = v_ * wide_ * (1 + spread * u_**1.3) * (1 + 0.03 * np.sin(5 * u_ + k_)); z_ = z0 - 0.5 * GRAVITY * t_**2 * drag**0.7
        p_ = flow(r_, s_, z_).reshape(-1, 3); there_ = (1 - np.abs(v_) ** 5) * (1 - 0.5 * u_ * min(1, spread)); rgb_ = np.repeat(there_.ravel()[f_].mean(1)[:, None], 3, 1)
        smooth.setdefault("veil", []).append((p_.astype(np.float32), f_.astype(np.int32), rgb_.astype(np.float32), np.full(len(f_), (k_ + 0.5) / layers_ + seed_ * 0.01, np.float32)))
level_ = lambda r: 0.0 if r >= 86 else math.ceil((86 - r) / 8 - 1e-6) * 3.0
edges_ = [27.0, *[30.0 + 8 * k_ for k_ in range(8)], 100.0]
for k_, (ra, rb) in enumerate(zip(edges_[:-1], edges_[1:])):
    z_ = level_(ra + 0.01); nx_, ny_ = int((rb - ra) * 11), 30
    x_, y_ = np.meshgrid(np.linspace(ra - 0.05, rb + 0.12, nx_), np.linspace(-1.12, 1.12, ny_), indexing="ij")
    WET = -0.13  # the water stands this far below the ground
    h_ = waves(x_, y_, 40 + k_); calm = 1 - np.abs(y_ / 1.12) ** 6
    skin_of("rapid", flow(x_, y_ * (1 + 0.03 * np.sin(x_ * 2.3)), z_ + WET + 0.045 * h_ * calm - 0.35 * np.clip(x_ - rb + 0.06, 0, 1)).reshape(1, -1, 3), grid(nx_, ny_, closed=False), (0.5, 0.5, 0.5), 0.5)
    low_ = level_(rb + 0.01) if rb < 99 else -66.0; deep = z_ - low_
    if deep < 0.5: continue
    last_ = rb > 99
    far_out = 1.0 if last_ else 0.42  # in the city it slides down close to the wall, at the rim it falls free
    veils(rb + 0.06, z_ + WET, deep, 1.06, 1.5 if last_ else 0.06, 9 if last_ else 6, 60 + k_, far_out); falls(rb + 0.08, z_ + WET, deep, 46000 if last_ else 7000, 1.05, 0.05, 1.7 if last_ else 0.12, 60 + k_, far_out)
    # a slot of light in the wall behind it, right under the lip: further down the water is too far from the wall to hide it
    z2 = z_ - 0.42; p_ = flow(np.full(4, rb + 0.032), 0.93 * np.array([-1, 1, 1, -1]), z2 + np.array([-0.022, -0.022, 0.022, 0.022])); glow(p_[None], "lamps", (0.55, 0.90, 1.0), 36 if last_ else 13)
    if not last_:  # and one under the water where it lands
        p_ = flow(np.array([rb + 0.09, rb + 0.14, rb + 0.14, rb + 0.09]), 0.95 * np.array([-1, -1, 1, 1]), np.full(4, low_ + WET + 0.10)); glow(p_[None], "lamps", (0.55, 0.90, 1.0), 9)
    if not last_:  # foam where it lands
        own_ = np.random.default_rng(130 + k_); m_ = 9000; d_ = own_.random(m_); a_ = flow(rb + 0.36 + 0.13 * np.clip(own_.standard_normal(m_), -2, 2), (own_.random(m_) * 2 - 1) * 1.07, low_ + WET + 0.02 + 0.30 * own_.random(m_) ** 2.5); rods("drops", a_, a_ + own_.standard_normal((m_, 3)) * 0.06 + up * 0.03, 0.0025 + 0.008 * d_, 0.002, rgb=(0.86, 0.90, 0.92), n=5)
say("the stream")
# signs: each letter a small lit plate
at_, all_ = plan["atlas"], plan["atlas"]["all"]
q = np.flatnonzero((kind == SIGN) & (A["LEVEL"] == 1))
one = lambda b_, f, u, v, off: world(b_, *((lambda a: ((np.cos(a) - np.sin(a) * u) * (A["HX"][b_] + off * abs(math.cos(f * math.pi / 2))), (np.sin(a) + np.cos(a) * u) * (A["HY"][b_] + off * abs(math.sin(f * math.pi / 2)))))(f * math.pi / 2)), A["Z"][b_] + v * A["HZ"][b_])
prisms(np.flatnonzero((kind == SIGN) & (A["LEVEL"] == 0)), "dark", (0.03, 0.03, 0.035))
LETTERS = []  # which one, its field in the world, its colour, where outside is
def letters(b_, f, row, count):
    c = A["marks"][A["SIGN"][b_] + row].astype(float)
    v1_, v0_ = 1 - 2 * row / count, 1 - 2 * (row + 1) / count
    field = np.stack([one(b_, f, 1, v0_, 0.006), one(b_, f, -1, v0_, 0.006), one(b_, f, -1, v1_, 0.006), one(b_, f, 1, v1_, 0.006)], 1); far = field.mean(1) - np.stack([A["X"][b_], A["Y"][b_], A["Z"][b_]], -1)
    side_ = np.cross(field[:, 1] - field[:, 0], field[:, 3] - field[:, 0]); side_ *= np.sign((side_ * far).sum(1))[:, None]
    LETTERS.append((c.astype(int), field, HUE[b_] * 0.6 + 0.4, side_ / np.maximum(np.linalg.norm(side_, axis=1), 1e-9)[:, None]))
letters(q, 1, np.zeros(len(q), int), 1)
q = np.flatnonzero((kind == SIGN) & (A["LEVEL"] == 0))
for q_, n_ in [(x, A["ROWS"][x]) for x in q]:
    r_ = np.arange(n_)
    for f in (0, 2): letters(np.full(n_, q_), f, r_, n_)
ring = lambda c, a, v0, v1: (c, np.stack([np.stack([a0 / TAU, np.full_like(a0, v)], -1) for a0, v in [(a - TAU / 1440, v0), (a + TAU / 1440, v0), (a + TAU / 1440, v1), (a - TAU / 1440, v1)]], 1))
c, a = strip_of(99.2, 0.015, 95.2, 0.015, 0, TAU); c, uv = ring(c, a, 0.0, 1.0); over_ = dry(97.2, a, 1.75); c, uv, a = c[over_], uv[over_], a[over_]; add("months", c, turnover[(a / TAU * 720).astype(int) % 720, :3] * 0.5 + 0.5, uv=uv)
say("city,", len(lamps), "kinds of light")

# ---- letters with a depth: Inter (SIL Open Font License), cut into triangles by letters.py, because Blender's own filler loses the lower half of a B ----
GLYPHS = np.load(f"{HERE}/letters.npz"); CAP = float(GLYPHS["capital"])  # height of a capital in parts of the size
GLYPH_AT = {chr(c): k for k, c in enumerate(GLYPHS["code"])}; GLYPHS = {k: GLYPHS[k] for k in GLYPHS.files}
def shape_of(text):
    """a word as triangles: x to the right, y up from the line, z from 0 (back) to 1 (front); and which triangles look to the front, which to the back"""
    v_, t_, kind, x_, n_ = [], [], [], 0.0, 0
    for ch in text:
        k = GLYPH_AT[ch]; v, t, e = (GLYPHS[a][GLYPHS[a + "0"][k]:GLYPHS[a + "0"][k + 1]] for a in "vte"); k_ = len(v)
        if k_:
            flat_v = v + np.array([x_, 0.0]); v_ += [np.c_[flat_v, np.zeros(k_)], np.c_[flat_v, np.ones(k_)]]; t, e = t.astype(int), e.astype(int); a, b = e[:, 0], e[:, 1]
            t_ += [x + n_ for x in (t + k_, t[:, ::-1], np.stack([a, b, b + k_], 1), np.stack([a, b + k_, a + k_], 1))]; kind += [np.full(len(t), 1), np.full(len(t), 2), np.zeros(2 * len(e), int)]; n_ += 2 * k_
        x_ += float(GLYPHS["advance"][k])
    kind = np.concatenate(kind); return np.concatenate(v_), np.concatenate(t_), kind == 1, kind == 2
SIGNS = " ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
which = np.concatenate([x[0] for x in LETTERS]); field, rgb_l, far_l = (np.concatenate([x[i] for x in LETTERS]) for i in (1, 2, 3))
for c in np.unique(which):
    if SIGNS[c] == " ": continue
    v_, t_, front_, back2 = shape_of(SIGNS[c]); m_ = which == c; f_ = field[m_]
    s_, h_ = ((v_[:, 0] - (v_[:, 0].min() + v_[:, 0].max()) / 2) * 42 / CAP / 48 + 0.5)[None, :, None], ((9 + v_[:, 1] * 42 / CAP) / 60)[None, :, None]; cell = np.linalg.norm(f_[:, 1] - f_[:, 0], axis=1)[:, None, None]
    p_ = (f_[:, None, 0] * (1 - s_) + f_[:, None, 1] * s_) * (1 - h_) + (f_[:, None, 3] * (1 - s_) + f_[:, None, 2] * s_) * h_ + far_l[m_][:, None] * (0.03 + 0.11 * v_[None, :, 2:]) * cell
    for name_, w_ in [("signface", front_), ("signside", ~front_ & ~back2)]: add(name_, p_[:, t_[w_]].reshape(-1, 3, 3), np.repeat(rgb_l[m_], int(w_.sum()), 0), np.repeat(cell[:, 0, 0] * 1.17 / FIXED / 10, int(w_.sum())))
for text, middle, foot_, size_ in [(plan["login"].upper(), -math.pi / 2 + 0.34, 1.05, 2.9), (f"{plan['total']:,} CONTRIBUTION" + ("" if plan["total"] == 1 else "S"), 0.2, 1.3, 2.3)]:
    v_, t_, front_, back2 = shape_of(text); x_ = (v_[:, 0] - (v_[:, 0].min() + v_[:, 0].max()) / 2) * size_ / CAP
    for turn_ in (0, math.pi):
        a_ = middle + turn_ + x_ / 100.0; p_ = at_ring(100.07 + 0.16 * v_[:, 2], a_, -4.9 + foot_ + v_[:, 1] * size_ / CAP)
        for name_, w_ in [("signface", front_), ("signside", ~front_ & ~back2)]: add(name_, p_[t_[w_]], (0.8, 0.95, 1.0), size_ / FIXED / 10)
say("letters:", len(which))
WORDS = {}; UNIT = FIXED  # every painted word stands on a thing that was built in this metre
for text, size_, rgb_, put_, finer, *on_ in PAINTED:  # words in paint: on tanks and containers; finer: how often each triangle is cut in four, for round things
    if text not in WORDS: v_, t_, front_, _ = shape_of(text); WORDS[text] = ((v_[:, 0] - (v_[:, 0].min() + v_[:, 0].max()) / 2) / CAP, v_[:, 1] / CAP, t_[front_])
    x_, y_, t_ = WORDS[text]; flat_t = np.stack([x_, y_], -1)[t_]
    for _ in range(finer): a_, b__, c_ = flat_t[:, 0], flat_t[:, 1], flat_t[:, 2]; ab, bc, ca_ = (a_ + b__) / 2, (b__ + c_) / 2, (c_ + a_) / 2; flat_t = np.concatenate([np.stack(x, 1) for x in ((a_, ab, ca_), (ab, b__, bc), (ca_, bc, c_), (ab, bc, ca_))])
    add(on_[0] if on_ else "stencil", put_(flat_t[..., 0].ravel() * size_, flat_t[..., 1].ravel() * size_).reshape(-1, 3, 3), rgb_)
say("painted words:", len(PAINTED))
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
        run = node("TexNoise", in_Vector=node("Mapping", in_Vector=where, in_Scale=(3.2, 3.2, 0.35)).outputs[0], in_Scale=1.0, in_Detail=5.0).outputs["Fac"]
        tone_ = attr(node, "tone", "Fac")
        k = math_("MULTIPLY", math_("ADD", 1 - dirt / 3, math_("MULTIPLY", math_("SUBTRACT", math_("ADD", big, run), 1.0), dirt * 1.25)), math_("ADD", 0.9, math_("MULTIPLY", tone_, 0.2)))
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
    shine = node("BsdfGlossy", in_Roughness=0.012, in_Color=(0.95, 0.97, 1, 1)).outputs[0]
    # a little dust and the traces of rain: it only shows where light falls on it
    where = node("VectorMath", operation="SCALE", in_0=node("NewGeometry").outputs["Position"], in_Scale=1 / M).outputs[0]
    dust = node("TexNoise", in_Vector=node("Mapping", in_Vector=where, in_Scale=(7.0, 7.0, 0.9)).outputs[0], in_Scale=1.3, in_Detail=6.0, in_Roughness=0.7).outputs["Fac"]
    veil = node("MixShader", in_0=0.5, in_1=node("BsdfDiffuse", in_Color=(0.55, 0.54, 0.52, 1)).outputs[0], in_2=node("BsdfTranslucent", in_Color=(0.55, 0.54, 0.52, 1)).outputs[0]).outputs[0]
    pane = node("MixShader", in_0=math_("MULTIPLY", math_("POWER", dust, 3.0), 0.22), in_1=clear, in_2=veil).outputs[0]
    return node("MixShader", in_0=two, in_1=pane, in_2=shine).outputs[0]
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
    return node("MixShader", in_0=gap, in_1=cloth(0.48)(node, math_, mat), in_2=node("BsdfTransparent").outputs[0]).outputs[0]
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
def joints(rough, wide_, high_, gap_, kind_, grain=2.2, dirt=0.5, metal=0.0):
    """walls with seams: stones, plates or the marks of the boards that held the concrete"""
    def build(node, math_, mat):
        g_ = node("NewGeometry"); where, nrm = g_.outputs["Position"], g_.outputs["True Normal"]
        along = node("VectorMath", operation="DOT_PRODUCT", in_0=where, in_1=node("VectorMath", operation="NORMALIZE", in_0=node("VectorMath", operation="CROSS_PRODUCT", in_0=(0, 0, 1), in_1=nrm).outputs[0]).outputs[0]).outputs["Value"]
        z = node("SeparateXYZ", in_Vector=where).outputs[2]; sheet = node("CombineXYZ", in_0=math_("DIVIDE", along, M), in_1=math_("DIVIDE", z, M)).outputs[0]
        br = node("TexBrick", in_Vector=sheet, in_Scale=1.0, in_Mortar_Size=gap_, in_Mortar_Smooth=0.25, in_Brick_Width=wide_, in_Row_Height=high_, in_Color1=(0.84, 0.84, 0.84, 1) if kind_ == "plate" else (0.72, 0.72, 0.72, 1), in_Color2=(1.07, 1.07, 1.07, 1) if kind_ == "plate" else (1.18, 1.18, 1.18, 1), in_Mortar=(0.55, 0.53, 0.50, 1) if kind_ == "brick" else (0.28, 0.28, 0.28, 1), offset=0.5 if kind_ == "brick" else 0.0, squash=1.0)
        big = node("TexNoise", in_Vector=where, in_Scale=grain, in_Detail=6.0, in_Roughness=0.62).outputs["Fac"]
        run = node("TexNoise", in_Vector=node("CombineXYZ", in_0=math_("DIVIDE", along, M * 0.85), in_1=math_("DIVIDE", z, M * 9.0)).outputs[0], in_Scale=1.0, in_Detail=6.0, in_Roughness=0.66).outputs["Fac"]
        here_ = smooth_step(node, node("TexNoise", in_Vector=where, in_Scale=0.55, in_Detail=3.0).outputs["Fac"], 0.42, 0.62)  # the weather side has more of them
        k = math_("SUBTRACT", math_("ADD", 1 - dirt * 0.12, math_("MULTIPLY", math_("SUBTRACT", big, 0.5), dirt * 1.3)), math_("MULTIPLY", math_("MULTIPLY", math_("MAXIMUM", math_("SUBTRACT", run, 0.46), 0.0), here_), dirt * 2.6))
        shade_ = node("VectorMath", operation="SCALE", in_0=br.outputs["Color"], in_Scale=math_("MULTIPLY", math_("MAXIMUM", k, 0.18), math_("ADD", 0.9, math_("MULTIPLY", attr(node, "tone", "Fac"), 0.2)))).outputs[0]
        col = node("VectorMath", operation="MULTIPLY", in_0=attr(node, "rgb"), in_1=shade_).outputs[0]
        fine2 = node("TexNoise", in_Vector=where, in_Scale=60.0 if kind_ != "plate" else 14.0, in_Detail=6.0, in_Roughness=0.7).outputs["Fac"]
        height_ = math_("ADD", math_("MULTIPLY", br.outputs["Fac"], -1.0), math_("MULTIPLY", fine2, 0.5 if kind_ != "plate" else 0.12))
        r_ = math_("MULTIPLY", rough, math_("ADD", 0.68, math_("MULTIPLY", math_("ADD", big, run), 0.32)))
        p_ = node("BsdfPrincipled", in_Base_Color=col, in_Roughness=r_, in_Metallic=metal)
        bump_ = node("Bump", in_Strength=0.55, in_Distance=0.012 * M, in_Height=height_); p_.id_data.links.new(bump_.outputs[0], p_.inputs["Normal"])
        return p_.outputs[0]
    return build
def round_edge(rough, metal=0.0, grain=6.0, dirt=0.3, edge=0.006):
    """like solid, but no edge is sharp: a ray looks around it for its neighbours"""
    plain_ = solid(rough, metal, grain=grain, dirt=dirt)
    def build(node, math_, mat):
        out_ = plain_(node, math_, mat); p_ = out_.node; b__ = node("Bevel", samples=4, in_Radius=edge * M); p_.id_data.links.new(b__.outputs[0], p_.inputs["Normal"])
        return out_
    return build
def drops(node, math_, mat):
    """white water: light goes in, gets lost and comes out everywhere"""
    c = (0.86, 0.90, 0.92, 1); milk = node("MixShader", in_0=0.5, in_1=node("BsdfDiffuse", in_Color=c).outputs[0], in_2=node("BsdfTranslucent", in_Color=c).outputs[0]).outputs[0]
    thin_ = math_("ADD", 0.25, math_("MULTIPLY", attr(node, "tone", "Fac"), 0.6))
    return node("MixShader", in_0=thin_, in_1=node("BsdfTransparent").outputs[0], in_2=node("MixShader", in_0=0.12, in_1=milk, in_2=node("BsdfGlossy", in_Roughness=0.15).outputs[0]).outputs[0]).outputs[0]
def veil(node, math_, mat):
    """a sheet of falling water, torn into streaks: white where there is water, nothing where there is none"""
    xyz = node("SeparateXYZ", in_Vector=node("Mapping", in_Vector=node("NewGeometry").outputs["Position"], in_Rotation=(0, 0, -GATE)).outputs[0]); across_, z_ = xyz.outputs[1], xyz.outputs[2]; seed = math_("MULTIPLY", attr(node, "tone", "Fac"), 41.0)
    noise_ = lambda wide_, long_, more, detail_: node("TexNoise", in_Vector=node("CombineXYZ", in_0=math_("MULTIPLY", across_, wide_), in_1=math_("MULTIPLY", z_, long_), in_2=math_("ADD", seed, more)).outputs[0], in_Scale=1.0, in_Detail=detail_, in_Roughness=0.68).outputs["Fac"]
    torn = math_("ADD", math_("MULTIPLY", noise_(24.0, 0.8, 0.0, 6.0), 0.62), math_("MULTIPLY", noise_(4.5, 0.30, 7.0, 3.0), 0.38)); cover_ = math_("MULTIPLY", smooth_step(node, torn, 0.43, 0.64), math_("MULTIPLY", attr(node, "rgb", "Fac"), 0.72))
    c = (0.90, 0.935, 0.95, 1); milk = node("MixShader", in_0=0.5, in_1=node("BsdfDiffuse", in_Color=c).outputs[0], in_2=node("BsdfTranslucent", in_Color=c).outputs[0]).outputs[0]
    return node("MixShader", in_0=cover_, in_1=node("BsdfTransparent").outputs[0], in_2=node("MixShader", in_0=0.10, in_1=milk, in_2=node("BsdfGlossy", in_Roughness=0.2).outputs[0]).outputs[0]).outputs[0]
def rapid(node, math_, mat):
    """water that runs fast: dark where it is smooth, white where it breaks"""
    where = node("NewGeometry").outputs["Position"]; turn_ = node("Mapping", in_Vector=where, in_Rotation=(0, 0, -GATE), in_Scale=(0.55, 2.2, 1.0)).outputs[0]
    f1 = node("TexNoise", in_Vector=turn_, in_Scale=2.4, in_Detail=9.0, in_Roughness=0.72, in_Distortion=0.8).outputs["Fac"]
    foam = node("MapRange", in_Value=f1, in_From_Min=0.46, in_From_Max=0.62, in_To_Min=0.0, in_To_Max=0.92).outputs[0]
    b__ = node("Bump", in_Strength=0.6, in_Distance=0.04, in_Height=f1).outputs[0]
    water_ = node("BsdfPrincipled", in_Base_Color=(0.01, 0.022, 0.026, 1), in_Roughness=0.06, in_Normal=b__).outputs[0]
    return node("MixShader", in_0=foam, in_1=water_, in_2=node("BsdfDiffuse", in_Color=(0.78, 0.82, 0.84, 1), in_Normal=b__).outputs[0]).outputs[0]
def smooth_step(node, v_, a_, b_, lo=0.0, hi=1.0): return node("MapRange", interpolation_type="SMOOTHSTEP", in_Value=v_, in_From_Min=a_, in_From_Max=b_, in_To_Min=lo, in_To_Max=hi).outputs[0]
def round_place(node, math_):
    """where on the disc: metres outwards, the angle as a part of the whole turn, metres up"""
    xyz = node("SeparateXYZ", in_Vector=node("NewGeometry").outputs["Position"]); x_, y_, z_ = xyz.outputs
    return math_("DIVIDE", math_("SQRT", math_("ADD", math_("MULTIPLY", x_, x_), math_("MULTIPLY", y_, y_))), M), math_("DIVIDE", math_("ARCTAN2", y_, x_), TAU), math_("DIVIDE", z_, M)
def seams(node, math_, u_, v_, wide_, high_, gap_):
    """how far inside its slab a place is (0 in the seam), and a number for the slab"""
    a_, b_ = math_("FRACT", u_), math_("FRACT", v_); e_ = math_("MINIMUM", math_("MULTIPLY", math_("MINIMUM", a_, math_("SUBTRACT", 1.0, a_)), wide_), math_("MULTIPLY", math_("MINIMUM", b_, math_("SUBTRACT", 1.0, b_)), high_))
    return smooth_step(node, e_, gap_ * 0.6, gap_ * 1.6), node("TexWhiteNoise", in_Vector=node("CombineXYZ", in_0=math_("FLOOR", u_), in_1=math_("FLOOR", v_), in_2=3.0).outputs[0]).outputs["Value"]
def rain_(node, math_, where, lower):
    """it has rained: where water stands (0 or 1, with a soft edge), and how wet the rest is. lower: places that lie a little deeper"""
    low_ = math_("ADD", node("TexNoise", in_Vector=where, in_Scale=0.23, in_Detail=7.0, in_Roughness=0.52, in_Distortion=0.3).outputs["Fac"], lower)
    return smooth_step(node, low_, 0.575, 0.592), smooth_step(node, low_, 0.40, 0.575)
def wet_(node, math_, col, rough, bump_, puddle, film):
    """a ground under water: wet stone is darker, and the water on it is a flat mirror of its own (a coat with the index of water), still where it stands, rough where it is only a film"""
    dark_ = node("VectorMath", operation="SCALE", in_0=col, in_Scale=math_("SUBTRACT", 1.0, math_("MULTIPLY", math_("MAXIMUM", puddle, math_("MULTIPLY", film, 0.75)), 0.52))).outputs[0]
    coat_ = math_("MAXIMUM", puddle, math_("MULTIPLY", film, 0.55)); still = math_("SUBTRACT", 0.17, math_("ADD", math_("MULTIPLY", puddle, 0.10), math_("MULTIPLY", film, 0.055)))
    return node("BsdfPrincipled", in_Base_Color=dark_, in_Roughness=rough, in_Specular_IOR_Level=0.45, in_Normal=bump_, in_Coat_Weight=coat_, in_Coat_Roughness=still, in_Coat_IOR=1.33).outputs[0]
def paving(node, math_, mat):
    """slabs of granite in rings, each a little different, worn and stained where people walk"""
    r_, turn_, _ = round_place(node, math_); where = node("VectorMath", operation="SCALE", in_0=node("NewGeometry").outputs["Position"], in_Scale=1 / M).outputs[0]
    row = math_("FLOOR", math_("DIVIDE", r_, 0.75)); many_ = math_("ROUND", math_("MULTIPLY", math_("ADD", row, 0.5), 0.75 * TAU / 1.25)); u_ = math_("ADD", math_("MULTIPLY", turn_, many_), math_("FRACT", math_("MULTIPLY", row, 0.3819)))
    inside, rnd = seams(node, math_, u_, math_("DIVIDE", r_, 0.75), 1.25, 0.75, 0.008)
    wide1 = node("TexNoise", in_Vector=where, in_Scale=0.11, in_Detail=7.0, in_Roughness=0.6).outputs["Fac"]; fine1 = node("TexNoise", in_Vector=where, in_Scale=38.0, in_Detail=5.0, in_Roughness=0.7).outputs["Fac"]
    spots = node("TexVoronoi", in_Vector=where, in_Scale=1.5); gum = smooth_step(node, spots.outputs["Distance"], 0.018, 0.034, 0.55, 1.0)
    speck = node("SeparateColor", in_Color=node("TexVoronoi", in_Vector=where, in_Scale=130.0).outputs["Color"]).outputs[0]; blot = smooth_step(node, node("TexNoise", in_Vector=where, in_Scale=1.7, in_Detail=8.0, in_Roughness=0.68, in_Distortion=0.4).outputs["Fac"], 0.36, 0.64, 0.56, 1.18); edge_ = seams(node, math_, u_, math_("DIVIDE", r_, 0.75), 1.25, 0.75, 0.055)[0]
    k_ = math_("MULTIPLY", math_("MULTIPLY", math_("ADD", 0.66, math_("MULTIPLY", rnd, 0.62)), math_("ADD", 0.45, math_("MULTIPLY", wide1, 1.1))), math_("MULTIPLY", math_("MULTIPLY", math_("MULTIPLY", blot, math_("ADD", 0.80, math_("MULTIPLY", edge_, 0.20))), math_("ADD", 0.62, math_("ADD", math_("MULTIPLY", fine1, 0.36), math_("MULTIPLY", speck, 0.42)))), math_("MULTIPLY", gum, math_("ADD", 0.20, math_("MULTIPLY", inside, 0.80)))))
    col = node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=k_).outputs[0]
    step_ = math_("MAXIMUM", math_("CEIL", math_("DIVIDE", math_("SUBTRACT", 86.0 / M, r_), 8.0 / M)), 0.0); mean_ = math_("SUBTRACT", 97.0 / M, math_("MULTIPLY", step_, 8.6 / M)); rays_ = math_("ROUND", math_("DIVIDE", math_("MULTIPLY", mean_, TAU), 6.4))
    beam_ = math_("LESS_THAN", math_("ABSOLUTE", math_("SUBTRACT", math_("FRACT", math_("MULTIPLY", turn_, rays_)), 0.5)), 0.045); rim_ = math_("FRACT", math_("DIVIDE", math_("SUBTRACT", 86.0 / M, r_), 8.0 / M)); rim_ = math_("MAXIMUM", math_("GREATER_THAN", r_, 99.55 / M), math_("MAXIMUM", math_("MULTIPLY", math_("LESS_THAN", r_, 94.72 / M), math_("GREATER_THAN", r_, 94.2 / M)), math_("MULTIPLY", math_("LESS_THAN", r_, 86.0 / M), math_("LESS_THAN", rim_, 0.055))))
    col = node("VectorMath", operation="MULTIPLY", in_0=col, in_1=node("MixRGB", in_0=math_("MAXIMUM", beam_, rim_), in_1=(1, 1, 1, 1), in_2=(0.36, 0.37, 0.40, 1)).outputs[0]).outputs[0]
    puddle, film = rain_(node, math_, where, math_("MULTIPLY", math_("SUBTRACT", rnd, 0.5), 0.030)); r2 = math_("SUBTRACT", math_("ADD", math_("ADD", 0.43, math_("MULTIPLY", blot, 0.18)), math_("MULTIPLY", rnd, 0.14)), math_("MULTIPLY", film, 0.24))
    b__ = node("Bump", in_Strength=0.5, in_Distance=0.004 * M, in_Height=math_("ADD", inside, math_("MULTIPLY", fine1, 0.25))).outputs[0]
    return wet_(node, math_, col, r2, b__, puddle, film)
def plates(node, math_, mat):
    """the floor of a works: large slabs of concrete with joints of tar, grey from wheels and boots, oil here and there"""
    r_, turn_, _ = round_place(node, math_); where = node("VectorMath", operation="SCALE", in_0=node("NewGeometry").outputs["Position"], in_Scale=1 / M).outputs[0]; inside, rnd = seams(node, math_, math_("MULTIPLY", turn_, 360.0), math_("DIVIDE", r_, 2.8), 4.8, 2.8, 0.018)
    wide1 = node("TexNoise", in_Vector=where, in_Scale=0.35, in_Detail=8.0, in_Roughness=0.64, in_Distortion=0.4).outputs["Fac"]; fine1 = node("TexNoise", in_Vector=where, in_Scale=26.0, in_Detail=5.0, in_Roughness=0.7).outputs["Fac"]; oil = smooth_step(node, node("TexNoise", in_Vector=where, in_Scale=0.9, in_Detail=5.0, in_Roughness=0.6).outputs["Fac"], 0.62, 0.70)
    lane = node("TexNoise", in_Vector=node("CombineXYZ", in_0=math_("MULTIPLY", r_, 1.7), in_1=math_("MULTIPLY", turn_, 160.0)).outputs[0], in_Scale=1.0, in_Detail=5.0).outputs["Fac"]
    k_ = math_("MULTIPLY", math_("MULTIPLY", math_("ADD", 0.80, math_("MULTIPLY", rnd, 0.30)), math_("ADD", 0.45, math_("MULTIPLY", wide1, 1.1))), math_("MULTIPLY", math_("MULTIPLY", math_("ADD", 0.7, math_("MULTIPLY", fine1, 0.6)), math_("ADD", 0.62, math_("MULTIPLY", lane, 0.76))), math_("MULTIPLY", math_("ADD", 0.25, math_("MULTIPLY", inside, 0.75)), math_("SUBTRACT", 1.0, math_("MULTIPLY", oil, 0.62)))))
    return node("BsdfPrincipled", in_Base_Color=node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=k_).outputs[0], in_Roughness=math_("SUBTRACT", math_("ADD", 0.40, math_("MULTIPLY", wide1, 0.35)), math_("MULTIPLY", oil, 0.34)), in_Normal=node("Bump", in_Strength=0.5, in_Distance=0.005 * M, in_Height=math_("ADD", inside, math_("MULTIPLY", fine1, 0.2))).outputs[0]).outputs[0]
def welded(node, math_, mat):
    """painted steel of a works: rings welded to each other, paint that went dull, rust that runs down from the seams"""
    where = node("NewGeometry").outputs["Position"]; z_ = math_("DIVIDE", node("SeparateXYZ", in_Vector=where).outputs[2], M)
    seam_ = smooth_step(node, math_("ABSOLUTE", math_("SUBTRACT", math_("FRACT", math_("DIVIDE", z_, 1.5)), 0.5)), 0.486, 0.497)
    big = node("TexNoise", in_Vector=where, in_Scale=2.4, in_Detail=6.0, in_Roughness=0.62).outputs["Fac"]
    run = node("TexNoise", in_Vector=node("Mapping", in_Vector=where, in_Scale=(9.0, 9.0, 0.5)).outputs[0], in_Scale=1.0, in_Detail=6.0, in_Roughness=0.66).outputs["Fac"]
    rust = math_("MULTIPLY", smooth_step(node, math_("ADD", run, math_("MULTIPLY", seam_, 0.06)), 0.56, 0.74), smooth_step(node, big, 0.40, 0.62, 0.15, 0.85))
    k_ = math_("MULTIPLY", math_("SUBTRACT", 1.0, rust), math_("MULTIPLY", math_("ADD", 0.62, math_("MULTIPLY", big, 0.7)), math_("SUBTRACT", 1.0, math_("MULTIPLY", seam_, 0.35))))
    colour = node("VectorMath", operation="ADD", in_0=node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=k_).outputs[0], in_1=node("VectorMath", operation="SCALE", in_0=(0.115, 0.042, 0.016), in_Scale=rust).outputs[0]).outputs[0]
    return node("BsdfPrincipled", in_Base_Color=colour, in_Roughness=math_("ADD", 0.38, math_("MULTIPLY", math_("ADD", rust, big), 0.28)), in_Normal=node("Bump", in_Strength=0.5, in_Distance=0.012 * M, in_Height=math_("ADD", seam_, math_("MULTIPLY", big, 0.3))).outputs[0]).outputs[0]
def crate(node, math_, mat):
    """a steel box that was at sea: sides with dents, soot at its foot, rust that runs down from the top rail and sits where the paint was knocked off. The rows stand 0.6 above each other in every city, so its own height can be worked out here"""
    where = node("NewGeometry").outputs["Position"]; up = math_("DIVIDE", math_("FRACT", math_("DIVIDE", math_("ADD", node("SeparateXYZ", in_Vector=where).outputs[2], 3.975), 0.6)), 0.55 / 0.6)
    big = node("TexNoise", in_Vector=where, in_Scale=2.2, in_Detail=6.0, in_Roughness=0.62).outputs["Fac"]; fine = node("TexNoise", in_Vector=where, in_Scale=46.0, in_Detail=5.0, in_Roughness=0.7).outputs["Fac"]; dent = node("TexNoise", in_Vector=where, in_Scale=4.5, in_Detail=1.5).outputs["Fac"]
    run = node("TexNoise", in_Vector=node("Mapping", in_Vector=where, in_Scale=(30.0, 30.0, 1.1)).outputs[0], in_Scale=1.0, in_Detail=5.0, in_Roughness=0.62).outputs["Fac"]
    scrape = smooth_step(node, node("TexNoise", in_Vector=node("Mapping", in_Vector=where, in_Scale=(1.4, 1.4, 75.0)).outputs[0], in_Scale=1.0, in_Detail=3.0).outputs["Fac"], 0.69, 0.73)
    runs = math_("MULTIPLY", smooth_step(node, math_("ADD", run, math_("ADD", math_("MULTIPLY", math_("MULTIPLY", up, up), 0.12), math_("MULTIPLY", math_("SUBTRACT", fine, 0.5), 0.12))), 0.60, 0.70), smooth_step(node, big, 0.40, 0.60, 0.10, 1.0))
    rust = math_("MAXIMUM", runs, math_("MAXIMUM", math_("MULTIPLY", smooth_step(node, fine, 0.63, 0.67), smooth_step(node, big, 0.50, 0.62)), math_("MULTIPLY", scrape, 0.7))); soot = math_("MULTIPLY", math_("SUBTRACT", 1.0, smooth_step(node, up, 0.0, 0.40)), math_("ADD", 0.25, math_("MULTIPLY", run, 0.9)))
    k_ = math_("MULTIPLY", math_("MULTIPLY", math_("SUBTRACT", 1.0, rust), math_("ADD", 0.66, math_("MULTIPLY", big, 0.6))), math_("MULTIPLY", math_("SUBTRACT", 1.0, math_("MULTIPLY", soot, 0.62)), math_("ADD", 0.84, math_("MULTIPLY", fine, 0.3))))
    colour = node("VectorMath", operation="ADD", in_0=node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=k_).outputs[0], in_1=node("VectorMath", operation="ADD", in_0=node("VectorMath", operation="SCALE", in_0=(0.105, 0.036, 0.013), in_Scale=math_("MULTIPLY", rust, math_("ADD", 0.45, fine))).outputs[0], in_1=node("VectorMath", operation="SCALE", in_0=(0.020, 0.018, 0.015), in_Scale=soot).outputs[0]).outputs[0]).outputs[0]
    return node("BsdfPrincipled", in_Base_Color=colour, in_Roughness=math_("ADD", 0.40, math_("MULTIPLY", math_("MAXIMUM", rust, soot), 0.42)), in_Normal=node("Bump", in_Strength=0.7, in_Distance=0.035 * M, in_Height=math_("ADD", dent, math_("MULTIPLY", rust, 0.05))).outputs[0]).outputs[0]
def ringwall(node, math_, mat):
    """a round wall of large plates, with the traces that rain leaves below every seam"""
    r_, turn_, z_ = round_place(node, math_); along = math_("MULTIPLY", turn_, math_("ROUND", math_("MULTIPLY", r_, TAU / 1.8)))
    inside, rnd = seams(node, math_, along, math_("DIVIDE", z_, 1.08), 1.8, 1.08, 0.006); metre_ = math_("MULTIPLY", turn_, math_("MULTIPLY", r_, TAU))
    run = node("TexNoise", in_Vector=node("CombineXYZ", in_0=math_("MULTIPLY", metre_, 1.1), in_1=math_("MULTIPLY", z_, 0.10)).outputs[0], in_Scale=1.0, in_Detail=6.0, in_Roughness=0.65).outputs["Fac"]
    fine1 = node("TexNoise", in_Vector=node("CombineXYZ", in_0=metre_, in_1=z_).outputs[0], in_Scale=22.0, in_Detail=5.0).outputs["Fac"]
    k_ = math_("MULTIPLY", math_("ADD", 0.89, math_("MULTIPLY", rnd, 0.18)), math_("MULTIPLY", math_("ADD", 0.50, math_("MULTIPLY", run, 1.0)), math_("MULTIPLY", math_("ADD", 0.8, math_("MULTIPLY", fine1, 0.4)), math_("ADD", 0.25, math_("MULTIPLY", inside, 0.75)))))
    return node("BsdfPrincipled", in_Base_Color=node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=k_).outputs[0], in_Roughness=math_("ADD", 0.42, math_("MULTIPLY", run, 0.3)), in_Normal=node("Bump", in_Strength=0.6, in_Distance=0.008 * M, in_Height=inside).outputs[0]).outputs[0]
def asphalt(node, math_, mat):
    """stones in tar: smooth where the wheels run, oil in the middle of each lane, patches, and cracks that were filled"""
    r_, turn_, _ = round_place(node, math_); where = node("VectorMath", operation="SCALE", in_0=node("NewGeometry").outputs["Position"], in_Scale=1 / M).outputs[0]
    lane = math_("FRACT", math_("DIVIDE", math_("SUBTRACT", r_, 86.68 / M), 1.243 / M)); off = math_("ABSOLUTE", math_("SUBTRACT", lane, 0.5))
    wheel = smooth_step(node, math_("ABSOLUTE", math_("SUBTRACT", off, 0.22)), 0.03, 0.12, 1.0, 0.0); oil = smooth_step(node, off, 0.02, 0.10, 1.0, 0.0)
    stone_ = node("TexVoronoi", in_Vector=where, in_Scale=95.0).outputs["Color"]; wide1 = node("TexNoise", in_Vector=where, in_Scale=0.16, in_Detail=8.0, in_Roughness=0.62).outputs["Fac"]
    long_ = node("TexNoise", in_Vector=node("CombineXYZ", in_0=math_("MULTIPLY", r_, 2.2), in_1=math_("MULTIPLY", turn_, 340.0)).outputs[0], in_Scale=1.0, in_Detail=5.0).outputs["Fac"]
    patch = node("TexWhiteNoise", in_Vector=node("CombineXYZ", in_0=math_("FLOOR", math_("MULTIPLY", turn_, 260.0)), in_1=math_("FLOOR", math_("DIVIDE", math_("SUBTRACT", r_, 86.68 / M), 1.243 / M))).outputs[0]).outputs["Value"]
    crack = node("TexVoronoi", feature="DISTANCE_TO_EDGE", in_Vector=node("VectorMath", operation="ADD", in_0=where, in_1=node("VectorMath", operation="SCALE", in_0=node("TexNoise", in_Vector=where, in_Scale=0.9, in_Detail=4.0).outputs["Color"], in_Scale=1.3).outputs[0]).outputs[0], in_Scale=0.13).outputs["Distance"]
    filled = smooth_step(node, crack, 0.004, 0.007, 0.35, 1.0)
    k_ = math_("MULTIPLY", math_("MULTIPLY", math_("ADD", 0.5, math_("MULTIPLY", node("SeparateColor", in_Color=stone_).outputs[0], 0.95)), math_("ADD", 0.5, math_("MULTIPLY", wide1, 1.0))), math_("MULTIPLY", math_("SUBTRACT", math_("SUBTRACT", 1.06, math_("MULTIPLY", wheel, 0.14)), math_("MULTIPLY", math_("MULTIPLY", oil, long_), 0.5)), math_("MULTIPLY", filled, smooth_step(node, patch, 0.90, 0.901, 1.0, 0.62))))
    r2 = math_("SUBTRACT", math_("SUBTRACT", 0.66, math_("MULTIPLY", wheel, 0.16)), math_("MULTIPLY", smooth_step(node, wide1, 0.50, 0.66), 0.34))
    b__ = node("Bump", in_Strength=0.45, in_Distance=0.004 * M, in_Height=node("TexVoronoi", in_Vector=where, in_Scale=95.0).outputs["Distance"]).outputs[0]
    puddle, film = rain_(node, math_, where, math_("MULTIPLY", math_("SUBTRACT", wheel, 0.4), 0.035)); return wet_(node, math_, node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=k_).outputs[0], r2, b__, puddle, film)
def sheen(node, math_):
    """what a sheet of glass gives back, 0 to 1, the same from both sides: the Fresnel node takes a face seen from behind for the way out of the glass and turns it into a mirror"""
    at_ = node("NewGeometry"); flat = math_("SUBTRACT", 1.0, math_("ABSOLUTE", node("VectorMath", operation="DOT_PRODUCT", in_0=at_.outputs["Incoming"], in_1=at_.outputs["Normal"]).outputs["Value"]))
    return math_("ADD", 0.04, math_("MULTIPLY", 0.96, math_("POWER", flat, 5.0)))
def pane(node, math_, mat):
    """the glass of a railing: two faces, green at the edge, nothing else"""
    return node("MixShader", in_0=math_("MINIMUM", math_("MULTIPLY", sheen(node, math_), 1.8), 0.9), in_1=node("BsdfTransparent", in_Color=(0.88, 0.93, 0.91, 1)).outputs[0], in_2=node("BsdfGlossy", in_Roughness=0.02).outputs[0]).outputs[0]
def buspane(node, math_, mat):
    """dark glass with a shine: one sees who sits inside when it is brighter there than outside"""
    return node("MixShader", in_0=math_("MINIMUM", math_("ADD", 0.03, math_("MULTIPLY", sheen(node, math_), 1.6)), 0.92), in_1=node("BsdfTransparent", in_Color=(0.42, 0.45, 0.46, 1)).outputs[0], in_2=node("BsdfGlossy", in_Roughness=0.015).outputs[0]).outputs[0]
def carpaint(node, math_, mat):
    dust = node("TexNoise", in_Vector=node("NewGeometry").outputs["Position"], in_Scale=6.0, in_Detail=6.0).outputs["Fac"]
    return node("BsdfPrincipled", in_Base_Color=attr(node, "rgb"), in_Metallic=0.25, in_Roughness=0.38, in_Coat_Weight=1.0, in_Coat_Roughness=math_("ADD", 0.02, math_("MULTIPLY", dust, 0.10))).outputs[0]
def lit_letter(share):
    """letters of milky plastic with lamps inside: bright at the front, a shimmer at the sides. tone is how high a letter is, in tens of metres: behind the large ones one guesses the rows of lamps, their fronts are made of several sheets, and rain leaves its traces below the upper edge"""
    def build(node, math_, mat):
        r_, turn_, z_ = round_place(node, math_); along = math_("MULTIPLY", turn_, math_("MULTIPLY", r_, TAU)); large = smooth_step(node, attr(node, "tone", "Fac"), 0.30, 0.55)
        row = lambda v_: math_("COSINE", math_("MULTIPLY", v_, TAU / 0.34)); spots = math_("MULTIPLY", math_("ADD", row(along), row(z_)), 0.055)
        old = node("TexWhiteNoise", in_Vector=node("CombineXYZ", in_0=math_("FLOOR", math_("DIVIDE", along, 1.02)), in_1=math_("FLOOR", math_("DIVIDE", z_, 1.02)), in_2=7.0).outputs[0]).outputs["Value"]
        seam_ = seams(node, math_, math_("DIVIDE", along, 2.04), math_("DIVIDE", z_, 3.06), 2.04, 3.06, 0.008)[0]
        run = node("TexNoise", in_Vector=node("CombineXYZ", in_0=math_("MULTIPLY", along, 2.3), in_1=math_("MULTIPLY", z_, 0.16)).outputs[0], in_Scale=1.0, in_Detail=6.0, in_Roughness=0.65).outputs["Fac"]
        worn = math_("MULTIPLY", math_("MULTIPLY", math_("ADD", math_("ADD", 0.86, spots), math_("MULTIPLY", old, 0.16)), math_("SUBTRACT", 1.0, math_("MULTIPLY", smooth_step(node, run, 0.50, 0.78), 0.34))), math_("ADD", 0.45, math_("MULTIPLY", seam_, 0.55)))
        k_ = math_("ADD", math_("SUBTRACT", 1.0, large), math_("MULTIPLY", math_("MULTIPLY", large, 0.62), worn))
        return node("AddShader", in_0=node("Emission", in_Color=attr(node, "rgb"), in_Strength=math_("MULTIPLY", 3.0 * share, k_)).outputs[0], in_1=node("BsdfPrincipled", in_Base_Color=(0.12, 0.12, 0.12, 1), in_Roughness=0.28).outputs[0]).outputs[0]
    return build
def timber(node, math_, mat):
    where = node("VectorMath", operation="SCALE", in_0=node("NewGeometry").outputs["Position"], in_Scale=1 / M).outputs[0]
    ring_ = node("TexNoise", in_Vector=node("Mapping", in_Vector=where, in_Scale=(2.0, 2.0, 26.0)).outputs[0], in_Scale=2.0, in_Detail=7.0, in_Roughness=0.65, in_Distortion=0.6).outputs["Fac"]
    col = node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=math_("ADD", 0.45, math_("MULTIPLY", ring_, 1.1))).outputs[0]
    b__ = node("Bevel", samples=4, in_Radius=0.004 * M)
    return node("BsdfPrincipled", in_Base_Color=col, in_Roughness=math_("ADD", 0.28, math_("MULTIPLY", ring_, 0.3)), in_Normal=b__.outputs[0]).outputs[0]
def boards(node, math_, mat):
    """a floor of boards that run inwards, each with its own tone"""
    where = node("VectorMath", operation="SCALE", in_0=node("NewGeometry").outputs["Position"], in_Scale=1 / M).outputs[0]
    br = node("TexBrick", in_Vector=where, in_Scale=1.0, in_Mortar_Size=0.0018, in_Brick_Width=1.4, in_Row_Height=0.14, in_Color1=(0.62, 0.62, 0.62, 1), in_Color2=(1.3, 1.3, 1.3, 1), in_Mortar=(0.2, 0.2, 0.2, 1), offset=0.37)
    ring_ = node("TexNoise", in_Vector=node("Mapping", in_Vector=where, in_Scale=(1.0, 14.0, 1.0)).outputs[0], in_Scale=2.5, in_Detail=6.0).outputs["Fac"]
    col = node("VectorMath", operation="MULTIPLY", in_0=attr(node, "rgb"), in_1=node("VectorMath", operation="SCALE", in_0=br.outputs["Color"], in_Scale=math_("ADD", 0.55, math_("MULTIPLY", ring_, 0.9))).outputs[0]).outputs[0]
    return node("BsdfPrincipled", in_Base_Color=col, in_Roughness=math_("ADD", 0.22, math_("MULTIPLY", ring_, 0.3))).outputs[0]
def fabric(node, math_, mat):
    where = node("VectorMath", operation="SCALE", in_0=node("NewGeometry").outputs["Position"], in_Scale=1 / M).outputs[0]
    weave = node("TexNoise", in_Vector=where, in_Scale=260.0, in_Detail=2.0).outputs["Fac"]; fold_ = node("TexNoise", in_Vector=where, in_Scale=7.0, in_Detail=4.0).outputs["Fac"]
    col = node("VectorMath", operation="SCALE", in_0=attr(node, "rgb"), in_Scale=math_("ADD", 0.5, math_("ADD", math_("MULTIPLY", weave, 0.55), math_("MULTIPLY", fold_, 0.45)))).outputs[0]
    b1 = node("Bump", in_Strength=0.5, in_Distance=0.02 * M, in_Height=fold_)
    return node("BsdfPrincipled", in_Base_Color=col, in_Roughness=0.92, in_Sheen_Weight=0.25, in_Normal=node("Bump", in_Strength=0.35, in_Distance=0.0015 * M, in_Height=weave, in_Normal=b1.outputs[0]).outputs[0]).outputs[0]
def canvas(node, math_, mat):
    """heavy cloth of an umbrella: a lamp below it shows through"""
    return node("MixShader", in_0=0.30, in_1=fabric(node, math_, mat), in_2=node("BsdfTranslucent", in_Color=attr(node, "rgb")).outputs[0]).outputs[0]
def screen_(node, math_, mat):
    """what people have on their screens at night: lines of text, most of them on a dark ground"""
    uv_ = node("SeparateXYZ", in_Vector=node("UVMap").outputs[0]); u, v_ = math_("MULTIPLY", uv_.outputs[0], 46.0), math_("MULTIPLY", uv_.outputs[1], 34.0); seed = attr(node, "tone", "Fac")
    row = math_("FLOOR", v_); rnd_ = lambda a_, b__: node("TexWhiteNoise", in_Vector=node("CombineXYZ", in_0=a_, in_1=b__, in_2=math_("MULTIPLY", seed, 771.0)).outputs[0])
    line = rnd_(row, 3.0).outputs["Value"]; start = math_("MULTIPLY", math_("FLOOR", math_("MULTIPLY", rnd_(row, 5.0).outputs["Value"], 4.0)), 2.4); end_ = math_("ADD", start, math_("MULTIPLY", line, 30.0))
    word = rnd_(math_("FLOOR", math_("DIVIDE", u, 2.6)), row); gap2 = math_("GREATER_THAN", math_("FRACT", math_("DIVIDE", u, 2.6)), 0.16)
    ink = math_("MULTIPLY", math_("MULTIPLY", math_("GREATER_THAN", u, math_("ADD", start, 3.0)), math_("LESS_THAN", u, math_("ADD", end_, 3.0))), math_("MULTIPLY", gap2, math_("MULTIPLY", math_("LESS_THAN", math_("FRACT", v_), 0.52), math_("GREATER_THAN", line, 0.18))))
    bright2 = math_("GREATER_THAN", seed, 0.62); text = node("HueSaturation", in_Color=word.outputs["Color"], in_Saturation=0.7, in_Value=1.1).outputs[0]
    dark_ = node("MixRGB", in_0=ink, in_1=(0.016, 0.02, 0.03, 1), in_2=text).outputs[0]; light_ = node("MixRGB", in_0=ink, in_1=(0.75, 0.86, 1.0, 1), in_2=(0.08, 0.09, 0.12, 1)).outputs[0]
    return node("AddShader", in_0=node("Emission", in_Color=node("MixRGB", in_0=bright2, in_1=dark_, in_2=light_).outputs[0], in_Strength=2.2).outputs[0], in_1=node("BsdfGlossy", in_Roughness=0.12, in_Color=(0.04, 0.04, 0.04, 1)).outputs[0]).outputs[0]
def print_(node, math_, mat):
    """a picture on the wall: soft fields of colour, like a print"""
    uv_ = node("UVMap").outputs[0]; seed = math_("MULTIPLY", attr(node, "tone", "Fac"), 99.0)
    n1 = node("TexNoise", noise_dimensions="4D", in_Vector=uv_, in_W=seed, in_Scale=2.6, in_Detail=3.0, in_Distortion=1.2)
    col = node("MixRGB", in_0=math_("GREATER_THAN", n1.outputs["Fac"], 0.5), in_1=attr(node, "rgb"), in_2=node("HueSaturation", in_Color=n1.outputs["Color"], in_Saturation=0.9, in_Value=0.7).outputs[0]).outputs[0]
    return node("BsdfPrincipled", in_Base_Color=col, in_Roughness=0.3).outputs[0]
def picture(name, wide_, high_, strength):
    img = bpy.data.images.new(name, wide_, high_, float_buffer=True, is_data=True)
    px = np.ones((wide_ * high_, 4), np.float32); px[:, :3] = (A[name].astype(np.float32) / 255)[:, None]
    img.pixels.foreach_set(px.ravel()); img.pack()
    def build(node, math_, mat):
        ink = node("TexImage", image=img, in_Vector=node("UVMap").outputs[0]).outputs["Color"]
        bw = node("SeparateColor", in_Color=ink).outputs[0]
        back = node("BsdfPrincipled", in_Base_Color=(0.03, 0.03, 0.035, 1), in_Roughness=0.3).outputs[0]
        if name == "months":  # paint on the stone, worn by wheels and feet
            worn = node("TexNoise", in_Vector=node("NewGeometry").outputs["Position"], in_Scale=5.0, in_Detail=8.0, in_Roughness=0.7).outputs["Fac"]
            paint_ = node("AddShader", in_0=node("BsdfPrincipled", in_Base_Color=(0.74, 0.73, 0.70, 1), in_Roughness=0.55).outputs[0], in_1=node("Emission", in_Color=attr(node, "rgb"), in_Strength=strength).outputs[0]).outputs[0]
            return node("MixShader", in_0=math_("MULTIPLY", bw, smooth_step(node, worn, 0.34, 0.46, 0.35, 0.97)), in_1=node("BsdfTransparent").outputs[0], in_2=paint_).outputs[0]
        return node("MixShader", in_0=bw, in_1=back, in_2=node("Emission", in_Color=attr(node, "rgb"), in_Strength=strength).outputs[0]).outputs[0]
    return build
made = {
    "clad": joints(0.42, 1.25, 0.85, 0.006, "plate", dirt=0.5, metal=0.35), "brick": joints(0.9, 0.25, 0.075, 0.007, "brick", dirt=0.7), "concrete": joints(0.85, 2.4, 1.2, 0.008, "board", dirt=0.95), "gloss": solid(0.07, grain=0.8, dirt=0.25), "cover": round_edge(0.5, dirt=0.35, edge=0.002), "screen": screen_, "print": print_, "drops": drops, "veil": veil, "rapid": rapid, "trim": solid(0.35, 0.6, grain=3.0, dirt=0.4), "steel": solid(0.4, 0.7, dirt=0.5), "hull": solid(0.55, grain=0.8, dirt=0.8, bump=0.1),
    "street": solid(0.55, grain=0.6, dirt=0.6, bump=0.05, wet=True), "paint": round_edge(0.7, grain=4.0, dirt=0.14), "floor": boards, "wood": timber, "dark": round_edge(0.4, grain=5.0, dirt=0.3, edge=0.004),
    "cloth": fabric, "canvas": canvas, "grass": solid(0.9, grain=9.0, dirt=1.2, bump=0.5), "water": solid(0.04, dirt=0.1), "line": solid(0.7, grain=5.0, dirt=1.2), "stencil": solid(0.6, grain=7.0, dirt=0.8), "dusk": solid(0.9, dirt=0.3),
    "paving": paving, "plates": plates, "welded": welded, "crate": crate, "ringwall": ringwall, "asphalt": asphalt, "stone": solid(0.6, grain=5.0, dirt=0.55, bump=0.15), "pane": pane, "buspane": buspane, "carpaint": carpaint, "carglass": solid(0.03, dirt=0.05), "tire": solid(0.8, dirt=0.3), "signface": lit_letter(1.0), "signside": lit_letter(0.22),
    "glass": glass, "glowcloth": glowcloth, "leaf": leaf, "curtain": cloth(0.55), "blind": blind, "books": books,
    "months": picture("months", plan["strips"]["months"]["wide"], plan["strips"]["months"]["high"], 0.10),
}
scene = bpy.context.scene
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
GROUPS = ["rooms", "neon", "lamps", "signs", "key", "sky"]
view = scene.view_layers[0]
for g in GROUPS: view.lightgroups.add(name=g)
faces = 0
def lamp_(name):
    """what a lamp is made of. The beam goes into the colour: Blender guesses how much a lamp matters from the values that hang on nothing, and the strength has to be one of them"""
    _, r_, g_, b_, s_, *beam = name
    def build(node, math_, mat):
        if not beam: return node("Emission", in_Color=(r_, g_, b_, 1), in_Strength=s_).outputs[0]
        g = node("NewGeometry"); front = math_("MAXIMUM", node("VectorMath", operation="DOT_PRODUCT", in_0=g.outputs["Normal"], in_1=g.outputs["Incoming"]).outputs["Value"], 0.0)
        return node("Emission", in_Color=node("VectorMath", operation="SCALE", in_0=(r_, g_, b_), in_Scale=math_("POWER", front, float(beam[0]))).outputs[0], in_Strength=s_ * (beam[0] + 2) / 2).outputs[0]
    return build
for name, bag in bags.items():
    mesh = bpy.data.meshes.new(str(name))
    V_ = np.concatenate([c.reshape(-1, 3) for c, *_ in bag]); many = np.concatenate([np.full(len(c), c.shape[1], np.int32) for c, *_ in bag])
    mesh.vertices.add(len(V_)); mesh.vertices.foreach_set("co", V_.ravel())
    mesh.loops.add(len(V_)); mesh.loops.foreach_set("vertex_index", np.arange(len(V_), dtype=np.int32))
    mesh.polygons.add(len(many)); mesh.polygons.foreach_set("loop_start", np.concatenate([[0], np.cumsum(many)[:-1]]).astype(np.int32))
    rgb = np.ones((len(many), 4), np.float32); rgb[:, :3] = np.concatenate([x for _, x, _, _ in bag])
    mesh.attributes.new("rgb", "FLOAT_COLOR", "FACE").data.foreach_set("color", rgb.ravel())
    mesh.attributes.new("tone", "FLOAT", "FACE").data.foreach_set("value", np.concatenate([x for _, _, x, _ in bag]).astype(np.float32))
    if name in ("books", "months", "glowcloth", "screen", "print"): mesh.uv_layers.new(name="UVMap").data.foreach_set("uv", np.concatenate([x.reshape(-1, 2) for *_, x in bag]).ravel())
    mesh.update(calc_edges=True)
    if isinstance(name, tuple):
        mat = material(name, lamp_(name))
    else: mat = material(name, made[name])
    mesh.materials.append(mat)
    o = bpy.data.objects.new(str(name), mesh); scene.collection.objects.link(o)
    o.lightgroup = name[0] if isinstance(name, tuple) else "rooms" if name in ("glowcloth", "screen") else "signs"
    faces += len(many)
bags.clear()
for name, bag in smooth.items():
    mesh = bpy.data.meshes.new("smooth " + str(name)); at_v = np.cumsum([0] + [len(v) for v, *_ in bag[:-1]])
    V_ = np.concatenate([v for v, *_ in bag]); F_ = np.concatenate([f + o_ for (_, f, _, _), o_ in zip(bag, at_v)]).astype(np.int32)
    mesh.vertices.add(len(V_)); mesh.vertices.foreach_set("co", V_.ravel())
    mesh.loops.add(F_.size); mesh.loops.foreach_set("vertex_index", F_.ravel())
    mesh.polygons.add(len(F_)); mesh.polygons.foreach_set("loop_start", np.arange(0, F_.size, 4, dtype=np.int32)); mesh.polygons.foreach_set("use_smooth", np.ones(len(F_), bool))
    rgb = np.ones((len(F_), 4), np.float32); rgb[:, :3] = np.concatenate([x for _, _, x, _ in bag])
    mesh.attributes.new("rgb", "FLOAT_COLOR", "FACE").data.foreach_set("color", rgb.ravel()); mesh.attributes.new("tone", "FLOAT", "FACE").data.foreach_set("value", np.concatenate([x for *_, x in bag]).astype(np.float32))
    mesh.update(calc_edges=True)
    if isinstance(name, tuple):
        mat = material(name, lamp_(name))
    else: mat = bpy.data.materials.get(name) or material(name, made[name])
    mesh.materials.append(mat); o = bpy.data.objects.new("smooth " + str(name), mesh); scene.collection.objects.link(o)
    o.lightgroup = name[0] if isinstance(name, tuple) else "signs"; faces += len(F_)
smooth.clear()
figures_in(); plants_in()
say(faces, "polygons,", len(bpy.data.objects), "objects")

# ---- the light from outside: the sky as we draw it, and the light of the planet ----
env_w, env_h = plan["env"]
img = bpy.data.images.new("env", env_w, env_h, float_buffer=True, is_data=True)
new_sky = os.path.join(HERE, "around.f16")  # the dusk of heaven.c from all sides; without it the sky of the live page
px = np.ones((env_w * env_h, 4), np.float32); px[:, :3] = np.fromfile(new_sky, np.float16).reshape(-1, 3) if os.path.exists(new_sky) else A["env"].reshape(-1, 3); img.pixels.foreach_set(px.ravel()); img.pack()
scene.world = bpy.data.worlds.new("sky"); scene.world.use_nodes = True
t = scene.world.node_tree
e = t.nodes.new("ShaderNodeTexEnvironment"); e.image = img
t.links.new(e.outputs[0], next(x for x in t.nodes if x.type == "BACKGROUND").inputs[0])
scene.world.lightgroup = "sky"
sun = bpy.data.lights.new("key", "SUN"); sun.energy, sun.color, sun.angle = math.pi * 0.10, (1.0, 0.56, 0.40), math.radians(40)  # the glow where the sun went down: low, wide and warm
o = bpy.data.objects.new("key", sun); o.lightgroup = "key"; scene.collection.objects.link(o)
from mathutils import Vector, Matrix
o.rotation_mode = "QUATERNION"; hr, hb = np.array(plan["cameras"]["city"]["right"]), np.array(plan["cameras"]["city"]["back"]); low_sun = np.array([-0.90 * hr[0] + 0.44 * hb[0], -0.90 * hr[1] + 0.44 * hb[1], 0.16])
o.rotation_quaternion = Vector(low_sun).to_track_quat("Z", "Y")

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
y.max_bounces, y.diffuse_bounces, y.glossy_bounces, y.transmission_bounces, y.transparent_max_bounces = 8, 3, 3, 4, 40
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
ROW0, ROW1 = PART * high // PARTS, (PART + 1) * high // PARTS; TOP, END = max(0, ROW0 - 32), min(high, ROW1 + 32)  # the denoiser looks at its neighbours, so a strip is drawn a little higher than it is kept
if PARTS > 1: r.use_border = r.use_crop_to_border = True; r.border_min_x, r.border_max_x, r.border_min_y, r.border_max_y = 0.0, 1.0, min(1.0, (high - END + 0.02) / high) if END < high else 0.0, min(1.0, (high - TOP + 0.02) / high)
say("drawing", wide, "x", high, "rows", ROW0, "to", ROW1, "with", spp, "samples")
bpy.ops.render.render(write_still=False)
say("drawn")
for name in GROUPS + ["position", "alpha"]:
    img = bpy.data.images.load(os.path.abspath(f"{out}/{name}{scene.frame_current:04d}.exr")); img.colorspace_settings.name = "Non-Color"
    assert tuple(img.size) == (wide, END - TOP), (tuple(img.size), wide, TOP, END)
    px = np.empty(wide * (END - TOP) * 4, np.float32); img.pixels.foreach_get(px)
    px = px.reshape(END - TOP, wide, 4)[::-1][ROW0 - TOP : ROW1 - TOP]
    px[..., : 1 if name == "alpha" else 3].astype(np.float32 if name == "position" else np.float16).tofile(f"{out}/{name}.raw")
    os.remove(f"{out}/{name}{scene.frame_current:04d}.exr")
json.dump(dict(wide=wide, high=high, rows=[ROW0, ROW1], shot=shot, samples=spp, groups=GROUPS, seconds=time.time() - began, camera=c), open(f"{out}/shot.json", "w"))
say("done")
