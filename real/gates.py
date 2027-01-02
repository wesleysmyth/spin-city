# Runs inside make.py after hull.py and shares its names and tools. The twelve portals over the road: posts of welded steel on bolted feet, a girder of plates, lamps behind milky covers,
# signals for the lanes, and the signs that hang on them. The road goes once around the year, so a sign says which month comes next and how far it is: outwards time runs on, on the inner lanes it runs back.
import datetime
UNIT = FIXED
GIRDER = np.flatnonzero((kind == METAL) & same(A["HX"], 0.2) & same(A["HY"], 4.1) & same(A["HZ"], 0.25))
claim(GIRDER, (-4, (0.14, 0.14, 1.8)), (-3, (0.17, 0.05, 1.8)), (-2, (0.14, 0.14, 1.8)), (-1, (0.17, 0.05, 1.8)), (0, (0.2, 4.1, 0.25)), (1, (0.22, 4.1, 0.03)))
STEP_, LAST_ = TAU / 54 / 7, plan["last"]; FIRST_ = datetime.date.fromisoformat(plan["first"]) if "first" in plan else None
GREEN_, WHITE_ = (0.006, 0.105, 0.052), (0.66, 0.67, 0.65)
def portals_(b):
    gates_ = np.random.default_rng(9061); foot = np.zeros(len(b)); body = np.array((0.155, 0.165, 0.175)); W, L, H0, H1 = 0.2 / UNIT, 4.1 / UNIT, 3.6 / UNIT, 4.1 / UNIT
    for k, e in ((-4, -1), (-2, 1)):  # the posts: a box of plates, a foot with bolts and webs, a door, a pipe for the cables, a thin line of light
        p = b + k; h = 0.14 / UNIT; q = np.zeros(len(p)); slab_("welded", p, 0, 0, H0 / 2, h - 0.02, h - 0.02, H0 / 2, body, q)
        for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1)): slab_("welded", p, i * (h - 0.03), j * (h - 0.03), H0 / 2, 0.03, 0.03, H0 / 2, body * 0.85, q)
        slab_("steel", p, 0, 0, 0.03, h + 0.24, h + 0.24, 0.03, (0.20, 0.20, 0.205), q)
        for i in (-1, 1):
            for j in (-1, 0, 1):
                for x, y in ((i * (h + 0.14), j * (h + 0.10)), (j * (h + 0.10), i * (h + 0.14))): axle_("steel", p, (x, y, 0.06), (0, 0, 1), steps_((0.045, 0.0), (0.045, 0.035), (0.02, 0.035), (0.02, 0.09), (0.0, 0.09)), GALVA, q, 6)
            for x, y, hx, hy in ((i * (h + 0.10), 0.14, 0.10, 0.012), (i * (h + 0.10), -0.14, 0.10, 0.012), (0.14, i * (h + 0.10), 0.012, 0.10), (-0.14, i * (h + 0.10), 0.012, 0.10)): slab_("welded", p, x, y, 0.21, hx, hy, 0.15, body, q)
        for z in (2.9, 5.8, 8.6): slab_("welded", p, 0, 0, z, h + 0.035, h + 0.035, 0.05, body * 0.9, q)
        slab_("welded", p, h - 0.01, 0, 1.25, 0.018, 0.20, 0.42, body * 1.12, q); slab_("steel", p, h + 0.015, 0.14, 1.25, 0.012, 0.012, 0.05, GALVA, q); sheet_("paint", p, [[(h + 0.010, 0.10, 1.95), (h + 0.010, -0.10, 1.95), (h + 0.010, -0.10, 2.15), (h + 0.010, 0.10, 2.15)]], YELLOW_, q)
        for z in np.arange(0.75, 1.65, 0.30): slab_("paint", p, 0, 0, z, h + 0.004, h + 0.004, 0.075, (0.55, 0.38, 0.03), q)
        for z in np.arange(0.90, 1.60, 0.30): slab_("paint", p, 0, 0, z, h + 0.004, h + 0.004, 0.075, (0.02, 0.02, 0.02), q)
        pipe_("steel", p, [(-h - 0.05, -0.1 * e, 0.1), (-h - 0.05, -0.1 * e, H0)], 0.038, GALVA, q, 8); [slab_("steel", p, -h - 0.03, -0.1 * e, z, 0.05, 0.06, 0.02, DARK_, q) for z in np.arange(1.0, H0, 1.9)]
        sheet_(light("neon", (1.0, 0.80, 0.55), 5), p, [[(x, -e * (h + 0.006), 2.2), (x + 0.045, -e * (h + 0.006), 2.2), (x + 0.045, -e * (h + 0.006), H0 - 0.6), (x, -e * (h + 0.006), H0 - 0.6)] for x in (-0.022,)], (1, 1, 1), q)
    # the girder: plates with a flange and bolts where two pieces meet, webs, a rail for those who change the lamps
    slab_("welded", b, 0, 0, (H0 + H1) / 2, W - 0.05, L, (H1 - H0) / 2 - 0.06, body, foot); [slab_("welded", b, 0, 0, z, W, L + 0.02, 0.035, body * 0.88, foot) for z in (H0 + 0.035, H1 - 0.035)]
    for y in np.linspace(-L + 1.0, L - 1.0, 17): slab_("welded", b, 0, y, (H0 + H1) / 2, W - 0.01, 0.012, (H1 - H0) / 2 - 0.06, body * 0.95, foot)
    for y in (-L * 0.34, L * 0.34):
        slab_("welded", b, 0, y, (H0 + H1) / 2, W + 0.03, 0.05, (H1 - H0) / 2 + 0.03, body * 0.82, foot)
        for s in (-1, 1):
            for z in np.linspace(H0 + 0.14, H1 - 0.14, 7): [axle_("steel", b, (s * (W + 0.03), y + d, z), (s, 0, 0), [(0.026, 0.0), (0.026, 0.02), (0.0, 0.021)], GALVA, foot, 6) for d in (-0.028, 0.028)]
    for s in (-1, 1):
        for z in (0.55, 1.05): rods("steel", spot_(b, s * (W - 0.06), -L + 0.2, H1 + z, foot), spot_(b, s * (W - 0.06), L - 0.2, H1 + z, foot), 0.020 * UNIT, rgb=GALVA, n=6)
        for y in np.linspace(-L + 0.2, L - 0.2, 15): rods("steel", spot_(b, s * (W - 0.06), y, H1, foot), spot_(b, s * (W - 0.06), y, H1 + 1.05, foot), 0.018 * UNIT, rgb=GALVA, n=6)
    # lamps in a long housing below it, in pieces with dark gaps between them
    slab_("dark", b, 0, 0, H0 - 0.05, 0.30, L - 0.5, 0.05, DARK_, foot); ends = np.linspace(-L + 0.6, L - 0.6, 13)
    sheet_(light("neon", (1.0, 0.86, 0.66), 11), b, [[(-0.17, y0 + 0.05, H0 - 0.104), (-0.17, y1 - 0.05, H0 - 0.104), (0.17, y1 - 0.05, H0 - 0.104), (0.17, y0 + 0.05, H0 - 0.104)] for y0, y1 in zip(ends[:-1], ends[1:])], (1, 1, 1), foot)
    # a signal over every lane, towards those who come: an arrow down in green, and on one lane in nine a red cross
    for lane in range(6):
        y = (86.68 + 1.243 * (lane + 0.5) - 90.3) / UNIT; s = -1 if lane < 3 else 1; x = s * (W + 0.16); z = H0 - 0.55; closed = (np.arange(len(b)) * 7 + lane * 5) % 9 == 0
        slab_("dark", b, s * (W + 0.05), y, z, 0.11, 0.36, 0.36, (0.012, 0.012, 0.013), foot); slab_("steel", b, s * (W - 0.05), y, H0 - 0.1, 0.03, 0.05, 0.16, DARK_, foot); slab_("dark", b, s * (W + 0.21), y, z + 0.37, 0.10, 0.37, 0.008, (0.012, 0.012, 0.013), foot)
        def strokes(lines, colour, w):  # short bars of light, each from (y, z) to (y, z)
            out_ = []
            for (ya, za), (yb, zb) in lines: d = np.array([yb - ya, zb - za]); d /= np.linalg.norm(d); t = np.array([-d[1], d[0]]) * 0.028; out_.append([(x + s * 0.003, y + p[0], z + p[1]) for p in (np.array([ya, za]) - t, np.array([yb, zb]) - t, np.array([yb, zb]) + t, np.array([ya, za]) + t)])
            if w.any(): sheet_(light("lamps", colour, 9), b[w], out_, (1, 1, 1), foot[w])
        strokes([((0, 0.24), (0, -0.20)), ((-0.17, -0.03), (0, -0.22)), ((0.17, -0.03), (0, -0.22))], (0.04, 1.0, 0.30), ~closed); strokes([((-0.2, -0.2), (0.2, 0.2)), ((-0.2, 0.2), (0.2, -0.2))], (1.0, 0.03, 0.02), closed)
    # the signs: a board on a frame, a white line around it, two lamps on arms above it
    if FIRST_ is None: return 0
    turn_ = np.arctan2(A["Y"][b], A["X"][b]); today = LAST_ - ((turn_ + math.pi / 2 - 4 * STEP_) % TAU) / STEP_; firsts = [(i, FIRST_ + datetime.timedelta(i)) for i in range(LAST_ + 1) if (FIRST_ + datetime.timedelta(i)).day == 1]; words = 0
    for inner in (True, False):
        s, y0 = (-1, -L * 0.47) if inner else (1, L * 0.47); x = s * (W + 0.28); hy, z0, z1 = 3.55, H0 + 0.05, H0 + 2.75; mid = (z0 + z1) / 2
        slab_("steel", b, x - s * 0.02, y0, mid, 0.018, hy, (z1 - z0) / 2, (0.24, 0.245, 0.25), foot); [slab_("steel", b, x - s * 0.09, y0 + y, mid, 0.05, 0.04, (z1 - z0) / 2 + 0.1, GALVA, foot) for y in (-2.4, 0.0, 2.4)]
        f = x + s * 0.002; board = lambda a, c, d, e, o: [(f + s * o, a, d), (f + s * o, c, d), (f + s * o, c, e), (f + s * o, a, e)]
        sheet_("paint", b, [board(y0 - hy, y0 + hy, z0, z1, 0.0)], GREEN_, foot)
        for a, c, d, e in ((-hy + 0.07, hy - 0.07, z0 + 0.07, z0 + 0.12), (-hy + 0.07, hy - 0.07, z1 - 0.12, z1 - 0.07), (-hy + 0.07, -hy + 0.12, z0 + 0.12, z1 - 0.12), (hy - 0.12, hy - 0.07, z0 + 0.12, z1 - 0.12)): sheet_("paint", b, [board(y0 + a, y0 + c, d, e, 0.003)], WHITE_, foot)
        for y in (-1.9, 1.9): rods("steel", spot_(b, s * W, y0 + y, H1 + 0.02, foot), spot_(b, x + s * 1.15, y0 + y, z1 + 0.35, foot), 0.025 * UNIT, rgb=GALVA, n=7); flood_(b, x + s * 1.15, y0 + y, z1 + 0.28, foot, 230, KELVIN[3], (0.09, 0.55), hood=0.06)
        for i, q in enumerate(b):
            put = lambda across, low, q=q, f=f, s=s, y0=y0: lambda u, v: spot_(np.full(len(u), q), f + s * 0.005, y0 + (-s) * (across + u), low + v, 0.0)  # to the right for the one who drives towards it; the words are painted later, so it keeps the values of now
            if inner:
                old = [d for d in firsts if d[0] <= today[i]]; goal, far = ("Today", today[i] + 378 - LAST_) if not old else ((old[-1][1] - datetime.timedelta(1)).strftime("%B"), today[i] - old[-1][0])
            else:
                new = [d for d in firsts if d[0] > today[i]]; goal, far = ("New Year", LAST_ - today[i]) if not new else (new[0][1].strftime("%B"), new[0][0] - today[i])
            metres_ = far * STEP_ * (88.5 if inner else 92.3) / UNIT; PAINTED.append((goal, 0.62, WHITE_, put(-0.45, z0 + 1.60), 0, "paint")); PAINTED.append((f"{max(10, int(round(metres_ / 10)) * 10)} m", 0.50, WHITE_, put(-0.45, z0 + 0.52), 0, "paint")); words += 2
        u = lambda a, c: spot_(b, f + s * 0.005, y0 + (-s) * (2.72 + a), z0 + 1.28 + c, 0.0)  # an arrow: straight on
        add("paint", np.stack([u(-0.075, -0.80), u(0.075, -0.80), u(0.075, 0.45), u(-0.075, 0.45)], 1), WHITE_); add("paint", np.stack([u(-0.36, 0.28), u(0.36, 0.28), u(0.0, 0.88)], 1), WHITE_)
    return words
words_ = portals_(GIRDER)
# work lamps under the walk of the rim: they look down and inwards at the hull, which would be black without them
a_ = (np.arange(216) + 0.5) / 216 * TAU; a_ = a_[np.random.default_rng(9062).random(216) < 0.86]; out3, side3 = np.stack([np.cos(a_), np.sin(a_), 0 * a_], -1), np.stack([-np.sin(a_), np.cos(a_), 0 * a_], -1)
at3 = lambda r, z: out3 * r + up * z; look3 = -out3 * 0.62 - up * 0.78; lift3 = np.cross(look3, side3); mid3 = at3(99.35, -5.32); half_ = lambda o, x, v: mid3 + look3 * o * UNIT + side3 * x * UNIT + lift3 * v * UNIT
ring3 = lambda o, x, v: [half_(o, i * x, j * v) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; back_, lip_ = ring3(-0.10, 0.26, 0.12), ring3(0.10, 0.34, 0.20)
add("dark", np.stack(back_, 1), DARK_); [add("dark", np.stack([back_[i], back_[(i + 1) % 4], lip_[(i + 1) % 4], lip_[i]], 1), DARK_) for i in range(4)]; add(light("lamps", KELVIN[2], 170), np.stack(ring3(0.05, 0.27, 0.13), 1)); rods("steel", mid3 - look3 * 0.1 * UNIT, mid3 - look3 * 0.1 * UNIT + up * 0.3, 0.03 * UNIT, rgb=DARK_, n=6)
say("the portals:", len(GIRDER), "with", words_, "words on their signs;", len(a_), "work lamps under the rim")
UNIT = M
