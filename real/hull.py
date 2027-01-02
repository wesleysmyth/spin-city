# Runs inside make.py after walls.py and shares its names and tools. What hangs below the city: 36 piers that carry the rim, 150 towers that hang from the hull, and the boxes of the works between them.
# The plan says where each one is, how wide and how long; here they get fields, belts, walkways, ladders, pipes and numbers. Lamps look down at the walkways, never at the one who looks: nothing here may pass for a lit window.
UNIT = FIXED
below_ = np.random.default_rng(9051)
PIERS = sized(0.55, 1.5, 4.6); claim(PIERS, (0, (0.55, 1.5, 4.6)))
HANG = np.flatnonzero((kind == METAL) & (A["Z"] < -5) & same(A["TAPER"], -1.0) & ~OURS); OURS[HANG] = True
WORKS = np.flatnonzero((kind == METAL) & (A["Z"] < -5) & (np.hypot(A["X"], A["Y"]) < 99) & (A["HX"] >= 0.1) & (A["HX"] <= 1.5) & same(A["TAPER"], 0.0) & ~OURS); OURS[WORKS] = True
PX, PY, PH, FLARE = 0.55 / UNIT, 1.5 / UNIT, 9.2 / UNIT, 2.6  # half sizes at the foot and the height of a pier in metres; it grows by FLARE on the way up
STEEL_, PALE_ = (0.095, 0.105, 0.115), (0.235, 0.225, 0.205)

def on_face(side, u, dx, h, o):
    """a place on a side of a pier, in metres for spot_: u from -1 to 1 across, dx metres beside that, h up from the foot, o out of the face. Sides: 0 outwards, 1 inwards, 2 and 3 along the ring"""
    u, dx, h, o = np.broadcast_arrays(*(np.asarray(v, float) for v in (u, dx, h, o))); s = 1 + FLARE * h / PH; e = 1 if side in (0, 2) else -1
    m = (PY if side < 2 else PX) * FLARE / PH; c = 1 / math.hypot(1, m); away = (PY if side < 2 else PX) * s + o * c; over = u * (PX if side < 2 else PY) * s + dx; z = h - o * c * m
    return (over, e * away, z) if side < 2 else (e * away, over, z)
def plate_(mat, b, side, u0, x0, u1, x1, h0, h1, o0, o1, rgb, foot):
    """a board on a side of a pier: its left edge at (u0, x0), its right edge at (u1, x1), so it can follow the slope or stay as wide as it is"""
    c = {(i, j, k): np.array(on_face(side, (u0, u1)[i], (x0, x1)[i], (h0, h1)[j], (o0, o1)[k])) for i in (0, 1) for j in (0, 1) for k in (0, 1)}
    sheet_(mat, b, [[c[0, 0, 1], c[1, 0, 1], c[1, 1, 1], c[0, 1, 1]], [c[0, 0, 0], c[1, 0, 0], c[1, 0, 1], c[0, 0, 1]], [c[0, 1, 1], c[1, 1, 1], c[1, 1, 0], c[0, 1, 0]], [c[0, 0, 0], c[0, 0, 1], c[0, 1, 1], c[0, 1, 0]], [c[1, 0, 1], c[1, 0, 0], c[1, 1, 0], c[1, 1, 1]]], rgb, foot)
def along_face(mat, b, side, way, r, rgb, foot, n=10):
    """a pipe on a side of a pier: way is a list of (u, dx, h, o)"""
    way = np.array(way, float); p = np.stack(on_face(side, *way.T), -1); p = fillet(p, min(3.2 * r, 0.6)); sweep_(mat, spot_(b[:, None], p[None, :, 0], p[None, :, 1], p[None, :, 2], np.asarray(foot)[:, None]), r, ways_(b)[:, 0 if side < 2 else 1] * 0.9 + ways_(b)[:, 2] * 0.05, rgb, n)

def piers_(b):
    """a pier: concrete between steel edges, four belts with webs, grilles and covers in the fields, a walkway with its lamps, a ladder, pipes that come down, a shoe with bolts and its number"""
    foot = A["Z"][b] - A["HZ"][b]; n = len(b); stone_ = np.array(PALE_) * (0.82 + 0.36 * below_.random(n))[:, None]; prisms(b, "concrete", stone_)
    BELTS = (5.2, 10.6, 16.0, 21.4)
    for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): rods("welded", spot_(b, i * PX, j * PY, 0.0, foot), spot_(b, i * PX * (1 + FLARE), j * PY * (1 + FLARE), PH, foot), 0.34 * UNIT, rgb=STEEL_, n=4)
    for side in range(4):
        slim = side < 2; columns = (-1, 0, 1) if slim else (-1, -0.5, 0, 0.5, 1)
        for h in BELTS:
            plate_("welded", b, side, -1, -0.5, 1, 0.5, h - 0.05, h + 0.05, 0.0, 0.50, STEEL_, foot); plate_("welded", b, side, -1, -0.5, 1, 0.5, h + 0.55, h + 0.65, 0.0, 0.50, STEEL_, foot); plate_("welded", b, side, -1, -0.3, 1, 0.3, h + 0.05, h + 0.55, 0.0, 0.16, np.array(STEEL_) * 0.8, foot)
            half = (PX if slim else PY) * (1 + FLARE * h / PH); many = int(2 * half / 1.55)
            for x in (np.arange(many) + 0.5) / many * 2 * half - half: plate_("welded", b, side, 0, x - 0.03, 0, x + 0.03, h + 0.05, h + 0.55, 0.16, 0.46, STEEL_, foot)
        for u in columns[1:-1]:
            for lo, hi in ((0.0, BELTS[2]), (BELTS[3] + 0.6, PH)) if side == 0 else ((0.0, PH),): plate_("concrete", b, side, u, -0.36, u, 0.36, lo, hi, 0.0, 0.28, stone_ * 0.92, foot)  # where the number is, the wall stays plain
        # what is in the fields between the belts: three piers share one plan, so neighbours differ
        for g in range(6):
            w = np.arange(n) % 6 == g; v, fv = b[w], foot[w]
            for lo, hi in zip((1.7,) + tuple(h + 0.65 for h in BELTS), BELTS + (PH,)):
                for ua, ub in zip(columns[:-1], columns[1:]):
                    um, mid = (ua + ub) / 2, (lo + hi) / 2; room = (ub - ua) * (PX if slim else PY) * (1 + FLARE * lo / PH) - 1.1; what = below_.random()
                    if room < 1.0 or hi - lo < 2.5 or (side == 0 and lo > 16 and lo < 18): continue
                    if what < 0.30:  # a grille
                        wide_, tall = min(room, 3.4) / 2, min(hi - lo - 1.2, 2.8) / 2; h_ = mid + 0.3 * (below_.random() - 0.5)
                        plate_("dark", v, side, um, -wide_, um, wide_, h_ - tall, h_ + tall, 0.0, 0.03, (0.010, 0.010, 0.011), fv)
                        for e in (-1, 1): plate_("steel", v, side, um, e * wide_ - 0.07, um, e * wide_ + 0.07, h_ - tall - 0.07, h_ + tall + 0.07, 0.0, 0.20, STEEL_, fv); plate_("steel", v, side, um, -wide_, um, wide_, h_ + e * tall - 0.07, h_ + e * tall + 0.07, 0.0, 0.20, STEEL_, fv)
                        z = np.arange(h_ - tall + 0.14, h_ + tall - 0.1, 0.19); sheet_("steel", v, [[np.array(on_face(side, um, x, h, o)) for x, h, o in ((-wide_, z_, 0.17), (wide_, z_, 0.17), (wide_, z_ + 0.15, 0.04), (-wide_, z_ + 0.15, 0.04))] for z_ in z], (0.16, 0.165, 0.17), fv)
                    elif what < 0.48:  # a cover with bolts and a handle
                        wide_, tall = min(room, 2.2) / 2, min(hi - lo - 1.4, 1.9) / 2; h_ = mid - 0.4; grey = np.array([(0.15, 0.155, 0.16), (0.24, 0.235, 0.22), (0.20, 0.115, 0.03)])[below_.integers(3)]
                        plate_("welded", v, side, um, -wide_, um, wide_, h_ - tall, h_ + tall, 0.0, 0.05, grey * 0.8, fv); plate_("welded", v, side, um, -wide_ + 0.12, um, wide_ - 0.12, h_ - tall + 0.12, h_ + tall - 0.12, 0.05, 0.11, grey, fv)
                        for x in np.linspace(-wide_ + 0.06, wide_ - 0.06, 7): [plate_("steel", v, side, um, x - 0.025, um, x + 0.025, h_ + e * (tall - 0.06) - 0.025, h_ + e * (tall - 0.06) + 0.025, 0.05, 0.08, GALVA, fv) for e in (-1, 1)]
                        plate_("steel", v, side, um, wide_ - 0.42, um, wide_ - 0.36, h_ - 0.25, h_ + 0.25, 0.11, 0.17, GALVA, fv)
                    elif what < 0.68:  # cables that come down in a tray and go through the wall
                        x0 = (below_.random() - 0.5) * (room - 0.9)
                        plate_("steel", v, side, um, x0 - 0.34, um, x0 + 0.34, lo, hi - 0.1, 0.05, 0.09, (0.20, 0.205, 0.21), fv); [plate_("steel", v, side, um, x0 + e * 0.34 - 0.02, um, x0 + e * 0.34 + 0.02, lo, hi - 0.1, 0.05, 0.18, GALVA, fv) for e in (-1, 1)]
                        for k, x in enumerate(np.linspace(-0.25, 0.25, 6)): along_face("dark", v, side, [(um, x0 + x, lo + 0.02, 0.135), (um, x0 + x * (1 + 0.1 * (k % 2)), mid, 0.135), (um, x0 + x, hi - 0.12, 0.135)], (0.030, 0.042, 0.024)[k % 3], ((0.02, 0.02, 0.022), (0.03, 0.03, 0.032), (0.16, 0.03, 0.02))[(k + g) % 3], fv, 7)
                    elif what < 0.80:  # a cabinet with a small roof
                        h_ = lo + 1.5; grey = np.array([(0.30, 0.30, 0.285), (0.12, 0.16, 0.16), (0.36, 0.35, 0.32)])[below_.integers(3)]
                        plate_("welded", v, side, um, -0.55, um, 0.55, h_ - 0.8, h_ + 0.8, 0.0, 0.42, grey, fv); plate_("welded", v, side, um, -0.64, um, 0.64, h_ + 0.8, h_ + 0.85, 0.0, 0.54, grey * 0.8, fv); plate_("dark", v, side, um, -0.008, um, 0.008, h_ - 0.74, h_ + 0.74, 0.42, 0.424, (0.02, 0.02, 0.02), fv)
                        for x in (-0.4, 0.0, 0.3): along_face("steel", v, side, [(um, x, h_ - 0.8, 0.2), (um, x, lo, 0.2)], 0.035, GALVA, fv, 7)
        # the shoe
        plate_("welded", b, side, -1, -0.42, 1, 0.42, -0.25, 1.35, 0.0, 0.34, STEEL_, foot); plate_("welded", b, side, -1, -0.5, 1, 0.5, 1.35, 1.47, 0.0, 0.5, np.array(STEEL_) * 1.15, foot)
        half = PX if slim else PY
        for x in np.arange(-half + 0.1, half, 0.62): [plate_("steel", b, side, 0, x - 0.055, 0, x + 0.055, h - 0.055, h + 0.055, 0.34, 0.41, (0.22, 0.20, 0.18), foot) for h in (0.15, 0.95)]
    slab_("welded", b, 0, 0, -0.30, PX + 0.35, PY + 0.35, 0.10, np.array(STEEL_) * 0.9, foot)
    # the walkway on the second belt: a floor of bars, posts, rails, a board for the feet; the wall leans outwards above it
    h = BELTS[1] + 0.66; wx, wy = (PX * (1 + FLARE * h / PH), PY * (1 + FLARE * h / PH)); ox, oy = wx + 1.45, wy + 2.15
    for e in (-1, 1):
        slab_("steel", b, 0, e * (wy + oy) / 2, h, ox, (oy - wy) / 2, 0.035, (0.13, 0.135, 0.14), foot); slab_("steel", b, e * (wx + ox) / 2, 0, h, (ox - wx) / 2, wy, 0.035, (0.13, 0.135, 0.14), foot)
        for z, r in ((1.10, 0.026), (0.58, 0.018)): rods("steel", spot_(b, -ox, e * oy, h + z, foot), spot_(b, ox, e * oy, h + z, foot), r * UNIT, rgb=YELLOW_, n=7); rods("steel", spot_(b, e * ox, -oy, h + z, foot), spot_(b, e * ox, oy, h + z, foot), r * UNIT, rgb=YELLOW_, n=7)
        slab_("steel", b, 0, e * oy, h + 0.10, ox, 0.008, 0.075, YELLOW_, foot); slab_("steel", b, e * ox, 0, h + 0.10, 0.008, oy, 0.075, YELLOW_, foot)
        for x in np.linspace(-ox, ox, 8): rods("steel", spot_(b, x, e * oy, h, foot), spot_(b, x, e * oy, h + 1.10, foot), 0.022 * UNIT, rgb=YELLOW_, n=6)
        for y in np.linspace(-oy, oy, 15)[1:-1]: rods("steel", spot_(b, e * ox, y, h, foot), spot_(b, e * ox, y, h + 1.10, foot), 0.022 * UNIT, rgb=YELLOW_, n=6)
        for x in np.linspace(-wx + 0.4, wx - 0.4, 4): rods("steel", spot_(b, x, e * oy, h - 0.05, foot), spot_(b, x, e * (wy - 0.75), h - 1.75, foot), 0.05 * UNIT, rgb=STEEL_, n=4)
        for y in np.linspace(-wy + 0.5, wy - 0.5, 7): rods("steel", spot_(b, e * ox, y, h - 0.05, foot), spot_(b, e * (wx - 0.2), y, h - 1.4, foot), 0.05 * UNIT, rgb=STEEL_, n=4)
        lamp_ = below_.random(n) < 0.8; k_ = below_.integers(1, 4)
        flood_(b[lamp_], 0.9 * e, e * (wy + 1.55), h + 2.9, foot[lamp_], 150, KELVIN[1], (0.26, 0.07), hood=0.07)
        slab_("dark", b, 0.9 * e, e * (wy + 1.35), h + 3.02, 0.03, 0.32, 0.03, DARK_, foot)
        for y in (-0.55, 0.55): flood_(b, e * (wx + 0.85), y * wy, h + 2.9, foot, 150, KELVIN[k_], (0.07, 0.26), hood=0.07); slab_("dark", b, e * (wx + 0.65), y * wy, h + 3.02, 0.32, 0.03, 0.03, DARK_, foot)
    # a ladder with its cage, from the walkway up to the hull
    u, x0 = -0.72, 0.0; rungs = np.arange(h + 0.3, PH - 0.1, 0.32)
    for side in (2, 3):
        for e in (-1, 1): along_face("steel", b, side, [(u, x0 + e * 0.24, h, 0.24), (u, x0 + e * 0.24, (h + PH) / 2, 0.24), (u, x0 + e * 0.24, PH, 0.24)], 0.026, GALVA, foot, 6)
        for z in rungs: p0, p1 = on_face(side, u, x0 - 0.24, z, 0.24), on_face(side, u, x0 + 0.24, z, 0.24); rods("steel", spot_(b, *p0, foot), spot_(b, *p1, foot), 0.013 * UNIT, rgb=GALVA, n=5)
        arc = np.linspace(0, math.pi, 9)
        for z in np.arange(h + 2.3, PH - 0.2, 0.95):
            p = np.stack(on_face(side, u, x0 - 0.36 * np.cos(arc), z, 0.24 + 0.72 * np.sin(arc)), -1); [rods("steel", spot_(b, *p[i], foot), spot_(b, *p[i + 1], foot), 0.012 * UNIT, rgb=GALVA, n=4) for i in range(8)]
        for t in (0.5, 1.05, 1.57, 2.1, 2.64): p0, p1 = (on_face(side, u, x0 - 0.36 * math.cos(t), z, 0.24 + 0.72 * math.sin(t)) for z in (h + 2.3, PH - 0.3)); rods("steel", spot_(b, *p0, foot), spot_(b, *p1, foot), 0.010 * UNIT, rgb=GALVA, n=4)
    # pipes that come down from the hull, each with its flanges, and end in a valve
    for side, pipes in ((2, ((0.30, 0.15, GALVA, "steel"), (0.345, 0.10, RED_, "welded"), (0.40, 0.21, (0.30, 0.29, 0.26), "welded"))), (3, ((0.66, 0.24, (0.11, 0.17, 0.16), "welded"), (0.73, 0.13, GALVA, "steel")))):
        for k, (u, r, rgb, mat) in enumerate(pipes):
            end = 2.2 + 1.1 * k; o = 0.62 + r; along_face(mat, b, side, [(u, 0, PH, o), (u, 0, PH / 2, o), (u, 0, end, o), (u, 0, end - 0.9, o + 1.0)], r, rgb, foot, 14)
            for z in (4.0 + 0.3 * k, 8.4, 13.2, 18.6, 24.0):
                p, q = np.array(on_face(side, u, 0, z, o)), np.array(on_face(side, u, 0, z + 0.10, o)); rods("steel", spot_(b, *p, foot), spot_(b, *q, foot), (r + 0.075) * UNIT, rgb=GALVA, n=16); [rods("steel", spot_(b, *on_face(side, u, 0, z + dz, o), foot), spot_(b, *on_face(side, u, 0, z + dz + 0.004, o), foot), (r + 0.075) * UNIT, 0.0, rgb=GALVA, n=16) for dz in (0.10,)]
                plate_("steel", b, side, u, -0.05, u, 0.05, z + 1.1, z + 1.2, 0.0, o + r + 0.03, DARK_, foot)
    for i, q in enumerate(b):
        word = lambda lift, q=q, f=foot[i]: lambda x, y: spot_(np.full(len(x), q), *on_face(0, 0, x, lift + y, 0.012), f)
        turn_ = (math.degrees(math.atan2(A["Y"][q], A["X"][q])) + 360) % 360; PAINTED.append((f"{int(round((turn_ - 5) / 10)) + 1:02d}", 2.7, (0.62, 0.61, 0.57), word(17.6), 0))

def towers_(b):
    """a tower that hangs: a skin of plates or stone, a ring at every floor, galleries with rails, bands of fins, pipes down its side, and a bundle of rods at its end"""
    sides = np.where(A["SIDES"][b] == 0, 40, A["SIDES"][b]); rings = rails = 0
    for s in np.unique(sides):
        q = b[sides == s]; k = len(q); look = below_.integers(3, size=k)
        for t, (mat, rgb) in enumerate((("concrete", (0.21, 0.205, 0.19)), ("clad", (0.15, 0.155, 0.165)), ("welded", (0.24, 0.235, 0.215)))): w = look == t; prisms(q[w], mat, np.array(rgb) * (0.75 + 0.5 * below_.random(int(w.sum())))[:, None])
        r0, high_, foot = A["HX"][q] / UNIT, 2 * A["HZ"][q] / UNIT, A["Z"][q] - A["HZ"][q]; form = outline(int(s) if s != 40 else -40, A["CUT"][q]); nx = np.roll(np.arange(form.shape[1]), -1); stretch = A["HY"][q] / A["HX"][q]
        def edge(i, h, o): r = r0[i] * (1 + h / high_[i]) + o; return spot_(np.full(form.shape[1], q[i]), form[i, :, 0] * r, form[i, :, 1] * (r * stretch[i]), h, foot[i])
        def hoop(mat, i, h0, h1, o0, o1, rgb):
            """a ring around the tower: outside, top and bottom"""
            a, c, d, e = edge(i, h0, o1), edge(i, h1, o1), edge(i, h1, o0), edge(i, h0, o0)
            for lo, hi in ((a, c), (c, d), (e, a)): add(mat, np.stack([lo, lo[nx], hi[nx], hi], 1), rgb)
        for i in range(k):
            floors = np.arange(1.2, high_[i] - 1.5, 3.3); many = len(floors); gallery = {int(below_.integers(1, max(2, many - 1))), int(below_.integers(1, max(2, many - 1)))}; dark = set(np.flatnonzero(below_.random(many) < 0.34).tolist()) - gallery; rings += many; m = form.shape[1]
            hoop("welded", i, high_[i] - 1.1, high_[i] + 0.1, 0.0, 0.7, STEEL_); hoop("welded", i, 0.0, 0.5, 0.0, 0.25, STEEL_)
            for j, h in enumerate(floors):
                hoop("steel", i, h - 0.10, h + 0.10, 0.0, 0.16, (0.13, 0.135, 0.14))
                if j in gallery:
                    rails += 1; hoop("steel", i, h + 0.10, h + 0.17, 0.0, 1.25, (0.13, 0.135, 0.14))
                    for z, r in ((1.25, 0.03), (0.72, 0.02)): p = edge(i, h + z, 1.2); rods("steel", p, p[nx], r * UNIT, rgb=YELLOW_, n=5)
                    lo, hi = edge(i, h + 0.15, 1.2), edge(i, h + 1.25, 1.2)
                    for t in (np.arange(1) if m == 40 else np.linspace(0, 1, 6)[:-1]): rods("steel", lo + (lo[nx] - lo) * t, hi + (hi[nx] - hi) * t, 0.024 * UNIT, rgb=YELLOW_, n=5)
                if j in dark:  # fins in front of a dark gap
                    a, c = edge(i, h + 0.35, 0.03), edge(i, h + 2.75, 0.03); add("dark", np.stack([a, a[nx], c[nx], c], 1), (0.011, 0.011, 0.012)); a2, c2 = edge(i, h + 0.35, 0.24), edge(i, h + 2.75, 0.24)
                    for t in (np.array([0.0, 0.5]) if m == 40 else (np.arange(14) + 0.5) / 14): f0, f1, f2, f3 = (p + (p[nx] - p) * t for p in (a, a2, c2, c)); add("steel", np.stack([f0, f1, f2, f3], 1), (0.17, 0.175, 0.18))
        # pipes down the side, and what is at the end
        for turn_, r, rgb, mat in ((0.35, 0.16, GALVA, "steel"), (0.46, 0.10, (0.28, 0.10, 0.04), "welded"), (2.6, 0.22, (0.30, 0.29, 0.26), "welded"), (4.2, 0.12, GALVA, "steel")):
            reach = 1.0 if s == 40 else 1 / max(abs(math.cos(turn_)), abs(math.sin(turn_))); c, d = math.cos(turn_) * reach, math.sin(turn_) * reach; lo, hi = r0 * 1.06 + 0.3 + r, r0 * 2 + 0.3 + r; rods(mat, spot_(q, c * lo, d * lo * stretch, high_ * 0.06, foot), spot_(q, c * hi, d * hi * stretch, high_, foot), r * UNIT, rgb=rgb, n=10)
        for e in range(6): a = e / 6 * TAU + 0.4; x, y = math.cos(a) * r0 * 0.6, math.sin(a) * r0 * 0.6; rods("steel", spot_(q, x, y, 0.0, foot), spot_(q, x, y, -1.2 - 3.6 * below_.random(k), foot), (0.05 + 0.05 * below_.random(k)) * UNIT, 0.02 * UNIT, rgb=GALVA, n=6)
    return rings, rails

def works_(b):
    """the boxes of the works: machines on legs, with grilles, fans or folds, joined to the hull by a duct; the round ones are tanks with bands"""
    hx, hy, hz = (A[w][b] / UNIT for w in ("HX", "HY", "HZ")); foot = A["Z"][b]; n = len(b); round_ = A["SIDES"][b] == 0; what = below_.integers(3, size=n)
    paint = np.array([(0.14, 0.145, 0.15), (0.26, 0.255, 0.24), (0.34, 0.33, 0.30), (0.10, 0.13, 0.13), (0.22, 0.075, 0.03)])[below_.choice(5, n, p=[0.34, 0.28, 0.16, 0.14, 0.08])] * (0.8 + 0.4 * below_.random(n))[:, None]
    w = np.flatnonzero(~round_); v, f, x, y, z, c = b[w], foot[w], hx[w], hy[w], hz[w], paint[w]
    slab_("welded", v, 0, 0, 0, x, y, z, c, f); slab_("welded", v, 0, 0, z + 0.02, x + 0.05, y + 0.05, 0.035, c * 0.8, f); slab_("steel", v, 0, 0, -z - 0.05, x * 0.96, y * 0.9, 0.05, STEEL_, f)
    for e in (-1, 1): rods("steel", spot_(v, e * (x - 0.08), y * 0.6, -z, f), spot_(v, e * (x - 0.08), -y - 1.1, -z - 1.0, f), 0.05 * UNIT, rgb=STEEL_, n=4); rods("steel", spot_(v, e * (x - 0.08), y * 0.6, -z - 0.05, f), spot_(v, e * (x - 0.08), -y - 1.6, -z - 0.05, f), 0.06 * UNIT, rgb=STEEL_, n=4)
    k = what[w] == 0; g = lambda a: a[k]  # a grille over most of the front
    slab_("dark", v[k], 0, g(y) + 0.002, 0, g(x) * 0.86, 0.004, g(z) * 0.78, (0.010, 0.010, 0.011), f[k])
    for t in np.linspace(-0.72, 0.72, 11): slab_("steel", v[k], 0, g(y) + 0.03, g(z) * t, g(x) * 0.86, 0.028, g(z) * 0.028, g(c) * 1.1, f[k])
    for t in (-0.88, 0.88): slab_("steel", v[k], g(x) * t, g(y) + 0.035, 0, 0.035, 0.04, g(z) * 0.82, g(c) * 0.9, f[k])
    k = what[w] == 1  # one or two fans
    for e in (-0.5, 0.5):
        r = np.minimum(x * 0.44, z * 0.80)[k]; p = spot_(v[k], x[k] * e, y[k] + 0.01, 0, f[k]); out_ = ways_(v[k])[:, 1]
        for a, c2, h0, h1, rgb, mat in ((1.0, 1.0, 0.0, 0.09, None, "welded"), (1.0, 0.9, 0.09, 0.09, None, "welded"), (0.9, 0.9, 0.09, 0.0, None, "welded"), (0.9, 0.0, 0.006, 0.007, (0.008, 0.008, 0.009), "dark"), (0.22, 0.0, 0.05, 0.055, (0.07, 0.07, 0.07), "dark")): rods(mat, p + out_ * h0 * UNIT, p + out_ * (h1 + 1e-4) * UNIT, r * a * UNIT, r * c2 * UNIT, rgb=c[k] if rgb is None else rgb, n=22)
        side_ = ways_(v[k])[:, 0]
        for i in range(5):
            t = i / 5 * TAU + 0.3 * e; u_, n_ = side_ * math.cos(t) + up * math.sin(t), up * math.cos(t) - side_ * math.sin(t); R = (r * UNIT)[:, None]; add("steel", np.stack([p + u_ * R * 0.2 + out_ * 0.02 * UNIT, p + u_ * R * 0.25 + n_ * R * 0.34 + out_ * 0.05 * UNIT, p + u_ * R * 0.82 + n_ * R * 0.5 + out_ * 0.05 * UNIT, p + u_ * R * 0.86 + out_ * 0.02 * UNIT], 1), (0.12, 0.12, 0.125))
    k = what[w] == 2  # folds, and a duct that leaves upwards
    for t in np.linspace(-0.9, 0.9, 9): slab_("welded", v[k], x[k] * t, y[k] + 0.03, 0, x[k] * 0.035, 0.03, z[k] * 0.96, c[k] * 0.9, f[k])
    slab_("steel", v[k], x[k] * 0.3, -y[k] * 0.2, z[k] + 0.9, np.minimum(x[k] * 0.35, 0.45), y[k] * 0.5, 0.9, (0.25, 0.255, 0.26), f[k])
    for t in (0.35, 0.9, 1.45): slab_("steel", v[k], x[k] * 0.3, -y[k] * 0.2, z[k] + t, np.minimum(x[k] * 0.35, 0.45) + 0.04, y[k] * 0.5 + 0.04, 0.02, (0.30, 0.305, 0.31), f[k])
    for e, r in ((-0.6, 0.045), (-0.35, 0.07)): rods("steel", spot_(v, x * e, 0, z, f), spot_(v, x * e, 0, z + 2.2, f), r * UNIT, rgb=GALVA, n=8)
    w = np.flatnonzero(round_); v, f, z, c = b[w], foot[w], hz[w], paint[w]; r = np.minimum(hx[w], hy[w])  # tanks
    rods("welded", spot_(v, 0, 0, -z, f), spot_(v, 0, 0, z, f), r * UNIT, rgb=c, n=28)
    for e in (-1, 1): [rods("welded", spot_(v, 0, 0, e * (z + r * 0.34 * math.sin(a)), f), spot_(v, 0, 0, e * (z + r * 0.34 * math.sin(d)), f), r * math.cos(a) * UNIT, r * math.cos(d) * UNIT, rgb=c, n=28) for a, d in zip(np.linspace(0, math.pi / 2, 6)[:-1], np.linspace(0, math.pi / 2, 6)[1:])]
    for t in (-0.7, 0.0, 0.7): rods("steel", spot_(v, 0, 0, z * t - 0.03, f), spot_(v, 0, 0, z * t + 0.03, f), (r + 0.02) * UNIT, rgb=GALVA, n=28); rods("steel", spot_(v, 0, -r, z * t, f), spot_(v, 0, -r - 1.5, z * t, f), 0.05 * UNIT, rgb=STEEL_, n=5)
    rods("steel", spot_(v, 0, 0, z, f), spot_(v, 0, 0, z + 2.4, f), 0.06 * UNIT, rgb=GALVA, n=10); rods("steel", spot_(v, 0, 0, -z, f), spot_(v, 0, 0, -z - 1.0, f), 0.05 * UNIT, rgb=GALVA, n=10)

def frames_():
    """the hull itself: ribs that run down it and belts around it, so that the large plates have something to be welded to"""
    for (r0, r1, z0, z1), many in zip(CONES, (144, 96, 60, 30)):
        d = np.array([r1 - r0, z1 - z0]); d /= np.linalg.norm(d); n_ = np.array([d[1], -d[0]]); a = (np.arange(many) + 0.5) / many * TAU; half = 0.17 * UNIT
        def spot2(t, side, o): r = r0 + (r1 - r0) * t + n_[0] * o * UNIT; return np.stack([np.cos(a) * r - np.sin(a) * side, np.sin(a) * r + np.cos(a) * side, np.full(many, z0 + (z1 - z0) * t + n_[1] * o * UNIT)], -1)
        for s0, o0, s1, o1 in ((-half, 0.0, -half, 0.42), (-half, 0.42, half, 0.42), (half, 0.42, half, 0.0)): add("welded", np.stack([spot2(0, s0, o0), spot2(0, s1, o1), spot2(1, s1, o1), spot2(1, s0, o0)], 1), STEEL_)
        for t in (0.04, 0.27, 0.5, 0.73, 0.96):
            r, z = r0 + (r1 - r0) * t, z0 + (z1 - z0) * t; e = 0.14 * UNIT; p = lambda side, o: (r + d[0] * side + n_[0] * o * UNIT, z + d[1] * side + n_[1] * o * UNIT)
            for (s0, o0), (s1, o1) in (((-e, 0.0), (-e, 0.30)), ((-e, 0.30), (e, 0.30)), ((e, 0.30), (e, 0.0))): (ra, za), (rb, zb) = p(s0, o0), p(s1, o1); add("welded", strip_of(ra, za, rb, zb, 0, TAU, 720)[0], STEEL_)
piers_(PIERS); floors_, rails_ = towers_(HANG); works_(WORKS); frames_()
say("below:", len(PIERS), "piers,", len(HANG), "towers with", floors_, "rings and", rails_, "galleries,", len(WORKS), "boxes of the works")
UNIT = M
