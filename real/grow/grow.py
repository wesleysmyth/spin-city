# python3 grow.py OUT.npz   grows the trees and hanging plants of the city once; make.py puts copies of them where the plan has trees
# Metres, z up, foot at 0. Branches grow towards points of light that are spread over the crown (space colonisation), their thickness follows from the twigs they feed.
import sys, math, numpy as np
try: from scipy.spatial import cKDTree
except ImportError: cKDTree = None  # Blender has none and only needs plant() and the needles
UP = np.array([0.0, 0.0, 1.0]); TAU = 2 * math.pi
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)

def colonise(rng, light, trunk, step, reach, kill, lift=0.12, most=5200):
    """from the polyline trunk towards the points light; gives the nodes and the parent of each"""
    at = [np.asarray(p, float) for p in trunk]; parent = list(range(-1, len(at) - 1))
    for _ in range(600):
        if not len(light) or len(at) > most: break
        d, i = cKDTree(np.array(at)).query(light); ok = d < reach
        if not ok.any(): reach *= 1.4; continue
        nodes = np.array(at); pull = np.zeros((len(at), 3)); np.add.at(pull, i[ok], unit(light[ok] - nodes[i[ok]])); who = np.flatnonzero(np.bincount(i[ok], minlength=len(at)))
        new = nodes[who] + step * unit(unit(pull[who]) + UP * lift + rng.standard_normal((len(who), 3)) * 0.22)
        far = cKDTree(nodes).query(new)[0] > step * 0.45
        if not far.any(): light = light[d > kill * 1.15]; kill *= 1.08; continue
        at += list(new[far]); parent += who[far].tolist(); light = light[cKDTree(new[far]).query(light)[0] > kill]
    at, parent = np.array(at), np.array(parent); own = np.arange(len(at))
    for _ in range(2):  # a branch does not grow in steps
        kids = np.bincount(parent[1:], minlength=len(at)); mean = np.zeros_like(at); np.add.at(mean, parent[1:], at[1:]); w = (kids > 0) & (own > 0)
        at[w] = 0.5 * at[w] + 0.25 * at[parent[w]] + 0.25 * mean[w] / kids[w][:, None]
    return at, parent

def thickness(parent, thick, thin):
    n = len(parent); kids = np.bincount(parent[1:], minlength=n); tips = np.zeros(n); tips[kids == 0] = 1
    for i in range(n - 1, 0, -1): tips[parent[i]] += tips[i]
    return thin * tips ** (math.log(thick / thin) / math.log(max(tips[0], 2.0)))

class Mesh:
    """wood as round bars (points and four-cornered faces), leaves as four-cornered halves"""
    def __init__(self): self.V, self.F, self.at, self.leaf, self.rgb, self.tone = [], [], 0, [], [], []
    def bars(self, a, b, r0, r1, n):
        if not len(a): return
        d = unit(b - a); u = unit(np.cross(d, np.where(np.abs(d[:, 2:]) > 0.9, (1.0, 0, 0), (0, 0, 1.0)))); v = np.cross(d, u); t = np.arange(n) / n * TAU
        c = u[:, None] * np.cos(t)[None, :, None] + v[:, None] * np.sin(t)[None, :, None]; p = np.concatenate([a[:, None] + c * r0[:, None, None], b[:, None] + c * r1[:, None, None]], 1)
        j = np.arange(n); f = np.stack([j, (j + 1) % n, n + (j + 1) % n, n + j], 1); self.V.append(p.reshape(-1, 3)); self.F.append((f[None] + np.arange(len(a))[:, None, None] * 2 * n + self.at).reshape(-1, 4)); self.at += p.shape[0] * 2 * n
    def wood(self, at, parent, r):
        big = np.zeros(len(at)); np.maximum.at(big, parent[1:], r[1:]); i = np.arange(1, len(at)); q = parent[1:]; first = np.where(r[i] >= big[q] - 1e-9, r[q], np.minimum(r[q], r[i] * 1.18))
        for lo, hi, n in ((0.03, 9, 12), (0.012, 0.03, 7), (0, 0.012, 4)): w = (r[i] >= lo) & (r[i] < hi); self.bars(at[q][w], at[i][w], first[w], r[i][w], n)
    def leaves(self, rng, foot, along, face, long, wide, rgb, droop=0.25):
        """a leaf lies along `along`, looks to `face`, is folded along its middle and bends down at its tip"""
        m = len(foot)
        if not m: return
        a = unit(along); s = unit(np.cross(a, face)); n = np.cross(s, a); n *= np.sign((n * face).sum(1, keepdims=True) + 1e-9); L, W = long[:, None], (long * wide)[:, None]; fold = n * W * (0.15 + 0.35 * rng.random(m))[:, None]; sink = UP * L * droop
        tone = rng.random(m)
        for e in (-1, 1):
            self.leaf.append(np.stack([foot, foot + a * L * 0.28 + s * e * W * 0.5 + fold, foot + a * L * 0.66 + s * e * W * 0.40 + fold * 0.8 - sink * 0.35, foot + a * L - sink], 1)); self.rgb.append(rgb); self.tone.append(tone)
    def needles(self, rng, a, b, each, long, rgb):
        """short blades all around a twig that leads from a to b"""
        self.twigs = (a, b, rgb); k = np.repeat(np.arange(len(a)), each); m = len(k); d = unit(b - a)[k]; t = rng.random(m)[:, None]; s = unit(np.cross(d, rng.standard_normal((m, 3)))); foot = a[k] + (b - a)[k] * t; way = unit(s * 0.8 + d * 0.75 + UP * 0.12); q = unit(np.cross(way, rng.standard_normal((m, 3)))); L = (long * (0.7 + 0.6 * rng.random(m)))[:, None]
        self.leaf.append(np.stack([foot - q * 0.0020, foot + way * L - q * 0.0009, foot + way * L + q * 0.0009, foot + q * 0.0020], 1)); self.rgb.append(rgb[k] * (0.75 + 0.5 * rng.random(m))[:, None]); self.tone.append(rng.random(m))

def crowned(seed, high, clear, radius, thick, leaves, size, shape, green, many=2600, step=0.11, stems=1, lean=0.05, gaps=0.5):
    """a tree with leaves. shape(h) is the width of the crown at the part h of its height"""
    rng = np.random.default_rng(seed); mesh = Mesh(); h = rng.random(many * 4); a = rng.random(len(h)) * TAU; w = np.vectorize(shape)(h); keep = rng.random(len(h)) < w / w.max(); h, a, w = h[keep][:many], a[keep][:many], w[keep][:many]
    lump = 1 + 0.16 * np.sin(a * 3 + h * 7 + seed) + 0.10 * np.sin(a * 7 - h * 13 + seed * 2); rad = radius * w * lump * (0.12 + 0.88 * rng.random(len(h))) ** 0.42; light = np.stack([np.cos(a) * rad, np.sin(a) * rad, clear + (high - clear) * h], 1)
    hole = unit(rng.standard_normal((9, 3))) * radius * 0.75 * np.array([1, 1, 1.2]) + UP * (clear + (high - clear) * 0.5)  # no crown is equally thick everywhere
    light = light[(np.linalg.norm(light[:, None] - hole[None], axis=2) > radius * 0.34 * gaps).all(1)]
    at, parent = [np.zeros(3)], [-1]; trunks = []
    for s in range(stems):
        k = max(3, int((clear + 0.5) / step)); way = unit(np.array([math.cos(s * TAU / stems + seed), math.sin(s * TAU / stems + seed), 0]) * (0.33 if stems > 1 else 0.0) + rng.standard_normal(3) * lean * np.array([1, 1, 0]) + UP); p = np.zeros(3); line = [p]
        for _ in range(k): way = unit(way + rng.standard_normal(3) * 0.05 + UP * 0.05); p = p + way * step; line.append(p)
        trunks.append(line)
    share = np.argmin(np.stack([np.linalg.norm(light[:, :2] - np.array(l[-1])[:2], axis=1) for l in trunks], 1), 1)
    V = []
    for s, line in enumerate(trunks):
        p_, q_ = colonise(rng, light[share == s], line, step, radius * 0.9, step * 2.0, most=5200 // stems); r = thickness(q_, thick / stems**0.5, 0.0032); foot = np.exp(-p_[:, 2] / 0.16); r = r * (1 + 0.55 * foot * (r > 0.02)); mesh.wood(p_, q_, r); V.append((p_, q_, r))
    p_ = np.concatenate([v[0] for v in V]); off = np.cumsum([0] + [len(v[0]) for v in V[:-1]]); q_ = np.concatenate([np.where(v[1] < 0, -1, v[1] + o) for v, o in zip(V, off)]); r = np.concatenate([v[2] for v in V])
    thin = np.flatnonzero((r < 0.0095) & (q_ >= 0) & (p_[:, 2] > clear * 0.8)); each = 9; twigs = max(1, leaves // each); k = thin[rng.integers(len(thin), size=twigs)]; way = unit(p_[k] - p_[q_[k]]); out = unit(p_[k] - UP * (clear + (high - clear) * 0.35) - 0)
    foot = p_[q_[k]] + (p_[k] - p_[q_[k]]) * rng.random(twigs)[:, None]; go = unit(way * 0.5 + rng.standard_normal((twigs, 3)) * 0.55 + out * 0.45 + UP * 0.18); long = 0.10 + 0.20 * rng.random(twigs); mid = foot + go * (long * 0.55)[:, None]; end = mid + unit(go - UP * 0.35) * (long * 0.45)[:, None]
    mesh.bars(foot, mid, np.full(twigs, 0.0022), np.full(twigs, 0.0016), 3); mesh.bars(mid, end, np.full(twigs, 0.0016), np.full(twigs, 0.0009), 3)
    j = np.repeat(np.arange(twigs), each); n = len(j); t = (np.tile(np.arange(each), twigs) + 0.3 + 0.5 * rng.random(n)) / each; on = np.where(t[:, None] < 0.55, foot[j] + (mid - foot)[j] * (t / 0.55)[:, None], mid[j] + (end - mid)[j] * ((t - 0.55) / 0.45)[:, None])
    side = unit(np.cross(go[j], UP + rng.standard_normal((n, 3)) * 0.5)) * np.where(np.tile(np.arange(each), twigs) % 2, 1, -1)[:, None]; along = side * 0.8 + go[j] * (0.25 + 0.9 * t[:, None]) - UP * 0.30 + rng.standard_normal((n, 3)) * 0.22; face = UP + out[j] * 0.45 + rng.standard_normal((n, 3)) * 0.42
    shade = np.array(green)[None] * (0.72 + 0.5 * rng.random(n))[:, None] * (0.85 + 0.3 * rng.random(twigs))[j][:, None]; old = rng.random(n) < 0.025; shade[old] = shade[old] * np.array([3.0, 1.5, 0.7])
    mesh.leaves(rng, on, along, face, size * (0.72 + 0.5 * rng.random(n)), 0.62 + 0.14 * rng.random(n), shade); return mesh

NEEDLES, LONG = 30, 0.027
def conifer(seed, high, radius, thick, green):
    """a straight trunk with rings of branches that hang a little and rise again at their tips"""
    rng = np.random.default_rng(seed); mesh = Mesh(); z = [0.0]
    while z[-1] < high: z.append(z[-1] + 0.14)
    line = np.stack([np.cumsum(rng.standard_normal(len(z)) * 0.006), np.cumsum(rng.standard_normal(len(z)) * 0.006), np.array(z)], 1); r = thick * (1 - np.array(z) / (high + 0.2)) ** 0.9 + 0.004; r[0] *= 1.35; mesh.bars(line[:-1], line[1:], r[:-1], r[1:], 12)
    a_, b_, A, B, shade = [], [], [], [], []; h = 0.55
    while h < high - 0.12:
        rest = 1 - h / high; many = int(5 + 3 * rest + rng.random() * 2); turn = rng.random() * TAU
        for k in range(many):
            long = radius * (rest ** 0.82) * (0.72 + 0.42 * rng.random()) + 0.06; q = turn + k * TAU / many + rng.standard_normal() * 0.18; out = np.array([math.cos(q), math.sin(q), 0]); s = np.array([-math.sin(q), math.cos(q), 0]); t = np.linspace(0, 1, max(4, int(long / 0.09)))
            rise = -0.34 * rest + 0.30 * (1 - rest); base = np.array([0, 0, h + rng.standard_normal() * 0.05]); p = base + out * (long * t)[:, None] + UP * (long * (rise * t + 0.30 * t**2.2))[:, None] + s * (0.05 * long * np.sin(t * 3 + rng.random() * 6))[:, None]
            rr = (0.006 + 0.016 * rest * long / radius) * (1 - 0.85 * t); mesh.bars(p[:-1], p[1:], rr[:-1], rr[1:], 5); a_.append(p[:-1][t[:-1] > 0.35]); b_.append(p[1:][t[:-1] > 0.35])
            for e in (-1, 1):  # twigs to both sides, the longest in the middle of the branch
                w = np.arange(0.12, 0.99, 0.046 / max(long, 0.2)) + rng.random() * 0.02; w = w[w < 1]; on = np.stack([np.interp(w, t, p[:, c]) for c in range(3)], 1); reach = (0.06 + 0.42 * long * np.sin(np.pi * np.minimum(1, 0.25 + 0.8 * w)) * (1 - 0.5 * w)) * (0.7 + 0.5 * rng.random(len(w)))
                go = unit(s * e * 0.85 + out * 0.62 - UP * (0.16 + 0.22 * rng.random(len(w)))[:, None] + rng.standard_normal((len(w), 3)) * 0.12); mid = on + go * reach[:, None] * 0.5; tip = mid + unit(go - UP * 0.25) * reach[:, None] * 0.5
                A += [on, mid]; B += [mid, tip]
        h += 0.15 + 0.11 * rest * rng.random() + 0.04 * rng.random()
    A, B = np.concatenate(A + a_), np.concatenate(B + b_); mesh.bars(A, B, np.full(len(A), 0.0026), np.full(len(A), 0.0016), 3); long = np.linalg.norm(B - A, axis=1); take = np.repeat(np.arange(len(A)), np.maximum(1, np.round(long / 0.12)).astype(int))
    mesh.needles(rng, A[take], B[take], NEEDLES, LONG, np.array(green)[None] * (0.7 + 0.6 * rng.random(len(take)))[:, None]); return mesh

def vine(seed, high, wide, green, strands=13):
    """ivy that comes over an edge and hangs down along a wall; the wall is at y = 0, the plant before it at y > 0"""
    rng = np.random.default_rng(seed); mesh = Mesh()
    for k in range(strands):
        x = (rng.random() * 2 - 1) * wide * 0.5; long = high * (0.35 + 0.65 * rng.random() ** 0.7); n = int(long / 0.05) + 5; p = [np.array([x, -0.10, 0.02])]; way = np.array([0.0, 0.8, 0.45])
        for i in range(n): way = unit(way * 0.75 + np.array([rng.standard_normal() * 0.34, (0.05 - p[-1][1]) * 1.6 + rng.standard_normal() * 0.10, -0.62 if i > 1 else 0.0])); p.append(p[-1] + way * 0.05)
        p = np.array(p); t = np.linspace(0, 1, len(p)); rr = 0.0042 * (1 - 0.75 * t); mesh.bars(p[:-1], p[1:], rr[:-1], rr[1:], 4)
        m = int(len(p) * 3.4); w = rng.random(m) ** 0.85; on = np.stack([np.interp(w, t, p[:, c]) for c in range(3)], 1); stalk = unit(rng.standard_normal((m, 3)) * np.array([1, 0.35, 0.5]) + np.array([0, 0.55, 0.0])) * (0.02 + 0.045 * rng.random(m))[:, None]; foot = on + stalk; mesh.bars(on, foot, np.full(m, 0.0011), np.full(m, 0.0008), 3)
        size = 0.050 * (0.6 + 0.7 * rng.random(m)) * (1.12 - 0.5 * w); young = np.clip(w - 0.7, 0, 1)[:, None] * np.array([[0.9, 1.3, 0.2]]); mesh.leaves(rng, foot, rng.standard_normal((m, 3)) * np.array([0.7, 0.2, 0.3]) - UP * 0.85, np.array([0, 1.0, 0.45]) + rng.standard_normal((m, 3)) * 0.33, size, 0.82 + 0.15 * rng.random(m), np.array(green)[None] * (0.7 + 0.6 * rng.random(m))[:, None] * (1 + young), droop=0.12)
    return mesh

oval = lambda h: math.sin(math.pi * min(1.0, 0.16 + 0.84 * h) ** 0.86) ** 0.72 * (1.0 if h < 0.97 else 0.7)
ball = lambda h: max(0.05, 1 - (2 * h - 0.94) ** 2) ** 0.5
bowl = lambda h: (0.35 + 0.75 * h) * max(0.04, 1 - max(0.0, h - 0.55) ** 2 * 4.6) ** 0.5
post = lambda h: (0.62 + 0.38 * math.sin(math.pi * min(1, 0.1 + h * 0.8))) * max(0.05, 1 - max(0.0, h - 0.6) ** 2 * 5.4) ** 0.5
KINDS = {  # name: how it is made
    **{f"linden_{k}": lambda s=40 + k, d=k: crowned(s, 6.6 + 0.4 * d, 1.9, 1.75, 0.084, 30000, 0.066, oval, (0.040, 0.088, 0.024)) for k in range(3)},
    **{f"maple_{k}": lambda s=50 + k: crowned(s, 4.7, 0.75, 1.95, 0.080, 29000, 0.052, bowl, (0.052, 0.085, 0.022), stems=3, gaps=0.8) for k in range(2)},
    **{f"column_{k}": lambda s=60 + k: crowned(s, 7.2, 0.55, 0.92, 0.075, 30000, 0.050, post, (0.030, 0.072, 0.024), many=3000, gaps=0.35) for k in range(2)},
    **{f"tub_{k}": lambda s=70 + k, d=k: crowned(s, 3.9 + 0.3 * d, 1.75, 1.10, 0.042, 18000, 0.050, ball, (0.045, 0.095, 0.028), many=1700, step=0.085, lean=0.07) for k in range(4)},
    **{f"fir_{k}": lambda s=80 + k, d=k: conifer(s, 6.9 + 0.7 * d, 1.5, 0.078, (0.024, 0.056, 0.026)) for k in range(2)},
    **{f"bush_{k}": lambda s=100 + k: crowned(s, 1.3, 0.10, 0.46, 0.024, 5200, 0.052, ball, (0.032, 0.080, 0.024), many=900, step=0.045, stems=5, gaps=0.3) for k in range(3)},
    **{f"vine_{k}": lambda s=90 + k: vine(s, 1.6, 0.62, (0.030, 0.074, 0.020)) for k in range(4)},
}
def plant(D, i):
    """one plant out of the file: wood as points and faces, leaves as four corners, their colours and tones"""
    step = float(D["step"]); V, F = D[f"V{i}"] * step, D[f"F{i}"]
    if f"S{i}" in D: m = Mesh(); t = D[f"S{i}"] * step; m.needles(np.random.default_rng(1000 + i), t[:, 0], t[:, 1], NEEDLES, LONG, D[f"C{i}"] / 1000); return V, F, m.leaf[0], m.rgb[0], m.tone[0]
    return V, F, D[f"L{i}"] * step, D[f"C{i}"] / 1000, D[f"T{i}"] / 255
if __name__ == "__main__":
    STEP = 1 / 2500.0; out = {"names": np.array(list(KINDS)), "step": STEP}; whole = lambda v: np.round(v / STEP).astype(np.int16)
    for i, (name, make) in enumerate(KINDS.items()):
        m = make(); V, F, L = np.concatenate(m.V), np.concatenate(m.F), np.concatenate(m.leaf); rgb, tone = np.concatenate(m.rgb), np.concatenate(m.tone); assert np.isfinite(V).all() and np.isfinite(L).all() and max(np.abs(V).max(), np.abs(L).max()) < 13, name
        out[f"V{i}"], out[f"F{i}"] = whole(V), F.astype(np.int32)
        if hasattr(m, "twigs"): out[f"S{i}"] = whole(np.stack(m.twigs[:2], 1)); rgb = m.twigs[2]  # needles are made again from their twigs, they would be most of the file
        else: out[f"L{i}"], out[f"T{i}"] = whole(L), np.round(tone * 255).astype(np.uint8)
        out[f"C{i}"] = np.round(np.clip(rgb, 0, 1) * 1000).astype(np.uint16)
        print(f"{name:10s} wood {len(F):7d} leaves {len(L):7d}  high {max(V[:, 2].max(), L[..., 2].max()):.2f}  low {min(V[:, 2].min(), L[..., 2].min()):.2f}  wide {np.ptp(L[..., 0]):.2f} x {np.ptp(L[..., 1]):.2f}", flush=True)
    np.savez_compressed(sys.argv[1], **out)
