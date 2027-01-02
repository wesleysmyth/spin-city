"""Turns the raw meshes of build.py into people.npz: thin, colour, pose. Needs numpy only.

python pose.py RAWDIR OUTFILE

Output frame: y up, the person looks toward -z, +x is the person's RIGHT. Metres, floor at y=0,
origin under the middle of the hips.
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from figures import FIGURES  # noqa: E402
from thin import thin  # noqa: E402

SKIN, HAIR, CLOTH, SHOE, EYE, GLASS = range(6)
MATERIAL = {"skin": SKIN, "hair": HAIR, "cloth": CLOTH, "shoes": SHOE, "eyes": EYE, "glasses": GLASS}
BUDGET = {"skin": 5200, "hair": 2000, "cloth": 2400, "shoes": 800, "eyes": 120, "glasses": 260}
X, Y, Z = np.eye(3)
FWD, BACK = -Z, Z


def unit(v):
    return v / max(np.linalg.norm(v), 1e-12)


def rot(axis, deg):
    a = unit(np.asarray(axis, float))
    t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def pitch(deg):
    """Bend forward by deg."""
    return rot(X, -deg)


def frame(d, n):
    d = unit(d)
    n = unit(n - d * (n @ d))
    return np.column_stack([d, n, np.cross(d, n)])


def linear(srgb):
    c = np.clip(np.asarray(srgb, float), 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def luminance(c):
    return c @ np.array([0.2126, 0.7152, 0.0722])


def components(F, V):
    """Label of the connected shell of every face (vertices at one spot count as one)."""
    _, weld = np.unique(np.round(V, 5), axis=0, return_inverse=True)
    parent = list(range(weld.max() + 1))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    G = weld[F].tolist()
    for a, b, c in G:
        ra = find(a)
        parent[find(b)] = ra
        parent[find(c)] = ra
    return np.array([find(f[0]) for f in G])


def nearest(points, cloud):
    out = np.empty(len(points), np.int64)
    for s in range(0, len(points), 500):
        d = ((points[s:s + 500, None, :] - cloud[None]) ** 2).sum(2)
        out[s:s + 500] = d.argmin(1)
    return out


class Body:
    """One person at rest, in the output frame, thinned and coloured."""

    def __init__(self, raw, spec):
        self.spec = spec
        scale = spec["height"] / float(raw["crown"] - raw["sole"])
        turn = np.array([[-1, 0, 0], [0, 0, 1], [0, 1, 0]], float) * scale
        kinds = [str(k) for k in raw["kinds"]]
        tints = [json.loads(str(t)) for t in raw["tints"]]
        verts = [raw[f"v{p}"].astype(float) @ turn.T for p in range(len(kinds))]
        floor = min(verts[p][np.unique(raw[f"f{p}"])][:, 1].min() for p in range(len(kinds)))
        for v in verts:
            v[:, 1] -= floor
        names = [str(n) for n in raw["bone_names"]]
        self.bone = {n: i for i, n in enumerate(names)}
        self.parent = raw["bone_parent"].astype(int)
        self.head = raw["bone_head"] @ turn.T - floor * Y
        self.tail = raw["bone_tail"] @ turn.T - floor * Y
        waist = self.at("upperleg01.L")[1] + 0.07 * spec["height"] / 1.7

        headish = np.array([n.startswith(("head", "jaw", "neck", "eye", "orbic", "oris", "levator", "risorius",
                                          "temporal", "special", "oculi", "tongue")) for n in names])
        handish = np.array([n.startswith(("finger", "metacarpal", "wrist")) for n in names])

        out_v, out_f, out_c, out_m, out_wi, out_ww = [], [], [], [], [], []
        base = 0
        for p, kind in enumerate(kinds):
            V, F = verts[p], raw[f"f{p}"].astype(np.int64)
            col, cover = linear(raw[f"c{p}"]), raw[f"a{p}"]
            # strand cards and lenses are mostly see-through: a solid face there reads as a helmet
            if kind in ("hair", "glasses"):
                keep = cover > (0.3 if kind == "hair" else 0.55)
                F, col = F[keep], col[keep]
            wi, ww = raw[f"wi{p}"].astype(np.int64), raw[f"ww{p}"].astype(float)
            col = self.recolour(kind, tints[p], col, F, V, waist)
            importance = np.ones(len(V))
            if kind == "skin":
                strong = wi[np.arange(len(V)), ww.argmax(1)]
                importance[handish[strong]] = 5.0
                importance[headish[strong]] = 3.0
            budget = BUDGET[kind]
            if kind == "skin":
                # what clothes hide needs no triangles, what is left is mostly head and hands
                used = wi[np.unique(F), 0]
                budget = int(np.clip(len(F) * 0.35, 3600, BUDGET["skin"])) if len(used) else budget
            G = thin(V, F, budget, importance)
            mid = V[F].mean(1)
            col = col[nearest(V[G].mean(1), mid)]
            used, G = np.unique(G, return_inverse=True)
            out_v.append(V[used])
            out_wi.append(wi[used])
            out_ww.append(ww[used])
            out_f.append(G.reshape(-1, 3) + base)
            out_c.append(col)
            out_m.append(np.full(len(col), MATERIAL[kind]))
            base += len(used)
        self.V = np.vstack(out_v)
        self.F = np.vstack(out_f)
        self.C = np.vstack(out_c)
        self.M = np.concatenate(out_m)
        self.wi = np.vstack(out_wi)
        ww = np.vstack(out_ww)
        lost = ww.sum(1) < 1e-6
        ww[lost] = (1, 0, 0, 0)
        self.wi[lost] = 0
        self.ww = ww / ww.sum(1, keepdims=True)
        self.main = self.wi[np.arange(len(ww)), self.ww.argmax(1)]
        self.names = names

    def recolour(self, kind, tint, col, F, V, waist):
        """Keep the texture's shading, replace its colour."""
        if tint is None:
            return col
        lum = luminance(col)
        if kind == "cloth" and isinstance(tint, dict):
            mid = V[F].mean(1)[:, 1]
            comp = components(F, V)
            top = mid > waist
            for c in np.unique(comp):
                sel = comp == c
                share = top[sel].mean()
                if share > 0.8 or share < 0.2:
                    top[sel] = share > 0.5
            out = col.copy()
            for name, sel in (("top", top), ("low", ~top)):
                if sel.any():
                    ratio = lum[sel] / max(np.median(lum[sel]), 1e-4)
                    new = linear(np.array(tint[name]) / 255) * np.clip(ratio, 0.75, 1.25)[:, None]
                    # a shirt under a dark jacket stays light
                    light = (lum[sel] > 0.35) & (np.median(lum[sel]) < 0.12)
                    new[light] = col[sel][light] * 0.8
                    out[sel] = new
            return out
        ratio = lum / max(np.median(lum), 1e-4)
        lo, hi = (0.55, 1.7) if kind == "hair" else (0.7, 1.35)
        return linear(np.array(tint) / 255) * np.clip(ratio, lo, hi)[:, None]

    def at(self, bone):
        return self.head[self.bone[bone]].copy()


class Pose:
    """Global rotation G and posed head H of every bone. local[] holds turns about the rest axes,
    fixed[] holds global rotations that ignore the parent (set by the limb solvers)."""

    def __init__(self, body):
        self.b = body
        self.local, self.fixed = {}, {}
        self.root = body.at("root")
        self.order = []
        seen = set()

        def visit(i):
            if i in seen:
                return
            if body.parent[i] >= 0:
                visit(body.parent[i])
            seen.add(i)
            self.order.append(i)

        for i in range(len(body.parent)):
            visit(i)
        self.solve()

    def solve(self):
        n = len(self.b.parent)
        self.G, self.H = np.tile(np.eye(3), (n, 1, 1)), np.zeros((n, 3))
        for i in self.order:
            p = self.b.parent[i]
            if p < 0:
                self.H[i] = self.root
                self.G[i] = np.eye(3)
            else:
                self.H[i] = self.H[p] + self.G[p] @ (self.b.head[i] - self.b.head[p])
                self.G[i] = self.G[p]
            if i in self.local:
                self.G[i] = self.G[i] @ self.local[i]
            if i in self.fixed:
                self.G[i] = self.fixed[i]

    def turn(self, bone, R):
        i = self.b.bone[bone]
        self.local[i] = R @ self.local.get(i, np.eye(3))

    def fix(self, bone, G):
        self.fixed[self.b.bone[bone]] = G

    def where(self, bone):
        return self.H[self.b.bone[bone]].copy()

    def G_of(self, bone):
        return self.G[self.b.bone[bone]].copy()

    def point(self, bone, rest_point):
        """Where a rest point carried by this bone is now."""
        i = self.b.bone[bone]
        return self.H[i] + self.G[i] @ (rest_point - self.b.head[i])

    # torso

    def spine(self, bend=0.0, twist=0.0, side=0.0):
        for k in range(1, 6):
            self.turn(f"spine0{k}", rot(Y, twist / 5) @ pitch(bend / 5) @ rot(Z, side / 5))

    def neck(self, nod=0.0, yaw=0.0, tilt=0.0):
        for bone, share in (("neck01", .25), ("neck02", .2), ("neck03", .2), ("head", .35)):
            self.turn(bone, rot(Y, yaw * share) @ pitch(nod * share) @ rot(Z, tilt * share))
        self.solve()

    # limbs

    def two_bone(self, names, rest, goal, pole, flex_rest):
        """Bend a limb so that its end reaches goal, the middle joint pushed toward pole."""
        a0, b0, c0 = rest
        l1, l2 = np.linalg.norm(b0 - a0), np.linalg.norm(c0 - b0)
        a = self.where(names[0])
        d = np.linalg.norm(goal - a)
        reach = np.clip(d, abs(l1 - l2) + 1e-3, (l1 + l2) * 0.999)
        u = unit(goal - a)
        side = unit(pole - u * (pole @ u))
        along = (l1 * l1 - l2 * l2 + reach * reach) / (2 * reach)
        mid = a + u * along + side * np.sqrt(max(l1 * l1 - along * along, 0))
        self.segments(names, rest, mid - a, a + u * reach - mid, -side, flex_rest)

    def segments(self, names, rest, upper, lower, flex, flex_rest):
        """Aim both halves of a limb. flex is the side the far half bends toward."""
        a0, b0, c0 = rest
        u0, f0 = unit(b0 - a0), unit(c0 - b0)
        h0 = unit(np.cross(u0, flex_rest))
        u, f = unit(upper), unit(lower)
        h = np.cross(u, f)
        if np.linalg.norm(h) < 0.2:
            h = h + np.cross(u, unit(flex)) * (0.2 - np.linalg.norm(h)) * 5
        h = unit(h)
        up = frame(u, h) @ frame(u0, h0).T
        low = frame(f, h) @ frame(f0, h0).T
        self.fix(names[0], up)
        self.fix(names[1], up)
        self.fix(names[2], low)
        self.fix(names[3], low)
        self.solve()

    def arm_rest(self, s):
        return self.b.at(f"upperarm01.{s}"), self.b.at(f"lowerarm01.{s}"), self.b.at(f"wrist.{s}")

    def leg_rest(self, s):
        return self.b.at(f"upperleg01.{s}"), self.b.at(f"lowerleg01.{s}"), self.b.at(f"foot.{s}")

    def limb(self, kind, s):
        a, b = ("upperarm", "lowerarm") if kind == "arm" else ("upperleg", "lowerleg")
        return [f"{a}01.{s}", f"{a}02.{s}", f"{b}01.{s}", f"{b}02.{s}"]

    def hand_rest(self, s):
        """Finger direction, palm normal of the resting hand."""
        w = self.b.at(f"wrist.{s}")
        index, little = self.b.at(f"finger2-1.{s}"), self.b.at(f"finger5-1.{s}")
        d = unit(self.b.at(f"finger3-1.{s}") - w)
        n = unit(np.cross(index - w, little - w))
        if n @ (self.b.tail[self.b.bone[f"finger1-3.{s}"]] - w) < 0:
            n = -n
        return d, n

    def hand(self, s, fingers, palm, curl=15.0, thumb=10.0):
        d0, n0 = self.hand_rest(s)
        G = frame(fingers, palm) @ frame(d0, n0).T
        self.fix(f"wrist.{s}", G)
        # the forearm takes half of the wrist's roll, or the wrist pinches like a sweet wrapper
        low = self.G_of(f"lowerarm01.{s}")
        f = unit(low @ (self.b.at(f"wrist.{s}") - self.b.at(f"lowerarm01.{s}")))
        have, want = low @ n0, G @ n0
        have, want = unit(have - f * (have @ f)), unit(want - f * (want @ f))
        roll = np.degrees(np.arctan2(np.cross(have, want) @ f, have @ want))
        self.fix(f"lowerarm02.{s}", rot(f, roll * 0.55) @ low)
        for k in range(2, 6):
            for j in range(1, 4):
                name = f"finger{k}-{j}.{s}"
                i = self.b.bone[name]
                along = unit(self.b.tail[i] - self.b.head[i])
                extra = (k - 3) * 3.0 if curl > 25 else 0.0
                self.local[i] = rot(np.cross(along, n0), (curl + extra) * (1.0 if j > 1 else 0.7))
        across = unit(self.b.at(f"finger2-1.{s}") - self.b.tail[self.b.bone[f"finger1-3.{s}"]])
        for j in (1, 2, 3):
            i = self.b.bone[f"finger1-{j}.{s}"]
            along = unit(self.b.tail[i] - self.b.head[i])
            self.local[i] = rot(np.cross(along, across), thumb * (0.6 if j == 1 else 1.0))
        self.solve()

    def arm(self, s, wrist, pole, fingers, palm, curl=15.0, thumb=10.0):
        self.two_bone(self.limb("arm", s), self.arm_rest(s), np.asarray(wrist, float),
                      unit(np.asarray(pole, float)), FWD)
        self.hand(s, np.asarray(fingers, float), np.asarray(palm, float), curl, thumb)

    def arm_by_elbow(self, s, elbow, wrist, fingers, palm, curl=15.0, thumb=10.0):
        """The elbow rests on something: aim the upper arm at it, then the forearm at the wrist."""
        a = self.where(f"upperarm01.{s}")
        upper = np.asarray(elbow, float) - a
        rest = self.arm_rest(s)
        real = a + unit(upper) * np.linalg.norm(rest[1] - rest[0])
        self.segments(self.limb("arm", s), rest, upper, np.asarray(wrist, float) - real, FWD, FWD)
        self.hand(s, np.asarray(fingers, float), np.asarray(palm, float), curl, thumb)

    def leg(self, s, ankle, pole=(0, 0, -1), yaw=0.0, toe=0.0):
        self.two_bone(self.limb("leg", s), self.leg_rest(s), np.asarray(ankle, float),
                      unit(np.asarray(pole, float)), BACK)
        self.fix(f"foot.{s}", rot(Y, yaw) @ pitch(toe))
        self.solve()

    # skin

    def deform(self):
        """Dual quaternion blending, so elbows and shoulders keep their volume."""
        b = self.b
        T = self.H - np.einsum("nij,nj->ni", self.G, b.head)
        q = quaternions(self.G)
        dual = 0.5 * qmul(np.hstack([np.zeros((len(T), 1)), T]), q)
        qv, dv = q[b.wi], dual[b.wi]
        pivot = qv[np.arange(len(b.V)), b.ww.argmax(1)]
        sign = np.where((qv * pivot[:, None]).sum(2) < 0, -1.0, 1.0)
        w = (b.ww * sign)[:, :, None]
        real, du = (qv * w).sum(1), (dv * w).sum(1)
        size = np.linalg.norm(real, axis=1, keepdims=True)
        real, du = real / size, du / size
        r, v = real[:, :1], real[:, 1:]
        turned = b.V + 2 * np.cross(v, np.cross(v, b.V) + r * b.V)
        shift = 2 * (r * du[:, 1:] - du[:, :1] * v + np.cross(v, du[:, 1:]))
        return turned + shift


def quaternions(G):
    out = np.empty((len(G), 4))
    for i, m in enumerate(G):
        K = np.array([
            [m[0, 0] + m[1, 1] + m[2, 2], m[2, 1] - m[1, 2], m[0, 2] - m[2, 0], m[1, 0] - m[0, 1]],
            [m[2, 1] - m[1, 2], m[0, 0] - m[1, 1] - m[2, 2], m[0, 1] + m[1, 0], m[0, 2] + m[2, 0]],
            [m[0, 2] - m[2, 0], m[0, 1] + m[1, 0], m[1, 1] - m[0, 0] - m[2, 2], m[1, 2] + m[2, 1]],
            [m[1, 0] - m[0, 1], m[0, 2] + m[2, 0], m[1, 2] + m[2, 1], m[2, 2] - m[0, 0] - m[1, 1]]]) / 3
        out[i] = np.linalg.eigh(K)[1][:, -1]
    return out


def qmul(a, b):
    aw, ax, ay, az = a.T
    bw, bx, by, bz = b.T
    return np.array([aw * bw - ax * bx - ay * by - az * bz, aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx, aw * bz + ax * by - ay * bx + az * bw]).T


# props

def box(centre, ax, ay, az):
    """Box from its centre and three half-edge vectors."""
    v = np.array([centre + i * ax + j * ay + k * az for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)])
    quads = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    f = np.array([t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))])
    if np.cross(ax, ay) @ az < 0:
        f = f[:, ::-1]
    return v, f


def tube(a, b, radius, sides=12):
    d = unit(b - a)
    e = unit(np.cross(d, X if abs(d[0]) < 0.9 else Y))
    g = np.cross(d, e)
    ring = [e * np.cos(t) + g * np.sin(t) for t in np.linspace(0, 2 * np.pi, sides, endpoint=False)]
    v = np.array([a + radius * r for r in ring] + [b + radius * r for r in ring] + [a, b])
    f = []
    for i in range(sides):
        j = (i + 1) % sides
        f += [(i, j, sides + j), (i, sides + j, sides + i), (2 * sides, j, i),
              (2 * sides + 1, sides + i, sides + j)]
    return v, np.array(f)


def palm_of(p, s):
    """Centre of the palm, its finger direction and its normal, posed."""
    d0, n0 = p.hand_rest(s)
    G = p.G_of(f"wrist.{s}")
    mid = p.b.at(f"wrist.{s}") * 0.4 + p.b.at(f"finger3-1.{s}") * 0.6
    return p.point(f"wrist.{s}", mid), G @ d0, G @ n0


# poses

def surface(p, bones, y, band=0.04):
    """The posed skin and clothes near height y that belong to these bones."""
    V = p.deform()
    sel = np.isin(p.b.main, [p.b.bone[n] for n in bones]) & (np.abs(V[:, 1] - y) < band)
    return V[sel]


TORSO = ["spine01", "spine02", "spine03", "spine04", "spine05", "breast.L", "breast.R",
         "clavicle.L", "clavicle.R"]


def legs_standing(p, spread=0.02, forward=0.0):
    for s, side in (("L", -1), ("R", 1)):
        a = p.b.at(f"foot.{s}")
        p.leg(s, (a[0] + side * spread, a[1], a[2] + forward), yaw=-side * 6)


def sit(p, body, seat, ankle_z=None, spread=0.04):
    """Thighs near level on the seat, shins down, feet flat."""
    hip0, knee0, foot0 = p.leg_rest("R")
    thigh = np.linalg.norm(knee0 - hip0)
    # how far the back of the thigh lies behind the bone, measured on the resting mesh
    y = hip0[1] * 0.6 + knee0[1] * 0.4
    sel = np.isin(body.main, [body.bone["upperleg01.R"], body.bone["upperleg02.R"]]) & (np.abs(body.V[:, 1] - y) < .05)
    axis_z = hip0[2] * 0.6 + knee0[2] * 0.4
    under = body.V[sel, 2].max() - axis_z
    p.root = p.b.at("root") + np.array([0, seat + under * 0.9 - hip0[1], 0])
    p.solve()
    for s, side in (("L", -1), ("R", 1)):
        hip = p.where(f"upperleg01.{s}")
        ankle_y = p.b.at(f"foot.{s}")[1]
        x = hip[0] + side * spread
        z = hip[2] - thigh * 0.97 if ankle_z is None else ankle_z
        p.leg(s, (x, ankle_y, z), pole=(side * 0.08, 1.0, -0.6), yaw=-side * 5)


def desk_hands(p, s, x, z=-0.35, y=0.79, curl=22.0, turn=0.0):
    side = 1 if s == "R" else -1
    p.arm(s, (x, y, z), (side * 0.8, -0.5, 0.6), rot(Y, side * turn) @ np.array([0, -0.12, -1.0]),
          (side * -0.15, -1, 0), curl=curl, thumb=15)


def typing(p, body, spec, lean=10, nod=14, yaw=0.0):
    p.spine(bend=lean)
    sit(p, body, 0.47)
    p.neck(nod=nod, yaw=yaw)
    desk_hands(p, "L", -0.11, turn=6)
    desk_hands(p, "R", 0.12, curl=28, turn=6)
    return 0.47, []


def typing2(p, body, spec):
    return typing(p, body, spec, lean=5, nod=8, yaw=8)


def chin(p, body, spec):
    p.spine(bend=24, twist=4)
    sit(p, body, 0.47)
    p.neck(nod=-2, tilt=-8, yaw=-6)
    jaw = p.point("jaw", p.b.tail[p.b.bone["jaw"]])
    wrist = jaw + np.array([0.035, -0.085, -0.035])
    p.arm_by_elbow("R", (wrist[0] + 0.07, 0.775, wrist[2] - 0.03), wrist, (-0.25, 1, 0.3), (-0.2, 0.25, 1),
                   curl=48, thumb=5)
    p.arm("L", (-0.02, 0.785, -0.31), (-1, -0.2, 0.2), (1, -0.1, -0.35), (0, -1, 0), curl=15)
    return 0.47, []


def leanback(p, body, spec):
    p.turn("root", pitch(-8))
    p.spine(bend=-16)
    sit(p, body, 0.47, ankle_z=-0.62, spread=0.07)
    p.neck(nod=14, yaw=-10)
    desk_hands(p, "R", 0.17, z=-0.37, y=0.785, curl=25)
    hip = p.where("upperleg01.L")
    p.arm("L", (hip[0] - 0.02, hip[1] + 0.13, hip[2] - 0.14), (-1, -0.2, 0.5), (0.5, -0.3, -1),
          (0.2, -1, 0), curl=30)
    return 0.47, []


def writing(p, body, spec):
    p.spine(bend=16, twist=-6, side=2)
    sit(p, body, 0.47, spread=0.01)
    p.neck(nod=24, yaw=-6, tilt=5)
    desk_hands(p, "L", -0.15, z=-0.33, curl=6, turn=28)
    p.arm("R", (0.11, 0.80, -0.32), (0.8, -0.4, 0.5), (-0.4, -0.2, -0.9), (-1, -0.35, 0.1), curl=50, thumb=25)
    c, d, n = palm_of(p, "R")
    tip = c + d * 0.07 + n * 0.035
    tip[1] = 0.762
    top = tip + unit(np.array([0.35, 0.75, 0.55])) * 0.15
    return 0.47, [(tube(tip, top, 0.0045, 6), (30, 36, 60), SHOE)]


def thigh_top(p, s, along):
    hip, knee = p.where(f"upperleg01.{s}"), p.where(f"lowerleg01.{s}")
    at = hip + (knee - hip) * along
    return at + np.array([0, 0.095, 0])


def sofa_relaxed(p, body, spec):
    p.turn("root", pitch(-12))
    p.spine(bend=-6)
    sit(p, body, 0.42, ankle_z=-0.55, spread=0.06)
    p.neck(nod=12, yaw=16)
    for s, side in (("L", -1), ("R", 1)):
        at = thigh_top(p, s, 0.45 if s == "R" else 0.3)
        p.arm(s, at + (side * -0.01, 0.0, 0.0), (side, -0.1, 0.5), (side * -0.35, -0.15, -1), (0, -1, 0), curl=20)
    return 0.42, []


def sofa_phone(p, body, spec):
    p.turn("root", pitch(-14))
    p.spine(bend=-2)
    sit(p, body, 0.42, ankle_z=-0.52, spread=-0.01)
    p.neck(nod=34, yaw=4, tilt=4)
    chest = p.where("spine02")
    c = np.array([0.02, chest[1] - 0.05, chest[2] - 0.32])
    up = unit(np.array([0, 0.75, -0.66]))
    face = unit(np.cross(X, up))
    if face[2] < 0:
        face = -face
    for s, side in (("L", -1), ("R", 1)):
        wrist = c + np.array([side * 0.07, -0.075, 0.035])
        p.arm(s, wrist, (side, -0.7, 0.2), (side * -0.45, 0.85, -0.3), (side * -0.9, 0.2, -0.3),
              curl=32, thumb=20)
    a, _, _ = palm_of(p, "L")
    b, _, _ = palm_of(p, "R")
    mid = (a + b) / 2 + up * 0.02
    return 0.42, [(box(mid, X * 0.036, up * 0.074, face * 0.005), (28, 30, 36), SHOE)]


def crossed(p, body, spec):
    p.spine(bend=-3)
    legs_standing(p, spread=0.03)
    p.neck(nod=2, yaw=-12)
    y = p.where("spine02")[1] - 0.05
    front = surface(p, TORSO, y)[:, 2].min()
    half = np.abs(p.where("upperarm01.R")[0])
    p.arm("R", (-half * 0.55, y - 0.01, front - 0.02), (1, -0.9, -0.05), (-1, 0.05, 0.35), (0.1, 0.1, 1),
          curl=30)
    p.arm("L", (half * 0.55, y + 0.035, front - 0.055), (-1, -0.9, -0.15), (1, 0.1, 0.4), (-0.1, -0.15, 1),
          curl=25)
    return 0, []


def hang(p, s, out=0.0, back=0.0, forward=0.0, curl=22):
    """An arm at rest beside the thigh, just clear of the hips."""
    side = 1 if s == "R" else -1
    hip = p.where(f"upperleg01.{s}")
    wide = np.abs(surface(p, TORSO + ["root", "pelvis.L", "pelvis.R", "upperleg01.L", "upperleg01.R"],
                          hip[1])[:, 0]).max()
    wrist = (side * (wide + 0.045 + out), hip[1] + 0.02, hip[2] + back - forward)
    p.arm(s, wrist, (side * 0.4, 0, 1), (side * -0.04, -1, -0.12), (-side, 0, 0.15), curl=curl)


def looking(p, body, spec):
    p.spine(bend=3, twist=5)
    legs_standing(p, spread=0.015)
    p.neck(nod=-3, yaw=14)
    hang(p, "L")
    hang(p, "R", forward=0.02)
    return 0, []


def phone_ear(p, body, spec):
    p.spine(bend=0, twist=-4, side=-2)
    legs_standing(p, spread=0.04)
    p.neck(nod=4, tilt=-9, yaw=6)
    ear = p.point("head", p.b.at("head") + np.array([0.08, 0.035, 0.005]))
    wrist = ear + np.array([0.04, -0.11, -0.035])
    p.arm("R", wrist, (0.6, -1, -0.35), (-0.15, 0.95, 0.35), (-1, 0, 0.1), curl=35, thumb=15)
    hang(p, "L", curl=28)
    c, d, n = palm_of(p, "R")
    up = unit(ear + np.array([0.012, 0.01, 0]) - (c - d * 0.03))
    face = unit(np.cross(up, Z))
    mid = ear + X * 0.022 - up * 0.035 + Z * -0.012
    return 0, [(box(mid, np.cross(up, face) * 0.035, up * 0.074, face * 0.005), (28, 30, 36), SHOE)]


def cup(p, body, spec):
    p.spine(bend=-2, twist=6, side=2)
    legs_standing(p, spread=0.0)
    p.neck(nod=8, yaw=-14)
    y = p.where("spine03")[1] + 0.02
    front = surface(p, TORSO, y)[:, 2].min()
    p.arm("R", (0.15, y - 0.03, front - 0.06), (0.8, -0.8, 0.4), (-0.55, 0.1, -0.85), (-0.85, 0, 0.55),
          curl=42, thumb=20)
    hang(p, "L")
    c, d, n = palm_of(p, "R")
    axis = c + n * 0.052 + d * 0.012
    mug = tube(axis - Y * 0.045, axis + Y * 0.055, 0.038, 14)
    return 0, [(mug, (178, 170, 158), SHOE)]


def shelf(p, body, spec):
    p.spine(bend=-6, twist=8, side=-4)
    legs_standing(p, spread=0.02)
    p.neck(nod=-22, yaw=-8)
    p.turn("clavicle.R", rot(Z, 14))
    p.solve()
    s = p.where("upperarm01.R")
    p.arm("R", (s[0] - 0.02, 1.665, -0.36), (1, -0.3, 0.3), (-0.05, 0.4, -0.9), (-0.2, -0.9, -0.4), curl=18)
    hang(p, "L", out=0.02, back=0.02)
    return 0, []


def walking(p, body, spec):
    p.root = p.b.at("root") + np.array([0, -0.045, 0])
    p.turn("root", rot(Y, 5))
    p.spine(bend=4, twist=-10)
    p.neck(nod=3, yaw=5)
    hl, hr = p.where("upperleg01.L"), p.where("upperleg01.R")
    ay = p.b.at("foot.L")[1]
    p.leg("L", (hl[0], ay + 0.035, hl[2] - 0.34), yaw=3, toe=-16)
    p.leg("R", (hr[0], ay + 0.13, hr[2] + 0.36), yaw=-5, toe=34)
    for s, side, z, y in (("R", 1, -0.24, 0.1), ("L", -1, 0.17, 0.05)):
        hip = p.where(f"upperleg01.{s}")
        sh = p.where(f"upperarm01.{s}")
        p.arm(s, (sh[0] + side * 0.07, hip[1] + y, hip[2] + z), (side * 0.3, 0, 1),
              (0, -1, z * 0.9), (-side, 0, 0), curl=30)
    return 0, []


def counter(p, body, spec):
    p.root = p.b.at("root") + np.array([0, -0.02, 0.0])
    p.turn("root", pitch(8))
    p.spine(bend=20)
    p.neck(nod=-18, yaw=10)
    for s, side in (("L", -1), ("R", 1)):
        a = p.b.at(f"foot.{s}")
        p.leg(s, (a[0] + side * 0.03, a[1], a[2] + (0.1 if s == "L" else 0.02)), yaw=-side * 7)
    for s, side in (("L", -1), ("R", 1)):
        sh = p.where(f"upperarm01.{s}")
        p.arm(s, (side * 0.24, 0.93, min(sh[2] - 0.2, -0.38)), (side * 0.7, 0.1, 0.8),
              (side * -0.15, -0.12, -1), (0, -1, 0), curl=10, thumb=5)
    return 0, []


POSES = {f.__name__: f for f in (typing, typing2, chin, leanback, writing, sofa_relaxed, sofa_phone,
                                 crossed, looking, phone_ear, cup, shelf, walking, counter)}


def figure(raw, spec):
    body = Body(raw, spec)
    p = Pose(body)
    seat, props = POSES[spec["pose"]](p, body, spec)
    V = p.deform()
    # origin under the middle of the hips
    hips = (p.where("upperleg01.L") + p.where("upperleg01.R")) / 2
    shift = np.array([hips[0], 0, hips[2]])
    if seat == 0:
        shift[1] = V[:, 1].min()
    else:
        legs = [i for n, i in body.bone.items() if n.startswith(("upperleg", "pelvis", "spine05", "root"))]
        # soft tissue gives way on the seat; shoes stay on the floor
        flat = np.isin(body.main, legs) & (V[:, 1] < seat) & (V[:, 1] > seat - 0.12)
        V[flat, 1] = seat - (seat - V[flat, 1]) * 0.15
        V[:, 1] = np.maximum(V[:, 1], 0)
    V = V - shift
    F, C, M = body.F, body.C, body.M
    for (pv, pf), colour, mat in props:
        F = np.vstack([F, pf + len(V)])
        V = np.vstack([V, pv - shift])
        C = np.vstack([C, np.tile(linear(np.array(colour) / 255), (len(pf), 1))])
        M = np.concatenate([M, np.full(len(pf), mat)])
    return V.astype(np.float32), F.astype(np.int32), np.clip(C, 0, 1).astype(np.float32), M.astype(np.uint8), seat


def main(raw_dir, out_file):
    data, names, seats = {}, [], []
    for i, spec in enumerate(FIGURES):
        path = os.path.join(raw_dir, f"raw{i:02d}.npz")
        with np.load(path) as raw:
            V, F, C, M, seat = figure(raw, spec)
        data.update({f"V{i}": V, f"F{i}": F, f"C{i}": C, f"M{i}": M})
        names.append(spec["name"])
        seats.append(seat)
        print(f"{i:2d} {spec['name']:20s} {len(F):6d} triangles {len(V):6d} vertices "
              f"y {V[:, 1].min():.3f}..{V[:, 1].max():.3f} z {V[:, 2].min():.2f}..{V[:, 2].max():.2f}")
    np.savez_compressed(out_file, names=np.array(names), seat=np.array(seats, np.float32), **data)
    print(out_file, os.path.getsize(out_file), "bytes")


if __name__ == "__main__":
    main(sys.argv[-2], sys.argv[-1])
