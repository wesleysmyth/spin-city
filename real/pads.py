# Runs inside make.py after deck.py and shares its names and tools. The landing places that stand out over the clouds: a deck of planks on ribs, markings worn by skids, lamps along the edge, a net for who slips,
# hoses and carts, a wind sock, the crew, and the bridge that leads there.
UNIT = FIXED
def pads_out(b):
    d = np.random.default_rng(9081); n = len(b)
    if not n: return
    top, R = A["Z"][b] + A["HZ"][b], float(A["HX"][b[0]]) / UNIT; middle = spot_(b, 0, 0, 0, top); t = lambda k, o=0.0: (np.arange(k) + o) / k * TAU; polar = lambda r, a, z: spot_(b[:, None], (r * np.sin(a))[None], (r * np.cos(a))[None], z, top[:, None]).reshape(-1, 3)
    # planks from edge to edge, a dark gap between them; here and there one was replaced
    y = np.linspace(-R + 0.12, R - 0.12, 39); half = np.sqrt(np.maximum((R - 0.10) ** 2 - y**2, 0.01)); k = len(y) - 1; tone_ = d.random((n, k)); new_ = d.random((n, k)) < 0.06
    for i in range(k): sheet_("street", b, [[(-half[i], y[i] + 0.006, 0.0), (half[i], y[i] + 0.006, 0.0), (half[i + 1], y[i + 1] - 0.006, 0.0), (-half[i + 1], y[i + 1] - 0.006, 0.0)]], np.array([(0.050, 0.060, 0.058)]) * (0.75 + 0.45 * tone_[:, i, None] + 0.7 * new_[:, i, None]), top)
    for shape in steps_((0.0, -0.05), (R - 0.05, -0.05)) + steps_((R - 0.16, 0.03), (R, 0.03), (R, -0.42), (R - 0.30, -0.42), (R - 0.30, -0.06)): turned_("welded", middle, shape, STEEL_, 120)
    # what is painted on them: rings, strokes, a large number that one reads on the way in, stripes where the bridge comes
    ring = lambda r, w, rgb, z=0.008, keep=slice(None): add("stencil", (np.stack([polar(np.full(180, r + s * w), t(180, o), z).reshape(n, 180, 3) for s, o in ((-1, 0), (1, 0), (1, 1), (-1, 1))], 2))[:, keep].reshape(-1, 4, 3), rgb)
    ring(R - 0.62, 0.16, (0.62, 0.62, 0.59)); ring(7.35, 0.24, (0.55, 0.38, 0.03)); ring(11.2, 0.05, (0.50, 0.50, 0.48), keep=np.arange(180) % 6 < 3)
    for a in t(12): u, v = math.sin(a), math.cos(a); sheet_("stencil", b, [[(u * r - v * e, v * r + u * e, 0.008) for r, e in ((11.9, -0.10), (11.9, 0.10), (14.6, 0.10), (14.6, -0.10))]], (0.58, 0.58, 0.55), top)
    for i in range(9): x = -3.5 + i * 0.875; sheet_("stencil", b, [[(x - 0.20, -R + 1.35, 0.009), (x + 0.24, -R + 1.35, 0.009), (x + 0.62, -R + 2.35, 0.009), (x + 0.18, -R + 2.35, 0.009)]], (0.52, 0.35, 0.02), top)
    for i, q in enumerate(b):
        word = lambda y0, x0=0.0, q=q, f=top[i]: lambda x, v: spot_(np.full(len(x), q), x0 + x, y0 - v, 0.010, f); PAINTED.append((f"P{i + 1}", 4.6, (0.60, 0.60, 0.57), word(2.3), 1)); PAINTED.append(("12 T", 1.0, (0.55, 0.55, 0.52), word(10.0, 4.6), 0)); PAINTED.append(("NO STEP", 0.55, (0.48, 0.10, 0.03), word(13.6, -3.6), 0))
    # lamps along the edge, each in a cage on a short post; rings in the deck to tie a ship down
    a = t(32, 0.5); p = polar(np.full(32, R - 0.10), a, 0.03); turned_("dark", p, [(0.06, 0.0), (0.03, 0.02), (0.03, 0.10), (0.065, 0.11), (0.065, 0.13)], DARK_, 10); turned_(light("lamps", (0.10, 1.0, 0.42), 26), p, [(0.050, 0.13), (0.050, 0.20), (0.030, 0.235), (0.0, 0.24)], n=10)
    p = np.concatenate([polar(np.full(k, r), t(k, o), 0.004) for r, k, o in ((4.4, 8, 0.5), (9.2, 16, 0.25), (13.0, 24, 0.1))]); turned_("steel", p, [(0.11, 0.0), (0.10, 0.006), (0.05, 0.004), (0.0, -0.002)], (0.20, 0.20, 0.205), 14)
    # the net around it: arms of steel that rise a little, ropes of wire between them
    arm = t(48); e0, e1 = polar(np.full(48, R), arm, -0.10), polar(np.full(48, R + 1.55), arm, 0.16); rods("steel", e0, e1, 0.030 * UNIT, rgb=GALVA, n=6)
    for s in np.linspace(0.12, 1.0, 8): q = (e0 + (e1 - e0) * s).reshape(n, 48, 3); rods("steel", q.reshape(-1, 3), np.roll(q, -1, 1).reshape(-1, 3), (0.022 if s == 1 else 0.007) * UNIT, rgb=GALVA, n=4)
    for s in np.arange(1, 8) / 8: f0, f1 = (x.reshape(n, 48, 3) * (1 - s) + np.roll(x.reshape(n, 48, 3), -1, 1) * s for x in (e0, e1)); rods("steel", f0.reshape(-1, 3), f1.reshape(-1, 3), 0.007 * UNIT, rgb=GALVA, n=4)
    # below: ribs that grow towards the stem, two rings that hold them, lamps that one sees from the clouds
    for a in t(20, 0.5):
        u, v = math.sin(a), math.cos(a)
        for e in (-1, 1): sheet_("welded", b, [[(u * 2.2 + e * v * 0.05, v * 2.2 - e * u * 0.05, -0.05), (u * (R - 0.3) + e * v * 0.05, v * (R - 0.3) - e * u * 0.05, -0.05), (u * (R - 0.3) + e * v * 0.05, v * (R - 0.3) - e * u * 0.05, -0.45), (u * 2.2 + e * v * 0.05, v * 2.2 - e * u * 0.05, -2.3)]], STEEL_, top)
        sheet_("welded", b, [[(u * 2.2 + v * 0.16, v * 2.2 - u * 0.16, -2.3), (u * (R - 0.3) + v * 0.16, v * (R - 0.3) - u * 0.16, -0.45), (u * (R - 0.3) - v * 0.16, v * (R - 0.3) + u * 0.16, -0.45), (u * 2.2 - v * 0.16, v * 2.2 + u * 0.16, -2.3)]], STEEL_, top)
    for r, z in ((7.0, -1.45), (11.5, -0.85)): turned_("welded", middle, [(r - 0.12, z), (r + 0.12, z), (r + 0.12, z + 0.35), (r - 0.12, z + 0.35), (r - 0.12, z)], STEEL_, 72)
    turned_(light("lamps", (1.0, 0.05, 0.03), 40), polar(np.full(6, 11.5), t(6), -0.98), [(0.0, 0.0), (0.07, 0.03), (0.07, 0.10)], n=10)
    # the bridge: grating, a rail at each side, stripes
    for e in (-1, 1):
        y = np.linspace(-R - 9.5, -R + 0.1, 13); foot_ = spot_(b[:, None], np.full((1, 13), e * 3.55), y[None], 0.0, top[:, None] - 0.0); rods("steel", foot_.reshape(-1, 3), (foot_ + up * 1.1 * UNIT).reshape(-1, 3), 0.024 * UNIT, rgb=GALVA, n=6)
        for h, r in ((1.10, 0.026), (0.74, 0.016), (0.38, 0.016)): rods("steel", (foot_[:, :-1] + up * h * UNIT).reshape(-1, 3), (foot_[:, 1:] + up * h * UNIT).reshape(-1, 3), r * UNIT, rgb=GALVA, n=6)
    for i in range(20): y0 = -R - 9.6 + i * 0.48; slab_("street", b, 0, y0 + 0.24, -0.03, 3.6, 0.232, 0.03, (0.10, 0.102, 0.105), top)
    # where it leaves the city: a gate in the wall of the rim, half open, with a lamp over it and its number
    wall = (100.0 - float(np.hypot(A["X"][b[0]], A["Y"][b[0]]))) / UNIT
    for x, z, hx, hz in ((-3.85, 2.05, 0.28, 2.05), (3.85, 2.05, 0.28, 2.05), (0, 4.28, 4.13, 0.26)): slab_("concrete", b, x, wall + 0.12, z, hx, 0.30, hz, (0.20, 0.195, 0.185), top)
    for i in range(6): [slab_("paint", b, e * 3.85, wall + 0.43, 0.22 + 0.4 * i, 0.285, 0.008, 0.2, (0.50, 0.34, 0.03) if i % 2 == 0 else (0.02, 0.02, 0.02), top) for e in (-1, 1)]
    sheet_("dark", b, [[(-3.6, wall + 0.03, 0.0), (3.6, wall + 0.03, 0.0), (3.6, wall + 0.03, 4.05), (-3.6, wall + 0.03, 4.05)]], (0.006, 0.006, 0.007), top)
    for i in range(14): slab_("steel", b, 0, wall + 0.10 + 0.02 * (i % 2), 2.02 + 0.145 * i, 3.6, 0.018, 0.070, (0.22, 0.225, 0.23), top)
    flood_(b, 0, wall + 0.75, 4.62, top, 220, KELVIN[2], (1.1, 0.07), hood=0.07)
    # what stands at its edge: a red cannon for foam at each side, a reel with a hose, carts, chocks, and a sock that shows the wind
    for x, y in ((-10.9, -10.2), (10.9, -10.2)):
        slab_("welded", b, x, y, 0.05, 0.45, 0.45, 0.05, (0.13, 0.13, 0.13), top); turned_("welded", spot_(b, x, y, 0.1, top), [(0.12, 0.0), (0.12, 0.75), (0.17, 0.76), (0.17, 0.95), (0.0, 0.96)], RED_, 16); rods("welded", spot_(b, x, y, 1.0, top), spot_(b, x * 0.91, y * 0.91, 1.42, top), 0.085 * UNIT, 0.055 * UNIT, rgb=RED_, n=12); pipe_("steel", b, [(x + 0.17 * math.cos(q), y + 0.17, 0.72 + 0.17 * math.sin(q)) for q in t(16)], 0.014, RED_, top, 6, closed=True)
    x, y = 5.6, -13.9; slab_("welded", b, x, y, 0.40, 0.52, 0.30, 0.38, (0.42, 0.42, 0.40), top); axle_("welded", b, (x, y - 0.36, 1.05), (0, 1, 0), steps_((0.0, 0.0), (0.42, 0.0), (0.42, 0.03), (0.0, 0.032)), RED_, top, 24); axle_("welded", b, (x, y + 0.33, 1.05), (0, 1, 0), steps_((0.0, 0.0), (0.42, 0.0), (0.42, 0.03), (0.0, 0.032)), RED_, top, 24)
    for h in range(6): axle_("dark", b, (x, y - 0.30 + 0.11 * h, 1.05), (0, 1, 0), [(0.30, 0.0), (0.35, 0.03), (0.35, 0.08), (0.30, 0.11)], (0.022, 0.022, 0.024), top, 22)
    for x, y, rgb in ((-6.4, -13.4, (0.40, 0.27, 0.03)), (-8.3, -12.3, (0.10, 0.16, 0.22))):  # carts with boxes
        slab_("welded", b, x, y, 0.42, 1.05, 0.62, 0.05, rgb, top); [axle_("tire", b, (x + i * 0.72, y + j * 0.50, 0.2), (0, j, 0), steps_((0.2, 0.0), (0.2, 0.12), (0.10, 0.12), (0.0, 0.10)), (0.018, 0.018, 0.019), top, 16) for i in (-1, 1) for j in (-1, 1)]
        for lx, ly, hx, hz, c in ((-0.62, 0.0, 0.34, 0.30, (0.30, 0.21, 0.13)), (0.05, 0.1, 0.28, 0.22, (0.13, 0.14, 0.15)), (0.62, -0.08, 0.33, 0.35, (0.28, 0.28, 0.26))): slab_("paint", b, x + lx, y + ly, 0.47 + hz, hx, 0.42, hz, c, top)
        rods("steel", spot_(b, x + 1.05, y, 0.40, top), spot_(b, x + 1.95, y, 0.30, top), 0.03 * UNIT, rgb=DARK_, n=6)
    for x, y in ((-2.6, -9.4), (-1.5, -9.9), (2.4, -9.6), (3.9, -12.9), (-4.4, -12.5)): turned_("paint", spot_(b, x, y, 0, top), [(0.19, 0.0), (0.19, 0.025), (0.13, 0.03), (0.095, 0.24)], (0.55, 0.13, 0.02), 16); turned_("paint", spot_(b, x, y, 0, top), [(0.095, 0.24), (0.07, 0.38)], (0.62, 0.62, 0.60), 16); turned_("paint", spot_(b, x, y, 0, top), [(0.07, 0.38), (0.03, 0.62), (0.0, 0.625)], (0.55, 0.13, 0.02), 16)
    x, y = 14.1, -6.4; rods("steel", spot_(b, x, y, 0, top), spot_(b, x, y, 6.0, top), 0.055 * UNIT, 0.035 * UNIT, rgb=(0.5, 0.5, 0.5), n=10); pipe_("steel", b, [(x + 0.10, y + 0.40 * math.cos(q), 5.75 + 0.40 * math.sin(q)) for q in t(20)], 0.014, GALVA, top, 6, closed=True)
    for i in range(5):  # the sock fills for a part of its length and hangs for the rest
        s0, s1 = i / 5, (i + 1) / 5; o = lambda s: np.array([x + 0.10 + 2.3 * s, y + 0.15 * math.sin(s * 4), 5.75 - 0.75 * s**2]); r = lambda s: 0.40 - 0.24 * s; f = np.arange(16) / 16 * TAU; w = [spot_(b[:, None], o(s)[0], o(s)[1] + (r(s) * np.cos(f))[None], o(s)[2] + (r(s) * np.sin(f))[None], top[:, None]) for s in (s0, s1)]; skin_of("canvas", np.concatenate(w, 1), grid(2, 16), (0.60, 0.17, 0.02) if i % 2 == 0 else (0.62, 0.61, 0.58))
    flood_(b, x - 0.05, y, 6.15, top, 60, KELVIN[3], (0.16, 0.16), hood=0.06); turned_(light("lamps", (1.0, 0.05, 0.03), 40), spot_(b, x, y, 6.25, top), [(0.05, 0.0), (0.05, 0.10), (0.0, 0.13)], n=10)
    for a in (0.55, -0.55, 2.2, -2.2):  # low lamps that light the deck from its edge, hooded against the eye of who lands
        x, y = 15.2 * math.sin(a + math.pi), 15.2 * math.cos(a + math.pi); slab_("dark", b, x, y, 0.16, 0.20, 0.20, 0.13, DARK_, top); u, v = -x / 15.2, -y / 15.2; sheet_(light("lamps", KELVIN[3], 260), b, [[(x + u * 0.29 - v * 0.15, y + v * 0.29 + u * 0.15, 0.20), (x + u * 0.29 + v * 0.15, y + v * 0.29 - u * 0.15, 0.20), (x + u * 0.25 + v * 0.15, y + v * 0.25 - u * 0.15, 0.27), (x + u * 0.25 - v * 0.15, y + v * 0.25 + u * 0.15, 0.27)]], (1, 1, 1), top)
    if FIGURES is not None:  # the crew: vests, most of them where the bridge comes in
        vest = np.array((2.6, 1.15, 0.22))
        for q, f in zip(b, top):
            k = 7; x, y = d.uniform(-6.5, 6.5, k), -R + d.uniform(1.6, 5.2, k); x[-2:], y[-2:] = d.uniform(-2.6, 2.6, 2), -R - d.uniform(1.5, 8.0, 2); look = d.random(k) * TAU; look[-2:] = np.where(d.random(2) < 0.5, 0, math.pi); way = ways_(np.full(k, q)); e = way[:, 1] * np.cos(look)[:, None] + way[:, 0] * np.sin(look)[:, None]
            names = ["stand_talking", "stand_arms_crossed", "stand_behind", "stand_talking_2", "stand_phone_ear", "walk_man", "walk_woman"]; PEOPLE.append((np.array([NAMED[x_] for x_ in names]), spot_(np.full(k, q), x, y, 0.004, np.full(k, f)), e, np.broadcast_to(vest, (k, 3)) * (0.8 + 0.4 * d.random(k))[:, None]))
pads_out(np.flatnonzero(kind == PAD)); say("landing places:", int((kind == PAD).sum()))
UNIT = M
