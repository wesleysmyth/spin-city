# Runs inside make.py after rim.py and shares its names and tools. What hangs on the walls of the terraces: doors, roller shutters, cooling units, hatches, pipes with a boiler, cupboards and the lamps above them.
# As on the rim, the plan says where and how large; here each thing gets the parts it has in a real city.
on_wall = lambda x, y, z: np.flatnonzero(same(A["HX"], x) & same(A["HY"], y) & same(A["HZ"], z) & (A["Z"] > 0))
middle_of = lambda b: A["Z"][b]
foot_of = lambda b: (A["Z"] - A["HZ"])[b]

def doors_(b):
    """a steel door in its frame: hinges, handle, a slot of glass, a plate against kicks, a roof and a lamp under it"""
    d = np.random.default_rng(9031); f = foot_of(b); n = len(b); wall = -0.03 / UNIT
    paint = np.array([(0.045, 0.075, 0.065), (0.13, 0.14, 0.15), (0.035, 0.055, 0.10), (0.24, 0.13, 0.04), (0.16, 0.035, 0.025), (0.28, 0.27, 0.24)])[d.choice(6, n, p=[0.25, 0.27, 0.17, 0.11, 0.08, 0.12])] * (0.8 + 0.4 * d.random(n))[:, None]
    for e in (-1, 1): slab_("steel", b, e * 0.555, wall + 0.06, 1.14, 0.065, 0.075, 1.14, (0.15, 0.15, 0.155), f)
    slab_("steel", b, 0, wall + 0.06, 2.32, 0.62, 0.075, 0.065, (0.15, 0.15, 0.155), f); slab_("welded", b, 0, wall + 0.045, 1.13, 0.485, 0.03, 1.115, paint, f); front = wall + 0.076
    slab_("steel", b, 0, front, 0.14, 0.47, 0.003, 0.12, (0.30, 0.30, 0.31), f); sheet_("carglass", b, [[(-0.30, front + 0.002, 1.25), (-0.18, front + 0.002, 1.25), (-0.18, front + 0.002, 1.95), (-0.30, front + 0.002, 1.95)]], (0.010, 0.012, 0.014), f)
    for x0, x1, z0, z1 in ((-0.325, -0.30, 1.225, 1.975), (-0.18, -0.155, 1.225, 1.975), (-0.30, -0.18, 1.225, 1.25), (-0.30, -0.18, 1.95, 1.975)): slab_("steel", b, (x0 + x1) / 2, front + 0.004, (z0 + z1) / 2, (x1 - x0) / 2, 0.006, (z1 - z0) / 2, (0.22, 0.22, 0.225), f)
    slab_("steel", b, 0.37, front + 0.004, 1.03, 0.025, 0.006, 0.11, GALVA, f); pipe_("steel", b, [(0.37, front, 1.05), (0.37, front + 0.06, 1.05), (0.25, front + 0.06, 1.05)], 0.010, GALVA, f, 8, 0.03)
    for z in (0.28, 1.15, 2.02): rods("steel", spot_(b, -0.488, front + 0.010, z, f), spot_(b, -0.488, front + 0.010, z + 0.12, f), 0.012 * UNIT, rgb=GALVA, n=8)
    slab_("dark", b, -0.10, front + 0.022, 2.17, 0.14, 0.022, 0.03, DARK_, f); slab_("stone", b, 0, wall + 0.20, 0.02, 0.66, 0.20, 0.02, (0.17, 0.165, 0.155), f)
    slab_("steel", b, 0, wall + 0.36, 2.60, 0.72, 0.36, 0.018, (0.085, 0.087, 0.09), f); [rods("steel", spot_(b, e * 0.62, wall + 0.62, 2.58, f), spot_(b, e * 0.62, wall, 2.95, f), 0.010 * UNIT, rgb=(0.085, 0.087, 0.09), n=6) for e in (-1, 1)]
    w = d.random(n) < 0.86  # a few of the lamps are broken
    flood_(b[w], 0, wall + 0.20, 2.52, f[w], 120, KELVIN[1], (0.16, 0.035), hood=0.03)
    sheet_("paint", b, [[(0.72, wall + 0.006, 1.42), (0.88, wall + 0.006, 1.42), (0.88, wall + 0.006, 1.66), (0.72, wall + 0.006, 1.66)]], (0.55, 0.55, 0.53), f); sheet_("dark", b, [[(0.74, wall + 0.008, z), (0.74 + x, wall + 0.008, z), (0.74 + x, wall + 0.008, z + 0.018), (0.74, wall + 0.008, z + 0.018)] for z, x in ((1.60, 0.10), (1.56, 0.12), (1.52, 0.07), (1.47, 0.11))], (0.03, 0.03, 0.03), f)
    slab_("dark", b, 0.80, wall + 0.015, 1.12, 0.035, 0.015, 0.06, DARK_, f)  # where one holds the card

def shutters_(b):
    """a garage: a curtain of narrow slats that runs in rails, the box it rolls into, lamps to the left and to the right"""
    d = np.random.default_rng(9032); f = foot_of(b); n = len(b); wall = -0.05 / UNIT; half = 1.1 / UNIT - 0.14; top = 3.15
    paint = np.array([(0.20, 0.21, 0.215), (0.30, 0.30, 0.29), (0.06, 0.09, 0.13), (0.26, 0.055, 0.035), (0.13, 0.15, 0.11)])[d.integers(5, size=n)]; high = np.where(d.random(n) < 0.2, 0.5 + 0.9 * d.random(n), 0.0)  # some are not quite closed
    sheet_("dark", b, [[(-half, wall + 0.012, 0), (half, wall + 0.012, 0), (half, wall + 0.012, top), (-half, wall + 0.012, top)]], (0.008, 0.008, 0.009), f)
    for lift in np.unique(high):
        w = high == lift; z = np.arange(lift, top - 0.01, 0.0875); y = wall + 0.10
        sheet_("welded", b[w], [q for h in z for q in ([(-half, y, h), (half, y, h), (half, y + 0.022, h + 0.022), (-half, y + 0.022, h + 0.022)], [(-half, y + 0.022, h + 0.022), (half, y + 0.022, h + 0.022), (half, y + 0.022, h + 0.066), (-half, y + 0.022, h + 0.066)], [(-half, y + 0.022, h + 0.066), (half, y + 0.022, h + 0.066), (half, y, h + 0.0875), (-half, y, h + 0.0875)])], paint[w], f[w])
        slab_("steel", b[w], 0, y + 0.01, lift + 0.03, half, 0.03, 0.045, GALVA, f[w]); sheet_("dark", b[w], [[(-half, y + 0.01, lift - 0.03), (half, y + 0.01, lift - 0.03), (half, y + 0.01, lift), (-half, y + 0.01, lift)]], (0.01, 0.01, 0.01), f[w])
    for e in (-1, 1): slab_("steel", b, e * (half + 0.05), wall + 0.09, top / 2, 0.07, 0.09, top / 2, (0.20, 0.20, 0.205), f); rods("welded", spot_(b, e * (half + 0.30), 0.62, 0, f), spot_(b, e * (half + 0.30), 0.62, 0.85, f), 0.08 * UNIT, rgb=YELLOW_, n=14); axle_("welded", b, (e * (half + 0.30), 0.62, 0.85), (0, 0, 1), [(0.08, 0.0), (0.06, 0.035), (0.0, 0.05)], YELLOW_, f, 14)
    slab_("welded", b, 0, wall + 0.20, top + 0.22, half + 0.16, 0.20, 0.22, paint * 0.85, f)
    for x in (-half * 0.62, half * 0.62): flood_(b, x, wall + 0.54, top + 0.05, f, 150, KELVIN[2], (0.20, 0.05), hood=0.035); slab_("dark", b, x, wall + 0.46, top + 0.13, 0.03, 0.10, 0.02, DARK_, f)

def coolers_(b):
    """a box with a fan behind wire, on two arms; two thin pipes lead into the wall, and one drips"""
    f = middle_of(b); hx, hy, hz = 0.46, 0.17, 0.36; y0 = -0.12 / UNIT + 0.10 + hy; grey = np.array([(0.48, 0.48, 0.46), (0.40, 0.39, 0.36), (0.52, 0.51, 0.48)])[np.arange(len(b)) * 7 % 3]
    slab_("welded", b, 0, y0, 0, hx, hy, hz, grey, f); [slab_("steel", b, e * 0.32, y0 - 0.03, -hz - 0.02, 0.018, hy + 0.06, 0.02, GALVA, f) for e in (-1, 1)]; y = y0 + hy; x = -0.10
    axle_("welded", b, (x, y, 0), (0, 1, 0), steps_((0.315, 0.0), (0.315, 0.022), (0.285, 0.022), (0.285, 0.002)), grey, f, 24); axle_("dark", b, (x, y + 0.002, 0), (0, 1, 0), [(0.29, 0.0), (0.0, 0.001)], (0.006, 0.006, 0.007), f, 24); axle_("dark", b, (x, y + 0.003, 0), (0, 1, 0), steps_((0.07, 0.0), (0.07, 0.02), (0.0, 0.022)), (0.06, 0.06, 0.06), f, 12)
    for i in range(3):
        t = i / 3 * TAU + 0.5; u, w = np.array([math.cos(t), math.sin(t)]), np.array([-math.sin(t), math.cos(t)]); sheet_("steel", b, [[(x + q[0], y + h, q[1]) for q, h in ((u * 0.06, 0.006), (u * 0.07 + w * 0.10, 0.016), (u * 0.24 + w * 0.17, 0.016), (u * 0.275, 0.006))]], (0.10, 0.10, 0.105), f)
    for r in (0.09, 0.16, 0.23, 0.29): pipe_("steel", b, [(x + r * math.cos(t), y + 0.027, r * math.sin(t)) for t in np.arange(20) / 20 * TAU], 0.0035, GALVA, f, 4, closed=True)
    sheet_("dark", b, [[(0.27, y + 0.001, z), (0.42, y + 0.001, z), (0.42, y + 0.001, z + 0.012), (0.27, y + 0.001, z + 0.012)] for z in np.arange(-0.28, 0.3, 0.035)], (0.03, 0.03, 0.03), f)
    pipe_("dark", b, [(hx - 0.02, y0 - 0.05, -0.22), (hx + 0.09, y0 - 0.05, -0.22), (hx + 0.09, y0 - 0.05, -0.75)], 0.018, (0.05, 0.05, 0.052), f, 7, 0.06); pipe_("steel", b, [(hx + 0.09, y0 - 0.05, -0.75), (hx + 0.09, y0 - 0.05, -1.0), (hx + 0.09, -0.5, -1.0)], 0.018, GALVA, f, 7, 0.06)

def hatches_(first):
    """nine plates on the wall become what such plates are: covers with screws, grilles, boxes for cables. Of two that lie on each other only one stays"""
    d = np.random.default_rng(9033); b = (first[:, None] + np.arange(9)).ravel(); q = first.repeat(9); x = ((A["X"][b] - A["X"][q]) * -A["SA"][q] + (A["Y"][b] - A["Y"][q]) * A["CA"][q]); z = A["Z"][b]; keep = np.ones(len(b), bool)
    for i in range(len(b)):
        for j in range(i // 9 * 9, i):
            if keep[j] and abs(x[i] - x[j]) < A["HX"][b[i]] + A["HX"][b[j]] + 0.03 and abs(z[i] - z[j]) < A["HZ"][b[i]] + A["HZ"][b[j]] + 0.03: keep[i] = False; break
    b = b[keep]; what = d.integers(3, size=len(b)); f = middle_of(b)
    for i in range(len(b)):  # each has a size of its own
        v, fv, hx, hz = b[i : i + 1], f[i : i + 1], A["HX"][b[i]] / UNIT, A["HZ"][b[i]] / UNIT; wall = -0.02 / UNIT; grey = np.array([(0.17, 0.17, 0.172), (0.24, 0.235, 0.22), (0.11, 0.12, 0.125)])[d.integers(3)]
        if what[i] == 0:
            slab_("welded", v, 0, wall + 0.012, 0, hx, 0.014, hz, grey, fv); slab_("welded", v, 0, wall + 0.030, 0, hx - 0.05, 0.006, hz - 0.05, grey * 1.1, fv)
            for e in (-1, 1): [axle_("steel", v, (e * (hx - 0.025), wall + 0.026, k * (hz - 0.025)), (0, 1, 0), [(0.011, 0.0), (0.009, 0.007), (0.0, 0.008)], GALVA, fv, 8) for k in (-1, 0, 1)]
        elif what[i] == 1:
            sheet_("dark", v, [[(-hx, wall + 0.004, -hz), (hx, wall + 0.004, -hz), (hx, wall + 0.004, hz), (-hx, wall + 0.004, hz)]], (0.008, 0.008, 0.008), fv); rows = np.arange(-hz + 0.04, hz - 0.03, 0.055)
            sheet_("steel", v, [[(-hx + 0.03, wall + 0.065, h), (hx - 0.03, wall + 0.065, h), (hx - 0.03, wall + 0.015, h + 0.045), (-hx + 0.03, wall + 0.015, h + 0.045)] for h in rows], grey * 1.2, fv)
            for e in (-1, 1): slab_("steel", v, e * (hx - 0.015), wall + 0.035, 0, 0.02, 0.035, hz, grey, fv); slab_("steel", v, 0, wall + 0.035, e * (hz - 0.015), hx, 0.035, 0.02, grey, fv)
        else:
            slab_("welded", v, 0, wall + 0.10, 0, hx * 0.8, 0.10, hz, grey * 1.15, fv); slab_("welded", v, 0, wall + 0.205, 0, hx * 0.8 - 0.03, 0.008, hz - 0.03, grey * 1.22, fv); slab_("steel", v, hx * 0.8 - 0.09, wall + 0.222, 0, 0.012, 0.012, min(0.07, hz * 0.4), GALVA, fv)
            for e in (-0.5, 0.0, 0.5): rods("steel", spot_(v, e * hx, wall + 0.07, -hz, fv), spot_(v, e * hx, wall + 0.07, -hz - 0.9, fv), 0.014 * UNIT, rgb=GALVA, n=7)
    return len(b)

def boilers_(b):
    """five pipes that come out of the ground and go into the wall, with flanges and clamps, and a small boiler between them. b: the boiler, which has the numbers after the pipes and their two clamps"""
    d = np.random.default_rng(9034); wall = -0.09 / UNIT
    for k in range(5):
        v = b - 7 + k; f = foot_of(v); kinds = d.integers(4, size=len(v))
        for what, (rgb, mat, r) in enumerate([(GALVA, "steel", 0.075), ((0.42, 0.43, 0.44), "welded", 0.13), (RED_, "welded", 0.055), ((0.30, 0.29, 0.26), "welded", 0.10)]):
            w = v[kinds == what]; g = f[kinds == what]
            if not len(w): continue
            y = wall + 0.07 + r; high = 2 * 1.35 / UNIT - 0.5; pipe_(mat, w, [(0, y, 0.0), (0, y, high), (0, wall - 0.05, high)], r, rgb, g, 14, min(0.16, y - wall)); axle_("steel", w, (0, y, 0.0), (0, 0, 1), steps_((r + 0.07, 0.0), (r + 0.07, 0.02), (r, 0.022)), GALVA, g, 16)
            for h in (1.75, 5.1): axle_("steel", w, (0, y, h), (0, 0, 1), steps_((r, 0.0), (r * 1.25 + 0.03, 0.0), (r * 1.25 + 0.03, 0.04), (r, 0.04)), GALVA, g, 16)
            for h in (3.86, 6.18): axle_("steel", w, (0, y, h - 0.03), (0, 0, 1), steps_((r, 0.0), (r + 0.01, 0.0), (r + 0.01, 0.06), (r, 0.06)), DARK_, g, 14); slab_("steel", w, 0, wall + 0.035, h, 0.03, 0.035, 0.02, DARK_, g)
    f = foot_of(b); R = 0.58; y = -0.22 / UNIT + 0.10 + R; at = spot_(b, 0, y, 0, f); paint = np.array([(0.42, 0.41, 0.38), (0.20, 0.24, 0.25), (0.44, 0.45, 0.46)])[d.integers(3, size=len(b))]; head = [(R * math.cos(t), 2.85 + 0.26 * math.sin(t)) for t in np.linspace(0, math.pi / 2, 7)]
    turned_("welded", at, [(R * math.cos(t), 0.26 - 0.26 * math.sin(t)) for t in np.linspace(math.pi / 2, 0, 7)] + [(R, 0.26), (R, 2.85)] + head[1:], paint, 36)
    for h in (0.40, 1.5, 2.70): [turned_("steel", at, run, GALVA, 36) for run in steps_((R, h), (R + 0.012, h), (R + 0.012, h + 0.06), (R, h + 0.06))]
    for e in (-1, 1): [slab_("steel", b, e * 0.35, y - 0.32, h, 0.04, 0.42, 0.05, DARK_, f) for h in (0.22, 2.3)]
    pipe_("steel", b, [(0, y, 3.05), (0, y, 3.5), (-0.6, y, 3.5), (-0.6, y, 4.3)], 0.045, GALVA, f, 10, 0.14); pipe_("steel", b, [(0, y, 0.05), (0, y, -0.45), (0, -1.0, -0.45)], 0.05, GALVA, f, 10, 0.16)
    axle_("steel", b, (0.22, y + R * 0.90, 1.75), (0.24, 0.97, 0), steps_((0.02, -0.03), (0.02, 0.05), (0.075, 0.05), (0.075, 0.085), (0.0, 0.086)), GALVA, f, 18); axle_("paint", b, (0.241, y + R * 0.90 + 0.086, 1.75), (0.24, 0.97, 0), [(0.064, 0.0), (0.0, 0.0005)], (0.62, 0.62, 0.60), f, 18)
    sheet_("paint", b, [[(-0.16, y + R * 0.985 + 0.012, 1.95), (0.06, y + R * 0.995 + 0.012, 1.95), (0.06, y + R * 0.995 + 0.012, 2.12), (-0.16, y + R * 0.985 + 0.012, 2.12)]], YELLOW_, f)

def cupboards_(b):
    """a cupboard for the current with a hooded lamp, and a smaller box for the meters on the other side of the ladder"""
    f = middle_of(b); wall = -0.05 / UNIT; hx, hz = 0.35 / UNIT, 0.35 / UNIT; n = len(b); body = np.array([(0.25, 0.27, 0.265), (0.33, 0.32, 0.29), (0.10, 0.15, 0.16)])[np.arange(n) % 3]
    slab_("welded", b, 0, wall + 0.16, 0, hx, 0.16, hz, body, f); front = wall + 0.32
    for e in (-1, 1): slab_("welded", b, e * hx / 2, front + 0.010, 0, hx / 2 - 0.02, 0.012, hz - 0.035, body * 1.07, f); slab_("steel", b, e * 0.07, front + 0.032, 0, 0.011, 0.014, 0.10, GALVA, f); sheet_("dark", b, [[(e * hx / 2 - 0.28, front + 0.0235, z), (e * hx / 2 + 0.28, front + 0.0235, z), (e * hx / 2 + 0.28, front + 0.0235, z + 0.014), (e * hx / 2 - 0.28, front + 0.0235, z + 0.014)] for z in np.arange(-hz + 0.14, -hz + 0.42, 0.04)], (0.012, 0.012, 0.012), f)
    sheet_("paint", b, [[(hx / 2 - 0.13, front + 0.024, 0.28), (hx / 2 + 0.13, front + 0.024, 0.28), (hx / 2 + 0.001, front + 0.024, 0.51), (hx / 2 - 0.001, front + 0.024, 0.51)]], (0.60, 0.42, 0.02), f); sheet_("dark", b, [[(hx / 2 - 0.012, front + 0.025, 0.315), (hx / 2 + 0.004, front + 0.025, 0.37), (hx / 2 + 0.028, front + 0.025, 0.37), (hx / 2 + 0.002, front + 0.025, 0.455)]], (0.01, 0.01, 0.01), f)
    slab_("welded", b, 0, wall + 0.20, hz + 0.02, hx + 0.05, 0.20, 0.015, body * 0.8, f); flood_(b, 0, wall + 0.52, hz + 0.16, f, 130, KELVIN[3], (0.24, 0.035), hood=0.03); [slab_("dark", b, e * 0.2, wall + 0.28, hz + 0.20, 0.015, 0.28, 0.012, DARK_, f) for e in (-1, 1)]
    for x in (-0.55, -0.40, 0.45): rods("steel", spot_(b, x, wall + 0.07, -hz, f), spot_(b, x, wall + 0.07, -1.35 / UNIT + 0.02, f), 0.022 * UNIT, rgb=GALVA, n=8)
    v = b + 2; f = middle_of(v); hx, hz = 0.3 / UNIT * 0.7, 0.2 / UNIT; slab_("welded", v, 0, wall + 0.11, 0, hx, 0.11, hz, body * 0.9, f); slab_("welded", v, 0, wall + 0.225, 0, hx - 0.03, 0.008, hz - 0.03, body, f)
    for x in (-0.33, 0.0, 0.33): axle_("steel", v, (x, wall + 0.232, 0.16), (0, 1, 0), steps_((0.105, 0.0), (0.105, 0.03), (0.088, 0.032)), GALVA, f, 18); axle_("carglass", v, (x, wall + 0.258, 0.16), (0, 1, 0), [(0.090, 0.0), (0.0, 0.004)], (0.03, 0.03, 0.03), f, 18); rods("steel", spot_(v, x, wall + 0.07, -hz, f), spot_(v, x, wall + 0.07, -hz - 1.3, f), 0.016 * UNIT, rgb=GALVA, n=7)

def wall_lamps_(b):
    """a lamp on a bent arm that throws its light down the wall"""
    f = middle_of(b); wall = -0.21 / UNIT; n = len(b); off = np.random.default_rng(9035).random(n) < 0.05
    axle_("dark", b, (0, wall, 0.12), (0, 1, 0), steps_((0.075, 0.0), (0.075, 0.02), (0.02, 0.022)), DARK_, f, 16); pipe_("dark", b, [(0, wall, 0.12), (0, wall + 0.22, 0.12), (0, wall + 0.34, 0.42), (0, wall + 0.50, 0.42), (0, wall + 0.50, 0.17)], 0.014, DARK_, f, 8, 0.09)
    p = spot_(b, 0, wall + 0.50, 0.10, f); turned_("dark", p, [(0.014, 0.10), (0.05, 0.09), (0.065, 0.05), (0.17, -0.045), (0.205, -0.10), (0.197, -0.10), (0.16, -0.045), (0.05, 0.035)], DARK_, 24)
    turned_(light("lamps", KELVIN[1], 150), p[~off], [(0.030, 0.02), (0.052, -0.03), (0.045, -0.075), (0.0, -0.095)], n=12)

def ducts_(b):
    """sheet metal: the duct itself, stiff by its folds, held by straps"""
    f = middle_of(b); hx, hy, hz = 1.53 / UNIT, 0.12 / UNIT, 0.11 / UNIT; slab_("steel", b, 0, 0, 0, hx, hy - 0.02, hz - 0.02, (0.30, 0.305, 0.31), f); x = np.linspace(-hx + 0.25, hx - 0.25, 17)
    for i, v in enumerate(x): slab_("steel", b, v, 0, 0, 0.012 if i % 4 else 0.03, hy - (0.008 if i % 4 else -0.02), hz - (0.008 if i % 4 else -0.02), (0.33, 0.335, 0.34) if i % 4 == 0 else (0.28, 0.285, 0.29), f)

FRAMES, GARAGES, COOLERS, BOILERS, CUPS, NECKS, DUCTS = on_wall(0.62 * M, 0.04, 1.25 * M), on_wall(1.1, 0.06, 1.8 * M), on_wall(0.18, 0.1, 0.135), on_wall(0.24, 0.2, 0.55), on_wall(0.35, 0.06, 0.35), on_wall(0.05, 0.05, 0.04), on_wall(1.53, 0.12, 0.11)
claim(FRAMES, (0, (0.62 * M, 0.04, 1.25 * M)), (1, (0.45 * M, 0.04, 1.1 * M)), (2, (0.7 * M, 0.09, 0.025)), (3, (0.5 * M, 0.03, 0.02)))
claim(GARAGES, (0, (1.1, 0.06, 1.8 * M)), *[(k, (1.0, 0.02, 0.13 * M)) for k in range(1, 10)], (10, (1.05, 0.05, 0.03)))
claim(COOLERS, (0, (0.18, 0.1, 0.135)), (1, (0.14, 0.01, 0.095)), (2, (0.02, 0.02, 0.6)))
claim(BOILERS, *[(k, (0.055, 0.055, 1.35)) for k in range(-7, -2)], *[(k, (0.52, 0.1, 0.035)) for k in (-2, -1)], (0, (0.24, 0.2, 0.55)), (1, (0.2, 0.17, 0.045)), *[(k, (0.26, 0.22, 0.02)) for k in (2, 3)])
claim(CUPS, (0, (0.35, 0.06, 0.35)), (1, (0.3, 0.02, 0.015)), (2, (0.3, 0.07, 0.2))); claim(NECKS, (-1, (0.02, 0.1, 0.015)), (0, (0.05, 0.05, 0.04))); claim(DUCTS, (0, (1.53, 0.12, 0.11)), *[(k, (0.03, 0.14, 0.13)) for k in range(1, 6)])
flat_plate = (kind == METAL) & (A["SIDES"] == 4) & (A["Z"] > 0) & (A["HX"] > 0.12) & (A["HX"] < 0.45) & (A["HY"] > 0.03) & (A["HY"] < 0.07) & (A["HZ"] > 0.05) & (A["HZ"] < 0.25) & (day < 0) & ~OURS & ~(same(A["HX"], 0.31) & same(A["HZ"], 0.25))
edge_ = np.flatnonzero(np.diff(np.concatenate([[0], flat_plate.astype(int), [0]]))); PLATES = edge_[::2][(edge_[1::2] - edge_[::2]) == 9]; claim(PLATES, *[(k, (None, None, None)) for k in range(9)])
UNIT = M; doors_(FRAMES); UNIT = FIXED; shutters_(GARAGES); coolers_(COOLERS); covers = hatches_(PLATES); boilers_(BOILERS); cupboards_(CUPS); wall_lamps_(NECKS); ducts_(DUCTS)
UNIT = M  # the street is measured in metres of people
say("the walls:", len(FRAMES), "doors,", len(GARAGES), "garages,", len(COOLERS), "coolers,", covers, "covers,", len(BOILERS), "boilers,", len(CUPS), "cupboards,", len(NECKS), "lamps,", len(DUCTS), "ducts")
