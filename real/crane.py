# Runs inside make.py after gates.py and shares its names and tools. The crane that stands at today's tower: a mast of painted steel in sections, a jib on ropes, a cab with somebody in it, weights, a hook and what hangs on it.
# In the plan its bars glow. Here strings of golden lamps hang along the edges, as on real cranes in winter, and lamps inside the mast light the steel: from far away the golden sign for today stays.
UNIT = FIXED
LEG = np.flatnonzero((kind == LIGHT) & same(A["HX"], 0.035) & same(A["HY"], 0.035) & (A["HZ"] > 1) & (day >= 0))
def crane_(leg):
    first = int(leg[0]); end = first
    while end < N and day[end] == day[first] and end - first < 2000: end += 1
    part = np.arange(first, end); OURS[part] = True; gold, black = (0.50, 0.31, 0.015), (0.03, 0.03, 0.032); LED = light("neon", (1.0, 0.62, 0.16), 30); m = UNIT; globe = [(0.02, -0.12), (0.03, -0.075), (0.065, -0.04), (0.075, 0.0), (0.065, 0.04), (0.035, 0.07), (0.0, 0.078)]
    at = lambda i: np.array([A["X"][i], A["Y"][i], A["Z"][i]], float); pick = lambda w: part[w(part)]
    chord = pick(lambda i: A["HX"][i] > 3); a = chord[0]; along = np.array([-A["SA"][a], A["CA"][a], 0.0]); reach = float(A["HX"][a]); mid = at(chord[:2]).mean(1); ends = pick(lambda i: same(A["HZ"][i], 0.2) & same(A["HX"][i], 0.02)); assert len(chord) == 3 and len(ends) > 4
    if np.dot(at(ends[-1]) - at(ends[0]), along) < 0: along = -along
    side = np.cross(up, along); foot = at(leg).mean(1); z0, z1 = float((A["Z"] - A["HZ"])[first]), float((A["Z"] + A["HZ"])[first]); foot[2] = 0; half = 0.22
    e0 = np.array([-A["SA"][first], A["CA"][first], 0.0]); e1 = np.cross(e0, up); edge = [foot + half * (i * e0 + j * e1) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    def bars(mat, pairs, r, rgb, n=5): p = np.array(pairs, float).reshape(-1, 2, 3); rods(mat, p[:, 0], p[:, 1], r * m, rgb=rgb, n=n)
    def brick2(mat, c, x, y, z, rgb, u=along, v=side):  # a box around c with half sizes in metres: along the jib, across, up
        k = [c + m * (i * x * u + j * y * v) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; lo, hi = [q - up * z * m for q in k], [q + up * z * m for q in k]; add(mat, np.array([lo[::-1], hi] + [[lo[i], lo[(i + 1) % 4], hi[(i + 1) % 4], hi[i]] for i in range(4)]), rgb)
    # the mast: legs, a frame and a slanting bar at every step, plates with bolts where two sections meet, ladders and floors inside
    many = int(round((z1 - z0) / (1.5 * m))); z = np.linspace(z0, z1, many + 1)
    bars("welded", [(q + up * z0, q + up * z1) for q in edge], 0.085, gold, 4); frame = []; slant = []
    for i in range(many):
        for k in range(4): p, q = edge[k], edge[(k + 1) % 4]; frame.append((p + up * z[i], q + up * z[i])); slant.append((p + up * z[i], q + up * z[i + 1]) if (i + k) % 2 else (q + up * z[i], p + up * z[i + 1]))
    bars("welded", frame, 0.034, gold); bars("welded", slant, 0.030, gold)
    for i in range(0, many, 4): [brick2("steel", q + up * z[i], 0.13, 0.13, 0.10, (0.20, 0.17, 0.10), e0, e1) for q in edge]; brick2("steel", foot + up * (z[i] + 0.02), 0.58, 0.58, 0.015, (0.10, 0.10, 0.10), e0, e1)
    rung = np.arange(z0, z1, 0.3 * m); lad = foot + e1 * 0.30 * m; bars("steel", [(lad + e0 * s * 0.19 * m + up * z0, lad + e0 * s * 0.19 * m + up * z1) for s in (-1, 1)], 0.018, GALVA, 6); bars("steel", [(lad - e0 * 0.19 * m + up * h, lad + e0 * 0.19 * m + up * h) for h in rung], 0.011, GALVA)
    for k in (0, 1, 2, 3): o = edge[k] - foot; o /= np.linalg.norm(o); q = edge[k] + o * 0.17 * m; bars("steel", [(q + up * z0, q + up * (z1 - 0.3))], 0.008, black); turned_(LED, np.array([q + up * v for v in z[1 + k % 2 : -1 : 2]]), globe, n=10)
    inner = np.array([foot - e1 * 0.25 * m + up * (z[i] - 0.05 * m) for i in range(4, many, 4)]); [add(light("lamps", KELVIN[1], 110), np.array([[c + m * (e0 * i * 0.10 + e1 * j * 0.05) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]])) for c in inner]
    brick2("stone", foot + up * (z0 + 0.35 * m), 1.9, 1.9, 0.45, (0.25, 0.245, 0.235), e0, e1)
    # the ring it turns on, the cab beside it, the head
    lathe("welded", [foot + up * (z1 - 1.25 * m)], [(0.55 * m / M, 0), (1.05 * m / M, 0.15 * m / M), (1.05 * m / M, 0.55 * m / M), (0.8 * m / M, 0.60 * m / M), (0.8 * m / M, 1.1 * m / M), (0, 1.1 * m / M)], (0.16, 0.16, 0.165), 32)
    hub = foot + up * (z1 + 0.05); low, high_ = 0.0, 0.42; wide_ = float(np.linalg.norm(at(chord[0]) - at(chord[1]))) / 2; A0 = float(np.dot(hub - mid, along)); base = lambda t, s, h: mid + along * t + side * s + up * (h + 0.035)
    cab = hub + along * 1.25 * m + side * 1.35 * m - up * 0.95 * m; gray = (0.50, 0.50, 0.48)
    brick2("welded", cab - up * 1.02 * m, 0.95, 0.66, 0.05, gray); brick2("welded", cab + up * 1.02 * m, 1.0, 0.70, 0.04, gray); brick2("welded", cab - along * 0.93 * m, 0.03, 0.66, 1.0, gray); brick2("welded", cab - up * 0.72 * m, 0.94, 0.655, 0.27, gray)
    for i, j in ((1, 1), (1, -1), (-0.1, 1), (-0.1, -1)): brick2("welded", cab + m * (along * 0.91 * i + side * 0.63 * j), 0.035, 0.035, 1.0, gray)
    pane_ = lambda *c: add("buspane", np.array([[cab + m * (along * x + side * y + up * h) for x, y, h in c]]), (0.01, 0.01, 0.012)); pane_((0.92, -0.62, -0.45), (0.92, 0.62, -0.45), (0.92, 0.62, 0.97), (0.92, -0.62, 0.97)); [pane_((-0.9, 0.64 * s, -0.45), (0.9, 0.64 * s, -0.45), (0.9, 0.64 * s, 0.97), (-0.9, 0.64 * s, 0.97)) for s in (-1, 1)]
    brick2("cloth", cab - up * 0.52 * m - along * 0.2 * m, 0.26, 0.26, 0.06, black); brick2("cloth", cab - up * 0.05 * m - along * 0.48 * m, 0.05, 0.26, 0.45, black); brick2("dark", cab - up * 0.35 * m + along * 0.52 * m, 0.10, 0.5, 0.06, black); someone(["desk_typing_1", "desk_leaning_back"], (cab - up * 0.97 * m - along * 0.2 * m)[None], along[None])
    c4 = [cab + m * (along * i * 0.16 + side * j * 0.10 + up * 0.975) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]; add(light("lamps", (1.0, 0.86, 0.66), 9), np.array([c4]))
    apex = hub + up * 1.86; stand = [hub + m * (along * i * 0.62) + side * j * wide_ for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; bars("welded", [(q, apex + (q - hub) * 0.12) for q in stand], 0.075, gold, 4)
    for h in (0.3, 0.55, 0.78): ring_ = [q + (apex + (q - hub) * 0.12 - q) * h for q in stand]; bars("welded", [(ring_[i], ring_[(i + 1) % 4]) for i in range(4)], 0.035, gold)
    brick2("welded", apex, 0.25, 0.25, 0.10, gold)
    # the jib: a beam of three edges; the short arm behind it carries the weights and the winch
    tip, tail = reach, -reach; bays = int(round((tip - A0) / (1.55 * m))); t = np.linspace(A0 + 0.25, tip, bays + 1); top = lambda v: 0.42 * min(1.0, 0.45 + 2.2 * (tip - v) / (tip - A0)); web = []; flat3 = []
    bars("welded", [(base(t[i], s * wide_, low), base(t[i + 1], s * wide_, low)) for i in range(bays) for s in (-1, 1)], 0.055, gold, 4); bars("welded", [(base(t[i], 0, top(t[i])), base(t[i + 1], 0, top(t[i + 1]))) for i in range(bays)], 0.062, gold, 6)
    for i in range(bays):
        c = (t[i] + t[i + 1]) / 2; h = (top(t[i]) + top(t[i + 1])) / 2
        for s in (-1, 1): web += [(base(t[i], s * wide_, low), base(c, 0, h)), (base(c, 0, h), base(t[i + 1], s * wide_, low))]
        flat3 += [(base(t[i], -wide_, low), base(t[i], wide_, low)), (base(t[i], -wide_ if i % 2 else wide_, low), base(t[i + 1], wide_ if i % 2 else -wide_, low))]
    bars("welded", web, 0.027, gold); bars("welded", flat3, 0.024, gold); [turned_(LED, np.array([base(v, s * (wide_ + 0.028), low - 0.03) for v in t[(s > 0) :: 2]]), globe, n=10) for s in (-1, 1)]; turned_(LED, np.array([base(v, 0, top(v) + 0.06) for v in t[: int(bays * 0.8) : 2]]), globe, n=10)
    bars("welded", [(base(A0 - 0.2, s * wide_ * 1.3, low), base(tail, s * wide_ * 1.3, low)) for s in (-1, 1)], 0.11, gold, 4); brick2("steel", base((A0 + tail) / 2, 0, 0.03), (A0 - tail) / 2 / m, wide_ * 1.3 / m, 0.02, (0.11, 0.11, 0.11))
    for s in (-1, 1): bars("steel", [(base(A0, s * wide_ * 1.5, 0.03 + h * m), base(tail, s * wide_ * 1.5, 0.03 + h * m)) for h in (0.55, 1.1)], 0.02, GALVA, 6); bars("steel", [(base(v, s * wide_ * 1.5, 0.02), base(v, s * wide_ * 1.5, 0.03 + 1.1 * m)) for v in np.linspace(A0, tail, 6)], 0.02, GALVA, 6)
    turned_(LED, np.array([base(v, -wide_ * 1.5, -0.05) for v in np.linspace(A0, tail, 6)]), globe, n=10)
    for k in range(4): brick2("stone", base(tail + (0.35 + 0.62 * k) * m, 0, 0.0) - up * 0.95 * m, 0.27, 0.75, 1.15, (0.26, 0.255, 0.245))
    drum = base(tail + 3.4 * m, 0, 0.03) + up * 0.5 * m; rods("steel", [drum - side * 0.45 * m], [drum + side * 0.45 * m], 0.34 * m, rgb=(0.20, 0.20, 0.205), n=22); [rods("welded", [drum + side * s * 0.45 * m], [drum + side * s * 0.50 * m], 0.45 * m, rgb=gold, n=22) for s in (-1, 1)]; brick2("welded", drum - along * 0.75 * m, 0.28, 0.35, 0.40, (0.10, 0.16, 0.17))
    ropes = [(apex, base(A0 + (tip - A0) * v, 0, top(A0 + (tip - A0) * v))) for v in (0.42, 0.82)] + [(apex, base(tail + 0.3, s * wide_ * 1.3, low)) for s in (-1, 1)] + [(drum + up * 0.3 * m, apex - up * 0.25), (apex - up * 0.25, base(A0 + 1.2, 0, 0.1))]
    bars("steel", ropes, 0.024, (0.13, 0.13, 0.13), 6)
    # the trolley, four ropes, the hook, and a window that is on its way up
    load = at(part[-1]); v = float(np.dot(load - mid, along)); car = base(v, 0, low - 0.05); brick2("welded", car, 0.55, wide_ / m + 0.08, 0.07, gold); [rods("steel", [car + along * i * 0.4 * m + side * (j * (wide_ + 0.03) - 0.02)], [car + along * i * 0.4 * m + side * (j * (wide_ + 0.03) + 0.02)], 0.11 * m, rgb=DARK_, n=14) for i in (-1, 1) for j in (-1, 1)]
    hx, hz = float(A["HX"][part[-1]]) / m, float(A["HZ"][part[-1]]) / m; hook = load + up * (hz + 2.3) * m; bars("steel", [(car + along * i * 0.14 * m + side * j * 0.09 * m, hook + up * 0.35 * m + along * i * 0.14 * m + side * j * 0.09 * m) for i in (-1, 1) for j in (-1, 1)], 0.010, (0.14, 0.14, 0.14), 5)
    brick2("welded", hook + up * 0.15 * m, 0.24, 0.13, 0.26, YELLOW_); brick2("dark", hook + up * 0.15 * m, 0.245, 0.135, 0.07, black); bars("steel", [(hook - up * 0.1 * m, hook - up * 0.42 * m)], 0.05, GALVA, 8)
    bars("steel", [(hook - up * 0.42 * m, load + m * (along * i * hx * 0.9 + up * hz)) for i in (-1, 1)], 0.012, (0.15, 0.15, 0.15), 5); u2 = np.array([-A["SA"][part[-1]], A["CA"][part[-1]], 0.0]); v2 = np.cross(up, u2)
    for z_ in (-1, 1): brick2("steel", load + up * z_ * hz * m, hx, 0.05, 0.05, (0.12, 0.12, 0.125), u2, v2)
    for x_ in (-1, 0, 1): brick2("steel", load + u2 * x_ * (hx - 0.05) * m, 0.05, 0.05, hz, (0.12, 0.12, 0.125), u2, v2)
    add("glass", np.array([[load + m * (u2 * i * hx + up * j * hz) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]]), (0.5, 0.5, 0.5))
    # lamps: work lights that look down from the jib, red ones where an aircraft could touch it
    for v_ in (0.25, 0.55, 0.85):
        c = base(A0 + (tip - A0) * v_, 0, low - 0.07); brick2("dark", c, 0.22, 0.22, 0.10, black); add(light("lamps", KELVIN[3], 420), np.array([[c + m * (along * i * 0.17 + side * j * 0.17 - up * 0.105) for i, j in ((-1, -1), (-1, 1), (1, 1), (1, -1))]]))
    lathe(light("lamps", (1.0, 0.05, 0.03), 60), [apex + up * 0.16 * m, base(tip, 0, 0.20), base(tail, 0, 0.03) + up * 1.2 * m], [(0.10, 0.0), (0.10, 0.14), (0.05, 0.20), (0.0, 0.21)], n=12)
    return len(part), many, bays
for g_ in (LEG[i : i + 4] for i in range(0, len(LEG), 4)): say("the crane at today's tower: %d pieces of the plan, %d steps of mast, %d of jib" % crane_(g_))
UNIT = M
