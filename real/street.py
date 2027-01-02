# Runs inside make.py after ground.py and shares its names. What people built on the ground: the channel of the stream, bridges, crossings, bollards, benches, trees in tubs, shelters, tables under umbrellas.
street_ = np.random.default_rng(8117)
EDGES_ = [27.0, 30.0, *[30.0 + 8 * k_ for k_ in range(1, 8)], 100.0]
ground_at = lambda r: 0.0 if r >= 86 else math.ceil((86 - r) / 8 - 1e-6) * 3.0
def flat_at(mat, r, side, z, rgb): add(mat, at_gate(np.asarray(r, float), np.asarray(side, float), np.asarray(z, float))[None], rgb)

# ---- the channel: walls, bed and a low edge of stone; under the road it goes on in the dark ----
for ra, rb in zip(EDGES_[:-1], EDGES_[1:]):
    z_ = ground_at(ra + 0.01); flat_at("concrete", [ra, rb, rb, ra], [-CHANNEL, -CHANNEL, CHANNEL, CHANNEL], np.full(4, z_ + BED), (0.07, 0.072, 0.07))
    for r0, r1 in ([(ra, rb)] if rb < 99 else [(86.0, 86.52), (94.32, 100.0)]):
        for e in (-1, 1):
            flat_at("stone", [r0, r1, r1, r0], np.full(4, CHANNEL * e), [z_ + BED, z_ + BED, z_ + 0.05, z_ + 0.05], (0.13, 0.13, 0.125)); flat_at("stone", [r0, r1, r1, r0], np.array([CHANNEL, CHANNEL, CHANNEL + 0.20, CHANNEL + 0.20]) * e, np.full(4, z_ + 0.05), (0.25, 0.245, 0.235))
            flat_at("stone", [r0, r1, r1, r0], np.full(4, (CHANNEL + 0.20) * e), [z_, z_, z_ + 0.05, z_ + 0.05], (0.22, 0.215, 0.205))
flat_at("stone", np.full(4, 27.0), np.array([-1, 1, 1, -1]) * CHANNEL, [24 + BED, 24 + BED, 24.05, 24.05], (0.13, 0.13, 0.125))
for e in (-1, 1): flat_at("stone", [86.52, 94.32, 94.32, 86.52], np.full(4, CHANNEL * e), [BED, BED, ROAD_Z - 0.02, ROAD_Z - 0.02], (0.09, 0.09, 0.09))
for r_ in (86.52, 94.32): flat_at("stone", np.full(4, r_), np.array([-1, 1, 1, -1]) * (CHANNEL + 0.02), [ROAD_Z - 0.06, ROAD_Z - 0.06, 0.006, 0.006], (0.20, 0.195, 0.185))

# ---- bridges: an arch of planks with glass at both sides and a thread of light under its edge ----
SPAN, RISE = 1.78, 0.21
arch = lambda s_: RISE * np.clip(1 - (np.asarray(s_, float) / SPAN) ** 2, 0, 1) + 0.006
BRIDGES = [(97.2, 0.0, 1.0)] + [(86.0 - 8 * k_ - 1.35, 3.0 * (k_ + 1), 0.72) for k_ in range(6)]  # how far out, the height of the ground, how wide
def fence(r, s_, z_):
    """a railing of steel and glass through the places s_ across the stream, standing on z_"""
    p_ = at_gate(np.full(len(s_), float(r)), s_, z_); hand = p_ + up * 1.06 * M; rods("steel", p_, hand, 0.018 * M, rgb=(0.32, 0.32, 0.33), n=6); rods("steel", hand[:-1], hand[1:], 0.024 * M, rgb=(0.36, 0.36, 0.37), n=8)
    add("pane", np.stack([p_[:-1] + up * 0.09 * M, p_[1:] + up * 0.09 * M, p_[1:] + up * 0.97 * M, p_[:-1] + up * 0.97 * M], 1), (0.5, 0.5, 0.5))
for r_, z_, w_ in BRIDGES:
    s_ = np.linspace(-SPAN, SPAN, 61); h_ = z_ + arch(s_); a_, b_ = s_[:-1] + 0.003, s_[1:] - 0.003; tone_ = street_.random(60)
    add("wood", np.stack([at_gate(np.full(60, r_ + i * w_ / 2), x_, hz_) for i, x_, hz_ in [(-1, a_, h_[:-1]), (1, a_, h_[:-1]), (1, b_, h_[1:]), (-1, b_, h_[1:])]], 1), np.array([(0.20, 0.13, 0.08)]) * (0.75 + 0.5 * tone_)[:, None], tone_)
    for e in (-1, 1):
        side_ = np.stack([at_gate(np.full(60, r_ + e * (w_ / 2 + 0.01)), x_, hz_) for x_, hz_ in [(s_[:-1], h_[:-1] - 0.075), (s_[1:], h_[1:] - 0.075), (s_[1:], h_[1:] + 0.012), (s_[:-1], h_[:-1] + 0.012)]], 1); add("steel", side_, (0.10, 0.10, 0.105))
        thread = np.stack([at_gate(np.full(40, r_ + e * (w_ / 2 + 0.014)), x_, hz_) for x_, hz_ in [(s_[10:50], h_[10:50] - 0.062), (s_[11:51], h_[11:51] - 0.062), (s_[11:51], h_[11:51] - 0.050), (s_[10:50], h_[10:50] - 0.050)]], 1); glow(thread, "neon", (1.0, 0.72, 0.42), 5)
        k_ = np.linspace(-1.62, 1.62, 9); fence(r_ + e * (w_ / 2 - 0.03), k_, z_ + arch(k_))
for r_ in (86.47, 94.40): k_ = np.linspace(-1.32, 1.32, 7); fence(r_, k_, np.full(7, 0.006))  # where the road goes over the stream

# ---- things that come in numbers ----
def boxes_at(mat, a, r, z, parts, rgb, tone=None):
    """the same small boxes at many places around the ring: x along it, y outwards, z up, all in metres, and half sizes"""
    a = np.asarray(a, float)
    if not len(a): return
    c_ = at_ring(np.broadcast_to(r, len(a)), a, np.broadcast_to(z, len(a))); t_, o_ = np.stack([-np.sin(a), np.cos(a), 0 * a], -1), np.stack([np.cos(a), np.sin(a), 0 * a], -1); rgb = np.broadcast_to(np.asarray(rgb, float), (len(a), 3))
    for x, y, h, hx, hy, hz in parts:
        k = lambda i, j, l: c_ + (t_ * (x + i * hx) + o_ * (y + j * hy) + up * (h + l * hz)) * M; q_ = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
        for f in [[k(i, j, 1) for i, j in q_], [k(i, j, -1) for i, j in q_[::-1]]] + [[k(*q_[i], -1), k(*q_[(i + 1) % 4], -1), k(*q_[(i + 1) % 4], 1), k(*q_[i], 1)] for i in range(4)]: add(mat, np.stack(f, 1), rgb, tone)
def place_of(a, r, z, x, y, h=0.0):
    a = np.asarray(a, float); x, y, h = (v[:, None] if (v := np.asarray(w_, float)).ndim == 1 else v for w_ in (x, y, h))
    return at_ring(np.broadcast_to(r, len(a)), a, np.broadcast_to(z, len(a))) + (np.stack([-np.sin(a), np.cos(a), 0 * a], -1) * x + np.stack([np.cos(a), np.sin(a), 0 * a], -1) * y + up * h) * M
tx_, ty_, tr_ = A["X"][tower], A["Y"][tower], np.hypot(A["HX"][tower], A["HY"][tower]); post_ = np.flatnonzero(POST | (kind == SIGN)); fx_, fy_ = A["X"][post_], A["Y"][post_]; folk_ = np.flatnonzero(LEGS); wx_, wy_, wz_ = A["X"][folk_], A["Y"][folk_], A["Z"][folk_]
def free(a, r, pad):
    """where no tower, lamp, sign or landing place stands and no water runs; pad in metres"""
    a = np.asarray(a, float); p_ = at_ring(np.broadcast_to(r, len(a)), a, 0 * a); ok = dry(r, a, 2.3 + pad * M)
    ok &= (np.hypot(p_[:, 0, None] - tx_, p_[:, 1, None] - ty_) > tr_ + pad * M).all(1) & (np.hypot(p_[:, 0, None] - fx_, p_[:, 1, None] - fy_) > pad * M).all(1)
    ok &= (np.hypot(p_[:, 0, None] - wx_, p_[:, 1, None] - wy_) > 0.6 * pad * M).all(1)  # and nobody
    return ok & (np.min([np.abs(np.angle(np.exp(1j * (a - q_)))) for q_ in pads_], 0) * np.asarray(r, float) > (1.9 if np.max(r) > 99 else 0) + pad * M)
CROSS = GATE + np.array([0.082, -0.105, 0.36, 0.78, 1.25, 1.72, 2.2, 2.7, 3.2, 3.7, 4.2, 4.7, 5.2, 5.7])
far_from_crossing = lambda a, metres: np.min([np.abs(np.angle(np.exp(1j * (np.asarray(a, float) - q_)))) for q_ in CROSS], 0) * 94.5 > metres * M
for c_ in CROSS:  # a crossing: white bars that lie along the way of the cars, and a line where these must wait
    bars = 86.86 + np.arange(22) * 0.98 * M; bars = bars[bars < 94.05]
    add("line", np.stack([at_ring(bars + i * 0.25 * M, c_ + j * 1.9 * M / bars, ROAD_Z + 0.004) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]], 1), (0.66, 0.66, 0.63))
    for r0, r1, e in ((86.75, 90.35, -1), (90.5, 94.15, 1)): add("line", at_ring(np.array([r0, r1, r1, r0]), c_ + e * np.array([3.1, 3.1, 3.5, 3.5]) * M / 90.4, ROAD_Z + 0.004)[None], (0.66, 0.66, 0.63))
    boxes_at("clad", [c_ - 2.5 * M / 94.5, c_ + 2.5 * M / 94.5], 94.6, 0.0, [(0, 0, 1.45, 0.05, 0.05, 1.45), (0, -0.06, 2.55, 0.13, 0.10, 0.36)], (0.03, 0.03, 0.032))  # its lamps
    lathe(light("lamps", (1.0, 0.06, 0.02), 14), place_of([c_ - 2.5 * M / 94.5, c_ + 2.5 * M / 94.5], 94.6, 0.0, 0, -0.165, 2.74), [(0.0, 0.07), (0.07, 0.0), (0.0, -0.07)], n=10)
n_ = int(TAU * 94.60 / (1.7 * M)); a_ = np.arange(n_) / n_ * TAU; a_ = a_[far_from_crossing(a_, 3.2) & dry(94.6, a_, 1.6)]
lathe("steel", at_ring(94.60, a_, 0.0), [(0.085, 0.0), (0.085, 0.012), (0.052, 0.016), (0.052, 0.80), (0.056, 0.805), (0.056, 0.845), (0.045, 0.875), (0.0, 0.885)], (0.055, 0.057, 0.06), 12)
# benches along the rim, some with a back; a bin next to every third
n_ = int(TAU * 99.3 / (8.5 * M)); a_ = (np.arange(n_) + 0.35 * street_.random(n_)) / n_ * TAU; a_ = a_[(street_.random(n_) < 0.75) & free(a_, 99.3, 1.4)]; back_too = street_.random(len(a_)) < 0.55; BENCHES = a_; STOOLS = []
boxes_at("wood", a_, 99.3, 0.0, [(0, y_, 0.45, 0.95, 0.055, 0.02) for y_ in (-0.19, -0.06, 0.07, 0.20)], (0.24, 0.15, 0.085), street_.random(len(a_))); boxes_at("dark", a_, 99.3, 0.0, [(x_, 0, 0.215, 0.025, 0.22, 0.215) for x_ in (-0.72, 0.72)], (0.05, 0.05, 0.052))
boxes_at("wood", a_[back_too], 99.3, 0.0, [(0, -0.27, h_, 0.95, 0.018, 0.05) for h_ in (0.66, 0.80)], (0.24, 0.15, 0.085)); boxes_at("dark", a_[back_too], 99.3, 0.0, [(x_, -0.245, 0.62, 0.022, 0.012, 0.24) for x_ in (-0.72, 0.72)], (0.05, 0.05, 0.052))
bins_ = a_[::3]; lathe("steel", place_of(bins_, 99.3, 0.0, 1.55, 0.05), [(0.0, 0.0), (0.21, 0.0), (0.22, 0.02), (0.22, 0.86), (0.23, 0.87), (0.23, 0.92), (0.17, 0.93), (0.16, 0.72), (0.0, 0.70)], (0.07, 0.072, 0.07), 16)
# trees and shrubs in tubs of rusty steel, on the walk and on every terrace
def leaves_at(mid_, size_, rgb_, keep=slice(None)):
    m_ = len(mid_); v1 = street_.standard_normal((m_, 3)); v1 /= np.linalg.norm(v1, axis=1)[:, None]; v2 = np.cross(v1, street_.standard_normal((m_, 3))); v2 /= np.linalg.norm(v2, axis=1)[:, None]; g_ = (size_ * (0.7 + 0.6 * street_.random(m_)))[:, None] * M; tone_ = street_.random(m_)
    add("leaf", np.stack([mid_ - v1 * g_, mid_ + v2 * g_ * 0.55, mid_ + v1 * g_, mid_ - v2 * g_ * 0.55], 1)[keep], rgb_[keep], tone_[keep])
unit_ = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def folded(mid_, along, size_, rgb_, dice_, lies=False):
    """leaves for the eye that is close: two halves with an angle between them, so the light falls on each in its own way; size_ is half the length in metres"""
    m_ = len(mid_)
    if not m_: return
    a1 = unit_(along); side_ = unit_(np.cross(a1, up + 0.25 * dice_.standard_normal((m_, 3)) if lies else dice_.standard_normal((m_, 3)))); n1 = np.cross(a1, side_); n1 *= np.where(n1[:, 2:] < 0, -1, 1); g_ = size_[:, None] * M; fold_ = n1 * g_ * (0.10 + 0.25 * dice_.random(m_))[:, None]; tip_ = mid_ + a1 * g_ - n1 * g_ * (0.3 * dice_.random(m_))[:, None] * (not lies); tone_ = dice_.random(m_)
    for e in (-1, 1): add("leaf", np.stack([mid_ - a1 * g_, mid_ - a1 * g_ * 0.38 + side_ * e * g_ * 0.46 + fold_, mid_ + a1 * g_ * 0.30 + side_ * e * g_ * 0.40 + fold_ * 0.8, tip_], 1), rgb_, tone_)
def twigs(fork_, end_, size_, near_px, green, dice_):
    """the end of a branch, close to the eye: thin twigs, and leaves that sit along them and hang a little"""
    many, each, big_ = (34, 24, 1.0) if near_px > 40 else (14, 12, 1.7)
    way = unit_(end_ - fork_); reach = np.linalg.norm(end_ - fork_); from_ = fork_ + way * reach * (0.35 + 0.70 * dice_.random(many))[:, None]; to_ = unit_(way * 0.55 + dice_.standard_normal((many, 3)) * 0.62 + up * 0.22); long_ = (0.24 + 0.36 * dice_.random(many))[:, None] * size_ * M
    rods("wood", from_, from_ + to_ * long_, 0.0055 * M, 0.002 * M, rgb=(0.075, 0.06, 0.04), n=4)
    w_ = np.repeat(np.arange(many), each); m_ = len(w_); mid_ = from_[w_] + to_[w_] * long_[w_] * (0.12 + 0.92 * dice_.random(m_))[:, None] + dice_.standard_normal((m_, 3)) * 0.028 * M
    folded(mid_, to_[w_] * 0.55 + dice_.standard_normal((m_, 3)) * 0.6 - up * 0.45, (0.030 + 0.020 * dice_.random(m_)) * big_, green * (0.65 + 0.7 * dice_.random(m_))[:, None] * (1 + np.array([0.5, 0.15, 0.0]) * (dice_.random(m_) < 0.07)[:, None]), dice_)
def planted(a, r, z, green, near_px, dice_):
    """what grows in a tub, close to the eye: low plants with leaves around their stems, and a few leaves that fell beside it"""
    many, each = (46, 20) if near_px > 40 else (22, 10); w_ = np.repeat(np.arange(many), each); m_ = len(w_); x_, y_ = (dice_.random(many) * 2 - 1) * 1.16, (dice_.random(many) * 2 - 1) * 0.54; h_ = 0.14 + 0.42 * dice_.random(many) ** 1.5; t_ = dice_.random(m_); q_ = dice_.random(m_) * TAU; out_ = 0.05 + 0.10 * t_ * (1.2 - t_)
    one = lambda v: np.full(len(v), float(a)); mid_ = place_of(one(w_), r, z, x_[w_] + np.cos(q_) * out_, y_[w_] + np.sin(q_) * out_, 0.545 + h_[w_] * t_); t0, o0 = np.array([-math.sin(a), math.cos(a), 0.0]), np.array([math.cos(a), math.sin(a), 0.0])
    folded(mid_, t0 * np.cos(q_)[:, None] + o0 * np.sin(q_)[:, None] + up * (0.15 + 0.9 * t_ * dice_.random(m_))[:, None], (0.040 + 0.035 * dice_.random(m_)) * (1.0 if near_px > 40 else 1.5), green * (0.55 + 0.9 * dice_.random(many))[w_][:, None], dice_)
    k_ = 26; q_ = dice_.random(k_) * TAU; far_ = 0.15 + 1.9 * dice_.random(k_) ** 1.6; x_, y_ = np.cos(q_) * (1.35 + far_), np.sin(q_) * (0.70 + far_)
    folded(place_of(one(x_), r, z, x_, y_, 0.012), t0 * np.cos(q_ * 7)[:, None] + o0 * np.sin(q_ * 7)[:, None], 0.032 + 0.018 * dice_.random(k_), np.array([(0.16, 0.10, 0.035), (0.11, 0.055, 0.025), (0.07, 0.085, 0.03)])[dice_.integers(3, size=k_)], dice_, lies=True)
for r_, z_, gap_ in [(96.05, 0.0, 15.0)] + [(86.0 - 8 * k_ - 0.85, 3.0 * (k_ + 1), 13.0) for k_ in range(7)]:
    n_ = int(TAU * r_ / (gap_ * M)); a_ = (np.arange(n_) + 0.5 * street_.random(n_)) / n_ * TAU; a_ = a_[(street_.random(n_) < 0.8) & free(a_, r_, 1.9)]; n_ = len(a_)
    if not n_: continue
    boxes_at("trim", a_, r_, z_, [(0, e * 0.66, 0.30, 1.30, 0.025, 0.30) for e in (-1, 1)] + [(e * 1.28, 0, 0.30, 0.025, 0.64, 0.30) for e in (-1, 1)], np.array([(0.105, 0.055, 0.032)]) * (0.8 + 0.4 * street_.random(n_))[:, None]); boxes_at("dark", a_, r_, z_, [(0, 0, 0.26, 1.26, 0.62, 0.28)], (0.018, 0.014, 0.010))
    who = np.repeat(np.arange(n_), 260); m_ = len(who); wild = street_.random(n_)[who]; h_ = street_.random(m_) ** 0.8 * (0.25 + 0.5 * wild)
    sharp = detail(place_of(a_, r_, z_, 0, 0, 0.8), 3.0); tint_ = np.array([(0.035, 0.085, 0.026)]) * (0.6 + 0.8 * street_.random(n_))[:, None]
    leaves_at(place_of(a_[who], r_, z_, (street_.random(m_) * 2 - 1) * 1.22, (street_.random(m_) * 2 - 1) * (0.58 + 0.2 * h_), 0.55 + h_), np.full(m_, 0.075), tint_[who], (sharp <= 14)[who])
    for i_ in np.flatnonzero(sharp > 14): planted(a_[i_], r_, z_, tint_[i_], sharp[i_], np.random.default_rng([8117, int(r_ * 100), i_]))
    tall_ = np.flatnonzero(street_.random(n_) < (0.62 if r_ > 90 else 0.5)); k2 = len(tall_)
    if not k2: continue
    high_ = 3.0 + 2.2 * street_.random(k2); lean_ = street_.standard_normal((k2, 2)) * 0.12; foot_ = place_of(a_[tall_], r_, z_, 0, 0, 0.5); fork = place_of(a_[tall_], r_, z_, lean_[:, :1], lean_[:, 1:], 0) + up * (high_ * 0.55)[:, None] * M; rods("wood", foot_, fork, 0.075 * M, 0.05 * M, rgb=(0.085, 0.065, 0.05), n=8); sharp = detail(fork + up * 0.8 * M, 4.0)
    for b2 in range(7):
        d_ = street_.standard_normal((k2, 3)); d_[:, 2] = np.abs(d_[:, 2]) + 0.7; d_ /= np.linalg.norm(d_, axis=1)[:, None]; end_ = fork + d_ * (high_ * 0.36)[:, None] * M; rods("wood", fork, end_, 0.032 * M, 0.010 * M, rgb=(0.085, 0.065, 0.05), n=5)
        who = np.repeat(np.arange(k2), 210); m_ = len(who); puff = street_.standard_normal((m_, 3)) * 0.30 * (high_ / 4)[who][:, None] * np.array([1, 1, 0.75]); tint_ = np.array([(0.045, 0.10, 0.030)]) * (0.65 + 0.7 * street_.random(k2))[:, None]; leaves_at(end_[who] + puff * M, np.full(m_, 0.085), tint_[who], (sharp <= 14)[who])
        for i_ in np.flatnonzero(sharp > 14): twigs(fork[i_], end_[i_], high_[i_] / 4, sharp[i_], tint_[i_], np.random.default_rng([8117, int(r_ * 100), 1000 + i_, b2]))
# shelters where the bus stops: a thin roof, glass behind it, a seat, a light in the roof that shines down
a_ = GATE + np.array([-0.055, 0.19, 0.62, 1.1, 1.9, 2.5, 3.4, 4.0, 4.9, 5.5]); a_ = a_[free(a_, 95.25, 2.6)]
boxes_at("clad", a_, 95.15, 0.0, [(0, 0, 2.52, 2.3, 0.82, 0.045)], (0.06, 0.062, 0.066)); boxes_at("steel", a_, 95.15, 0.0, [(x_, 0.66, 1.25, 0.035, 0.035, 1.25) for x_ in (-2.05, 0, 2.05)], (0.12, 0.12, 0.125)); boxes_at("wood", a_, 95.15, 0.0, [(-0.4, 0.38, 0.47, 1.3, 0.17, 0.022)], (0.24, 0.15, 0.085)); boxes_at("dark", a_, 95.15, 0.0, [(x_, 0.40, 0.23, 0.02, 0.14, 0.22) for x_ in (-1.4, 0.6)], (0.05, 0.05, 0.052))
for x0_, x1_ in ((-2.0, -0.05), (0.05, 2.0)): add("pane", np.stack([place_of(a_, 95.15, 0.0, x_, 0.68, h_) for x_, h_ in ((x0_, 0.22), (x1_, 0.22), (x1_, 2.36), (x0_, 2.36))], 1), (0.5, 0.5, 0.5))
add(light("lamps", KELVIN[2], 30), np.stack([place_of(a_, 95.15, 0.0, x_, y_, 2.47) for x_, y_ in ((-2.0, -0.03), (-2.0, 0.03), (2.0, 0.03), (2.0, -0.03))], 1))
# tables under umbrellas, a small warm lamp in each
CLOTHS = np.array([(0.55, 0.50, 0.42), (0.30, 0.07, 0.045), (0.05, 0.09, 0.13), (0.42, 0.28, 0.10), (0.06, 0.12, 0.08)])
for c_ in GATE + np.array([0.27, 0.5, 0.95, 1.5, 2.05, 2.9, 3.55, 4.4, 5.05, 5.9]):
    x_, y_ = np.meshgrid(np.arange(4) * 3.4 - 5.1, (0.0, 3.3)); x_, y_ = x_.ravel() + street_.random(8) * 0.5, y_.ravel() + street_.random(8) * 0.4; rr = 96.9 + y_ * M; a_ = c_ + x_ * M / rr; ok = free(a_, rr, 1.2); a_, rr = a_[ok], rr[ok]; n_ = len(a_)
    if not n_: continue
    p_ = at_ring(rr, a_, 0.0); rgb_ = CLOTHS[street_.integers(5)]
    lathe("dark", p_, [(0.0, 0.0), (0.27, 0.0), (0.27, 0.05), (0.03, 0.07), (0.024, 2.62), (0.0, 2.66)], (0.10, 0.10, 0.10), 12); lathe("wood", p_, [(0.024, 0.715), (0.40, 0.715), (0.41, 0.73), (0.40, 0.745), (0.024, 0.745)], (0.26, 0.17, 0.10), 24)
    lathe("cloth", p_, [(1.48, 1.98), (1.50, 2.14), (1.02, 2.34), (0.5, 2.50), (0.02, 2.60)], rgb_, 8); lathe(light("lamps", KELVIN[0], 90), p_, [(0.03, 2.20), (0.075, 2.16), (0.03, 2.12)], n=10)
    for k_ in range(3):
        t_ = street_.random(n_) * 0.7 + k_ * TAU / 3; cx_, cy_ = 0.72 * np.cos(t_)[:, None], 0.72 * np.sin(t_)[:, None]; seat = place_of(a_, rr, 0.0, cx_, cy_); STOOLS.append((seat, p_ - seat)); lathe("trim", seat, [(0.0, 0.44), (0.20, 0.44), (0.21, 0.455), (0.20, 0.47), (0.0, 0.475)], (0.12, 0.12, 0.12), 14)
        for j_ in range(4): q_ = TAU * (j_ + 0.5) / 4; rods("dark", seat + np.array([0.17 * math.cos(q_), 0.17 * math.sin(q_), 0]) * M, seat + np.array([0.13 * math.cos(q_), 0.13 * math.sin(q_), 0.45]) * M, 0.011 * M, rgb=(0.05, 0.05, 0.05), n=5)
        o2 = place_of(a_, rr, 0.0, cx_ * 1.26, cy_ * 1.26); side2 = np.cross(o2 - seat, up); side2 /= np.linalg.norm(side2, axis=1)[:, None]; add("trim", np.stack([o2 - side2 * 0.18 * M + up * 0.60 * M, o2 + side2 * 0.18 * M + up * 0.60 * M, o2 + side2 * 0.18 * M + up * 0.84 * M, o2 - side2 * 0.18 * M + up * 0.84 * M], 1), (0.12, 0.12, 0.12))
say("the street")
