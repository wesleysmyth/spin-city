# Runs inside make.py after crane.py and shares its names and tools. Two places the plan leaves bare: the service deck that runs once around below the walk of the rim (11 m wide, 3.6 m high),
# and the twelve pylons around the landing field in the middle of the city.
UNIT = FIXED
PLAN_ = {k: A[k] for k in ("X", "Y", "Z", "HX", "HY", "HZ", "CA", "SA")}
def places(a, r, z):
    """points to build at, as if the plan had something there: all tools take their numbers. put_back() takes them out again"""
    a = np.asarray(a, float); n = len(a); at0 = len(A["X"]); r = np.broadcast_to(np.asarray(r, float), n); z = np.broadcast_to(np.asarray(z, float), n)
    for k, v in (("X", np.cos(a) * r), ("Y", np.sin(a) * r), ("Z", z), ("HX", 0 * r), ("HY", 0 * r), ("HZ", 0 * r), ("CA", np.cos(a)), ("SA", np.sin(a))): A[k] = np.concatenate([A[k], v])
    return np.arange(at0, at0 + n)
def put_back(): A.update(PLAN_)
DECK, R0, R1 = -6.194, 95.1, 98.95  # its floor, its wall and its edge. The first cone of the hull ends at -6.2 with a lid: everything of ours has to lie above it
def deck_():
    d = np.random.default_rng(9071); turn = lambda n, o=0.5: (np.arange(n) + o) / n * TAU; flat3 = np.zeros
    add("plates", strip_of(R1, DECK + 0.004, 94.0, DECK + 0.004, 0, TAU, 1440)[0], (0.15, 0.148, 0.142)); add("welded", strip_of(R1 + 0.02, DECK - 0.05, R1 + 0.02, DECK + 0.05, 0, TAU, 1440)[0], STEEL_); add("welded", strip_of(R1 + 0.02, DECK + 0.05, R1 - 0.03, DECK + 0.05, 0, TAU, 1440)[0], STEEL_)
    # its back wall: bare concrete above, painted as high as a hand reaches, a line between them, a dark kerb against wheels; numbers, doors with a small lamp, pipes that come down
    dado = DECK + 1.30 * UNIT; add("ringwall", strip_of(R0, dado, R0, -5.0, 0, TAU, 1440)[0], (0.105, 0.102, 0.096)); add("stencil", strip_of(R0 + 0.003, DECK, R0 + 0.003, dado, 0, TAU, 1440)[0], (0.040, 0.062, 0.064)); add("stencil", strip_of(R0 + 0.005, dado, R0 + 0.005, dado + 0.07 * UNIT, 0, TAU, 1440)[0], (0.42, 0.28, 0.03))
    add("stone", strip_of(R0 + 0.06, DECK, R0 + 0.06, DECK + 0.05, 0, TAU, 1440)[0], (0.05, 0.05, 0.052)); add("stone", strip_of(R0 + 0.06, DECK + 0.05, R0, DECK + 0.05, 0, TAU, 1440)[0], (0.06, 0.06, 0.062))
    for i, a in enumerate(turn(72, 0.5)): word = lambda x, v, a=a: at_ring(np.full(len(x), R0 + 0.007), a + x * UNIT / R0, DECK + (1.62 + v) * UNIT); PAINTED.append((f"B{i + 1:02d}", 0.62, (0.42, 0.42, 0.40), word, 0))  # words are painted when these places are gone again, so they count for themselves
    b = places(turn(72, 0.0), R0, DECK); f = A["Z"][b]
    for x, z, hx, hz in ((-1.16, 1.2, 0.06, 1.25), (1.16, 1.2, 0.06, 1.25), (0, 2.47, 1.22, 0.06)): slab_("welded", b, x, 0.05, z, hx, 0.09, hz, (0.30, 0.20, 0.02), f)
    for e in (-1, 1): slab_("welded", b, e * 0.55, 0.05, 1.2, 0.535, 0.03, 1.19, (0.10, 0.12, 0.12), f); slab_("steel", b, e * 0.12, 0.12, 1.05, 0.016, 0.03, 0.16, GALVA, f); slab_("dark", b, e * 0.55, 0.085, 1.72, 0.14, 0.006, 0.24, (0.012, 0.012, 0.013), f); slab_("steel", b, e * 0.55, 0.085, 0.16, 0.50, 0.006, 0.13, (0.24, 0.24, 0.245), f)
    flood_(b, 0, 0.26, 2.78, f, 60, KELVIN[1], (0.16, 0.05), hood=0.05)
    b = places(turn(216, 0.28), R0, DECK); f = A["Z"][b]; w = d.random(216) < 0.7
    for x, r, rgb in ((0.0, 0.055, GALVA), (0.16, 0.035, (0.30, 0.03, 0.02)), (0.28, 0.022, GALVA)): rods("welded", spot_(b[w], x, 0.12, 0.05, f[w]), spot_(b[w], x, 0.12, 3.5, f[w]), r * UNIT, rgb=rgb, n=10)
    for r, w, rgb in ((R1 - 0.20, 0.035, YELLOW_), (R1 - 0.95, 0.018, (0.5, 0.5, 0.48)), (R0 + 0.75, 0.018, (0.5, 0.5, 0.48))): add("stencil", strip_of(r + w, DECK + 0.007, r - w, DECK + 0.007, 0, TAU, 1440)[0], rgb)
    # the railing at the edge, in steel
    b = places(turn(1080), R1 - 0.03, DECK); f = A["Z"][b]; slab_("steel", b, 0, 0, 0.55, 0.022, 0.022, 0.55, GALVA, f); slab_("steel", b, 0, 0, 0.02, 0.07, 0.05, 0.012, GALVA, f)
    for h, r in ((1.10, 0.024), (0.74, 0.016), (0.40, 0.016)): p = at_ring(np.full(1080, R1 - 0.03), turn(1080), DECK + h * UNIT); rods("steel", p, np.roll(p, -1, 0), r * UNIT, rgb=GALVA, n=6)
    add("steel", strip_of(R1 - 0.025, DECK + 0.01, R1 - 0.025, DECK + 0.055, 0, TAU, 1080)[0], (0.45, 0.30, 0.03))
    # columns that carry the walk above, with plates at both ends and stripes where something could run into them; beams across the ceiling
    b = places(turn(144, 0.25), 98.1, DECK); f = A["Z"][b]; top = (-5.0 - DECK) / UNIT
    for x, hx, hy in ((0, 0.012, 0.15), (-0.15, 0.012, 0.15), (0.15, 0.012, 0.15)): slab_("welded", b, x, 0, top / 2, hx if x else 0.15, hy if x else 0.010, top / 2, STEEL_, f)
    for z in (0.015, top - 0.02): slab_("welded", b, 0, 0, z, 0.27, 0.27, 0.018, STEEL_, f)
    for k in range(6): slab_("paint", b, 0, 0, 0.14 + 0.2 * k, 0.166, 0.156, 0.1, (0.50, 0.34, 0.03) if k % 2 == 0 else (0.02, 0.02, 0.02), f)
    slab_("welded", b, 0, -4.1, top - 0.24, 0.09, 4.6, 0.2, STEEL_, f); [slab_("welded", b, 0, -4.1, top - 0.24 + e * 0.2, 0.16, 4.6, 0.012, STEEL_, f) for e in (-1, 1)]
    # lamps under the ceiling: long, hooded, some of them broken
    b = places(turn(216, 0.3), 97.0, DECK); w = d.random(216) < 0.93; kinds = d.random(216) < 0.8
    for k, t in ((kinds, 3), (~kinds, 2)): v = b[w & k]; flood_(v, 0, 0, top - 0.52, A["Z"][v], 85, KELVIN[t], (0.62, 0.05), hood=0.06)
    # pipes and trays that follow the wall
    t = np.arange(900) / 900 * TAU
    for r, z, size, rgb, mat in ((95.38, -5.22, 0.17, GALVA, "steel"), (95.62, -5.20, 0.11, (0.30, 0.03, 0.02), "welded"), (95.84, -5.21, 0.13, (0.10, 0.17, 0.12), "welded"), (96.02, -5.19, 0.075, (0.42, 0.28, 0.03), "welded")): sweep_(mat, at_ring(np.full(900, r), t, z)[None], size, np.array([[0.0, 0.0, 1.0]]), rgb, 12, True)
    b = places(turn(288), 95.7, DECK); f = A["Z"][b]; slab_("steel", b, 0, 0, 2.62, 0.03, 1.05, 0.03, DARK_, f); [slab_("steel", b, 0, y, 3.05, 0.012, 0.012, 0.42, DARK_, f) for y in (-1.0, 1.0)]
    b = places(turn(288), 96.35, DECK); f = A["Z"][b]; slab_("steel", b, 0, 0, 2.72, 1.6, 0.22, 0.008, (0.20, 0.205, 0.21), f); [slab_("steel", b, 0, e * 0.22, 2.77, 1.6, 0.008, 0.06, GALVA, f) for e in (-1, 1)]
    for k, x in enumerate(np.linspace(-0.15, 0.15, 5)): slab_("dark", b, 0, x, 2.76, 1.63, 0.022 + 0.008 * (k % 2), 0.025, ((0.02, 0.02, 0.022), (0.035, 0.035, 0.037), (0.16, 0.03, 0.02))[k % 3], f)
    # what stands about: each thing at places of its own, between the lines at the wall and the lane in the middle
    spots = turn(300, 0.1) + 0.004 * d.standard_normal(300); order = d.permutation(300); take = lambda n, r: places(spots[order[take.at : take.at + n]], r, DECK)
    def some(n, r): b = take(n, r + 0.12 * d.standard_normal(n)); take.at += n; return b, A["Z"][b], n
    take.at = 0
    b, f, n = some(34, 95.9)  # pallets with boxes
    for y in (-0.45, 0.0, 0.45): slab_("wood", b, 0, y, 0.06, 0.6, 0.05, 0.05, (0.30, 0.20, 0.11), f)
    for x in np.linspace(-0.54, 0.54, 7): slab_("wood", b, x, 0, 0.125, 0.055, 0.5, 0.012, (0.34, 0.23, 0.13), f)
    for lx, ly, lz, h, share in ((-0.29, -0.24, 0.37, 0.23, 1.0), (0.29, -0.24, 0.35, 0.21, 0.95), (-0.29, 0.24, 0.34, 0.20, 0.9), (0.29, 0.24, 0.38, 0.24, 0.85), (-0.26, -0.2, 0.80, 0.20, 0.6), (0.28, 0.1, 0.78, 0.18, 0.45)):
        w = d.random(n) < share; slab_("paint", b[w], lx, ly, lz, 0.27, 0.22, h, np.array([(0.38, 0.26, 0.15), (0.30, 0.21, 0.13), (0.13, 0.16, 0.20), (0.34, 0.34, 0.32)])[d.integers(4, size=int(w.sum()))], f[w])
    b, f, n = some(30, 95.8)  # drums, two to four
    for k, (x, y) in enumerate(((0, 0), (0.66, 0.08), (0.30, 0.62), (-0.60, 0.25))):
        w = d.random(n) < (1, 0.85, 0.6, 0.4)[k]; rgb = np.array([(0.03, 0.09, 0.22), (0.30, 0.04, 0.02), (0.10, 0.11, 0.11), (0.42, 0.28, 0.03)])[d.integers(4, size=int(w.sum()))]
        turned_("welded", spot_(b[w], x, y, 0, f[w]), [(0.0, 0.01), (0.285, 0.01), (0.295, 0.03), (0.285, 0.06), (0.285, 0.28), (0.300, 0.30), (0.285, 0.32), (0.285, 0.57), (0.300, 0.59), (0.285, 0.61), (0.285, 0.85), (0.295, 0.88), (0.27, 0.865), (0.0, 0.86)], rgb, 24)
    b, f, n = some(26, 95.7)  # bottles of gas in a frame
    for x in np.linspace(-0.55, 0.55, 5): turned_("welded", spot_(b, x, 0, 0.04, f), [(0.0, 0.0), (0.108, 0.0), (0.114, 0.03), (0.114, 1.18), (0.10, 1.30), (0.05, 1.38), (0.035, 1.40), (0.035, 1.46), (0.055, 1.47), (0.055, 1.60), (0.0, 1.61)], ((0.10, 0.12, 0.13), (0.34, 0.33, 0.31), (0.05, 0.16, 0.10))[int(x * 10) % 3], 16)
    for z in (0.45, 1.05): [slab_("steel", b, 0, y, z, 0.72, 0.012, 0.03, YELLOW_, f) for y in (-0.15, 0.15)]
    for x in (-0.72, 0.72): [slab_("steel", b, x, y, 0.62, 0.02, 0.02, 0.62, YELLOW_, f) for y in (-0.15, 0.15)]
    slab_("steel", b, 0, 0, 0.03, 0.74, 0.18, 0.012, (0.15, 0.15, 0.15), f)
    b, f, n = some(22, 96.0)  # reels for cable, standing on their rims
    for e in (-1, 1): axle_("wood", b, (0, e * 0.34, 0.62), (0, e, 0), steps_((0.0, 0.0), (0.62, 0.0), (0.62, 0.05), (0.0, 0.052)), (0.32, 0.22, 0.12), f, 28)
    axle_("dark", b, (0, -0.34, 0.62), (0, 1, 0), steps_((0.47, 0.0), (0.47, 0.68)), (0.025, 0.025, 0.028), f, 26)
    b, f, n = some(36, 95.45)  # cabinets, in rows of three
    for k in (-1, 0, 1): slab_("welded", b, k * 0.82, 0, 1.0, 0.40, 0.25, 0.97, (0.34, 0.345, 0.33), f); slab_("dark", b, k * 0.82, 0.252, 1.0, 0.37, 0.003, 0.93, (0.02, 0.02, 0.02), f); slab_("welded", b, k * 0.82, 0.258, 1.0, 0.365, 0.006, 0.925, (0.37, 0.375, 0.36), f); slab_("steel", b, k * 0.82 + 0.29, 0.275, 1.05, 0.012, 0.014, 0.09, GALVA, f); sheet_("paint", b, [[(k * 0.82 - 0.09, 0.267, 1.5), (k * 0.82 + 0.09, 0.267, 1.5), (k * 0.82, 0.267, 1.655), (k * 0.82 - 0.001, 0.267, 1.655)]], (0.60, 0.42, 0.02), f)
    b, f, n = some(18, 96.6)  # small trucks with a fork
    body = np.array([(0.50, 0.24, 0.02), (0.46, 0.33, 0.03), (0.10, 0.20, 0.16)])[d.integers(3, size=n)]
    slab_("welded", b, -0.35, 0, 0.55, 0.62, 0.45, 0.30, body, f); slab_("welded", b, -0.85, 0, 0.72, 0.18, 0.44, 0.34, body * 0.8, f); slab_("cloth", b, -0.35, 0, 0.92, 0.22, 0.22, 0.07, (0.02, 0.02, 0.022), f); slab_("cloth", b, -0.56, 0, 1.18, 0.05, 0.22, 0.24, (0.02, 0.02, 0.022), f); slab_("dark", b, 0.12, 0, 0.95, 0.03, 0.05, 0.22, DARK_, f)
    for x, y in ((0.20, -0.40), (0.20, 0.40), (-0.90, -0.40), (-0.90, 0.40)): slab_("dark", b, x, y, 1.35, 0.025, 0.025, 0.72, DARK_, f)
    slab_("dark", b, -0.35, 0, 2.08, 0.60, 0.44, 0.02, DARK_, f)
    for y in (-0.28, 0.28): slab_("steel", b, 0.45, y, 1.10, 0.03, 0.045, 1.05, (0.12, 0.12, 0.125), f); slab_("steel", b, 0.98, y, 0.10, 0.50, 0.05, 0.018, (0.16, 0.16, 0.165), f)
    for h in (0.12, 1.1, 2.1): slab_("steel", b, 0.45, 0, h, 0.02, 0.30, 0.04, (0.12, 0.12, 0.125), f)
    for x, r in ((0.15, 0.27), (-0.78, 0.22)):
        for e in (-1, 1): axle_("tire", b, (x, e * 0.36, r), (0, e, 0), steps_((r, 0.0), (r, 0.16), (r * 0.55, 0.16), (r * 0.5, 0.13), (0.0, 0.13)), (0.018, 0.018, 0.019), f, 20)
    b, f, n = some(40, 97.3)  # cones
    turned_("paint", spot_(b, 0, 0, 0, f), [(0.19, 0.0), (0.19, 0.025), (0.13, 0.03), (0.095, 0.24)], (0.55, 0.13, 0.02), 16); turned_("paint", spot_(b, 0, 0, 0, f), [(0.095, 0.24), (0.07, 0.38)], (0.62, 0.62, 0.60), 16); turned_("paint", spot_(b, 0, 0, 0, f), [(0.07, 0.38), (0.03, 0.62), (0.0, 0.625)], (0.55, 0.13, 0.02), 16)
    # people who work here, in vests that one sees from far away
    if FIGURES is not None:
        n = 90; a = d.random(n) * TAU; r = 96.9 + 1.75 * d.random(n); way = np.where(d.random(n) < 0.5, 1, -1); walk = d.random(n) < 0.45
        for w, names in ((walk, ["walk_man", "walking", "walk_woman"]), (~walk, ["stand_talking", "stand_talking_2", "stand_arms_crossed", "stand_phone_ear", "stand_behind"])):
            look = a[w] + np.where(walk[w], way[w] * math.pi / 2, d.random(int(w.sum())) * TAU); PEOPLE.append((np.array([NAMED[x] for x in names])[d.integers(len(names), size=int(w.sum()))], at_ring(r[w], a[w], DECK + 0.004), np.stack([np.cos(look), np.sin(look), 0 * look], -1), np.broadcast_to(np.array((2.6, 1.15, 0.22)), (int(w.sum()), 3)) * (0.8 + 0.4 * d.random(int(w.sum())))[:, None]))
        two = np.flatnonzero(~walk)[:30]; look = a[two] + d.random(30) * TAU; e = np.stack([np.cos(look), np.sin(look), 0 * look], -1); PEOPLE.append((np.array([NAMED["stand_talking"], NAMED["stand_arms_crossed"]])[d.integers(2, size=30)], at_ring(r[two], a[two], DECK + 0.004) + e * 0.85 * M, -e, np.broadcast_to(np.array((2.6, 1.15, 0.22)), (30, 3))))
    return take.at

def pylons_(b):
    """a pylon at the landing field: a shaft of stone between steel ribs, a slot with light in it that looks at the field, galleries, a crown of floodlights, its number, and the house for its machines"""
    d = np.random.default_rng(9072); n = len(b); foot = A["Z"][b] - A["HZ"][b]; H = 2 * 5.2 / UNIT; taper = float(A["TAPER"][b[0]]); wx, wy = A["HX"][b[0]] / UNIT, A["HY"][b[0]] / UNIT; at = lambda h: 1 - taper * h / H; stone_ = np.array((0.26, 0.25, 0.23)); prisms(b, "concrete", stone_)
    cut = float(A["CUT"][b[0]]) * math.sqrt(2) - 1; form = [(1, cut), (cut, 1), (-cut, 1), (-1, cut), (-1, -cut), (-cut, -1), (cut, -1), (1, -cut)]
    for i, j in form: rods("welded", spot_(b, i * wx, j * wy, 0, foot), spot_(b, i * wx * at(H), j * wy * at(H), H, foot), 0.13 * UNIT, rgb=STEEL_, n=4)
    def belt(h, o, t, rgb, mat="welded"):
        k = [(i * (wx * at(h) + o), j * (wy * at(h) + o)) for i, j in form]
        for (x0, y0), (x1, y1) in zip(k, k[1:] + k[:1]): sheet_(mat, b, [[(x0, y0, h), (x1, y1, h), (x1, y1, h + t), (x0, y0, h + t)], [(x0, y0, h + t), (x1, y1, h + t), (x1 * 0.8, y1 * 0.8, h + t), (x0 * 0.8, y0 * 0.8, h + t)], [(x0, y0, h), (x1, y1, h), (x1 * 0.8, y1 * 0.8, h), (x0 * 0.8, y0 * 0.8, h)]], rgb, foot)
        return k
    for h in np.arange(2.5, H - 1, 2.5): belt(h, 0.10, 0.16, STEEL_)
    for h in (H * 0.40, H * 0.74, H - 0.9):
        k = belt(h, 1.15, 0.10, (0.13, 0.135, 0.14), "steel")
        for (x0, y0), (x1, y1) in zip(k, k[1:] + k[:1]):
            for z, r in ((1.15, 0.026), (0.65, 0.018)): rods("steel", spot_(b, x0, y0, h + z, foot), spot_(b, x1, y1, h + z, foot), r * UNIT, rgb=YELLOW_, n=6)
            for t in np.linspace(0, 1, 5)[:-1]: rods("steel", spot_(b, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h, foot), spot_(b, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, h + 1.15, foot), 0.022 * UNIT, rgb=YELLOW_, n=6)
    # dark grilles on the two long sides, and the slot with its light
    for e in (-1, 1):
        for h in np.arange(3.2, H - 4, 5.0): x0, x1 = e * (wx * at(h) + 0.03), e * (wx * at(h + 3.2) + 0.03); y = wy * cut * 0.62 * at(h + 1.6); sheet_("dark", b, [[(x0, -y, h), (x0, y, h), (x1, y, h + 3.2), (x1, -y, h + 3.2)]], (0.011, 0.011, 0.012), foot); [sheet_("steel", b, [[(x0 + (x1 - x0) * v + e * 0.16, -y, h + 3.2 * v), (x0 + (x1 - x0) * v + e * 0.16, y, h + 3.2 * v), (x0 + (x1 - x0) * v + e * 0.02, y, h + 3.2 * v + 0.15), (x0 + (x1 - x0) * v + e * 0.02, -y, h + 3.2 * v + 0.15)]], (0.17, 0.175, 0.18), foot) for v in np.arange(0.04, 0.96, 0.066)]
    rungs = np.arange(1.0, H - 1, 0.3); side_ = lambda h, o: wy * at(h) + o
    for x in (-0.22, 0.22): rods("steel", spot_(b, x, side_(0.6, 0.22), 0.6, foot), spot_(b, x, side_(H, 0.22), H, foot), 0.022 * UNIT, rgb=GALVA, n=6)
    for h in rungs: rods("steel", spot_(b, -0.22, side_(h, 0.22), h, foot), spot_(b, 0.22, side_(h, 0.22), h, foot), 0.012 * UNIT, rgb=GALVA, n=5)
    for h0, h1 in ((1.2, H * 0.40 - 0.3), (H * 0.40 + 2.2, H * 0.74 - 0.3)): sheet_("dark", b, [[(-0.30, -side_(h0, 0.02), h0), (0.30, -side_(h0, 0.02), h0), (0.30, -side_(h1, 0.02), h1), (-0.30, -side_(h1, 0.02), h1)]], (0.02, 0.02, 0.022), foot); rods(light("neon", (0.62, 0.88, 1.0), 9), spot_(b, 0, -side_(h0, 0.07), h0 + 0.2, foot), spot_(b, 0, -side_(h1, 0.07), h1 - 0.2, foot), 0.035 * UNIT, n=8)
    # the crown: floodlights on two rails, all of them turned to the field
    y = -(wy * at(H) + 1.25)
    for row, z in ((0, H + 0.5), (1, H + 1.5)):
        rods("steel", spot_(b, -1.9, y + 0.3, z, foot), spot_(b, 1.9, y + 0.3, z, foot), 0.06 * UNIT, rgb=STEEL_, n=8)
        for x in np.linspace(-1.6, 1.6, 4):
            tilt = 0.62; fy, fz = -math.cos(tilt), -math.sin(tilt); q = lambda u, v, o: (x + u, y + fy * o + fz * v * -1.0, z + fz * o + fy * v * -1.0); k = [(-1, -1), (1, -1), (1, 1), (-1, 1)]; back, lip = [q(0.22 * i, 0.16 * j, -0.05) for i, j in k], [q(0.30 * i, 0.24 * j, 0.16) for i, j in k]
            sheet_("dark", b, [back] + [[back[i], back[(i + 1) % 4], lip[(i + 1) % 4], lip[i]] for i in range(4)], DARK_, foot); w = d.random(n) < 0.94; sheet_(light("lamps", KELVIN[4], 420, 4), b[w], [[q(0.24 * i, 0.18 * j, 0.08) for i, j in k]], (1, 1, 1), foot[w])
    for x in (-1.9, 1.9): rods("steel", spot_(b, x, y + 0.3, H - 0.8, foot), spot_(b, x, y + 0.3, H + 1.9, foot), 0.07 * UNIT, rgb=STEEL_, n=8)
    rods("steel", spot_(b, 0, 0, H, foot), spot_(b, 0, 0, H + 4.5, foot), 0.06 * UNIT, 0.02 * UNIT, rgb=(0.4, 0.4, 0.4), n=8); turned_(light("lamps", (1.0, 0.05, 0.03), 60), spot_(b, 0, 0, H + 4.5, foot), [(0.09, 0.0), (0.09, 0.14), (0.04, 0.20), (0.0, 0.21)], n=12)
    for i, q0 in enumerate(b):  # twelve of them, like the hours
        word = lambda lift, q0=q0, f=foot[i], turn=1: lambda x, v: spot_(np.full(len(x), q0), x, (wy * at(lift + v) + 0.02), lift + v, f); PAINTED.append((f"{i + 1}", 1.9, (0.62, 0.61, 0.57), word(H * 0.52), 0))
def houses_(b):
    """the house below it: a plinth, a door, doors for machines, grilles, an edge of metal around the roof and what hums on top of it"""
    d = np.random.default_rng(9073); n = len(b); foot = A["Z"][b] - A["HZ"][b]; X, Y, H = (A[k][b[0]] / UNIT * (2 if k == "HZ" else 1) for k in ("HX", "HY", "HZ")); body = np.array([(0.24, 0.235, 0.22), (0.17, 0.175, 0.18), (0.21, 0.17, 0.14)])[np.arange(n) % 3]; prisms(b, "concrete", body)
    slab_("stone", b, 0, 0, 0.2, X * 0.72, Y + 0.05, 0.2, (0.14, 0.14, 0.14), foot); slab_("welded", b, 0, 0, H + 0.06, X * 0.80, Y * 0.95, 0.09, STEEL_, foot)
    for e in (-1, 1):
        y = e * (Y + 0.02); slab_("welded", b, -0.3 * X, y, 1.45, 1.1, 0.04, 1.4, (0.20, 0.21, 0.22), foot); [slab_("steel", b, -0.3 * X, y + e * 0.045, z, 1.05, 0.008, 0.012, (0.28, 0.285, 0.29), foot) for z in np.arange(0.2, 2.8, 0.2)]
        slab_("welded", b, 0.25 * X, y, 1.1, 0.5, 0.04, 1.05, (0.07, 0.10, 0.09), foot); slab_("steel", b, 0.25 * X + 0.36, y + e * 0.07, 1.05, 0.012, 0.03, 0.09, GALVA, foot); flood_(b, -0.02 * X, y + e * 0.28, 3.35, foot, 150, KELVIN[1], (0.5, 0.05), hood=0.06)
        for z in np.arange(4.0, 5.2, 0.17): slab_("steel", b, 0, y + e * 0.03, z, 0.48 * X, 0.05, 0.025, (0.16, 0.165, 0.17), foot)
    for x, y, r, h in ((-0.35, 0.35, 0.55, 0.9), (0.30, 0.45, 0.45, 0.7), (0.05, -0.45, 0.65, 1.0), (-0.40, -0.50, 0.4, 0.8)): p = spot_(b, x * X, y * Y, H + 0.1, foot); turned_("welded", p, [(r, 0.0), (r, h), (r * 0.9, h + 0.05), (r * 0.9, h - 0.1), (0.0, h - 0.1)], (0.30, 0.30, 0.29), 22)
    slab_("welded", b, 0.1 * X, 0.05 * Y, H + 0.75, 1.2, 0.8, 0.6, (0.36, 0.36, 0.345), foot); slab_("steel", b, 0.1 * X, 0.05 * Y, H + 1.4, 1.25, 0.85, 0.05, (0.2, 0.2, 0.205), foot)
SHAFT, HOUSE, BAR, BENCH2 = (np.flatnonzero((kind == k) & same(A["HX"], x) & same(A["HY"], y) & same(A["HZ"], z) & (A["Z"] > 24)) for k, x, y, z in ((METAL, 1.0, 1.9, 5.2), (METAL, 1.5, 2.6, 1.1), (LIGHT, 0.14, 0.14, 4.6), (METAL, 2.4, 0.5, 0.4)))
OURS[SHAFT] = OURS[HOUSE] = OURS[BAR] = True; pylons_(SHAFT); houses_(HOUSE); things_ = deck_(); put_back()
say("the service deck:", things_, "things on it; pylons at the landing field:", len(SHAFT))
UNIT = M
