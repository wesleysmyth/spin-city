# Runs inside make.py after ground.py and before the plain shapes of the plan are drawn, and shares its names. What stands on the rim, built like a works builds it:
# tanks with ladders and valves, pipes with flanges, boxes with fans, containers, and the docks with their ships.
# The plan keeps its say: where a thing stands and how large it is comes from there, nothing here looks like a lit window.
PAINTED = []  # words for make.py to paint: text, height of a capital, colour, where a point (x, y) of the word is in the world (x and y in metres), how often to cut its triangles
GALVA, DARK_, OFFWHITE, RED_, YELLOW_ = (0.34, 0.345, 0.35), (0.045, 0.046, 0.05), (0.46, 0.45, 0.42), (0.34, 0.022, 0.014), (0.50, 0.33, 0.03)

UNIT = FIXED = 0.34525669  # a metre for things whose size in the plan is the same in every city; M, the metre of people and doors, depends on how busy the year was. Who uses these tools says which one counts
def turned_(mat, p, shape, rgb=None, n=12, tone=None):
    """the lathe of ground.py with the metre that counts here"""
    lathe(mat, p, [(a * UNIT / M, h * UNIT / M) for a, h in shape], rgb, n, tone)
def spot_(b, x, y, z, foot):
    """places in metres around the middle of the prisms b: along the ring, outwards, and up from foot (in units)"""
    b, x, y, z, foot = np.broadcast_arrays(b, x, y, z, foot); return world(b, x * UNIT, y * UNIT, foot + z * UNIT)
def ways_(b):
    """along the ring, outwards, up: the directions that belong to spot_"""
    c, s = A["CA"][b], A["SA"][b]; return np.stack([np.stack([-s, c, 0 * c], -1), np.stack([c, s, 0 * c], -1), np.broadcast_to(up, (len(b), 3))], 1)
def fillet(points, rad, k=7):
    """a way around corners instead of through them"""
    p = np.array(points, float); out_ = [p[0]]
    for a, b, c in zip(p[:-2], p[1:-1], p[2:]):
        u, v = (a - b) / np.linalg.norm(a - b), (c - b) / np.linalg.norm(c - b); t = np.linspace(0, 1, k)[:, None]; out_ += list((1 - t) ** 2 * (b + rad * u) + 2 * t * (1 - t) * b + t**2 * (b + rad * v))
    return np.array(out_ + [p[-1]])
def sweep_(mat, path, r, normal, rgb, n=10, closed=False):
    """a round skin along a path (things, points, 3); normal: a direction that the path never takes"""
    t = np.roll(path, -1, 1) - np.roll(path, 1, 1) if closed else np.gradient(path, axis=1); t = t / np.maximum(np.linalg.norm(t, axis=-1, keepdims=True), 1e-12)
    u = np.cross(t, normal[:, None]); u /= np.maximum(np.linalg.norm(u, axis=-1, keepdims=True), 1e-12); v = np.cross(t, u); a = np.arange(n) / n * TAU; k, m = path.shape[:2]
    r = np.broadcast_to(np.asarray(r, float), (k, m)) * UNIT; p = path[:, :, None] + (u[:, :, None] * np.cos(a)[None, None, :, None] + v[:, :, None] * np.sin(a)[None, None, :, None]) * r[:, :, None, None]
    if closed: p = np.concatenate([p, p[:, :1]], 1)
    skin_of(mat, p.reshape(k, -1, 3), grid(p.shape[1], n), rgb)
def pipe_(mat, b, points, r, rgb, foot, n=12, bend=None, closed=False, smooth_=True):
    """a pipe through points (along, outwards, up; in metres) that lie in one plane; the same for all b"""
    p = np.array(points, float); turn_ = np.zeros(3)
    for i in range(len(p) - 2): turn_ = turn_ + np.abs(np.cross(p[i + 1] - p[i], p[i + 2] - p[i + 1]))
    if np.linalg.norm(turn_) < 1e-9: turn_ = np.eye(3)[np.argmin(np.abs(p[-1] - p[0]))]
    else:
        i = max(range(len(p) - 2), key=lambda j: np.linalg.norm(np.cross(p[j + 1] - p[j], p[j + 2] - p[j + 1]))); turn_ = np.cross(p[i + 1] - p[i], p[i + 2] - p[i + 1])
    if len(p) > 2 and smooth_ and not closed: p = fillet(p, 3 * np.max(r) if bend is None else bend)
    sweep_(mat, spot_(b[:, None], p[None, :, 0], p[None, :, 1], p[None, :, 2], np.broadcast_to(foot, len(b))[:, None]), r, np.einsum("kij,i->kj", ways_(b), turn_ / np.linalg.norm(turn_)), rgb, n, closed)
def axle_(mat, b, at, way, shape, rgb, foot, n=20):
    """a turned thing on an axle of any direction: shape is a list of (radius, how far along the axle), in metres; a new list for each sharp corner"""
    w = np.einsum("kij,i->kj", ways_(b), np.array(way, float) / np.linalg.norm(way)); u = np.cross(w, up) if abs(way[2]) < 0.9 else np.cross(w, ways_(b)[:, 1]); u /= np.linalg.norm(u, axis=1)[:, None]; v = np.cross(w, u); p = spot_(b, *at, foot); a = np.arange(n) / n * TAU
    for run in shape if isinstance(shape[0], list) else [shape]:
        r, h = np.array(run, float).T * UNIT; skin_of(mat, (p[:, None, None] + w[:, None, None] * h[None, :, None, None] + (u[:, None, None] * np.cos(a)[None, None, :, None] + v[:, None, None] * np.sin(a)[None, None, :, None]) * r[None, :, None, None]).reshape(len(b), -1, 3), grid(len(r), n), rgb)
def steps_(*corners):
    """the outline of a turned thing with sharp corners: one piece between each two"""
    return [[a, b] for a, b in zip(corners[:-1], corners[1:])]
def slab_(mat, b, x, y, z, hx, hy, hz, rgb, foot, tone=None):
    """a box: its middle and its half sizes in metres"""
    f = np.broadcast_to(np.asarray(foot, float), len(b)); o = np.ones(len(b)); block(mat, b, x * UNIT * o, y * UNIT * o, f + (z - hz) * UNIT, f + (z + hz) * UNIT, hx * UNIT, hy * UNIT, rgb, tone)
def sheet_(mat, b, corners, rgb, foot, tone=None):
    """flat pieces: corners (pieces, 4, 3) in metres, the same at every b"""
    c = np.array(corners, float).reshape(-1, 4, 3); k, m = len(b), len(c); p = spot_(b[:, None, None], c[None, ..., 0], c[None, ..., 1], c[None, ..., 2], np.broadcast_to(foot, k)[:, None, None])
    rgb = np.asarray(rgb, float); add(mat, p.reshape(-1, 4, 3), np.repeat(rgb, m, 0) if rgb.ndim == 2 and len(rgb) == k else np.tile(rgb, (k, 1)) if rgb.ndim == 2 else rgb, tone)
def flood_(b, x, y, z, foot, strength, colour, half=(0.10, 0.10), drop=0.0, hood=0.05):
    """a lamp under a hood that only looks down"""
    slab_("dark", b, x, y, z + 0.02 + hood / 2, half[0] + 0.05, half[1] + 0.05, hood / 2, DARK_, foot); lip = 0.02
    for e, f, hx, hy in [(1, 0, 0.006, half[1] + 0.05), (-1, 0, 0.006, half[1] + 0.05), (0, 1, half[0] + 0.05, 0.006), (0, -1, half[0] + 0.05, 0.006)]: slab_("dark", b, x + e * (half[0] + 0.044), y + f * (half[1] + 0.044), z + 0.02 - 0.04, hx, hy, 0.045, DARK_, foot)
    c = np.array([(-1, -1), (-1, 1), (1, 1), (1, -1)], float) * half; sheet_(light("lamps", colour, strength, 2), b, np.stack([x + c[:, 0], y + c[:, 1], np.full(4, z + lip - 0.004)], 1)[None], (1, 1, 1), foot)
def bolts_(mat, b, at, way, r, many, foot, size=0.018, rgb=GALVA):
    """a ring of bolts"""
    w = np.array(way, float) / np.linalg.norm(way); u = np.cross(w, (0, 0, 1) if abs(w[2]) < 0.9 else (0, 1, 0)); u /= np.linalg.norm(u); v = np.cross(w, u)
    for i in range(many): t = (i + 0.5) / many * TAU; p = np.array(at, float) + (u * math.cos(t) + v * math.sin(t)) * r; rods(mat, spot_(b, *p, foot), spot_(b, *(p + w * size * 1.4), foot), size * UNIT, rgb=rgb, n=6)

def tanks_(b):
    """a tank: skirt, girdle, body with rings, a domed head; a ladder in a cage, a rail on top, manhole, gauge, valve, a name and a lamp"""
    R, group, foot, rim_ = 1.17, np.arange(len(b)) // 4, (A["Z"] - A["HZ"])[b], np.random.default_rng(9014); at = spot_(b, 0, 0, 0, foot)
    paint = np.array([(0.46, 0.45, 0.42), (0.27, 0.31, 0.31), (0.44, 0.38, 0.27), (0.50, 0.50, 0.49)])[(group * 3 + 1) % 4] * (0.93 + 0.14 * rim_.random(len(b)))[:, None]; band = np.array([RED_, (0.02, 0.12, 0.30), YELLOW_, (0.03, 0.20, 0.10)])[group % 4]
    head = [(R * math.cos(t), 7.75 + 0.62 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 9)]
    for run in steps_((1.30, 0.0), (1.30, 0.035), (R, 0.035), (R, 0.56), (1.22, 0.57), (1.22, 0.64), (R, 0.65)) + [[(R, 0.65), (R, 7.75)] + head[1:]]: turned_("welded", at, run, paint, 48)
    for h in (2.55, 5.05): [turned_("welded", at, run, paint * 0.9, 48) for run in steps_((R, h - 0.05), (1.24, h - 0.04), (1.24, h + 0.04), (R, h + 0.05))]
    turned_("welded", at, [(R + 0.004, 6.15), (R + 0.004, 6.75)], band, 48)
    on = lambda phi, out_=0.0, side=0.0: (math.sin(phi) * (R + out_) + math.cos(phi) * side, math.cos(phi) * (R + out_) - math.sin(phi) * side)  # a place at the angle phi from the front
    # ladder and cage
    for phi in (0.80,):
        for e in (-0.21, 0.21): pipe_("steel", b, [(*on(phi, 0.22, e), 0.15), (*on(phi, 0.22, e), 9.25)], 0.021, YELLOW_, foot, 8); [pipe_("steel", b, [(*on(phi, 0, e), h), (*on(phi, 0.22, e), h)], 0.014, YELLOW_, foot, 6) for h in (0.9, 3.0, 5.4, 7.5)]
        for h in np.arange(0.45, 8.6, 0.30): rods("steel", spot_(b, *on(phi, 0.22, -0.21), h, foot), spot_(b, *on(phi, 0.22, 0.21), h, foot), 0.012 * UNIT, rgb=GALVA, n=6)
        t = np.linspace(-0.22 * math.pi, 1.22 * math.pi, 15); hoop = [(0.37 * math.cos(x), 0.40 + 0.37 * math.sin(x)) for x in t]
        for h in np.arange(2.7, 9.1, 0.85): pipe_("steel", b, [(*on(phi, o_, s_), h) for s_, o_ in hoop], 0.014, YELLOW_, foot, 6, smooth_=False)
        for s_, o_ in hoop[1::3]: rods("steel", spot_(b, *on(phi, o_, s_), 2.7, foot), spot_(b, *on(phi, o_, s_), 9.05, foot), 0.011 * UNIT, rgb=YELLOW_, n=6)
    # a rail around the head
    t = np.arange(40) / 40 * TAU
    for h in (8.72, 9.14): pipe_("steel", b, [(1.06 * math.sin(x), 1.06 * math.cos(x), h) for x in t], 0.018, YELLOW_, foot, 6, closed=True)
    for x in t[::5]: rods("steel", spot_(b, 1.06 * math.sin(x), 1.06 * math.cos(x), 7.9, foot), spot_(b, 1.06 * math.sin(x), 1.06 * math.cos(x), 9.14, foot), 0.018 * UNIT, rgb=YELLOW_, n=6)
    # out of its head into the pipe along the wall
    top = (-0.45 - foot[0]) / UNIT
    axle_("steel", b, (0, 0, 8.3), (0, 0, 1), steps_((0.15, 0.0), (0.15, 0.25), (0.25, 0.25), (0.25, 0.36), (0.13, 0.36)), GALVA, foot); pipe_("steel", b, [(0, 0, 8.6), (0, 0, 9.75), (0, -1.15, 9.75), (0, -1.15, top)], 0.125, GALVA, foot, 16, 0.36)
    axle_("steel", b, (0, -1.15, 10.3), (0, 0, 1), steps_((0.125, 0.0), (0.21, 0.0), (0.21, 0.09), (0.125, 0.09)), GALVA, foot)
    # manhole
    x, y = on(-0.12); w = (math.sin(-0.12), math.cos(-0.12), 0); axle_("welded", b, (x * 0.96, y * 0.96, 1.35), w, steps_((0.30, 0.0), (0.30, 0.16), (0.385, 0.16), (0.385, 0.24), (0.0, 0.245)), paint * 0.85, foot, 28); bolts_("steel", b, (x * 0.96 + w[0] * 0.24, y * 0.96 + w[1] * 0.24, 1.35), w, 0.345, 16, foot)
    pipe_("steel", b, [(x + w[0] * 0.20 - 0.1, y + w[1] * 0.20, 1.35), (x + w[0] * 0.28 - 0.1, y + w[1] * 0.28, 1.35), (x + w[0] * 0.28 + 0.1, y + w[1] * 0.28, 1.35), (x + w[0] * 0.20 + 0.1, y + w[1] * 0.20, 1.35)], 0.012, GALVA, foot, 6, 0.03)
    # a gauge: glass in front of a white scale
    phi = -0.66; d = lambda o_, s_, z_: (*on(phi, o_, s_), z_); pipe_("steel", b, [d(-0.02, 0, 1.2), d(0.15, 0, 1.2), d(0.15, 0, 7.3), d(-0.02, 0, 7.3)], 0.026, GALVA, foot, 8, 0.06); sheet_("paint", b, [[d(0.10, 0.05, 1.5), d(0.10, 0.19, 1.5), d(0.10, 0.19, 7.0), d(0.10, 0.05, 7.0)]], (0.62, 0.62, 0.60), foot)
    sheet_("dark", b, [[d(0.104, 0.05, h), d(0.104, 0.05 + (0.11 if i % 4 == 0 else 0.055), h), d(0.104, 0.05 + (0.11 if i % 4 == 0 else 0.055), h + 0.018), d(0.104, 0.05, h + 0.018)] for i, h in enumerate(np.arange(1.6, 6.95, 0.125))], (0.02, 0.02, 0.02), foot)
    # the valve at its foot
    phi = 0.30; w = (math.sin(phi), math.cos(phi), 0); d = lambda o_, z_: (*on(phi, o_), z_); pipe_("steel", b, [d(-0.05, 0.98), d(0.52, 0.98), d(0.52, -0.55)], 0.075, GALVA, foot, 14, 0.17)
    for o_ in (0.03, 0.14, 0.32): axle_("steel", b, d(o_, 0.98), w, steps_((0.075, 0.0), (0.145, 0.0), (0.145, 0.035), (0.075, 0.035)), GALVA, foot)
    axle_("welded", b, d(0.16, 0.98), w, [(0.08, 0.0), (0.135, 0.05), (0.135, 0.11), (0.08, 0.16)], RED_, foot); rods("steel", spot_(b, *d(0.245, 1.05), foot), spot_(b, *d(0.245, 1.36), foot), 0.017 * UNIT, rgb=GALVA, n=8)
    cx, cy, _ = d(0.245, 0); pipe_("steel", b, [(cx + 0.15 * math.cos(x), cy + 0.15 * math.sin(x), 1.34) for x in np.arange(20) / 20 * TAU], 0.014, RED_, foot, 8, closed=True)
    for x in (0, math.pi / 3, 2 * math.pi / 3): rods("steel", spot_(b, cx + 0.15 * math.cos(x), cy + 0.15 * math.sin(x), 1.34, foot), spot_(b, cx - 0.15 * math.cos(x), cy - 0.15 * math.sin(x), 1.34, foot), 0.010 * UNIT, rgb=RED_, n=6)
    # what is in it: four colours in a square that stands on its corner
    c = lambda s_, z_: (math.sin(s_ / R - 0.02) * (R + 0.022), math.cos(s_ / R - 0.02) * (R + 0.022), 3.15 + z_)
    for (s_, z_), rgb in zip([(0, 0.17), (-0.17, 0), (0.17, 0), (0, -0.17)], [(0.45, 0.02, 0.015), (0.02, 0.07, 0.34), (0.60, 0.42, 0.02), (0.62, 0.62, 0.60)]): sheet_("paint", b, [[c(s_, z_ - 0.16), c(s_ + 0.16, z_), c(s_, z_ + 0.16), c(s_ - 0.16, z_)]], rgb, foot)
    # its name, painted around it, and the lamp above
    for i, q in enumerate(b):
        word = lambda z0, q=q, f=foot[i]: lambda x, y: spot_(np.full(len(x), q), np.sin(x / R) * (R + 0.006), np.cos(x / R) * (R + 0.006), z0 + y, f)
        PAINTED.append((["LH2", "LOX", "N2", "H2O"][group[i] % 4], 0.52, (0.035, 0.037, 0.04), word(4.02), 2)); PAINTED.append((f"T{group[i] + 1:02d}-{i % 4 + 1}", 0.17, (0.035, 0.037, 0.04), word(3.66), 1))
    pipe_("steel", b, [(0, R - 0.02, 5.42), (0, R + 0.52, 5.62), (0, R + 0.58, 5.52)], 0.022, DARK_, foot, 8, 0.04); p = spot_(b, 0, R + 0.58, 5.50, foot); turned_("dark", p, [(0.0, 0.03), (0.05, 0.03), (0.16, -0.05), (0.19, -0.10), (0.18, -0.10), (0.05, 0.0)], DARK_, 20); turned_(light("lamps", KELVIN[2], 150), p, [(0.045, -0.02), (0.060, -0.07), (0.035, -0.11), (0.0, -0.12)], n=12)

def under_tanks_(b):
    """one frame for four tanks; b: the long box above them, which has their middle"""
    foot = np.full(len(b), -4.25)
    for y in (0.10, 1.35, 2.55): slab_("steel", b, 0, y, -0.14, 6.05, 0.10, 0.015, DARK_, foot); slab_("steel", b, 0, y, -0.26, 6.05, 0.008, 0.12, DARK_, foot); slab_("steel", b, 0, y, -0.38, 6.05, 0.10, 0.015, DARK_, foot)
    slab_("steel", b, 0, 1.25, -0.075, 6.10, 1.42, 0.045, (0.15, 0.15, 0.155), foot); slab_("line", b, 0, 2.66, -0.075, 6.10, 0.012, 0.05, YELLOW_, foot)
    for x in (-5.6, -2.9, 0.0, 2.9, 5.6): rods("steel", spot_(b, x, 2.45, -0.40, foot), spot_(b, x, -0.28, -2.05, foot), 0.065 * UNIT, rgb=DARK_, n=10); slab_("steel", b, x, 1.2, -0.27, 0.07, 1.40, 0.12, DARK_, foot); slab_("steel", b, x, -0.24, -2.05, 0.16, 0.03, 0.20, DARK_, foot)
    # the pipe that all four give into
    z = (A["Z"][b] + 4.25)[0] / UNIT; rods("steel", spot_(b, -6.2, 0.02, z, foot), spot_(b, 6.2, 0.02, z, foot), 0.17 * UNIT, rgb=GALVA, n=20)
    for x in (-6.2, -4.35 + 0.75, -0.72, 2.2, 5.1, 6.2): axle_("steel", b, (x - 0.05, 0.02, z), (1, 0, 0), steps_((0.0, 0.0), (0.255, 0.0), (0.255, 0.10), (0.0, 0.10)), GALVA, foot)
    for x in (-5.0, -1.9, 1.0, 3.8): slab_("steel", b, x, -0.12, z - 0.20, 0.05, 0.22, 0.025, DARK_, foot); slab_("steel", b, x, -0.30, z - 0.05, 0.05, 0.02, 0.30, DARK_, foot)

def pipes_(c):
    """nine pipes side by side, clamped to three beams; a cupboard for the current and a cooler with two fans. c: the cupboard, which has the number after the third beam"""
    rim_ = np.random.default_rng(9015); wall = -0.14 / UNIT; foot0 = -4.8
    KINDS_ = [(GALVA, "steel", 1.0), ((0.44, 0.45, 0.46), "welded", 1.0), (RED_, "welded", 0.42), (YELLOW_, "welded", 0.50), ((0.05, 0.14, 0.08), "welded", 0.72), ((0.30, 0.29, 0.27), "welded", 0.86)]
    for q in c:
        for k in range(9):
            v = np.array([q - 12 + k]); what = KINDS_[rim_.choice(6, p=[0.26, 0.24, 0.12, 0.10, 0.10, 0.18])]; r = 0.24 * what[2]; high = 2 * A["HZ"][v[0]] / UNIT; rgb = np.array(what[0]) * (0.85 + 0.3 * rim_.random()); y = wall + 0.10 + 0.24 + r - 0.24
            pipe_(what[1], v, [(0, wall - 0.05, 0.0), (0, y, 0.0), (0, y, high), (0, wall - 0.05, high)], r, rgb, np.full(1, foot0), 18, min(0.30, y - wall - 0.02) if r > 0.15 else 0.20)
            for h in 0.7 + (high - 1.4) * np.sort(rim_.random(3)): axle_("steel", v, (0, y, h), (0, 0, 1), steps_((r, 0.0), (r * 1.33 + 0.02, 0.0), (r * 1.33 + 0.02, 0.05), (r * 1.33 + 0.02, 0.052), (r, 0.052)), GALVA, np.full(1, foot0), 18); axle_("steel", v, (0, y, h + 0.062), (0, 0, 1), steps_((r, 0.0), (r * 1.33 + 0.02, 0.0), (r * 1.33 + 0.02, 0.05), (r, 0.05)), GALVA, np.full(1, foot0), 18); bolts_("steel", v, (0, y, h + 0.11), (0, 0, 1), r * 1.18 + 0.01, 8, np.full(1, foot0), 0.014)
            for z_ in (1.2, 2.4, 3.5): axle_("steel", v, (0, y, (z_ + 0.045) / UNIT - 0.03), (0, 0, 1), steps_((r, 0.0), (r + 0.014, 0.0), (r + 0.014, 0.06), (r, 0.06)), DARK_, np.full(1, foot0), 18) if z_ / UNIT < high - 0.4 else None
            if rim_.random() < 0.35:  # somebody can close it
                h = 1.4 + 1.6 * rim_.random(); axle_("welded", v, (0, y, h - 0.16), (0, 0, 1), [(r, 0.0), (r + 0.10, 0.08), (r + 0.10, 0.24), (r, 0.32)], RED_ if what[0] != RED_ else DARK_, np.full(1, foot0), 18); rods("steel", spot_(v, 0, y + r, h, foot0), spot_(v, 0, y + r + 0.34, h, foot0), 0.016 * UNIT, rgb=GALVA, n=8)
                pipe_("steel", v, [(0.17 * math.cos(x), y + r + 0.32, h + 0.17 * math.sin(x)) for x in np.arange(20) / 20 * TAU], 0.014, RED_, np.full(1, foot0), 8, closed=True); [rods("steel", spot_(v, 0.17 * math.cos(x), y + r + 0.32, h + 0.17 * math.sin(x), foot0), spot_(v, -0.17 * math.cos(x), y + r + 0.32, h - 0.17 * math.sin(x), foot0), 0.010 * UNIT, rgb=RED_, n=6) for x in (0, math.pi / 3, 2 * math.pi / 3)]
    for k in (-3, -2, -1):  # channels of steel, held by consoles in the wall
        v = c + k; f = A["Z"][v]; front = 0.30
        slab_("steel", v, 0, front, 0, 6.05, 0.006, 0.09, DARK_, f); [slab_("steel", v, 0, front - 0.04, e * 0.086, 6.05, 0.04, 0.005, DARK_, f) for e in (-1, 1)]
        for x in (-5.9, -3.0, 0.0, 3.0, 5.9): slab_("steel", v, x, -0.06, -0.10, 0.035, 0.38, 0.012, DARK_, f); slab_("steel", v, x, -0.415, -0.12, 0.08, 0.02, 0.16, DARK_, f)
    # the cupboard: 2.9 m wide, two doors, slots for air, a roof that keeps the rain off
    f = A["Z"][c]; hx, hy, hz = 1.42, 0.84, 1.0; y = hy; body = np.array([(0.30, 0.32, 0.31), (0.40, 0.39, 0.35), (0.13, 0.19, 0.20)])[np.arange(len(c)) % 3]
    slab_("welded", c, 0, 0, 0, hx, hy - 0.02, hz, body, f); slab_("welded", c, 0, 0.03, hz + 0.03, hx + 0.07, hy + 0.10, 0.03, body * 0.8, f)
    for e in (-1, 1):
        slab_("welded", c, e * 0.70, y - 0.012, -0.02, 0.675, 0.022, 0.93, body * 1.06, f)
        for z0 in (0.42, -0.78): [sheet_("welded", c, [[(e * 0.70 - 0.40, y + 0.012, z0 + i * 0.055), (e * 0.70 + 0.40, y + 0.012, z0 + i * 0.055), (e * 0.70 + 0.40, y + 0.050, z0 + i * 0.055 - 0.035), (e * 0.70 - 0.40, y + 0.050, z0 + i * 0.055 - 0.035)]], body * 0.9, f) for i in range(7)]; sheet_("dark", c, [[(e * 0.70 - 0.40, y + 0.0115, z0 - 0.05), (e * 0.70 + 0.40, y + 0.0115, z0 - 0.05), (e * 0.70 + 0.40, y + 0.0115, z0 + 0.36), (e * 0.70 - 0.40, y + 0.0115, z0 + 0.36)]], (0.01, 0.01, 0.01), f)
        slab_("steel", c, e * 0.09, y + 0.035, -0.02, 0.014, 0.022, 0.16, GALVA, f); [rods("steel", spot_(c, e * 1.385, y + 0.018, h, f), spot_(c, e * 1.385, y + 0.018, h + 0.14, f), 0.018 * UNIT, rgb=GALVA, n=8) for h in (-0.75, -0.07, 0.6)]
    sheet_("paint", c, [[(0.70 - 0.17, y + 0.0125, 0.02), (0.70 + 0.17, y + 0.0125, 0.02), (0.70 + 0.001, y + 0.0125, 0.32), (0.70 - 0.001, y + 0.0125, 0.32)]], (0.60, 0.42, 0.02), f); sheet_("dark", c, [[(0.685, y + 0.014, 0.07), (0.705, y + 0.014, 0.14), (0.735, y + 0.014, 0.14), (0.70, y + 0.014, 0.25)]], (0.01, 0.01, 0.01), f)
    for x in (-1.05, -0.85, -0.65, 0.95): pipe_("steel", c, [(x, -0.2, -hz), (x, -0.2, -2.1), (x, -1.5, -2.1)], 0.045, GALVA, f, 10, 0.16)
    flood_(c, 0.0, y + 0.13, hz - 0.03, f, 110, KELVIN[2], (0.30, 0.035), hood=0.03)
    # the cooler: two fans behind a guard of wire
    v = c + 2; f = A["Z"][v]; hx, hy, hz = 1.72, 0.70, 0.71; slab_("welded", v, 0, 0, 0, hx, hy, hz, (0.42, 0.42, 0.40), f); [slab_("steel", v, e * 1.3, -0.30, -hz - 0.06, 0.05, 1.0, 0.05, DARK_, f) for e in (-1, 1)]
    for e in (-1, 1):
        x = e * 0.84; axle_("welded", v, (x, hy, 0), (0, 1, 0), steps_((0.66, 0.0), (0.66, 0.07), (0.59, 0.07), (0.59, 0.003)), (0.36, 0.36, 0.35), f, 32); axle_("dark", v, (x, hy + 0.004, 0), (0, 1, 0), [(0.60, 0.0), (0.0, 0.001)], (0.008, 0.008, 0.009), f, 32); axle_("dark", v, (x, hy + 0.01, 0), (0, 1, 0), steps_((0.15, 0.0), (0.15, 0.05), (0.0, 0.055)), (0.05, 0.05, 0.05), f, 16)
        for i in range(5):
            t = i / 5 * TAU + 0.3 * e; u_, w_ = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)]); q_ = [(*(u_ * 0.14), 0.02), (*(u_ * 0.14 + w_ * 0.13), 0.05), (*(u_ * 0.55 + w_ * 0.30), 0.05), (*(u_ * 0.56), 0.015)]; sheet_("steel", v, [[(x + p_[0], hy + p_[2], p_[1]) for p_ in q_]], (0.09, 0.09, 0.095), f)
        for r in (0.20, 0.33, 0.46, 0.59): pipe_("steel", v, [(x + r * math.cos(t), hy + 0.085, r * math.sin(t)) for t in np.arange(28) / 28 * TAU], 0.006, GALVA, f, 5, closed=True)
        for t in (0.4, 0.4 + math.pi / 2): rods("steel", spot_(v, x + 0.63 * math.cos(t), hy + 0.085, 0.63 * math.sin(t), f), spot_(v, x - 0.63 * math.cos(t), hy + 0.085, -0.63 * math.sin(t), f), 0.007 * UNIT, rgb=GALVA, n=5)

def containers_(b):
    """steel boxes with walls in folds, posts with castings at the corners, a number, and rust where they were hit"""
    rim_ = np.random.default_rng(9016); hx, hy, hz = A["HX"][b[0]] / UNIT, A["HY"][b[0]] / UNIT, A["HZ"][b[0]] / UNIT; f = A["Z"][b]; n = len(b)
    paint = np.array([(0.22, 0.035, 0.022), (0.022, 0.075, 0.17), (0.40, 0.11, 0.018), (0.30, 0.30, 0.29), (0.035, 0.13, 0.085), (0.50, 0.49, 0.46), (0.10, 0.045, 0.10), (0.42, 0.28, 0.03)])[rim_.choice(8, n, p=[0.22, 0.20, 0.13, 0.13, 0.11, 0.12, 0.03, 0.06])] * (0.62 + 0.38 * rim_.random(n))[:, None]; paint = paint + (paint.mean(1, keepdims=True) * 1.15 + 0.012 - paint) * (0.12 + 0.45 * rim_.random(n))[:, None]  # the sun took some of the colour
    slab_("crate", b, 0, -0.03, 0.01, hx - 0.03, hy - 0.05, hz - 0.03, paint * 0.92, f)
    x0, pitch = -hx + 0.13, 0.208; many = int((2 * hx - 0.26) / pitch); pitch = (2 * hx - 0.26) / many; line = [(x0 + (i + t) * pitch, d) for i in range(many) for t, d in ((0.0, 0.0), (0.34, 0.0), (0.50, -0.036), (0.84, -0.036))] + [(hx - 0.13, 0.0)]
    sheet_("crate", b, [[(xa, hy - 0.012 + da, -hz + 0.13), (xb, hy - 0.012 + db, -hz + 0.13), (xb, hy - 0.012 + db, hz - 0.09), (xa, hy - 0.012 + da, hz - 0.09)] for (xa, da), (xb, db) in zip(line[:-1], line[1:])], paint, f)
    slab_("crate", b, 0, hy - 0.04, -hz + 0.065, hx, 0.04, 0.065, paint * 0.95, f); slab_("crate", b, 0, hy - 0.035, hz - 0.045, hx, 0.035, 0.045, paint * 0.95, f)
    for e in (-1, 1):
        slab_("crate", b, e * (hx - 0.065), hy - 0.05, 0, 0.065, 0.05, hz - 0.02, paint * 0.95, f)
        for z in (-hz + 0.06, hz - 0.06): slab_("steel", b, e * (hx - 0.085), hy - 0.075, z, 0.09, 0.085, 0.062, (0.16, 0.15, 0.145), f); sheet_("dark", b, [[(e * (hx - 0.085) - 0.035, hy + 0.0115, z - 0.028), (e * (hx - 0.085) + 0.035, hy + 0.0115, z - 0.028), (e * (hx - 0.085) + 0.035, hy + 0.0115, z + 0.028), (e * (hx - 0.085) - 0.035, hy + 0.0115, z + 0.028)]], (0.004, 0.004, 0.004), f)
    for i, q in enumerate(b):
        pale = (0.60, 0.60, 0.58) if paint[i].max() < 0.42 else (0.05, 0.05, 0.05); flat_ = lambda x_, z_, q=q, f_=f[i]: lambda x, y: spot_(np.full(len(x), q), x_ + x, hy - 0.006, z_ + y, f_)
        PAINTED.append((f"SPCU {rim_.integers(100000, 999999)} {rim_.integers(10)}", 0.115, pale, flat_(hx - 0.95, hz - 0.33), 0))
        if rim_.random() < 0.45: PAINTED.append((str(rim_.choice(["SPIN", "HALO", "NIMBUS", "STRATUS", "ORBITAL"])), 0.42, pale, flat_(-0.35, -0.22), 0))
def racks_(p):
    """what the containers stand on; p: the left post of each rack"""
    f = np.full(len(p), -5 + 0.72); m = 2.15 / UNIT
    for j in range(5): [slab_("steel", p, m, y, j * 0.6 / UNIT - 0.02, 2.13 / UNIT, 0.05, 0.06, (0.36, 0.13, 0.02), f) for y in (-0.95, 0.72)]
    for x in (0, m * 2 / 3, m * 4 / 3, 2 * m): [slab_("steel", p, x, y, 4.6, 0.05, 0.05, 4.75, (0.035, 0.07, 0.13), f) for y in (0.84,)]
    for x in (m / 3, m * 5 / 3): slab_("steel", p, x, 1.43, 9.08, 0.03, 0.60, 0.03, GALVA, f); flood_(p, x, 1.95, 8.93, f, 120, KELVIN[1], (0.24, 0.10))  # somebody has to read the numbers at night

def docks_(d):
    """a dock: a gate of steel behind, posts with warning stripes, lamps under the beam that look down, a floor with its marks, and the ship"""
    rim_ = np.random.default_rng(9017); n = len(d); foot = np.full(n, -5 + 0.812); wall, edge = -0.3 / UNIT, 1.6 / UNIT; half = 1.87 / UNIT; top = 3.34 / UNIT  # the coordinates start at the beam, which stands 0.3 out from the wall
    steel_ = np.array([(0.13, 0.17, 0.19), (0.20, 0.20, 0.20), (0.24, 0.20, 0.13), (0.10, 0.15, 0.13)])[rim_.integers(4, size=n)]; rolled = np.arange(n) % 2 == 0; back = wall + 0.25
    if rolled.any():  # a gate that rolls up: narrow slats
        h = np.arange(0, top - 0.02, 0.155); v = d[rolled]; sheet_("welded", v, [q for z in h for q in ([(-half, back, z), (half, back, z), (half, back + 0.030, z + 0.045), (-half, back + 0.030, z + 0.045)], [(-half, back + 0.030, z + 0.045), (half, back + 0.030, z + 0.045), (half, back + 0.030, z + 0.110), (-half, back + 0.030, z + 0.110)], [(-half, back + 0.030, z + 0.110), (half, back + 0.030, z + 0.110), (half, back, z + 0.155), (-half, back, z + 0.155)])], steel_[rolled], foot[rolled])
        for x in (-half + 0.08, half - 0.08): slab_("steel", v, x, back + 0.05, top / 2, 0.10, 0.06, top / 2, GALVA, foot[rolled])
    if (~rolled).any():  # or one of four leaves with ribs
        v, f, c = d[~rolled], foot[~rolled], steel_[~rolled]; w = half / 2
        for i in range(4):
            x = -half + w * (i + 0.5); slab_("welded", v, x, back, top / 2, w / 2 - 0.02, 0.03, top / 2, c * (1.0 if i % 2 else 0.93), f); [slab_("welded", v, x + e * (w / 2 - 0.10), back + 0.05, top / 2, 0.06, 0.03, top / 2 - 0.1, c * 0.9, f) for e in (-1, 1)]
            for z in np.arange(0.35, top, 1.55): slab_("welded", v, x, back + 0.05, z, w / 2 - 0.12, 0.03, 0.06, c * 0.9, f)
        slab_("welded", v, -half + w * 0.5, back + 0.075, 1.05, 0.50, 0.012, 1.02, c * 1.15, f); rods("steel", spot_(v, -half + w * 0.5 + 0.38, back + 0.11, 0.98, f), spot_(v, -half + w * 0.5 + 0.38, back + 0.11, 1.18, f), 0.014 * UNIT, rgb=GALVA, n=8)  # a door for people in the first leaf
    # the floor: a strip of warning along the edge, lines to steer by, a ring to land in
    z = 0.006; low, far_ = back + 0.15, edge - 0.10
    sheet_("line", d, [[(-half, far_ - 0.30, z), (half, far_ - 0.30, z), (half, far_ - 0.18, z), (-half, far_ - 0.18, z)]] + [[(x - 0.04, low + 0.5, z), (x + 0.04, low + 0.5, z), (x + 0.04, far_ - 0.45, z), (x - 0.04, far_ - 0.45, z)] for x in (-3.55, 3.55)], YELLOW_, foot)
    t = np.linspace(0, TAU, 49); mid = (low + far_) / 2; sheet_("line", d, [[(r0 * math.cos(a), mid + r0 * math.sin(a), z), (r0 * math.cos(b_), mid + r0 * math.sin(b_), z), (r1 * math.cos(b_), mid + r1 * math.sin(b_), z), (r1 * math.cos(a), mid + r1 * math.sin(a), z)] for r0, r1 in ((2.05, 2.17),) for a, b_ in zip(t[:-1], t[1:])], (0.60, 0.60, 0.57), foot)
    k = np.arange(-half + 0.2, half - 0.2, 0.44); sheet_("line", d, [[(x, edge + 0.004, -0.24), (x + 0.22, edge + 0.004, -0.24), (x + 0.44, edge + 0.004, -0.02), (x + 0.22, edge + 0.004, -0.02)] for x in k[:-1]], YELLOW_, foot); sheet_("dark", d, [[(-half, edge + 0.002, -0.25), (half, edge + 0.002, -0.25), (half, edge + 0.002, -0.01), (-half, edge + 0.002, -0.01)]], (0.015, 0.015, 0.015), foot)
    slab_("steel", d, 0, edge - 0.05, 0.06, half - 0.05, 0.05, 0.06, (0.10, 0.10, 0.105), foot)
    for x in np.linspace(-half + 0.5, half - 0.5, 6): p = spot_(d, x, edge - 0.05, 0.12, foot); turned_("steel", p, [(0.075, 0.0), (0.07, 0.02), (0.045, 0.022)], GALVA, 12); turned_(light("lamps", (1.0, 0.55, 0.10), 9), p, [(0.045, 0.02), (0.04, 0.05), (0.0, 0.06)], n=10)
    # the posts: stripes up to where a ship can hit them, and a thin tube of light in a channel
    for e in (-1, 1):
        x = e * 2.0 / UNIT; h = np.arange(-0.4, 1.7, 0.36); w = 0.13 / UNIT; y = 0.32 / UNIT + 0.006
        sheet_("dark", d, [[(x - w, y - 0.002, 0), (x + w, y - 0.002, 0), (x + w, y - 0.002, 1.75), (x - w, y - 0.002, 1.75)]], (0.015, 0.015, 0.015), foot); sheet_("line", d, [[(x - w, y, min(1.75, max(0, z0))), (x + w, y, min(1.75, max(0, z0 + 0.40))), (x + w, y, min(1.75, max(0, z0 + 0.58))), (x - w, y, min(1.75, max(0, z0 + 0.18)))] for z0 in h], YELLOW_, foot)
        slab_("steel", d, e * (half - 0.02), 0.58, top / 2, 0.06, 0.05, top / 2 - 0.15, (0.20, 0.20, 0.205), foot)
    lights = d[:, None] + np.array([-3, -1]); hue = HUE[lights[:, 0]] * 0.8 + 0.2; c = np.round(hue * 5) / 5
    for row in np.unique(c, axis=0):
        v = (c == row).all(1)
        for e in (-1, 1): x = e * (half - 0.02); sheet_(light("neon", row, 4.0), d[v], [[(x - 0.018, 0.634, 0.35), (x + 0.018, 0.634, 0.35), (x + 0.018, 0.634, top - 0.35), (x - 0.018, 0.634, top - 0.35)]], (1, 1, 1), foot[v])
    # lamps under the beam: they look down, so one sees the floor and not them
    awake = rim_.random(n) < 0.55; warm_ = rim_.random(n) < 0.35
    for w_, colour in ((warm_, KELVIN[1]), (~warm_, KELVIN[3])): [flood_(d[awake & w_], x, 1.5, top - 0.42, foot[awake & w_], 105, colour, (0.26, 0.11)) for x in (-3.3, 0.0, 3.3)] if (awake & w_).any() else None
    for x in (-3.3, 0.0, 3.3): slab_("steel", d, x, 1.15, top - 0.28, 0.03, 0.42, 0.03, DARK_, foot)
    # what carries the floor
    for x in (-4.6, 0.0, 4.6): rods("steel", spot_(d, x, edge - 0.5, -0.28, foot), spot_(d, x, wall, -2.15, foot), 0.095 * UNIT, rgb=DARK_, n=12); slab_("steel", d, x, wall + 0.03, -2.1, 0.24, 0.03, 0.26, DARK_, foot); slab_("steel", d, x, (edge + wall) / 2, -0.36, 0.09, (edge - wall) / 2 - 0.2, 0.10, DARK_, foot)
    # on the inner sides of the posts: an extinguisher, a hose on its reel
    x = half - 0.10; rods("carpaint", spot_(d, x, 0.15, 0.95, foot), spot_(d, x, 0.15, 1.42, foot), 0.075 * UNIT, rgb=(0.42, 0.012, 0.01), n=14); axle_("carpaint", d, (x, 0.15, 1.42), (0, 0, 1), [(0.075, 0.0), (0.05, 0.04), (0.02, 0.05), (0.02, 0.09), (0.0, 0.09)], (0.42, 0.012, 0.01), foot, 14)
    at = (-half, 0.05, 1.35); axle_("carpaint", d, at, (1, 0, 0), steps_((0.33, 0.02), (0.33, 0.035), (0.24, 0.035), (0.24, 0.02)), (0.36, 0.014, 0.01), foot, 28); axle_("carpaint", d, (-half + 0.20, 0.05, 1.35), (1, 0, 0), steps_((0.33, 0.0), (0.33, 0.015), (0.27, 0.015), (0.27, 0.0)), (0.36, 0.014, 0.01), foot, 28); axle_("dark", d, (-half + 0.035, 0.05, 1.35), (1, 0, 0), [(0.15, 0.0), (0.29, 0.005), (0.30, 0.04), (0.285, 0.08), (0.30, 0.12), (0.29, 0.16), (0.10, 0.163), (0.0, 0.165)], (0.02, 0.02, 0.022), foot, 28)
    for t in (0, math.pi / 3, 2 * math.pi / 3): rods("carpaint", spot_(d, -half + 0.21, 0.05 + 0.3 * math.cos(t), 1.35 + 0.3 * math.sin(t), foot), spot_(d, -half + 0.21, 0.05 - 0.3 * math.cos(t), 1.35 - 0.3 * math.sin(t), foot), 0.012 * UNIT, rgb=(0.36, 0.014, 0.01), n=6)
    return d[DOCKED], foot[DOCKED]

def bulkheads_(b):
    """the small lamps on the wall along the walk: a dome of glass behind two bars"""
    f = A["Z"][b]; axle_("dark", b, (0, -0.14, 0), (0, 1, 0), steps_((0.13, 0.0), (0.13, 0.07), (0.10, 0.08)), DARK_, f, 20); axle_(light("lamps", KELVIN[1], 16), b, (0, -0.06, 0), (0, 1, 0), [(0.095, 0.0), (0.085, 0.05), (0.05, 0.085), (0.0, 0.095)], (1, 1, 1), f, 16)
    for w in ((1, 0), (0, 1)): pipe_("dark", b, [(w[0] * 0.115 * math.cos(t), -0.07 + 0.125 * math.sin(t), w[1] * 0.115 * math.cos(t)) for t in np.linspace(0, math.pi, 11)], 0.009, DARK_, f, 6, smooth_=False)

# ---- which ones they are: every thing on the rim has sizes that nothing else has, and its parts follow each other ----
sized = lambda x, y, z: np.flatnonzero(same(A["HX"], x) & same(A["HY"], y) & same(A["HZ"], z) & (A["Z"] < 0))
def claim(first, *parts):
    """these parts are built here: the plain shapes of the plan stay away. Each part is checked, so a plan that changes is noticed"""
    for k, sizes in parts: assert all(same(A[w][first + k], v).all() for w, v in zip(("HX", "HY", "HZ"), sizes) if v is not None), (k, sizes); OURS[first + k] = True
TANKS, HEADER, CUPBOARD, BOXES, RACK, DOCK, BULK = sized(0.43, 0.43, 1.45), sized(2.1, 0.09, 0.05), sized(0.5, 0.3, 0.35), sized(0.64, 0.3, 0.275), sized(0.05, 0.36, 1.7), sized(2.13, 0.32, 0.14), sized(0.06, 0.05, 0.04)
claim(TANKS, (0, (0.43, 0.43, 1.45)), (1, (0.34, 0.34, 0.08)), *[(k, (0.455, 0.455, 0.025)) for k in (2, 3, 4)], (5, (0.1, 0.01, 0.15)), (6, (0.05, 0.05, 0.6))); claim(HEADER, (0, (2.1, 0.09, 0.05)))
claim(CUPBOARD, *[(k, (0.09, 0.09, None)) for k in range(-12, -3)], *[(k, (2.1, 0.17, 0.045)) for k in (-3, -2, -1)], (0, (0.5, 0.3, 0.35)), (1, (0.3, 0.02, 0.03)), (2, (0.6, 0.25, 0.25)))
claim(BOXES, (0, (0.64, 0.3, 0.275)), *[(k, (0.025, 0.02, 0.225)) for k in range(1, 10)]); claim(RACK, (0, (0.05, 0.36, 1.7))); claim(BULK, (0, (0.06, 0.05, 0.04)))
claim(DOCK, (-3, (0.03, 0.06, 1.6)), (-1, (0.03, 0.06, 1.6)), (1, (1.9, 0.04, 1.725)), (3, (0.16, 0.03, 0.05)), (4, (0.16, 0.03, 0.05)), *[(k, (0.02, 0.8, 0.002)) for k in range(5, 12)])
DOCK_SHIPS = sized(0.42, 0.85, 0.21); claim(DOCK_SHIPS, (0, (0.42, 0.85, 0.21)), (1, (0.3, 0.2, 0.14)), (2, (0.26, 0.34, 0.1)), (3, (0.2, 0.2, 0.05)), (4, (1.2, 0.42, 0.035)), *[(k, (0.13, 0.55, 0.15)) for k in (5, 7)], *[(k, (0.07, 0.02, 0.07)) for k in (6, 8)], *[(k, (0.04, 0.04, 0.2)) for k in (9, 10)])
DOCKED = np.isin(DOCK, [DOCK[DOCK < s_].max() for s_ in DOCK_SHIPS]); RACK = RACK[::2]
def step_aside():
    """in the plan people walk where tanks, pipes and ships are solid now: they go and work on the floor of the nearest dock, next to its ship"""
    rim_ = np.random.default_rng(9019); i = np.flatnonzero(LEGS & (A["Z"] < -2) & (np.hypot(A["X"], A["Y"]) > 100)); turn = lambda b: np.arctan2(A["Y"][b], A["X"][b]); apart = lambda a, b: np.angle(np.exp(1j * (a[:, None] - b[None]))) * 100
    a, r = turn(i), np.hypot(A["X"][i], A["Y"][i]); blocked = np.concatenate([turn(HEADER), turn(CUPBOARD) - 0.01, turn(RACK) + 0.0215]); gates = turn(DOCK); away = apart(a, gates); near = np.abs(away).argmin(1); x = away[np.arange(len(i)), near]; feet = A["Z"][i] - A["HZ"][i]
    moved = (np.abs(apart(a, blocked)) < 2.3).any(1); beside = ~moved & (feet > -4.3) & DOCKED[near] & (np.abs(x) < 0.85); side = np.where(rim_.random(len(i)) < 0.5, -1, 1) * (0.92 + 0.72 * rim_.random(len(i))); far_ = 0.45 + 1.25 * rim_.random(len(i))
    for g in np.unique(near[moved]):  # a place of their own for each
        w = np.flatnonzero(moved & (near == g)); places = [(s * x_, y_) for s in (-1, 1) for x_ in (0.95, 1.28, 1.61) for y_ in (0.5, 0.88, 1.26, 1.64)]; order = rim_.permutation(len(places))
        for k, one in enumerate(w): side[one], far_[one] = np.array(places[order[k % len(places)]]) + 0.05 * rim_.standard_normal(2)
    new_a = np.where(moved | beside, gates[near] + side / 100, a); new_r = np.where(moved, 100.0 + far_, r); new_z = np.where(moved, -4.188, feet)
    for k in "XYZ": A[k] = A[k].copy()
    for part in range(3): A["X"][i + part] += np.cos(new_a) * new_r - np.cos(a) * r; A["Y"][i + part] += np.sin(new_a) * new_r - np.sin(a) * r; A["Z"][i + part] += new_z - feet
    return int(moved.sum()), int(beside.sum())
tanks_(TANKS); under_tanks_(HEADER); pipes_(CUPBOARD); containers_(BOXES); racks_(RACK); bulkheads_(BULK); home_, floor_ = docks_(DOCK)
SIZE_ = np.full((len(home_), 1), 0.235); liv_ = np.array([(0.50, 0.50, 0.49), (0.16, 0.17, 0.18), (0.035, 0.04, 0.05), (0.32, 0.30, 0.27), (0.42, 0.13, 0.03), (0.05, 0.10, 0.17)])[np.random.default_rng(9018).integers(6, size=len(home_))]
build_ships(home_, SIZE_, lambda x_, y_, z_: world(home_[:, None], -np.asarray(y_, float).ravel()[None] * SIZE_, np.asarray(x_, float).ravel()[None] * SIZE_ + 0.62, floor_[:, None] + np.asarray(z_, float).ravel()[None] * SIZE_), liv_)
say("the rim:", len(TANKS), "tanks,", len(CUPBOARD), "racks of pipes,", len(BOXES), "containers,", len(DOCK), "docks with", len(home_), "ships")
say("people who stepped aside:", *step_aside())

# ---- under it all: ribs of lattice, pipes that run around, and lamps that light the hull instead of looking like windows ----
CONES = [(90.0, 99.0, -12.5, -6.2), (66.0, 84.0, -20.0, -12.5), (34.0, 56.0, -31.0, -21.4), (7.0, 24.0, -50.0, -32.4)]  # lower and upper radius, lower and upper height
RUNG, WASH, TIP, SPOT = sized(0.09, 0.9, 0.08), sized(0.3, 0.3, 0.25), sized(0.16, 0.16, 0.5), sized(0.07, 0.07, 0.06)
RUNG = RUNG[::6]; claim(RUNG, *[(k, (0.09, 0.9, 0.08)) for k in range(6)]); claim(WASH, (0, (0.3, 0.3, 0.25))); claim(TIP, (0, (0.16, 0.16, 0.5))); claim(SPOT, (0, (0.07, 0.07, 0.06)))
def ribs_(q):
    """six steps of the plan become one beam of lattice that follows the hull"""
    p0, p1 = (np.stack([A["X"][q + k], A["Y"][q + k], A["Z"][q + k] + 0.55], -1) for k in (0, 5)); d = p1 - p0; p0, p1 = p0 - d * 0.09, p1 + d * 0.09; long_ = np.linalg.norm(p1 - p0, axis=1)
    side = np.stack([-A["SA"][q], A["CA"][q], 0 * A["CA"][q]], -1); out_ = np.cross(d, side); out_ /= np.linalg.norm(out_, axis=1)[:, None]; out_ *= np.where(out_[:, 2] > 0, -1, 1)[:, None]
    grey = np.array([(0.10, 0.10, 0.105), (0.17, 0.165, 0.155), (0.20, 0.085, 0.035)])[np.random.default_rng(9020).choice(3, len(q), p=[0.5, 0.35, 0.15])]; rail = [side * 0.62 * UNIT, -side * 0.62 * UNIT, out_ * 0.95 * UNIT]
    for o in rail: rods("steel", p0 + o, p1 + o, 0.085 * UNIT, rgb=grey, n=8)
    for near in (False, True):  # the short ones need fewer bays
        w = (long_ > 14) == near
        if not w.any(): continue
        bays = max(6, int(round(np.median(long_[w]) / UNIT / 1.9))); at = lambda t, o: (p0 + (p1 - p0) * t + o)[w]
        for i in range(bays):
            for a, b in ((0, 1), (1, 2), (2, 0)): rods("steel", at(i / bays, rail[a]), at((i + 1) / bays, rail[b]), 0.038 * UNIT, rgb=grey[w], n=5); rods("steel", at(i / bays, rail[a]), at(i / bays, rail[b]), 0.038 * UNIT, rgb=grey[w], n=5)
def around_the_hull():
    """pipes that run once around, in bundles"""
    rim_ = np.random.default_rng(9021); t = np.arange(900) / 900 * TAU
    for r0, r1, z0, z1 in CONES:
        n_ = np.array([z1 - z0, -(r1 - r0)]) / math.hypot(z1 - z0, r1 - r0)
        for v in (0.16, 0.38, 0.62, 0.85):
            for k in range(rim_.integers(1, 4)):
                r = rim_.choice([0.11, 0.17, 0.26]); v_ = v + k * 0.055; off = 0.16 + r * UNIT; R_, z_ = r0 + (r1 - r0) * v_ + n_[0] * off, z0 + (z1 - z0) * v_ + n_[1] * off
                sweep_("welded" if rim_.random() < 0.6 else "steel", at_ring(np.full(900, R_), t, z_)[None], r, np.array([[0.0, 0.0, 1.0]]), (GALVA, (0.20, 0.20, 0.20), (0.28, 0.10, 0.04), (0.12, 0.16, 0.17))[rim_.integers(4)], 10, True)
def washers_(b):
    """floodlights at the feet of the beams: they look inwards and light the hull; from outside one sees their backs"""
    c, s = A["CA"][b], A["SA"][b]; p = np.stack([A["X"][b], A["Y"][b], A["Z"][b] - 0.05], -1); t = np.stack([-s, c, 0 * c], -1); look = np.stack([-c, -s, 0 * c - 0.30], -1); look /= np.linalg.norm(look, axis=1)[:, None]; v = np.cross(look, t)
    for e in (-1, 1):
        m = p + t * e * 0.62 * UNIT; face = lambda far, a, h: [m + look * far * UNIT + t * i * a * UNIT + v * j * h * UNIT for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; f, g = face(0.16, 0.48, 0.34), face(-0.16, 0.34, 0.22)
        add("dark", np.stack(g, 1), DARK_); [add("dark", np.stack([f[i], f[(i + 1) % 4], g[(i + 1) % 4], g[i]], 1), DARK_) for i in range(4)]; lamp_ = np.stack(face(0.13, 0.44, 0.30), 1)
        for warm_ in (False, True): w = (np.arange(len(b)) % 3 == 0) == warm_; add(light("lamps", KELVIN[1] if warm_ else KELVIN[4], 520), lamp_[w])
def beacons_(tip, spot):
    """a red or white lamp at the lower end of everything that hangs, and small lamps for those who work on the hull"""
    p = np.stack([A["X"][tip], A["Y"][tip], A["Z"][tip] + 0.5], -1); rods("steel", p, p - up * 0.9 * UNIT, 0.05 * UNIT, rgb=DARK_, n=8); red = np.arange(len(tip)) % 3 != 0
    for w, colour, power in ((red, (1.0, 0.05, 0.03), 40), (~red, KELVIN[4], 34)): turned_(light("lamps", colour, power), (p - up * 0.9 * UNIT)[w], [(0.06, 0.02), (0.14, -0.05), (0.14, -0.20), (0.06, -0.28), (0.0, -0.29)], n=12)
    f = A["Z"][spot]; rods("steel", spot_(spot, 0, -1.3, 0.1, f), spot_(spot, 0, 0, 0.1, f), 0.03 * UNIT, rgb=DARK_, n=6); axle_("dark", spot, (0, 0, 0.12), (0, 0, 1), [(0.0, 0.03), (0.08, 0.02), (0.17, -0.06), (0.16, -0.06), (0.04, 0.0)], DARK_, f, 16)
    for w, colour in ((A["HUE"].reshape(-1, 3)[spot, 0] < 0.5, KELVIN[4]), (A["HUE"].reshape(-1, 3)[spot, 0] >= 0.5, KELVIN[1])): axle_(light("lamps", colour, 45), spot[w], (0, 0, 0.10), (0, 0, -1), [(0.05, 0.0), (0.07, 0.05), (0.04, 0.10), (0.0, 0.11)], (1, 1, 1), f[w], 12)
ribs_(RUNG); around_the_hull(); washers_(WASH); beacons_(TIP, SPOT)
say("under it all:", len(RUNG), "ribs,", len(WASH), "floodlights,", len(TIP), "beacons,", len(SPOT), "small lamps")
