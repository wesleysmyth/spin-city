# Runs inside make.py and shares its names. What the city stands on: paving, the road, railings, lamps that shine down, cars, hedges.
# The plan says where each of these things is; here they only get the shape and the light they have in a real city.
same = lambda a_, v_: np.abs(a_ - v_) < 1e-4
HEAD = (kind == LIGHT) & same(A["HX"], 0.16 * M) & same(A["TAPER"], -0.4)
POST = (kind == METAL) & same(A["HX"], 0.05 * M) & same(A["HY"], 0.05 * M)
ARM = (kind == LIGHT) & same(A["HX"], 0.08) & same(A["HY"], 0.3)
CAR = (kind == METAL) & same(A["HY"], 0.9 * M) & same(A["TAPER"], 0.06)
CABIN = (kind == METAL) & same(A["TAPER"], 0.35) & same(A["HY"], 0.765 * M)
BEAM = (kind == LIGHT) & same(A["HX"], 0.03) & same(A["HY"], 0.774 * M)
UNDER = (kind == LIGHT) & same(A["HY"], 0.81 * M) & same(A["HZ"], 0.025 * M)
BODY = (kind == METAL) & (A["SIDES"] == 8) & same(A["CUT"], 1.15) & same(A["HX"] / np.maximum(A["HY"], 1e-9), 3.75) & same(A["HZ"] / np.maximum(A["HY"], 1e-9), 0.5)  # the trunk of every ship; its 35 other parts follow right after it
SHIP = np.zeros(N, bool)
for q_ in np.flatnonzero(BODY): SHIP[q_ : q_ + 36] = True
OURS = HEAD | POST | ARM | CAR | CABIN | BEAM | UNDER | SHIP  # the plain shapes of the plan that are built anew here
GATE = -math.pi / 2 - 3 * TAU / 54 / 7
LEVELS = [(86.0 - 8 * k_, 3.0 * k_, 3.0 * (k_ + 1)) for k_ in range(7)] + [(30.0, 21.0, 24.0)]  # radius, foot and top of each wall
ROAD_Z = -0.035
own = np.random.default_rng(7001)
at_ring = lambda r, a, z: np.stack([np.cos(a) * r, np.sin(a) * r, np.broadcast_to(np.asarray(z, float), np.shape(a))], -1)
dry = lambda r, a, side=1.45: (np.abs(r * np.sin(a - GATE)) > side) | (np.cos(a - GATE) < 0)  # not in the stream
def lathe(mat, p, shape, rgb=None, n=12, tone=None):
    """the same turned thing at many places; shape is a list of (radius, height) in metres"""
    p = np.asarray(p, float).reshape(-1, 3); r_, h_ = np.array(shape, float).T * M; a_ = np.arange(n) / n * TAU
    one_ = np.stack([np.outer(r_, np.cos(a_)).ravel(), np.outer(r_, np.sin(a_)).ravel(), np.repeat(h_, n)], -1)
    skin_of(mat, p[:, None] + one_[None], grid(len(r_), n), rgb, tone)
def block(mat, b_, lx, ly, z0, z1, hx, hy, rgb=None, tone=None):
    """a box at the place of each prism b_: along the ring, outwards, from z0 to z1"""
    c_ = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; lo = [world(b_, lx + i * hx, ly + j * hy, z0) for i, j in c_]; hi = [world(b_, lx + i * hx, ly + j * hy, z1) for i, j in c_]
    for f in [lo[::-1], hi] + [[lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]] for i in range(4)]: add(mat, np.stack(f, 1), rgb, tone)
CHANNEL, BED, WEIR = 1.10, -0.35, -0.20  # the stream: half its width, its bed and the lip it runs over, below the ground
at_gate = lambda r, side, z: np.stack([np.asarray(r, float) * math.cos(GATE) - np.asarray(side, float) * math.sin(GATE), np.asarray(r, float) * math.sin(GATE) + np.asarray(side, float) * math.cos(GATE), np.broadcast_to(np.asarray(z, float), np.broadcast(r, side).shape)], -1)
def ring_cut(r0, z0, r1, z1, n=1440):
    """like strip_of for a whole ring, but open where the stream is; the opening is as wide inside as outside"""
    t = np.arange(n + 1) / n
    def p(r, z): d_ = math.asin(CHANNEL / r); a = GATE + d_ + t * (TAU - 2 * d_); return np.stack([np.cos(a) * r, np.sin(a) * r, np.full_like(a, z)], -1)
    return np.stack([p(r0, z0)[:-1], p(r0, z0)[1:], p(r1, z1)[1:], p(r1, z1)[:-1]], 1)
def under_water(mat, r, z0, z1, rgb): add(mat, at_gate(np.full(4, float(r)), CHANNEL * np.array([-1.0, 1, 1, -1]), np.array([z0, z0, z1, z1]))[None], rgb)

# ---- paving, walls, the road with its kerbs ----
STONE_ = (0.135, 0.128, 0.118)
for r_, z0_, z1_ in LEVELS:
    if r_ == 30: add("paving", ring_cut(r_ - 0.14, z1_, 27.0, z1_), STONE_); add("paving", strip_of(27.0, z1_, 0.01, z1_, 0, TAU, 1440)[0], STONE_)
    else: add("paving", ring_cut(r_ - 0.14, z1_, r_ - 8, z1_), STONE_)
    add("ringwall", ring_cut(r_, z0_, r_, z1_ - 0.05), (0.120, 0.118, 0.115)); under_water("ringwall", r_, z0_ + BED, z1_ + WEIR, (0.07, 0.07, 0.07))
    for a_, b__ in [((r_ + 0.05, z1_ - 0.05), (r_ + 0.05, z1_ + 0.035)), ((r_ + 0.05, z1_ + 0.035), (r_ - 0.14, z1_ + 0.035)), ((r_ - 0.14, z1_ + 0.035), (r_ - 0.14, z1_)), ((r_, z1_ - 0.05), (r_ + 0.05, z1_ - 0.05))]:  # the coping
        add("stone", ring_cut(*a_, *b__), (0.24, 0.235, 0.225))
    add("stone", ring_cut(r_ + 0.03, z0_, r_ + 0.03, z0_ + 0.12), (0.10, 0.10, 0.10)); add("stone", ring_cut(r_ + 0.03, z0_ + 0.12, r_, z0_ + 0.12), (0.10, 0.10, 0.10))
add("paving", ring_cut(86.52, 0.0, 86.0, 0.0), STONE_); add("paving", ring_cut(100.0, 0.0, 94.32, 0.0), STONE_)
add("asphalt", strip_of(94.25, ROAD_Z, 86.57, ROAD_Z, 0, TAU, 1440)[0], (0.047, 0.047, 0.050))
for ra_, rb_ in [(86.52, 86.57), (94.25, 94.32)]: add("stone", strip_of(rb_, 0.006, ra_, 0.006, 0, TAU, 1440)[0], (0.28, 0.275, 0.26))
add("stone", strip_of(86.57, ROAD_Z, 86.57, 0.006, 0, TAU, 1440)[0], (0.26, 0.255, 0.24)); add("stone", strip_of(94.25, 0.006, 94.25, ROAD_Z, 0, TAU, 1440)[0], (0.26, 0.255, 0.24))
add("ringwall", ring_cut(100.0, -5.0, 100.0, 0.0), (0.085, 0.087, 0.092)); under_water("ringwall", 100.0, -5.0, WEIR, (0.05, 0.05, 0.055)); add("hull", strip_of(90.0, -5.0, 100.0, -5.0, 0, TAU, 720)[0], (0.10, 0.10, 0.105))
for k_ in range(7):  # lanes: a line on each side, strokes between
    c_, a_ = strip_of(86.70 + 1.243 * k_, ROAD_Z + 0.003, 86.655 + 1.243 * k_, ROAD_Z + 0.003, 0, TAU, 900); add("line", c_ if k_ in (0, 6) else c_[::3] if k_ != 3 else c_, (0.62, 0.62, 0.59) if k_ != 3 else (0.55, 0.42, 0.10))
a_ = own.random(150) * TAU; r_ = 86.7 + 1.243 * (own.integers(6, size=150) + 0.5) + 0.1 * own.standard_normal(150)
lathe("steel", at_ring(r_, a_, ROAD_Z), [(0.36, 0.004), (0.31, 0.007), (0.0, 0.007)], (0.10, 0.095, 0.09), 20)  # lids over the sewers
a_ = (np.arange(260) + 0.3) / 260 * TAU; c_ = [at_ring(94.24 + i * 0.06 - 0.06, a_ + j * 0.0017, ROAD_Z + 0.002) for i, j in [(-1, -1), (-1, 1), (1, 1), (1, -1)]]; add("dark", np.stack(c_, 1), (0.02, 0.02, 0.02))

# ---- railings of steel and glass along every edge ----
pads_ = [-math.pi / 2 + k_ * TAU for k_ in (0.09, 0.3, 0.47, 0.66, 0.86)]
for r_, z_ in [(r_ - 0.05, z1_ + 0.035) for r_, _, z1_ in LEVELS] + [(99.9, 0.0)]:
    n_ = int(TAU * r_ / (1.4 * M)); a_ = np.arange(n_) / n_ * TAU; ok = dry(r_, a_)
    if r_ > 99: ok &= np.min([np.abs(np.angle(np.exp(1j * (a_ - p_)))) for p_ in pads_], 0) > 0.0155
    both = ok & np.roll(ok, -1); p_ = at_ring(r_, a_, z_); q_ = np.roll(p_, -1, 0)
    rods("steel", p_[ok], p_[ok] + up * 1.06 * M, 0.019 * M, rgb=(0.32, 0.32, 0.33), n=6)
    rods("steel", (p_ + up * 1.08 * M)[both], (q_ + up * 1.08 * M)[both], 0.024 * M, rgb=(0.36, 0.36, 0.37), n=8)
    a2, b2 = p_ + (q_ - p_) * 0.045, p_ + (q_ - p_) * 0.955
    add("pane", np.stack([a2 + up * 0.09 * M, b2 + up * 0.09 * M, b2 + up * 0.99 * M, a2 + up * 0.99 * M], 1)[both], (0.5, 0.5, 0.5))

# ---- lamps: a hood keeps their light off the sky, so from above one sees what they light and not the lamp ----
h_ = np.flatnonzero(HEAD); assert POST[h_ - 1].all()  # in the plan the post always comes right before its lamp
foot, tip = np.stack([A["X"][h_], A["Y"][h_], (A["Z"] - A["HZ"])[h_ - 1]], -1), np.stack([A["X"][h_], A["Y"][h_], (A["Z"] + A["HZ"])[h_ - 1]], -1)
lathe("steel", foot, [(0.13, 0.0), (0.13, 0.015), (0.075, 0.025), (0.07, 0.62), (0.045, 0.68)], (0.05, 0.052, 0.055), 12); rods("steel", foot, tip, 0.044 * M, 0.034 * M, rgb=(0.05, 0.052, 0.055), n=10)
lathe("dark", tip, [(0.0, 0.075), (0.09, 0.07), (0.23, 0.022), (0.27, 0.0), (0.262, -0.014), (0.118, -0.016)], (0.055, 0.056, 0.06), 20)
warm_, much = np.where(own.random(len(h_)) < 0.86, 1, 2), np.array([190.0, 250.0, 320.0])[own.integers(3, size=len(h_))]; much[own.random(len(h_)) < 0.02] = 0
for t_ in (1, 2):
    for s_ in (190.0, 250.0, 320.0): lathe(light("lamps", KELVIN[t_], s_), tip[(warm_ == t_) & (much == s_)], [(0.116, -0.016), (0.110, -0.052), (0.06, -0.064), (0.0, -0.066)], n=12)
b_ = np.flatnonzero(ARM); z_ = A["Z"][b_]; o_ = np.zeros(len(b_))
block("dark", b_, o_, o_, z_ - 0.012, z_ + 0.03, 0.19 * M, 0.42 * M, (0.06, 0.062, 0.066))
q_ = np.stack([world(b_, o_ + i * 0.13 * M, o_ + j * 0.33 * M, z_ - 0.014) for i, j in [(-1, -1), (-1, 1), (1, 1), (1, -1)]], 1); add(light("lamps", KELVIN[2], 300), q_)

# ---- cars: one smooth skin from the front to the back, glass where it has glass, lights as small as they are ----
#        where   top   shoulder  belly  width
SEDAN = [(1.00, 0.62, 0.57, 0.32, 0.76), (0.985, 0.74, 0.66, 0.24, 0.87), (0.93, 0.84, 0.74, 0.20, 0.95), (0.80, 0.92, 0.81, 0.19, 0.99), (0.62, 0.99, 0.87, 0.19, 1.0), (0.50, 1.12, 0.90, 0.19, 1.0), (0.34, 1.29, 0.92, 0.19, 1.0), (0.18, 1.41, 0.94, 0.19, 1.0), (0.02, 1.47, 0.95, 0.19, 1.0), (-0.24, 1.48, 0.96, 0.19, 1.0), (-0.48, 1.43, 0.97, 0.19, 1.0), (-0.68, 1.31, 0.98, 0.19, 0.99), (-0.84, 1.12, 0.98, 0.20, 0.96), (-0.94, 1.01, 0.95, 0.24, 0.92), (-0.985, 0.92, 0.86, 0.30, 0.87), (-1.0, 0.74, 0.70, 0.36, 0.80)]
BUS = [(1.00, 1.05, 0.95, 0.34, 0.80), (0.985, 1.60, 1.00, 0.28, 0.90), (0.965, 2.25, 1.03, 0.26, 0.96), (0.93, 2.66, 1.05, 0.25, 0.99), (0.88, 2.80, 1.05, 0.25, 1.0), (0.5, 2.84, 1.05, 0.25, 1.0), (0.0, 2.84, 1.05, 0.25, 1.0), (-0.5, 2.84, 1.05, 0.25, 1.0), (-0.9, 2.82, 1.05, 0.25, 1.0), (-0.96, 2.70, 1.05, 0.26, 0.98), (-0.99, 2.40, 1.04, 0.28, 0.94), (-1.0, 1.9, 1.02, 0.32, 0.90)]
PAINTS = np.array([(0.62, 0.62, 0.61), (0.012, 0.012, 0.014), (0.11, 0.115, 0.12), (0.34, 0.35, 0.36), (0.02, 0.05, 0.14), (0.22, 0.012, 0.01), (0.03, 0.07, 0.05), (0.45, 0.30, 0.06), (0.28, 0.24, 0.19)])
def inside_bus(b_, spot, half, w_, way):
    """floor, seats in rows, rails to hold on to, lamps in the ceiling, a wall behind the driver, and people who go home"""
    n_ = len(b_); long_ = float(half[0, 0]); ride = np.random.default_rng(7003); s_of = lambda x: np.asarray(x, float) / long_
    def box_(mat, x, y, z, hx, hy, hz, rgb, w=slice(None)):  # in metres: to the front, to the side, up
        c = [(i * hx, j * hy) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; lo, hi = ([spot(s_of(x + i), (y + j) / w_, z + e * hz)[:, 0] for i, j in c] for e in (-1, 1))
        for f in [lo[::-1], hi] + [[lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]] for i in range(4)]: add(mat, np.stack(f, 1)[w], rgb)
    box_("dark", -0.02 * long_, 0, 0.62, long_ * 0.90, 1.04, 0.02, (0.075, 0.078, 0.082)); box_("paint", -0.02 * long_, 0, 2.66, long_ * 0.88, 0.95, 0.02, (0.55, 0.55, 0.53))
    for e in (-1, 1): box_("paint", -0.02 * long_, e * 1.06, 0.88, long_ * 0.90, 0.02, 0.25, (0.33, 0.34, 0.34))
    for e in (-1, 1): add(light("lamps", (1.0, 0.95, 0.86), 7), np.concatenate([np.stack([spot(s_of(x + i * 0.5), (e * 0.55 + j * 0.05) / w_, 2.635)[:, 0] for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))], 1) for x in np.arange(-long_ * 0.84, long_ * 0.80, 1.15)]))
    rows = np.arange(-long_ * 0.80, long_ * 0.62, 0.86)
    for x in rows:
        if abs(x) < 0.55: continue  # the door in the middle
        for e in (-1, 1):
            for y in (0.42, 0.84):
                box_("cloth", x, e * y, 1.04, 0.21, 0.19, 0.045, (0.035, 0.075, 0.15)); box_("cloth", x - 0.22, e * y, 1.38, 0.035, 0.19, 0.34, (0.035, 0.075, 0.15)); box_("dark", x - 0.262, e * y, 1.36, 0.006, 0.20, 0.36, (0.05, 0.05, 0.052))
                sits = ride.random(n_) < 0.34
                if FIGURES is not None and sits.any(): d_ = spot(s_of(x + 0.5), e * y / w_, 0.64)[:, 0] - spot(s_of(x), e * y / w_, 0.64)[:, 0]; someone(["sofa_phone", "sofa_relaxed", "desk_leaning_back"], spot(s_of(x - 0.02), e * y / w_, 0.64 + 0.0)[:, 0][sits], (d_ / np.linalg.norm(d_, axis=1)[:, None])[sits])
            box_("steel", x - 0.25, e * 0.63, 1.76, 0.018, 0.16, 0.018, (0.42, 0.30, 0.03))
    for x in np.arange(-long_ * 0.72, long_ * 0.66, 1.72):
        for e in (-1, 1): rods("steel", spot(s_of(x), e * 0.24 / w_, 0.64)[:, 0], spot(s_of(x), e * 0.24 / w_, 2.64)[:, 0], 0.017 * M, rgb=(0.50, 0.36, 0.03), n=8)
    for e in (-1, 1): rods("steel", spot(s_of(-long_ * 0.8), e * 0.24 / w_, 2.05)[:, 0], spot(s_of(long_ * 0.66), e * 0.24 / w_, 2.05)[:, 0], 0.016 * M, rgb=(0.50, 0.36, 0.03), n=8)
    box_("dark", long_ * 0.70, 0.55, 1.45, 0.02, 0.50, 0.80, (0.05, 0.05, 0.052)); box_("dark", long_ * 0.86, 0.50, 1.10, 0.10, 0.45, 0.28, (0.02, 0.02, 0.022)); box_("cloth", long_ * 0.77, 0.52, 1.05, 0.22, 0.22, 0.05, (0.02, 0.02, 0.022))
    if FIGURES is not None: d_ = spot(s_of(1.0), 0.0, 0.64)[:, 0] - spot(s_of(0.0), 0.0, 0.64)[:, 0]; someone(["desk_typing_1", "desk_typing_2"], spot(s_of(long_ * 0.77), 0.52 / w_, 0.64)[:, 0], d_ / np.linalg.norm(d_, axis=1)[:, None])
car_ = np.flatnonzero(CAR); rc_ = np.hypot(A["X"][car_], A["Y"][car_]); car_, rc_ = car_[dry(rc_, np.arctan2(A["Y"][car_], A["X"][car_]), 3.0)], rc_[dry(rc_, np.arctan2(A["Y"][car_], A["X"][car_]), 3.0)]
for is_bus, shape in [(False, SEDAN), (True, BUS)]:
    b_ = car_[(A["HZ"][car_] / M > 1) == is_bus]; n_ = len(b_)
    if not n_: continue
    way = np.where((np.hypot(A["X"][b_], A["Y"][b_]) - 86.6) // 1.25 < 3, 1.0, -1.0)[:, None]; half = A["HX"][b_][:, None] * (1.0 if is_bus else 1.06); w_ = (1.18 if is_bus else 0.94) * M
    s_, t_, sh, be, wd = np.array(shape).T; i_ = len(s_); tall_ = t_ - sh; head_room = np.clip(tall_ / 0.5, 0, 1)
    Y_ = np.stack([-0.90 * wd, -0.985 * wd, -1.0 * wd, -0.97 * wd, -(0.97 - 0.09 * head_room) * wd, -(0.95 - 0.19 * head_room) * wd, -(0.80 - 0.18 * head_room) * wd, -0.34 * wd, 0.34 * wd, (0.80 - 0.18 * head_room) * wd, (0.95 - 0.19 * head_room) * wd, (0.97 - 0.09 * head_room) * wd, 0.97 * wd, 1.0 * wd, 0.985 * wd, 0.90 * wd], 1)
    up_ = [be, be + 0.25 * (sh - be), be + 0.65 * (sh - be), sh, sh + 0.5 * tall_, sh + 0.90 * tall_, sh + 0.985 * tall_, t_ + 0.012]; Z_ = np.stack(up_ + up_[::-1], 1); j_ = Y_.shape[1]
    spot = lambda s__, y__, z__: world(b_[:, None], s__ * half * way, y__ * w_ + 0 * half, ROAD_Z + z__ * M)
    P_ = spot(np.repeat(s_, j_)[None], Y_.ravel()[None], Z_.ravel()[None])
    f_ = grid(i_, j_, closed=False); fi, fj = f_[:, 0] // j_, f_[:, 0] % j_
    roomy = (tall_[fi] > 0.17) & (tall_[fi + 1] > 0.17); steep = np.abs(np.diff(t_) / np.diff(s_))[fi] > (1.5 if is_bus else 0.42)
    side_ = np.isin(fj, [3, 4, 10, 11]) & roomy & (True if is_bus else ~np.isin(fi, [9]) | np.isin(fj, [3, 4, 10, 11])); front_ = np.isin(fj, [6, 7, 8]) & steep & (t_[fi] > (1.2 if is_bus else 0.98)) & (t_[fi + 1] > (1.2 if is_bus else 0.98))
    see_through = side_ | front_
    rgb_ = np.array([(0.55, 0.56, 0.56), (0.05, 0.12, 0.16)])[own.integers(2, size=n_)] if is_bus else PAINTS[own.choice(len(PAINTS), n_, p=[0.25, 0.19, 0.20, 0.13, 0.08, 0.06, 0.03, 0.02, 0.04])]
    skin_of("carpaint", P_, f_[~see_through], rgb_); skin_of("buspane" if is_bus else "carglass", P_, f_[see_through], (0.012, 0.014, 0.016))
    for e_ in (0, i_ - 1): add("carpaint", P_.reshape(n_, i_, j_, 3)[:, e_], rgb_)
    add("dark", np.stack([spot(a_, c_, 0.24 if not is_bus else 0.3)[:, 0] for a_, c_ in [(-0.93, -0.88), (0.93, -0.88), (0.93, 0.88), (-0.93, 0.88)]], 1), (0.01, 0.01, 0.01))
    rad_, turn_ = 0.47 if is_bus else 0.335, np.arange(20) / 20 * TAU
    for at_s in (-0.60, 0.62):
        for e_ in (-1, 1):
            hub = lambda r__, y__: world(b_[:, None], at_s * half * way + np.cos(turn_)[None] * r__ * M, np.full((n_, 20), y__ * e_ * w_), ROAD_Z + (rad_ + np.sin(turn_)[None] * r__) * M)
            add("dark", hub(rad_ + 0.055, 1.003), (0.004, 0.004, 0.004)); add("tire", hub(rad_, 1.012), (0.018, 0.018, 0.019)); add("steel", hub(rad_ * 0.70, 1.018), (0.22, 0.22, 0.23)); add("dark", hub(rad_ * 0.16, 1.022), (0.03, 0.03, 0.03))
            in_, out_ = hub(rad_, 0.80), hub(rad_, 1.012); k2 = np.roll(np.arange(20), -1); add("tire", np.stack([in_, in_[:, k2], out_[:, k2], out_], 2).reshape(-1, 4, 3), (0.018, 0.018, 0.019))
    def plate(s__, y0, y1, z0, z1, off=0.012): return np.stack([world(b_, (s__ * half * way)[:, 0] + np.sign(s__) * way[:, 0] * off * M, np.full(n_, y_ * w_), ROAD_Z + z_ * M) for y_, z_ in [(y0, z0), (y1, z0), (y1, z1), (y0, z1)]], 1)
    for e_ in (-1, 1): add(light("lamps", (0.92, 0.97, 1.05), 130), plate(1.0, 0.42 * e_, 0.70 * e_, 0.50, 0.56) if not is_bus else plate(1.0, 0.45 * e_, 0.72 * e_, 0.62, 0.70))
    add(light("lamps", (0.85, 0.95, 1.1), 14), plate(1.0, -0.70, 0.70, 0.585, 0.60) if not is_bus else plate(1.0, -0.74, 0.74, 0.86, 0.88)); add(light("lamps", (1.0, 0.03, 0.012), 11), plate(-1.0, -0.74, 0.74, 0.66, 0.69) if not is_bus else plate(-1.0, -0.80, 0.80, 1.2, 1.24))

    if is_bus: inside_bus(b_, spot, half / M, w_ / M, way)

# ---- ships: a smooth trunk with a glass nose, short wings, two fans in rings, fins, and the lights that every flying thing must show ----
b_ = np.flatnonzero(BODY); n_ = len(b_); k_ = (A["HY"][b_] / 0.8)[:, None]; base_ = A["Z"][b_][:, None] - 0.9 * k_
# those on the landing places stand there: in the plan they hang at one height over places of different heights
home_pad = np.flatnonzero(kind == PAD); over_ = np.hypot(A["X"][b_][:, None] - A["X"][home_pad], A["Y"][b_][:, None] - A["Y"][home_pad]) < 1.0; PARKED = over_.any(1) & (np.abs(base_[:, 0] + 1.6) < 0.05)
if PARKED.any(): base_[PARKED, 0] = (A["Z"] + A["HZ"])[home_pad[over_[PARKED].argmax(1)]] + 0.02 * k_[PARKED, 0]
def freight_(b_, lx, ly, z0, z1, hx, hy, rgb):
    """a container: a frame of posts and rails, sides in folds, doors with four bars at one end"""
    put = lambda a, c, z: world(b_, lx + a * hx, ly + c * hy, z0 + (z1 - z0) * z); many = 26; deep = 0.05
    line = [(-0.95 + 1.90 * (i + t) / many, d) for i in range(many) for t, d in ((0.0, 0.0), (0.34, 0.0), (0.50, 1.0), (0.84, 1.0))] + [(0.95, 0.0)]
    for s_ in (-1, 1):
        for (xa, da), (xb, db) in zip(line[:-1], line[1:]): add("welded", np.stack([put(xa, s_ * (0.985 - deep * da), 0.06), put(xb, s_ * (0.985 - deep * db), 0.06), put(xb, s_ * (0.985 - deep * db), 0.95), put(xa, s_ * (0.985 - deep * da), 0.95)], 1), rgb)
        add("welded", np.stack([put(0.975 * s_, -0.95, 0.06), put(0.975 * s_, 0.95, 0.06), put(0.975 * s_, 0.95, 0.95), put(0.975 * s_, -0.95, 0.95)], 1), rgb * 0.95)
        for y_ in (-0.62, -0.24, 0.24, 0.62): rods("steel", put(0.995 * s_, y_, 0.05), put(0.995 * s_, y_, 0.96), 0.014 * hy, rgb=(0.32, 0.325, 0.33), n=6)
        for e in (-1, 1): block("welded", b_, lx + e * 0.965 * hx, ly + s_ * 0.965 * hy, z0, z1, 0.035 * hx, 0.045 * hy, rgb * 0.85); [block("steel", b_, lx + e * 0.965 * hx, ly + s_ * 0.965 * hy, z0 + (z1 - z0) * z - 0.03 * hy, z0 + (z1 - z0) * z + 0.03 * hy, 0.042 * hx, 0.06 * hy, (0.15, 0.145, 0.14)) for z in (0.03, 0.97)]
        for z in (0.03, 0.975): block("welded", b_, lx, ly + s_ * 0.97 * hy, z0 + (z1 - z0) * (z - 0.025), z0 + (z1 - z0) * (z + 0.025), 0.95 * hx, 0.03 * hy, rgb * 0.85)
    for z in (0.05, 0.955): add("welded", np.stack([put(-0.96, -0.96, z), put(0.96, -0.96, z), put(0.96, 0.96, z), put(-0.96, 0.96, z)], 1), rgb * 0.8)
def build_ships(b_, k_, ship_at, LIVERY, base_=None, stands=None):
    """b_: which; k_: how large; ship_at: where a point of a ship is in the world, x to its nose; LIVERY: its colours; stands: which of them have their legs out (without it all)"""
    down_ = np.ones(len(b_), bool) if stands is None else stands
    def hull_(stations, n=24, square=0.82, side=0.0, parts=None, rgb=None, mat="carpaint"):
        """a round skin through stations (x, half width, middle, half height); parts: which faces get another material"""
        rgb = LIVERY if rgb is None else rgb; x_, w_, m_, h_ = np.array(stations, float).T; a_ = np.arange(n) / n * TAU; f_ = lambda c_: np.sign(c_) * np.abs(c_) ** square
        X_, Y_, Z_ = np.repeat(x_, n), np.outer(w_, f_(np.cos(a_))).ravel() + side, (m_[:, None] + np.outer(h_, f_(np.sin(a_)))).ravel(); faces_ = grid(len(x_), n); P_ = ship_at(X_, Y_, Z_)
        other = np.zeros(len(faces_), bool) if parts is None else parts(X_[faces_].mean(1), np.arctan2(Z_[faces_].mean(1) - np.repeat(m_, n)[faces_].mean(1), Y_[faces_].mean(1) - side))
        skin_of(mat, P_, faces_[~other], rgb); skin_of("carglass", P_, faces_[other], (0.012, 0.014, 0.016)) if other.any() else None
    def plate_(mat, corners, thick, rgb):
        """a flat part with a thickness: four corners (x, y, z), thicker at the first two"""
        c_ = np.array(corners, float); d_ = np.cross(c_[1] - c_[0], c_[3] - c_[0]); d_ /= np.linalg.norm(d_); t_ = np.array([1, 1, 0.45, 0.45])[:, None] * thick * d_; hi, lo = c_ + t_, c_ - t_
        for f in [hi, lo[::-1]] + [np.array([lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]]) for i in range(4)]: add(mat, ship_at(*f.T), rgb)
    if len(b_):
        hull_([(4.15, 0.02, 0.80, 0.02), (4.05, 0.11, 0.80, 0.08), (3.8, 0.22, 0.82, 0.16), (3.4, 0.37, 0.86, 0.26), (2.9, 0.51, 0.92, 0.36), (2.3, 0.64, 0.98, 0.45), (1.6, 0.74, 1.02, 0.50), (0.6, 0.80, 1.03, 0.52), (-0.6, 0.80, 1.03, 0.52), (-1.6, 0.74, 1.04, 0.48), (-2.4, 0.58, 1.06, 0.40), (-3.0, 0.38, 1.08, 0.27), (-3.35, 0.20, 1.09, 0.15), (-3.42, 0.02, 1.09, 0.02)], parts=lambda x_, a_: (x_ > 1.9) & (x_ < 3.5) & (a_ > 0.42) & (a_ < math.pi - 0.42))
        hull_([(1.3, 0.02, 1.50, 0.02), (1.0, 0.24, 1.52, 0.10), (0.2, 0.34, 1.54, 0.15), (-1.4, 0.32, 1.54, 0.14), (-2.2, 0.16, 1.50, 0.08), (-2.4, 0.02, 1.48, 0.02)], 16, 1.0, rgb=LIVERY * 0.55)  # the machine on its back
        for e in (-1, 1):
            plate_("carpaint", [(0.15, 0.70 * e, 1.02), (-1.75, 0.70 * e, 1.02), (-1.85, 2.0 * e, 1.10), (-0.75, 2.0 * e, 1.10)], 0.055, LIVERY * 0.9); plate_("carpaint", [(-1.9, 0.30 * e, 1.42), (-3.0, 0.24 * e, 1.34), (-3.35, 0.72 * e, 2.20), (-2.85, 0.74 * e, 2.22)], 0.03, LIVERY * 0.8)
            hull_([(-0.15, 0.40, 1.06, 0.40), (-0.05, 0.46, 1.06, 0.46), (-0.5, 0.50, 1.06, 0.50), (-1.6, 0.47, 1.06, 0.47), (-2.6, 0.36, 1.06, 0.36), (-2.62, 0.32, 1.06, 0.32), (-1.9, 0.34, 1.06, 0.34)], 28, 1.0, 2.2 * e)
            hull_([(-0.15, 0.40, 1.06, 0.40), (-0.55, 0.39, 1.06, 0.39), (-0.56, 0.10, 1.06, 0.10), (-0.30, 0.02, 1.06, 0.02)], 28, 1.0, 2.2 * e, rgb=(0.02, 0.02, 0.022), mat="dark")
            for j in range(11): a_ = j / 11 * TAU; c_, s_ = math.cos(a_), math.sin(a_); add("steel", ship_at([-0.42, -0.50, -0.46, -0.40], [2.2 * e + 0.10 * c_, 2.2 * e + 0.10 * c_ - 0.05 * s_, 2.2 * e + 0.385 * c_ - 0.07 * s_, 2.2 * e + 0.385 * c_], [1.06 + 0.10 * s_, 1.06 + 0.10 * s_ + 0.05 * c_, 1.06 + 0.385 * s_ + 0.07 * c_, 1.06 + 0.385 * s_]), (0.10, 0.10, 0.11))
            ring_ = np.arange(20) / 20 * TAU; add(light("neon", (0.45, 0.80, 1.0), 2.6), ship_at(np.full(20, -2.3), 2.2 * e + 0.27 * np.cos(ring_), 1.06 + 0.27 * np.sin(ring_)))
            for x_ in (1.2, -1.5): rods("steel", ship_at([x_], [0.5 * e], [0.62])[down_, 0], ship_at([x_], [0.72 * e], [0.02])[down_, 0], 0.035 * k_[down_, 0], rgb=(0.14, 0.14, 0.15), n=8); rods("dark", ship_at([x_ - 0.13], [0.72 * e], [0.03])[down_, 0], ship_at([x_ + 0.13], [0.72 * e], [0.03])[down_, 0], 0.05 * k_[down_, 0], rgb=(0.03, 0.03, 0.03), n=8)
            lathe(light("lamps", (1.0, 0.03, 0.02) if e < 0 else (0.05, 1.0, 0.25), 16), ship_at([-0.5], [2.72 * e], [1.06])[:, 0], [(0.0, 0.05), (0.05, 0.0), (0.0, -0.05)], n=8)  # red on the left, green on the right
            add(light("lamps", (0.95, 0.97, 1.0), 26), ship_at(np.full(4, 3.30), [0.20 * e, 0.28 * e, 0.28 * e, 0.20 * e], [0.60, 0.60, 0.65, 0.65]))
        lathe(light("lamps", (1.0, 1.0, 1.0), 16), ship_at([-3.45], [0.0], [1.09])[:, 0], [(0.0, 0.05), (0.05, 0.0), (0.0, -0.05)], n=8); rods("steel", ship_at([0.2], [0.0], [1.66])[:, 0], ship_at([-0.15], [0.0], [2.15])[:, 0], 0.012 * k_[:, 0], rgb=(0.2, 0.2, 0.2), n=6)
        big = (k_[:, 0] > 1.5)
        for x_ in (-1.35, 0.0, 1.35):  # the large ones carry boxes under their trunk
            for e in (-1, 1):
                c_ = np.array([(0.45, 0.10, 0.03), (0.05, 0.12, 0.22), (0.30, 0.30, 0.29), (0.10, 0.20, 0.10), (0.45, 0.30, 0.06)])[own.integers(5, size=len(b_))]; v_ = b_[big]; kk = k_[big, 0]
                if big.any(): freight_(v_, x_ * kk, 0.42 * e * kk, base_[big, 0] + 0.02 * kk, base_[big, 0] + 0.50 * kk, 0.62 * kk, 0.38 * kk, c_[big] * (0.7 + 0.5 * own.random(len(v_)))[:, None])
        if big.any():  # the cradle they hang in
            v_, kk, low_ = b_[big], k_[big, 0], base_[big, 0]; grey_ = (0.10, 0.105, 0.11)
            for x_ in (-2.0, -0.675, 0.675, 2.0): block("steel", v_, x_ * kk, 0 * kk, low_ + 0.50 * kk, low_ + 0.56 * kk, 0.035 * kk, 0.84 * kk, grey_); [block("steel", v_, x_ * kk, e * 0.82 * kk, low_ - 0.02 * kk, low_ + 0.56 * kk, 0.022 * kk, 0.018 * kk, grey_) for e in (-1, 1)]
            for y_ in (-0.80, 0.0, 0.80): block("steel", v_, 0 * kk, y_ * kk, low_ + 0.50 * kk, low_ + 0.55 * kk, 2.04 * kk, 0.030 * kk, grey_)
LIVERY = np.array([(0.50, 0.50, 0.49), (0.16, 0.17, 0.18), (0.035, 0.04, 0.05), (0.32, 0.30, 0.27), (0.42, 0.13, 0.03), (0.05, 0.10, 0.17)])[own.choice(6, n_, p=[0.34, 0.22, 0.16, 0.14, 0.07, 0.07])] if n_ else np.zeros((0, 3))
ship_at = lambda x_, y_, z_: world(b_[:, None], np.asarray(x_, float).ravel()[None] * k_, np.asarray(y_, float).ravel()[None] * k_, base_ + np.asarray(z_, float).ravel()[None] * k_)
build_ships(b_, k_, ship_at, LIVERY, base_, PARKED)  # all others fly
# ---- hedges along the foot of the walls, with gaps where one can walk up to the stone ----
for k_, (r_, z0_, _) in enumerate(LEVELS):
    n_ = int(TAU * r_ * 46); a_ = own.random(n_) * TAU; there = np.sin(a_ * (9 + k_) + k_) + 0.5 * np.sin(a_ * 31 + 2 * k_) > -0.25; a_ = a_[there & dry(r_, a_, 1.7)]; n_ = len(a_)
    deep_ = own.random(n_); h_ = own.random(n_) ** 0.7 * (0.75 + 0.3 * np.sin(a_ * 77 + k_)) * M; p_ = at_ring(r_ + 0.06 + 0.24 * deep_, a_, 0) + up * (z0_ + 0.03 + h_ * (1 - 0.35 * (2 * deep_ - 1) ** 2))[:, None]
    v1 = own.standard_normal((n_, 3)); v1 /= np.linalg.norm(v1, axis=1)[:, None]; v2 = np.cross(v1, own.standard_normal((n_, 3))); v2 /= np.linalg.norm(v2, axis=1)[:, None]; g_ = (0.07 + 0.07 * own.random(n_))[:, None] * M
    add("leaf", np.stack([p_ - v1 * g_, p_ + v2 * g_ * 0.6, p_ + v1 * g_, p_ - v2 * g_ * 0.6], 1), np.array([(0.035, 0.08, 0.024)]) * (0.6 + 0.8 * own.random(n_))[:, None], own.random(n_))
    add("dark", strip_of(r_ + 0.33, z0_ + 0.05, r_ + 0.03, z0_ + 0.05, 0, TAU, 720)[0][dry(r_, (np.arange(720) + 0.5) / 720 * TAU, 1.7)], (0.02, 0.016, 0.012))
say("the ground")
