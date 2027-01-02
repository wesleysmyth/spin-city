"""Half-edge collapse by quadric error. Vertices are only removed, never moved, so every
survivor keeps its own skin weights."""
import heapq

import numpy as np


def thin(V, F, target, importance):
    """V (nv,3), F (nf,3), importance (nv,) >= 1. Returns the surviving faces (indices into V)."""
    if len(F) <= target:
        return F.copy()
    P = V.tolist()
    faces = [list(map(int, f)) for f in F]
    alive = [True] * len(faces)
    around = [set() for _ in P]
    for i, f in enumerate(faces):
        for v in f:
            around[v].add(i)

    tri = V[F]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    area = np.linalg.norm(n, axis=1)
    n = n / np.maximum(area, 1e-12)[:, None]
    plane = np.hstack([n, -(n * tri[:, 0]).sum(1, keepdims=True)])
    K = plane[:, :, None] * plane[:, None, :] * (area / 2)[:, None, None]
    Q = np.zeros((len(V), 4, 4))
    for k in range(3):
        np.add.at(Q, F[:, k], K)

    # open edges get a wall standing on them, so hems, collars and hair ends keep their line
    edges = {}
    for i, f in enumerate(faces):
        for k in range(3):
            a, b = f[k], f[(k + 1) % 3]
            edges.setdefault((min(a, b), max(a, b)), []).append(i)
    for (a, b), fs in edges.items():
        if len(fs) == 1:
            e = V[b] - V[a]
            m = np.cross(e, n[fs[0]])
            length = np.linalg.norm(m)
            if length < 1e-12:
                continue
            m /= length
            p = np.append(m, -m @ V[a])
            wall = np.outer(p, p) * (e @ e) * 4.0
            Q[a] += wall
            Q[b] += wall

    stamp = [0] * len(P)
    heap = []

    def push(u, v):
        h = np.array((*P[v], 1.0))
        cost = float(h @ (Q[u] + Q[v]) @ h)
        d2 = sum((P[u][k] - P[v][k]) ** 2 for k in range(3))
        heapq.heappush(heap, ((cost + 1e-7 * d2) * importance[u] + 1e-13 * d2, u, v, stamp[u], stamp[v]))

    for a, b in edges:
        push(a, b)
        push(b, a)

    def normal(a, b, c):
        ux, uy, uz = (P[b][k] - P[a][k] for k in range(3))
        vx, vy, vz = (P[c][k] - P[a][k] for k in range(3))
        return (uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)

    def flips(u, v, shared):
        for i in around[u] - shared:
            f = faces[i]
            old = normal(*f)
            new = normal(*[v if x == u else x for x in f])
            dot = sum(a * b for a, b in zip(old, new))
            size = (sum(a * a for a in old) * sum(b * b for b in new)) ** 0.5
            if size < 1e-18 or dot < 0.25 * size:
                return True
        return False

    count = len(faces)
    while heap and count > target:
        _, u, v, su, sv = heapq.heappop(heap)
        if su != stamp[u] or sv != stamp[v] or not around[u]:
            continue
        shared = around[u] & around[v]
        if not shared or flips(u, v, shared):
            continue
        # link condition: collapsing must not pinch the surface
        nu = {x for i in around[u] for x in faces[i]} - {u, v}
        nv = {x for i in around[v] for x in faces[i]} - {u, v}
        thirds = {x for i in shared for x in faces[i]} - {u, v}
        if (nu & nv) - thirds:
            continue
        for i in shared:
            alive[i] = False
            count -= 1
            for x in faces[i]:
                if x != u:
                    around[x].discard(i)
        for i in around[u] - shared:
            faces[i] = [v if x == u else x for x in faces[i]]
            around[v].add(i)
        around[u] = set()
        Q[v] += Q[u]
        stamp[u] += 1
        stamp[v] += 1
        for x in {x for i in around[v] for x in faces[i]} - {v}:
            push(v, x)
            push(x, v)
    return np.array([f for f, a in zip(faces, alive) if a], np.int64)
