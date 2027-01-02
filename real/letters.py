# python3 letters.py Inter.woff2 letters.npz      (needs fontTools, brotli, shapely 2.1; runs on our side, once)
# Cuts the letters of Inter into triangles. Blender's own filler loses the lower half of a B, and nobody sees that before the picture is drawn.
# Here the filled area is where the outlines wind around a point, as the font means it; every letter is then compared with a count of points.
import sys, numpy as np, shapely
from shapely.geometry import LineString, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import polygonize, unary_union
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import DecomposingRecordingPen
BOLD, STEPS = 0.012, 5  # how much fatter on every side, in parts of the size; straight pieces per curve
font = TTFont(sys.argv[1]); cmap, glyphs, upm = font.getBestCmap(), font.getGlyphSet(), font["head"].unitsPerEm
def outlines(name):
    pen = DecomposingRecordingPen(glyphs); glyphs[name].draw(pen); out, cur = [], []
    for op, a in pen.value:
        a = [np.array(p, float) / upm for p in a if p is not None]
        if op == "moveTo": cur = [a[0]]
        elif op == "lineTo": cur.append(a[0])
        elif op == "qCurveTo":
            for i in range(len(a) - 1):
                p0, c, e = cur[-1], a[i], a[-1] if i == len(a) - 2 else (a[i] + a[i + 1]) / 2
                cur += [(1 - t) ** 2 * p0 + 2 * t * (1 - t) * c + t * t * e for t in np.linspace(0, 1, STEPS + 1)[1:]]
        elif op == "closePath": out.append(np.array(cur)); cur = []
        else: raise SystemExit(f"{name}: what is {op}?")
    return out
def winding(lines, p):
    """how often the outlines go around each point"""
    w = np.zeros(len(p), int)
    for c in lines:
        for a, b in zip(c, np.roll(c, -1, 0)):
            if a[1] == b[1]: continue
            hit = (p[:, 1] >= min(a[1], b[1])) & (p[:, 1] < max(a[1], b[1])); x = a[0] + (p[:, 1] - a[1]) / (b[1] - a[1]) * (b[0] - a[0]); w += np.where(hit & (p[:, 0] < x), 1 if b[1] > a[1] else -1, 0)
    return w
code, advance, V, T, E, v0, t0, e0, worst = [], [], [], [], [], [0], [0], [0], 0.0
for k in range(32, 127):
    name = cmap[k]; lines = outlines(name); v, t, e = np.zeros((0, 2)), np.zeros((0, 3), int), np.zeros((0, 2), int)
    if lines:
        cut = unary_union([LineString(np.vstack([c, c[:1]])) for c in lines]); faces = list(polygonize(cut)); inside = winding(lines, np.array([f.representative_point().coords[0] for f in faces])) != 0
        thin = unary_union([f for f, i in zip(faces, inside) if i]); fat = thin.buffer(BOLD, join_style="mitre", mitre_limit=3).simplify(0.0004)
        lo, hi = np.array(thin.bounds[:2]), np.array(thin.bounds[2:]); n = 260; grid = lo + (np.stack(np.meshgrid(np.arange(n), np.arange(n)), -1).reshape(-1, 2) + 0.5) / n * (hi - lo)
        counted = (winding(lines, grid) != 0).mean() * (hi - lo).prod(); off = abs(thin.area / counted - 1); worst = max(worst, off); assert off < 0.03, (chr(k), thin.area, counted)
        for part in getattr(fat, "geoms", [fat]):
            part = orient(part)
            for ring in [part.exterior, *part.interiors]:
                p = np.array(ring.coords)[:-1]; i = np.arange(len(p)) + len(v); v = np.vstack([v, p]); e = np.vstack([e, np.stack([i, np.roll(i, -1)], 1)])
        where = {tuple(p): i for i, p in enumerate(map(tuple, v))}
        for tri in shapely.constrained_delaunay_triangles(fat).geoms: t = np.vstack([t, [[where[p] for p in orient(tri).exterior.coords[:-1]]]])
        a, b, c = v[t[:, 0]], v[t[:, 1]], v[t[:, 2]]; area = ((b - a)[:, 0] * (c - a)[:, 1] - (b - a)[:, 1] * (c - a)[:, 0]) / 2; assert (area > 0).all() and abs(area.sum() - fat.area) < 1e-9, chr(k)
        if chr(k) in "ABDOPQR0689": assert sum(len(g.interiors) for g in getattr(fat, "geoms", [fat])) == (2 if chr(k) in "B8" else 1), (chr(k), "holes")  # the 4 of this font is open at the top
    code.append(k); advance.append(glyphs[name].width / upm); V.append(v); T.append(t); E.append(e); v0.append(v0[-1] + len(v)); t0.append(t0[-1] + len(t)); e0.append(e0[-1] + len(e))
np.savez_compressed(sys.argv[2], code=np.array(code, np.int16), advance=np.array(advance, np.float32), capital=np.float32(font["OS/2"].sCapHeight / upm), v=np.concatenate(V).astype(np.float32), t=np.concatenate(T).astype(np.int16), e=np.concatenate(E).astype(np.int16), v0=np.array(v0, np.int32), t0=np.array(t0, np.int32), e0=np.array(e0, np.int32))
print(len(code), "signs,", v0[-1], "points,", t0[-1], "triangles; largest difference from the count of points: %.1f %%" % (worst * 100), "; height of a capital", round(font["OS/2"].sCapHeight / upm, 4))
