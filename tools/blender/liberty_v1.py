"""HOLIDAY-01 (Claude Opus 5.6, 2026-12-24): the Statue of Liberty after Bartholdi's original, sculpted from nothing.

  blender -b --factory-startup -P tools/blender/liberty_v1.py -- <outdir>

Everything is in metres of the real statue (heel z = 0, front = -y, the tablet on +x): 46.05 m to the tip of the flame, 33.9 m to the top of the
head, a tablet of 7.19 x 4.14 x 0.61 m, seven rays, twenty-five windows in the crown, Hunt's granite pedestal below. Proportions were read off
photographs by eye; no mesh, scan or image of the statue is used. Forms are signed distance fields meshed with OpenVDB at high resolution, cut
down to the budget of the shelf, and the lost detail is baked into one normal map and one colour map.
"""
import bpy, bmesh, sys, math, os, json
import numpy as np
import openvdb as vdb
from mathutils import Vector as V, Matrix

OUT = sys.argv[sys.argv.index('--') + 1]
FAST = 'fast' in sys.argv
LOOK = 'look' in sys.argv
ONLY = next((a[5:].split(',') for a in sys.argv if a.startswith('only:')), None)     # with look: just these parts
SIZE = 1024 if FAST else 2048
TAU = math.tau
F32 = np.float32


# ---------- fields ----------
def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def pleat(t, sharp=.62):
    """cloth: round crests, sharp valleys; 0..1"""
    return (np.sin(np.pi * t) ** 2 + .012) ** (sharp / 2)     # the floor keeps valleys wide enough to mesh


def lattice(seed):
    return np.random.default_rng(seed).random((32, 32, 32)).astype(F32)


LAT = lattice(7)


def noise(x, y, z):
    """value noise, -1..1"""
    out = 0
    xi, yi, zi = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32), np.floor(z).astype(np.int32)
    fx, fy, fz = x - xi, y - yi, z - zi
    fx, fy, fz = [f * f * (3 - 2 * f) for f in (fx, fy, fz)]
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (fx if dx else 1 - fx) * (fy if dy else 1 - fy) * (fz if dz else 1 - fz)
                out = out + w * LAT[(xi + dx) & 31, (yi + dy) & 31, (zi + dz) & 31]
    return out * 2 - 1


def curve(tab, z, col):
    """smooth table lookup"""
    zs = np.array([r[0] for r in tab], float)
    vs = np.array([r[col] for r in tab], float)
    fine = np.linspace(zs[0], zs[-1], 400)
    lin = np.interp(fine, zs, vs)
    k = np.hanning(33)
    pad = np.pad(lin, 16, mode='edge')
    return np.interp(z, fine, np.convolve(pad, k / k.sum(), 'valid')).astype(F32)


def smooth_path(P, rad, per=3):
    """Catmull-Rom through the given points"""
    if len(P) < 3:
        return P, rad
    q, w = [], []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(len(P) - 1, i + 2)]
        for j in range(per):
            t = j / per
            q.append(.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
            w.append(rad[i] + (rad[i + 1] - rad[i]) * (t * t * (3 - 2 * t)))
    return q + [P[-1]], w + [rad[-1]]


class Vol:
    def __init__(self, lo, hi, h):
        self.lo, self.h = np.array(lo, float), h
        self.n = np.ceil((np.array(hi, float) - self.lo) / h).astype(int) + 1
        self.ax = [(self.lo[i] + h * np.arange(self.n[i])).astype(F32) for i in range(3)]
        self.d = np.full(self.n, 9, F32)

    def box(self, lo=None, hi=None):
        s = []
        for i in range(3):
            a = 0 if lo is None else max(0, int((lo[i] - self.lo[i]) / self.h))
            b = self.n[i] if hi is None else min(self.n[i], int((hi[i] - self.lo[i]) / self.h) + 2)
            s.append(slice(a, max(a + 1, b)))
        s = tuple(s)
        return s, np.meshgrid(*[self.ax[i][s[i]] for i in range(3)], indexing='ij')

    def add(self, s, d, k=0):
        self.d[s] = smin(self.d[s], d.astype(F32), k)

    def cut(self, s, d, k=0):
        self.d[s] = smax(self.d[s], -d.astype(F32), k)

    def ball(self, c, r, k=0, R=None, cut=False, wave=None):
        c, r = V(c), np.array(r if hasattr(r, '__len__') else (r,) * 3, float)
        m = max(r) + max(k, 0) + .3
        s, (x, y, z) = self.box([q - m for q in c], [q + m for q in c])
        p = [x - c.x, y - c.y, z - c.z]
        if R is not None:
            M = R.transposed()
            p = [M[i][0] * p[0] + M[i][1] * p[1] + M[i][2] * p[2] for i in range(3)]
        k0 = np.sqrt(sum((p[i] / r[i]) ** 2 for i in range(3)))
        k1 = np.sqrt(sum((p[i] / r[i] ** 2) ** 2 for i in range(3)))
        d = k0 * (k0 - 1) / np.maximum(k1, 1e-5)
        if wave:
            d = d - wave(*p)
        (self.cut if cut else self.add)(s, d, k)

    def tube(self, pts, rad, k=0, wave=None, cut=False, up=(0, 0, 1)):
        """a chain of tapered capsules; wave(t 0..1, angle, length along) lifts the surface"""
        P = [V(p) for p in pts]
        rad = list(rad) if hasattr(rad, '__len__') else [rad] * len(P)
        P, rad = smooth_path(P, rad)
        m = max(rad) + k + .6
        s, (x, y, z) = self.box([min(p[i] for p in P) - m for i in range(3)], [max(p[i] for p in P) + m for i in range(3)])
        best = np.full(x.shape, 99, F32)
        T = np.zeros_like(best)
        A = np.zeros_like(best)
        total = sum((b - a).length for a, b in zip(P, P[1:]))
        run = 0
        n = None
        for i, (a, b) in enumerate(zip(P, P[1:])):
            ab = b - a
            L = ab.length
            t = np.clip(((x - a.x) * ab.x + (y - a.y) * ab.y + (z - a.z) * ab.z) / (L * L), 0, 1)
            qx, qy, qz = x - a.x - t * ab.x, y - a.y - t * ab.y, z - a.z - t * ab.z
            q = np.sqrt(qx * qx + qy * qy + qz * qz)
            d = q - (rad[i] + (rad[i + 1] - rad[i]) * t)
            hit = d < best
            best = np.where(hit, d, best)
            if wave:
                w = ab.normalized()
                n = (V(up) - w * V(up).dot(w)).normalized() if n is None else (n - w * n.dot(w)).normalized()
                e = w.cross(n)
                T = np.where(hit, run + t * L, T)
                A = np.where(hit, np.arctan2(qx * e.x + qy * e.y + qz * e.z, qx * n.x + qy * n.y + qz * n.z), A)
            run += L
        if wave:
            best = best - wave(T / total, A, T)
        (self.cut if cut else self.add)(s, best, k)

    def slab(self, c, half, R=None, r=.05, k=0, cut=False):
        c, half = V(c), np.array(half, float)
        m = float(np.linalg.norm(half)) + k + .2
        s, (x, y, z) = self.box([q - m for q in c], [q + m for q in c])
        p = [x - c.x, y - c.y, z - c.z]
        if R is not None:
            M = R.transposed()
            p = [M[i][0] * p[0] + M[i][1] * p[1] + M[i][2] * p[2] for i in range(3)]
        q = [np.abs(p[i]) - half[i] + r for i in range(3)]
        d = np.sqrt(sum(np.maximum(a, 0) ** 2 for a in q)) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
        (self.cut if cut else self.add)(s, d, k)

    def mesh(self, name):
        g = vdb.FloatGrid(1.0)
        b = self.h * 3
        g.copyFromArray(np.clip(self.d, -b, b))
        pts, quads = g.convertToQuads(isovalue=0.0)
        pts = pts * self.h + self.lo
        me = bpy.data.meshes.new(name)
        me.from_pydata(pts.tolist(), [], quads[:, ::-1].tolist())
        me.update()
        # keep the pieces that matter: specks of a few voxels are noise
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        bm = bmesh.new()
        bm.from_mesh(me)
        seen, drop = set(), []
        for v in bm.verts:
            if v.index in seen:
                continue
            isle, stack = [], [v]
            seen.add(v.index)
            while stack:
                q = stack.pop()
                isle.append(q)
                for e in q.link_edges:
                    o = e.other_vert(q)
                    if o.index not in seen:
                        seen.add(o.index)
                        stack.append(o)
            if len(isle) < 400:
                drop += isle
        if drop:
            bmesh.ops.delete(bm, geom=drop, context='VERTS')
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.shade_smooth()
        return ob


def rot(x=0, y=0, z=0):
    return Matrix.Rotation(z, 3, 'Z') @ Matrix.Rotation(y, 3, 'Y') @ Matrix.Rotation(x, 3, 'X')


def basis(x, y, z):
    return Matrix((x, y, z)).transposed()


# ---------- the robe ----------
#        z    cx    cy    half width, half depth of the body under the cloak
TAB = [(0, .10, .75, 5.05, 4.85), (3, .15, .60, 4.80, 4.45), (6.5, .30, .45, 4.60, 4.10), (10, .50, .30, 4.45, 3.80), (13.5, .40, .20, 4.25, 3.60), (17, .30, .10, 4.00, 3.45),
       (20, .20, .10, 3.75, 3.35), (22.5, .15, .10, 3.75, 3.30), (24.5, .20, .15, 3.65, 2.95), (26, .25, .20, 3.10, 2.45), (27.2, .25, .25, 2.10, 1.95), (28.2, .22, .25, 1.40, 1.45), (29, .2, .25, 1.2, 1.25)]
SHOULDER = (2.55, 27.0)      # where the cloak is gathered, over her left shoulder
ARM_AT = (-3.3, 27.6)        # the raised arm pulls the tunic


def neckline(x):
    return 27.35 + (x - 2.3) * 1.04


def robe():
    h = .115 if FAST else .072
    v = Vol((-7.6, -6.6, -.1), (8.6, 7.4, 29.2), h)
    s, (x, y, z) = v.box()
    cx, cy, a, b = [curve(TAB, z, i) for i in (1, 2, 3, 4)]
    px, py = x - cx, y - cy
    th = np.arctan2(px, -py)                       # 0 front, + towards the tablet
    rho = np.sqrt(px * px + py * py)
    ell = 1 / np.sqrt((np.sin(th) / a) ** 2 + (np.cos(th) / b) ** 2)
    n1 = noise(x * .32 + 3, y * .32, z * .16)
    n2 = noise(x * .9, y * .9 + 7, z * .35)

    # body forms that press through the cloth
    form = np.zeros_like(x)

    def bump(tc, zc, wt, wz, amp):
        nonlocal form
        dt = (th - tc + np.pi) % TAU - np.pi
        form = form + amp * np.exp(-(dt / wt) ** 2 - ((z - zc) / wz) ** 2)
    bump(-.52, 23.2, .33, 1.35, .62)
    bump(.62, 23.1, .33, 1.35, .55)
    bump(-.48, 11.0, .34, 3.4, .62)                # her right knee, stepping
    bump(-.35, 16.0, .55, 3.0, .28)
    bump(.75, 14.5, .40, 4.5, .26)                 # the hip that carries the weight
    bump(-2.35, 1.0, .42, 4.8, 1.25)               # cloth dragged by the trailing foot
    bump(-1.35, 1.0, .40, 3.5, .45)
    bump(1.45, 1.0, .5, 3.0, .35)
    bump(3.05, 21.0, .5, 3.5, -.25)
    base = ell + form

    # tunic: long upright pleats to the ground, finer over the breast
    sway = .55 * np.sin(z * .19 + th * 1.3) + .35 * n1
    low = pleat(th * 5.1 + sway + .25 * np.sin(th * 3), .55)
    fine = pleat(th * 11.7 + 1.7 * sway + .5 * n2, .7)
    deep = 1 - step(9, 15, z)
    skirt = deep * (.52 * low + .17 * fine) * (1 + .35 * (1 - step(0, 5, z)))
    pull = np.arctan2(z - ARM_AT[1], x - ARM_AT[0])
    away = np.hypot(z - ARM_AT[1], x - ARM_AT[0])
    chest = step(15, 18, z) * (.26 * pleat(pull * 5.2 + .30 * n1 + .05 * away, .6) * step(.5, 3, away) + .07 * pleat(pull * 13 + n2, .8)) * (1 - step(27.2, 28.2, z))
    tunic = base + skirt + chest
    d = (rho - tunic) * .72
    d = np.maximum(d, -(z - .02))
    d = np.maximum(d, (z - 28.0) * .8)
    v.add(s, d)

    # cloak: folds radiate from the left shoulder, front and back
    sf = th * 4.1
    front = np.arctan2(SHOULDER[0] - sf, np.maximum(SHOULDER[1] - z, .05))
    df = np.hypot(SHOULDER[0] - sf, SHOULDER[1] - z)
    tb = np.where(th < 0, th + TAU, th)
    sb = (tb - 2.45) * 4.1                         # behind the shoulder
    back = np.arctan2(sb, np.maximum(SHOULDER[1] - z, .05))
    db = np.hypot(sb, SHOULDER[1] - z)
    wb = step(1.15, 1.75, tb) * (1 - step(TAU - 2.15, TAU - 1.75, tb))
    calm = 1 - .50 * np.exp(-((th + .15) / .55) ** 2 - ((z - 14.5) / 4.0) ** 2)       # the smooth sheet over the thigh
    warp = .34 * n1 + .10 * n2
    ff = pleat(front * 3.45 + warp + .018 * df, .58) * .50 * step(.4, 4.5, df) * calm + pleat(front * 8.6 + 2 * warp, .75) * .10 * calm
    fb = pleat(back * 3.2 + warp + .3, .55) * .56 * step(.4, 4.5, db) + pleat(back * 9.1 + 2 * warp, .75) * .13
    fold = ff * (1 - wb) + fb * wb
    # the thick rolled edge that crosses the breast
    under = neckline(x) - z
    reach = np.abs(x - SHOULDER[0]) + .8
    roll = pleat(under / (.42 + .175 * reach) + .22 * n1, .5) * step(.9, 3.0, reach) * np.exp(-np.maximum(under, 0) / (1.3 + .45 * reach)) * (.40 + .095 * reach)
    # hanging side below the left arm
    side = np.exp(-((th - 1.65) / .62) ** 2)
    hang = side * step(3, 7, z) * (1 - step(17, 21, z)) * .55 * pleat(th * 3.4 + .25 * n1 + .04 * z, .5)
    thick = .34

    hem = np.interp(th, [-3.142, -2.7, -2.2, -1.55, -1.15, -.75, -.45, -.10, .22, .42, .52, .62, .80, 1.02, 1.20, 1.34, 1.55, 1.70, 1.92, 2.10, 2.40, 2.75, 3.142],
                    [5.2, 4.4, 3.2, 2.0, 1.9, 2.7, 3.5, 4.5, 5.0, 5.7, 7.6, 8.4, 9.0, 9.7, 8.1, 10.8, 9.0, 11.6, 7.4, 9.3, 6.0, 6.6, 5.2]).astype(F32)
    hem = hem - .55 * fold + .18 * n2
    curl = .34 * np.exp(-((z - hem) / .75) ** 2)
    r1 = base + thick + fold + roll * (under > -.5) + hang + curl
    d1 = (rho - r1) * .70
    d1 = smax(d1, (hem - z) * .72, .10)
    d1 = smax(d1, -(under + .30 * pleat(x * .55 + n1, .8)) * .70, .14)
    v.add(s, d1)

    # second fall of the cloak: its edge climbs from the right hip to the waist
    hem2 = np.interp(x, [-5.6, -4.6, -3.4, -2.2, -1.0, .1, 1.0, 1.55, 1.75, 1.95], [8.0, 8.5, 9.3, 10.4, 11.9, 13.5, 15.0, 16.2, 16.6, 17.0]).astype(F32)
    rear = step(.3, 2.2, y - cy)
    hem2 = hem2 + rear * 2.2 - .30 * fold
    curl2 = .28 * np.exp(-((z - hem2) / .6) ** 2)
    r2 = r1 - .06 + (.36 + curl2) * (1 - step(.7, 2.3, x)) + .10 * (1 - step(.7, 2.3, x)) * pleat(front * 6.3 + .5 + warp, .7) * (1 - wb)
    d2 = (rho - r2) * .70
    d2 = smax(d2, (hem2 - z) * .30, .06)
    d2 = smax(d2, -(under - .55) * .70, .2)
    v.add(s, d2)

    # the heavy loop under the raised arm, and the bunch at the waist
    wv = lambda t, a, l: .20 * pleat(a * 1.6 + l * .10, .55) - .08
    v.tube([(1.9, -1.9, 26.6), (.2, -2.9, 24.7), (-1.9, -3.1, 22.4), (-3.7, -2.0, 20.6), (-4.55, .1, 19.4), (-4.1, 2.0, 20.2), (-2.4, 3.2, 22.0), (0, 3.3, 24.3), (2.0, 2.0, 26.4)], [.42, .52, .62, .76, .86, .76, .64, .52, .42], .45, wv)

    # sleeve of the raised arm, slipped down to the shoulder
    ring = lambda t, a, l: .40 * pleat(l * .70 + .62 * np.cos(a - 2.9) + .22 * np.sin(a * 2 + l), .52) * step(0, .2, t) + .10 * pleat(l * 1.8 + 1.2 * np.cos(a - 2.7) + .3 * np.sin(a * 3), .8) - .12
    v.tube([(-1.7, .25, 23.8), (-2.7, .15, 26.0), (-3.55, .05, 28.3), (-4.05, 0, 30.7)], [2.0, 2.05, 1.80, 1.46], .55, ring, up=(0, -1, 0))
    v.tube([(-3.2, .2, 23.6), (-4.4, .15, 26.2), (-5.05, .05, 28.6), (-4.7, 0, 30.4)], [.85, 1.05, .95, .55], .55, ring, up=(0, -1, 0))
    v.tube([(-3.9, .5, 21.6), (-4.35, .5, 23.8), (-4.6, .35, 26.0)], [.45, .75, .80], .5, ring, up=(0, -1, 0))
    # the mouth of the sleeve hangs low on the outside, and the arm comes out of it
    s2, (x2, y2, z2) = v.box((-7.6, -3.4, 27.6), (-1.0, 3.4, 29.2))
    v.cut(s2, (29.55 + (x2 + 3.6) * .62 + .16 * np.sin(x2 * 4.1 + y2 * 1.7) - z2) * .85, .28)
    v.tube([(-4.0, 0, 27.6), (-4.15, 0, 29.6), (-4.5, 0, 32.6)], [1.05, 1.24, 1.3], .10, cut=True)

    # left arm under the cloak, the wide sleeve hanging from it
    ring2 = lambda t, a, l: .30 * pleat(l * .58 + .75 * np.cos(a - .3) + .25 * np.sin(a * 2 + l * .7), .52) + .07 * pleat(l * 1.5 + 1.4 * np.cos(a) + .4 * np.sin(a * 3), .8) - .10
    v.tube([(2.6, .35, 25.2), (3.9, .75, 23.4), (5.0, 1.15, 20.6), (5.55, .95, 18.4)], [1.55, 1.60, 1.52, 1.45], .7, ring2, up=(0, -1, 0))
    v.tube([(5.55, 1.05, 18.0), (6.0, .1, 18.4), (6.35, -.75, 19.0)], [1.45, 1.35, 1.12], .5, ring2)
    v.tube([(5.5, 1.3, 17.2), (5.6, .4, 16.5), (5.75, -.5, 17.2)], [.95, .95, .55], .6, ring2)
    v.tube([(6.25, -.65, 18.95), (7.0, -2.4, 20.2)], [.80, .74], .02, cut=True)
    v.tube([(4.6, 1.8, 18.6), (4.9, 1.6, 14.5), (5.1, 1.3, 11.2)], [.8, .75, .55], .9, wv)

    # knot of the cloak on the shoulder, collar of the tunic
    v.ball((2.35, -.95, 26.95), (.95, .75, .62), .45)
    v.tube([(2.35, -1.2, 27.1), (2.75, -.2, 27.75), (2.75, .9, 27.6), (2.4, 1.8, 26.9)], [.50, .56, .56, .45], .40, lambda t, a, l: .10 * pleat(a * 6 / TAU + .1 * l, .6))
    v.tube([(-1.5, .6, 27.75), (-1.25, -.75, 27.35), (-.3, -1.55, 26.95), (.8, -1.55, 26.95), (1.75, -.75, 27.4), (1.85, .7, 27.8), (.2, 1.75, 28.1), (-1.5, .6, 27.75)], .22, .22, lambda t, a, l: .05 * pleat(a * 1.2 + l * .7))
    # the hem lifts over the heel of the trailing foot
    v.ball((-4.35, 5.75, .35), (1.30, 1.55, 2.25), .30, rot(z=.45), cut=True)
    return v


def feet():
    v = Vol((-6.8, -6.9, -.05), (4.6, 7.2, 3.2), .055 if not FAST else .09)

    def foot(at, R, heel):
        M = lambda p: V(at) + R @ V(p)
        v.tube([M((0, 1.6, heel)), M((0, .2, .62 + heel * .55)), M((0, -1.2, .42))], [.62, .62, .52], .3)
        v.slab(M((0, -.15 if heel < .3 else -.9, .13)), (.80, 2.1 if heel < .3 else 1.1, .13), R, .10, .02)
        for i, (x, l, r) in enumerate(((-.50, 2.15, .27), (-.17, 2.10, .21), (.12, 1.98, .19), (.38, 1.82, .175), (.60, 1.62, .16))):
            x = x if at[0] > 0 else -x
            v.tube([M((x * .8, -1.05, .48)), M((x, -l + .35, .46)), M((x, -l, .34))], [r * 1.05, r, r * .9], .07)
        for y in (-.75, -.1):
            v.tube([M((-.62, y, .35)), M((-.35, y - .05, .86 + heel * .2)), M((.35, y - .05, .86 + heel * .2)), M((.62, y, .35))], .09, .04)
    foot((1.55, -4.0, 0), rot(z=.16), .1)
    foot((-3.75, 3.95, 0), rot(z=-.30), 1.55)
    # broken shackle and chain
    def link(c, u, w, r=.36, t=.10):
        c, u, w = V(c), V(u).normalized(), V(w).normalized()
        v.tube([c + u * math.cos(TAU * i / 14) * r * 1.45 + w * math.sin(TAU * i / 14) * r for i in range(15)], t)
    for i in range(6):
        p = V((-1.0 - i * .72, -5.05 + .10 * math.sin(i * 1.7), .16 + .14 * (i % 2)))
        link(p, (1, .15 * math.sin(i), 0), (0, 1, .1) if i % 2 else (0, .35, 1), .31, .095)
    for i in range(3):
        link((.35 + i * .62, -5.35 - .1 * i, .20 + .1 * (i % 2)), (1, -.2, 0), (0, 1, .1) if i % 2 else (0, .35, 1), .31, .095)
    return v


def arm():
    v = Vol((-6.9, -2.2, 28.6), (-2.6, 1.9, 42.6), .034 if not FAST else .06)
    k = .35
    v.tube([(-3.75, 0, 28.6), (-4.02, 0, 31.2), (-4.18, .02, 33.0), (-4.38, 0, 34.8), (-4.66, -.04, 37.0), (-4.80, -.02, 38.5)], [1.16, 1.10, 1.02, 1.06, .80, .66], k)
    v.ball((-4.52, .05, 34.4), (.80, .92, 1.7), .5, rot(y=-.12))
    # palm behind the handle, fingers folded round it
    ax = V((-5.08, -.42, 0))
    v.ball((-4.92, .16, 39.9), (.66, .50, 1.10), .35, rot(y=-.05))
    v.tube([(-4.80, 0, 38.4), (-4.92, .12, 39.4)], [.66, .62], .3)
    for i, z in enumerate((41.05, 40.42, 39.82, 39.27)):
        r = (.27, .285, .275, .24)[i]
        R = .66
        pts = [(-4.98 + .02 * i, .42, z + .02)]
        for a in (1.95, 2.75, 3.65, 4.55, 5.25):
            pts.append((ax.x + math.cos(a) * (R + .06), ax.y + math.sin(a) * (R + .02), z - .07 * (a - 1.9)))
        v.tube(pts, [r * 1.12, r * 1.08, r * 1.10, r, r * 1.02, r * .84], .07)
    v.tube([(-4.45, .10, 39.3), (-4.32, -.40, 40.1), (-4.42, -.92, 40.8), (-4.72, -1.16, 41.35)], [.40, .34, .31, .25], .16)
    v.tube([(-4.60, -1.20, 41.28), (-4.76, -1.33, 41.48)], [.14, .12], .05)
    return v


TC = V((7.80, -2.12, 22.30))                       # centre of the tablet
_zt = V((.325, .10, .94)).normalized()             # its long axis leans out
_nt = V((-.44, -.88, 0))
_nt = (_nt - _zt * _nt.dot(_zt)).normalized()      # the inscribed face looks forward and across
TR = basis((-_nt).cross(_zt).normalized() * 1.0, -_nt, _zt)  # x along the lines, -y = face, z up


def tpt(x, y, z):
    return TC + TR @ V((x, y, z))


def lefthand():
    tpt = lambda x, y, z: globals()['tpt'](x, y, z - 1.72)     # below the inscription
    v = Vol((4.9, -5.0, 16.8), (10.2, .9, 23.6), .034 if not FAST else .06)
    palm = tpt(1.45, .62, .35)
    v.tube([(5.8, .0, 18.5), (6.55, -.95, 19.35), palm + V((-.45, .55, -.45))], [1.00, .88, .66], .3)
    v.ball(palm, (.52, .62, 1.02), .3, TR @ rot(x=.10))
    # fingers come round the outer edge on to the face, the thumb stays behind
    for i, z in enumerate((1.18, .56, -.04, -.60)):
        r = (.25, .265, .255, .22)[i]
        l = (.80, 1.00, .92, .66)[i]
        v.tube([tpt(1.55, .72, z - .05), tpt(2.22, .52, z + .02), tpt(2.42, -.08, z + .06), tpt(2.20, -.55, z + .09), tpt(2.12 - l * .55, -.62, z + .10), tpt(2.10 - l, -.55, z + .08)], [r * 1.1, r * 1.12, r * 1.08, r * 1.05, r * .98, r * .82], .06)
    v.tube([tpt(1.2, .72, .9), tpt(.75, .66, 1.5), tpt(.35, .58, 1.95)], [.36, .32, .25], .15)
    return v


# ---------- head ----------
H = V((.2, .05, 31.55))


def head():
    v = Vol((-3.0, -3.3, 26.9), (3.4, 4.0, 35.2), .030 if not FAST else .055)
    P = lambda x, y, z: (H.x + x, H.y + y, H.z + z)
    both = (-1, 1)
    # neck and skull
    v.tube([P(0, .55, -.6), P(0, .42, -2.3), P(0, .35, -4.6)], [1.30, 1.18, 1.42], .3)
    v.ball(P(0, .35, .85), (1.72, 2.05, 1.95), .3)
    # face: a broad oval with a heavy jaw
    v.ball(P(0, -.35, .10), (1.46, 1.42, 1.75), .3)
    v.ball(P(0, -.50, -1.10), (1.24, 1.16, 1.12), .45)
    for x in both:
        v.tube([P(x * 1.26, .10, -.90), P(x * 1.02, -.66, -1.66), P(x * .34, -1.36, -2.00)], [.40, .42, .38], .42)
        v.ball(P(x * .72, -1.16, -.40), (.62, .54, .66), .45)
        v.tube([P(x * 1.30, -.55, .00), P(x * .84, -1.28, -.12)], [.28, .30], .35)
    v.ball(P(0, -1.48, -1.86), (.50, .36, .36), .30)
    v.ball(P(0, -1.20, -1.15), (.80, .60, .66), .35)          # the mouth sits on a full round
    v.ball(P(0, -1.12, 1.05), (1.18, .72, .80), .4)           # forehead
    # brow runs straight into the nose, the Greek way
    for x in both:
        v.tube([P(x * .16, -1.80, .62), P(x * .50, -1.78, .80), P(x * .88, -1.54, .74), P(x * 1.20, -1.12, .46)], [.16, .15, .14, .12], .22)
    v.tube([P(0, -1.72, .85), P(0, -1.86, .35), P(0, -2.00, -.15), P(0, -2.08, -.47)], [.23, .215, .225, .245], .18)
    v.ball(P(0, -2.06, -.55), (.24, .20, .17), .10)
    v.tube([P(0, -2.00, -.70), P(0, -1.72, -.74)], [.085, .10], .08)     # septum
    for x in both:
        v.ball(P(x * .265, -1.84, -.60), (.165, .24, .165), .09)
        v.ball(P(x * .150, -1.92, -.775), (.070, .12, .060), .04, cut=True)
        # eye: a hollow under the brow, a blank ball with a faint iris, two lids
        v.ball(P(x * .62, -1.84, .24), (.45, .36, .30), .16, rot(z=x * .30), cut=True)
        v.ball(P(x * .62, -1.24, .20), (.42, .38, .38), .02)
        v.ball(P(x * .59, -1.70, .21), (.115, .10, .125), .03, cut=True)
        up = [P(x * .215, -1.50, .15), P(x * .38, -1.645, .37), P(x * .62, -1.69, .475), P(x * .88, -1.54, .37), P(x * 1.06, -1.32, .13)]
        lo = [P(x * .215, -1.50, .12), P(x * .42, -1.61, -.035), P(x * .66, -1.61, -.085), P(x * .88, -1.49, -.02), P(x * 1.06, -1.32, .11)]
        v.tube(up, [.045, .068, .075, .07, .045], .03)
        v.tube(lo, [.035, .045, .05, .045, .035], .03)
        v.tube([P(x * .28, -1.68, .53), P(x * .62, -1.72, .645), P(x * 1.02, -1.38, .43)], .030, .06, cut=True)
    v.tube([P(0, -1.86, -.86), P(0, -1.86, -1.0)], [.045, .05], .07, cut=True)
    v.tube([P(-.46, -1.66, -1.29), P(-.24, -1.80, -1.135), P(-.085, -1.865, -1.06), P(0, -1.86, -1.095), P(.085, -1.865, -1.06), P(.24, -1.80, -1.135), P(.46, -1.66, -1.29)], [.030, .095, .115, .105, .115, .095, .030], .05)
    v.tube([P(-.36, -1.70, -1.345), P(-.15, -1.80, -1.40), P(.15, -1.80, -1.40), P(.36, -1.70, -1.345)], [.05, .135, .135, .05], .06)
    v.tube([P(-.47, -1.74, -1.315), P(-.22, -1.92, -1.235), P(0, -1.97, -1.235), P(.22, -1.92, -1.235), P(.47, -1.74, -1.315)], .020, .03, cut=True)
    v.tube([P(-.22, -1.90, -1.645), P(.22, -1.90, -1.645)], .05, .16, cut=True)
    # ears, half covered
    for x in both:
        v.ball(P(x * 1.50, .15, -.28), (.16, .36, .52), .10, rot(x=.18))
        v.ball(P(x * 1.64, .08, -.22), (.10, .19, .30), .08, rot(x=.18), cut=True)
    # hair: parted, rolled back in thick waves over the temples
    strand = lambda t, a, l: .085 * pleat(a * 10 / TAU + l * .95 + .22 * np.sin(l * 2.6 + a), .62) + .030 * pleat(a * 24 / TAU + l * 2.1, .8) - .05
    for x in both:
        v.tube([P(x * .02, -1.42, 1.50), P(x * .62, -1.44, 1.40), P(x * 1.22, -1.05, 1.02), P(x * 1.60, -.42, .42), P(x * 1.72, .30, -.02), P(x * 1.55, .95, -.10)], [.40, .50, .56, .56, .50, .42], .09, strand)
        v.tube([P(x * .02, -1.12, 1.92), P(x * .80, -1.05, 1.72), P(x * 1.42, -.45, 1.22), P(x * 1.72, .35, .62), P(x * 1.55, 1.15, .30)], [.38, .48, .52, .50, .42], .10, strand)
        # the long curls that fall behind the ears
        curl = lambda t, a, l: .085 * pleat(a * 6 / TAU + l * 1.35, .55) - .03
        v.tube([P(x * 1.58, .60, -.35), P(x * 1.80, .62, -1.25), P(x * 1.86, .48, -2.25), P(x * 1.92, .10, -3.15), P(x * 1.98, -.25, -3.75)], [.34, .36, .34, .30, .16], .08, curl)
        v.tube([P(x * 1.38, 1.05, -.45), P(x * 1.52, 1.10, -1.55), P(x * 1.62, .95, -2.6), P(x * 1.70, .70, -3.4)], [.34, .36, .32, .20], .08, curl)
    # crown of the head combed back, gathered in a knot
    def comb(px, py, pz):
        return .055 * pleat(np.arctan2(px, pz + .6) * 7.5 + .25 * np.sin(py * 2), .65) - .03
    v.ball(P(0, .50, 1.05), (1.80, 2.05, 1.92), .06, wave=comb)
    v.ball(P(0, 2.10, .10), (1.05, .78, 1.15), .15, rot(x=-.2), wave=lambda px, py, pz: .07 * pleat(np.arctan2(px, pz) * 30 / TAU + 1.2 * np.hypot(px, pz), .6) - .03)
    v.tube([P(-1.02, 2.0, .55), P(0, 2.62, .70), P(1.02, 2.0, .55)], [.24, .27, .24], .08, strand)
    return v


# the crown: a leaning half ring; e1 across, e2 up and forward
CE = V((.2, .15, 32.05))
E1, E2 = V((1, 0, 0)), V((0, -.52, .854)).normalized()
EN = E1.cross(E2)                                  # looks forward and down


def ring_pt(a, r, off):
    """a: 0 = over the brow, +-90 deg = the ears"""
    return CE + E1 * math.sin(a) * r * .985 + E2 * math.cos(a) * r - EN * off


# ---------- mesh helpers ----------
def obj(name, verts, faces, smooth=False, turn=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.validate()
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if turn:
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
    if smooth:
        me.shade_smooth()
    return ob


class Soup:
    """many small pieces in one object"""
    def __init__(self):
        self.v, self.f = [], []

    def add(self, v, f):
        n = len(self.v)
        self.v += [V(p) for p in v]
        self.f += [[n + i for i in q] for q in f]

    def box(self, c, half, R=None, top=1.0):
        R = R or Matrix.Identity(3)
        c = V(c)
        p = [c + R @ V((x * half[0] * (top if z > 0 else 1), y * half[1] * (top if z > 0 else 1), z * half[2])) for z in (-1, 1) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        self.add(p, [[3, 2, 1, 0], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])

    def lathe(self, prof, at, s=24, wave=None, caps=True):
        at = V(at)
        rows = []
        for i, (r, z) in enumerate(prof):
            rows.append([at + V((math.cos(TAU * j / s) * r * (wave(j / s, i) if wave else 1), math.sin(TAU * j / s) * r * (wave(j / s, i) if wave else 1), z)) for j in range(s)])
        f = [[i * s + j, i * s + (j + 1) % s, (i + 1) * s + (j + 1) % s, (i + 1) * s + j] for i in range(len(prof) - 1) for j in range(s)]
        if caps:
            f += [list(range(s))[::-1], [(len(prof) - 1) * s + j for j in range(s)]]
        self.add([p for r in rows for p in r], f)

    def strip(self, rows, closed=False):
        n = len(rows[0])
        m = n if closed else n - 1
        self.add([p for r in rows for p in r], [[i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j] for i in range(len(rows) - 1) for j in range(m)])

    def ob(self, name, smooth=False, turn=True):
        return obj(name, self.v, self.f, smooth, turn)


def crown(hi):
    """diadem with twenty-five windows; the high version has them cut out"""
    q = Soup()
    a0 = 1.78
    n = 200 if hi else 38
    prof = [(2.12, -.12), (2.13, .40), (2.24, .50), (2.72, .36), (2.86, .20), (2.84, -.04), (2.68, -.10), (2.30, -.04)]     # (radius, forward)
    rows = []
    if hi:
        inner, outer = (2.24, .50), (2.72, .36)
        m = 26
        prof = prof[:2] + [(inner[0] + (outer[0] - inner[0]) * i / m, inner[1] + (outer[1] - inner[1]) * i / m) for i in range(m + 1)] + prof[4:]
    W = 25
    N = n if not hi else W * 24
    for j in range(N + 1):
        a = -a0 + 2 * a0 * j / N
        row = []
        for i, (r, f) in enumerate(prof):
            if hi and 2 < i < 2 + m:
                u = (j / N * W) % 1
                w = (i - 2) / m
                half = .33 * (1 if w < .62 else math.sqrt(max(0, 1 - ((w - .62) / .30) ** 2)))
                if .10 < w < .92 and abs(u - .5) < half:
                    f -= .22
            row.append(ring_pt(a, r, -f))
        rows.append(row)
    q.strip(rows, True)
    for row in (rows[0], rows[-1]):
        q.add(row, [list(range(len(row)))])
    return q.ob('crown' + ('_hi' if hi else ''))


def rays(hi):
    q = Soup()
    for i in range(7):
        a = (i - 3) * math.radians(28.5)
        d = E1 * math.sin(a) + E2 * math.cos(a)
        s = E1 * math.cos(a) - E2 * math.sin(a)
        L = 2.75 if i in (0, 6) else 2.95
        p = ring_pt(a, 2.70, -.14)
        w, t = .345, .13
        base = [p + s * w, p - EN * -t, p - s * w, p + EN * -t]
        tip = p + d * L
        mid = [p + d * L * .97 + (b - p) * .035 for b in base]
        q.add(base + mid + [tip], [[k, (k + 1) % 4, 4 + (k + 1) % 4, 4 + k] for k in range(4)] + [[4 + k, 4 + (k + 1) % 4, 8] for k in range(4)] + [[3, 2, 1, 0]])
    return q.ob('rays' + ('_hi' if hi else ''))


# strokes on a 0..1 square; Roman letters as on the tablet
LETTERS = {'J': [[(.62, 1), (.62, .22), (.48, .04), (.28, .04), (.15, .2)]], 'U': [[(.12, 1), (.12, .25), (.3, .03), (.7, .03), (.88, .25), (.88, 1)]], 'L': [[(.2, 1), (.2, .03), (.85, .03)]],
           'Y': [[(.08, 1), (.5, .5), (.92, 1)], [(.5, .5), (.5, 0)]], 'I': [[(.5, 1), (.5, 0)]], 'V': [[(.08, 1), (.5, 0), (.92, 1)]], 'M': [[(.05, 0), (.15, 1), (.5, .2), (.85, 1), (.95, 0)]],
           'D': [[(.15, .03), (.15, .97), (.5, .97), (.86, .7), (.86, .3), (.5, .03), (.15, .03)]], 'C': [[(.88, .8), (.62, .98), (.34, .94), (.12, .66), (.12, .34), (.34, .06), (.62, .02), (.88, .2)]],
           'X': [[(.1, 1), (.9, 0)], [(.9, 1), (.1, 0)]]}


def tablet(hi):
    q = Soup()
    hx, hy, hz = 2.07, .305, 3.595
    if not hi:
        c = .05
        p = [tpt(x * (hx - (c if y < 0 else 0)), y * hy, z * (hz - (c if y < 0 else 0))) for y in (-1, 1) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        m = [tpt(x * hx, -(hy - c), z * hz) for x, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        q.add(p[:4] + m + p[4:], [[0, 1, 2, 3]] + [[k, 4 + k, 4 + (k + 1) % 4, (k + 1) % 4] for k in range(4)] + [[4 + k, 8 + k, 8 + (k + 1) % 4, 4 + (k + 1) % 4] for k in range(4)] + [[11, 10, 9, 8]])
        return q.ob('tablet')
    v = Vol((-2.2, -.55, -3.75), (2.2, .4, 3.75), .026 if not FAST else .05)
    v.slab((0, 0, 0), (hx, hy, hz), r=.05)
    for x in (-1, 1):
        v.tube([(x * 1.84, -.32, -3.36), (x * 1.84, -.32, 3.36)], .035, .03, cut=True)
        v.tube([(-1.84, -.32, x * 3.36), (1.84, -.32, x * 3.36)], .035, .03, cut=True)
    for word, z, h, w, gap in (('JULY', 1.85, .80, .56, .22), ('IV', .75, .80, .56, .10), ('MDCCLXXVI', -.32, .72, .315, .075)):
        total = len(word) * w + (len(word) - 1) * gap
        x = -total / 2
        for ch in word:
            for line in LETTERS[ch]:
                v.tube([(x + u * w, -.315, z + t * h) for u, t in line], .058, .015)
            x += w + gap
    ob = v.mesh('tablet_hi')
    ob.data.transform(Matrix.Translation(TC) @ TR.to_4x4())
    return ob


T0 = V((-5.08, -.42, 0))


def torch(hi):
    q = Soup()
    s = 96 if hi else 20
    flute = (lambda u, i: 1 + (.055 * abs(math.cos(u * math.pi * 14)) if 5 <= i <= 9 or 17 <= i <= 19 else 0)) if hi else None
    prof = [(.06, 36.75), (.20, 36.82), (.26, 37.02), (.14, 37.22), (.34, 37.45), (.44, 37.95), (.42, 38.3), (.48, 38.42), (.40, 38.6), (.44, 40.0), (.50, 41.5), (.60, 41.62), (.66, 41.80), (.56, 41.95), (.62, 42.15), (.86, 42.45), (1.18, 42.68), (1.42, 42.90), (1.52, 43.05), (1.68, 43.10), (1.74, 43.20), (1.74, 43.32), (1.45, 43.34)]
    q.lathe(prof, T0, s, flute)
    q.lathe([(.80, 43.33), (.84, 43.42), (.72, 43.52), (.70, 44.05), (.82, 44.15), (.84, 44.28), (.6, 44.34)], T0, 64 if hi else 16)
    # balustrade
    n = 16
    for i in range(n):
        a = TAU * i / n
        c = T0 + V((math.cos(a) * 1.62, math.sin(a) * 1.62, 43.60))
        q.box(c, (.05, .05, .28), rot(z=a), .8)
        a2 = TAU * (i + .5) / n
        for t in (-1, 1):
            p, r = V((math.cos(a2 + t * .15) * 1.62, math.sin(a2 + t * .15) * 1.62, 43.36)), V((math.cos(a2) * 1.80, math.sin(a2) * 1.66, 43.78))
            w = V((math.cos(a2) * .035, math.sin(a2) * .035, 0))
            u = V((-math.sin(a2) * .05, math.cos(a2) * .05, 0))
            q.add([T0 + p - w - u, T0 + p + w - u, T0 + p + w + u, T0 + p - w + u, T0 + r - w - u, T0 + r + w - u, T0 + r + w + u, T0 + r - w + u], [[0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
    m = 64 if hi else 24
    q.strip([[T0 + V((math.cos(TAU * j / m) * (1.62 + x), math.sin(TAU * j / m) * (1.62 + x), 43.86 + z)) for j in range(m)] for x, z in ((-.06, -.045), (.06, -.045), (.06, .045), (-.06, .045), (-.06, -.045))], True)
    return q.ob('torch' + ('_hi' if hi else ''), hi)


def flame():
    v = Vol((-7.2, -2.3, 43.9), (-3.0, 1.9, 46.6), .026 if not FAST else .045)
    c = T0
    v.ball((c.x, c.y, 44.66), (.74, .74, .46), .2)
    for i in range(11):   # licking tongues, twisted one way
        a = TAU * i / 11
        top = (45.10, 45.55, 45.30)[i % 3]
        pts = []
        for t in (0, .3, .6, .85, 1):
            b = a + t * 1.0
            q = .62 * (1 + .55 * math.sin(t * 2.4) - .35 * t)
            pts.append((c.x + math.cos(b) * q + .22 * t * t, c.y + math.sin(b) * q + .25 * t * t, 44.40 + (top - 44.40) * t))
        v.tube(pts, [.20, .255, .19, .09, .02], .035)
    v.tube([(c.x, c.y, 44.7), (c.x - .05, c.y, 45.15), (c.x + .12, c.y + .16, 45.50), (c.x + .42, c.y + .46, 45.74), (c.x + .40, c.y + .56, 46.05)], [.55, .42, .27, .15, .02], .06)
    v.tube([(c.x - .1, c.y - .15, 44.8), (c.x - .30, c.y - .20, 45.3), (c.x - .12, c.y - .02, 45.72)], [.40, .24, .02], .05)
    return v


# ---------- Hunt's pedestal ----------
PZ = -1.75        # top of the granite, under the copper plinth
def pedestal(hi):
    q = Soup()
    lev = lambda z: PZ + z

    def wall(h0, z0, h1, z1, joints=1.15, course=.62, deep=.05, quoin=0, blank=None):
        """four sloping sides; the high version has its courses of granite"""
        for k in range(4):
            R = rot(z=k * math.pi / 2)
            if not hi:
                q.add([R @ V(p) for p in ((-h0, -h0, lev(z0)), (h0, -h0, lev(z0)), (h1, -h1, lev(z1)), (-h1, -h1, lev(z1)))], [[0, 1, 2, 3]])
                continue
            nu, nv = int(2 * h0 / .085), max(2, int(abs(z1 - z0) / .075))
            rows = []
            for j in range(nv + 1):
                t = j / nv
                h, z = h0 + (h1 - h0) * t, z0 + (z1 - z0) * t
                cz = (z - z1) / course
                r = math.floor(cz)
                row = []
                for i in range(nu + 1):
                    x = -h + 2 * h * i / nu
                    cu = x / joints + (.5 if r % 2 else 0)
                    g = min(abs(cz - round(cz)) * course, abs(cu - round(cu)) * joints)
                    out = -deep if g < .055 else .0
                    if quoin and abs(x) > h - quoin and g >= .055:
                        out = .15 * min(1, (g - .055) / .10 + .35) + .03 * math.sin(math.floor(cu) * 2.3 + r * 1.7)
                    if abs(x) > h - .03 and quoin == 0:
                        out = 0
                    row.append(R @ V((x, -h - out, lev(z))))
                rows.append(row)
            q.strip(rows)

    def flat(h0, h1, z):   # a ledge
        for k in range(4):
            R = rot(z=k * math.pi / 2)
            q.add([R @ V(p) for p in ((-h0, -h0, lev(z)), (h0, -h0, lev(z)), (h1, -h1, lev(z)), (-h1, -h1, lev(z)))], [[0, 1, 2, 3]])
    seq = [(6.75, 0), (6.95, -.35), (6.95, -.75), (6.80, -.95), (6.85, -3.3)]
    q.add([(x * 6.75, y * 6.75, lev(0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [[0, 1, 2, 3]])
    for (h1, z1), (h0, z0) in zip(seq, seq[1:]):
        wall(h0, z0, h1, z1, 1.9, .8)
    flat(8.1, 6.85, -3.3)
    wall(8.10, -2.45, 8.10, -3.3, 1.7, 5)          # inner face of the parapet
    flat(8.45, 8.10, -2.45)
    wall(8.45, -4.55, 8.45, -2.45, 1.7, 1.05)
    flat(8.05, 8.45, -4.55)
    wall(7.85, -5.75, 8.05, -4.55, 1.7, 5)
    wall(7.95, -7.15, 7.85, -5.75, 1.7, 1.4)
    # the storey with the loggia: corner piers of rough blocks, three deep bays on each side
    z1, z0, hl = -7.15, -12.9, 4.95
    H0, H1 = 8.05, 7.95
    for k in range(4):
        R = rot(z=k * math.pi / 2)
        for x0, x1 in ((-1, 0), (1, 0)):
            a, b = (x0 * H0, x0 * hl)
            if hi:
                rows = []
                nu, nv = 40, 90
                for j in range(nv + 1):
                    z = z0 + (z1 - z0) * j / nv
                    cz = (z - z1) / .72
                    r = math.floor(cz)
                    row = []
                    for i in range(nu + 1):
                        x = a + (b - a) * i / nu
                        e = abs(abs(x) - hl)
                        cu = abs(x) / 1.55 + (.5 if r % 2 else 0)
                        g = min(abs(cz - round(cz)) * .72, abs(cu - round(cu)) * 1.55, 9)
                        row.append(R @ V((x, -8.0 - (.0 if g < .055 else .15 * min(1, (g - .055) / .10 + .35) + .03 * math.sin(math.floor(cu) * 2.3 + r * 1.7)), lev(z))))
                    rows.append(row if x0 < 0 else row[::-1])
                q.strip(rows)
            else:
                c = sorted((a, b))
                q.add([R @ V((x, -8.12, lev(z))) for x, z in ((c[0], z0), (c[1], z0), (c[1], z1), (c[0], z1))], [[0, 1, 2, 3]])
            q.add([R @ V(p) for p in ((x0 * hl, -8.12, lev(z0)), (x0 * hl, -6.1, lev(z0)), (x0 * hl, -6.1, lev(z1)), (x0 * hl, -8.12, lev(z1)))], [[0, 1, 2, 3] if x0 < 0 else [3, 2, 1, 0]])
        q.add([R @ V(p) for p in ((-hl, -6.1, lev(z0)), (hl, -6.1, lev(z0)), (hl, -6.1, lev(z1)), (-hl, -6.1, lev(z1)))], [[0, 1, 2, 3]])
        q.add([R @ V(p) for p in ((-hl, -8.12, lev(z0)), (hl, -8.12, lev(z0)), (hl, -6.1, lev(z0)), (-hl, -6.1, lev(z0)))], [[0, 1, 2, 3]])
        for i in range(4):   # square Doric piers
            x = (-4.5, -1.5, 1.5, 4.5)[i]
            for zc, hh, w in ((z0 + .20, .20, .52), ((z0 + z1) / 2 - .05, 2.55, .42), (z1 - .42, .12, .50), (z1 - .16, .16, .60)):
                q.box(R @ V((x, -7.55, lev(zc))), (w, w, hh), R)
                if hi and hh > 1:
                    for g in (-.2, 0, .2):
                        q.box(R @ V((x + g, -7.55 - w, lev(zc))), (.055, .03, hh * .96), R)
        q.box(R @ V((0, -6.12, lev(-11.4))), (.62, .10, .70), R)   # window
        # string course, frieze of shields
        q.box(R @ V((0, -8.02, lev(-13.05))), (8.2, .22, .17), R)
        for i in range(10):
            x = (i - 4.5) * 1.78
            c = R @ V((x, -9.24, lev(-21.35)))
            m, ringr = (36, [(1.0, 0), (.80, .74), (.80, .86), (.45, .86), (.45, .72), (.0, .62)]) if hi else (10, [(1.0, 0), (.62, .80)])
            n = R @ V((0, -1, 0))
            u = R @ V((1, 0, 0))
            rows = []
            for r, d in ((1.0, 0), (.95, .30), (.72, .46), (.36, .54), (.01, .56)) if hi else ((1.0, 0), (.86, .36), (.40, .54)):
                rows.append([c + n * d * .82 + (u * math.cos(TAU * j / m) + V((0, 0, 1)) * math.sin(TAU * j / m)) * r * .80 for j in range(m)])
            q.strip(rows, True)
            q.add(rows[-1], [list(range(m))])
        # gabled door at the foot
        q.box(R @ V((0, -9.95, lev(-25.6))), (1.55, .42, 1.55), R)
        g = [R @ V(p) for p in ((-1.95, -10.45, lev(-24.05)), (1.95, -10.45, lev(-24.05)), (0, -10.45, lev(-23.1)), (-1.95, -9.5, lev(-24.05)), (1.95, -9.5, lev(-24.05)), (0, -9.5, lev(-23.1)))]
        q.add(g, [[0, 1, 2], [0, 2, 5, 3], [1, 4, 5, 2], [0, 3, 4, 1]])
        q.box(R @ V((0, -10.38, lev(-25.9))), (.72, .06, 1.25), R)
    wall(8.15, -16.4, 8.05, -12.9, 1.55, .72, .05, 1.9)
    flat(8.45, 8.15, -16.4)
    wall(8.60, -17.0, 8.45, -16.4, 1.7, 5)
    wall(9.10, -18.6, 8.60, -17.0, 1.5, .8)
    flat(9.35, 9.10, -18.6)
    wall(9.35, -19.2, 9.35, -18.6, 1.7, 5)
    flat(9.20, 9.35, -19.2)
    wall(9.25, -22.6, 9.20, -19.2, 1.78, 1.13)
    flat(9.75, 9.25, -22.6)
    wall(10.05, -27.1, 9.75, -22.6, 1.6, .75)
    flat(12.6, 10.05, -27.1)
    wall(12.7, -29.9, 12.6, -27.1, 2.0, .93)
    flat(14.6, 12.7, -29.9)
    wall(14.7, -31.9, 14.6, -29.9, 2.2, 1.0)
    # two broad flights of steps up the terraces
    for z, y, n, w in ((-31.9, -14.62, 5, 3.4), (-29.9, -12.62, 7, 2.6)):
        for i in range(n):
            deep = .30 * (n - i)
            q.box((0, y - deep / 2, lev(z + .40 * i + .20)), (w, deep / 2, .20))
        for x in (-1, 1):
            q.box((x * (w + .22), y - .15 * n, lev(z + .20 * n + .10)), (.24, .15 * n + .1, .20 * n + .10))
    ob = q.ob('pedestal' + ('_hi' if hi else ''), turn=False)     # sheets, each wound to face outwards
    return ob


def plinth(hi):
    q = Soup()
    rows = lambda h, z: [V(p + (z,)) for p in ((-h, -h), (h, -h), (h, h), (-h, h))]
    R = [(6.55, -1.75), (6.55, -1.45), (6.30, -1.30), (6.22, -.25), (6.32, -.12), (6.30, .02)]
    q.strip([rows(h, z) for h, z in R], True)
    q.add(rows(R[-1][0], R[-1][1]), [[0, 1, 2, 3]])
    return q.ob('plinth' + ('_hi' if hi else ''))


# ---------- colour of the high models ----------
def lin(h):
    h = h.lstrip('#')
    c = np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)])
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def paint(ob, kind):
    me = ob.data
    n = len(me.vertices)
    co = np.empty(n * 3, F32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    no = np.empty(n * 3, F32)
    me.vertices.foreach_get('normal', no)
    no = no.reshape(-1, 3)
    x, y, z = co.T
    mix = lambda a, b, t: a * (1 - t[:, None]) + b * t[:, None]
    if kind == 'copper':
        c = np.tile(lin('#78b39c'), (n, 1))
        c = mix(c, lin('#a6d3c0'), np.clip(.30 + .55 * no[:, 2] + .25 * noise(x * .5, y * .5, z * .3), 0, 1) * .75)
        streak = noise(x * 2.3 + 5, y * 2.3, z * .13) * .6 + noise(x * 5.1, y * 5.1 + 3, z * .25) * .4
        c = mix(c, lin('#4f8d7c'), np.clip(streak * 1.5 - .18, 0, 1) * .55)
        c = mix(c, lin('#c3e2d3'), np.clip(noise(x * 1.6, y * 1.6 + 9, z * .10) * 1.7 - .55, 0, 1) * .45)
        c = mix(c, lin('#5b7a68'), np.clip(noise(x * .8 + 20, y * .8, z * .5) * 2 - 1.0, 0, 1) * .4)
    elif kind == 'gold':
        c = mix(np.tile(lin('#e0a02c'), (n, 1)), lin('#ffd766'), np.clip(.45 + .5 * no[:, 2] + .2 * noise(x * 3, y * 3, z * 3), 0, 1))
    else:
        c = np.tile(lin('#a89a88'), (n, 1))
        r = np.floor((z - PZ) / .75)
        u = np.where(np.abs(no[:, 0]) > np.abs(no[:, 1]), y, x)
        blk = noise(np.floor(u / 1.6 + .5 * (r % 2)) * 3.7 + .5, r * 5.3 + .5, no[:, 0] * 9 + no[:, 1] * 5)
        c = mix(c, lin('#8a7a6a'), np.clip(.35 + .65 * blk, 0, 1) * .6)
        c = mix(c, lin('#c2b4a0'), np.clip(-.1 - .8 * blk + .5 * no[:, 2], 0, 1) * .6)
        c = mix(c, lin('#7f9a88'), np.clip(noise(x * 1.1, y * 1.1, z * .12) * 1.6 - .62, 0, 1) * .45)
        door = (np.abs(np.abs(no[:, 0]) + np.abs(no[:, 1])) > .5) & (((z > PZ - 27.15) & (z < PZ - 24.6) & (np.minimum(np.abs(x), np.abs(y)) < .73) & (np.maximum(np.abs(x), np.abs(y)) > 10.40)) | ((z > PZ - 12.15) & (z < PZ - 10.65) & (np.minimum(np.abs(x), np.abs(y)) < .63) & (np.maximum(np.abs(x), np.abs(y)) < 6.3)))
        c[door] = lin('#2f3a3c')
    if ob.name.startswith('crown'):   # dark behind the windows
        rel = co - np.array(CE)
        f = rel @ np.array(EN)
        rad = np.hypot(rel @ np.array(E1) / .985, rel @ np.array(E2))
        c[(f < .335) & (f > .05) & (rad > 2.24) & (rad < 2.70)] = lin('#22302e')
    a = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT')
    a.data.foreach_set('color', np.concatenate([c, np.ones((n, 1))], 1).astype(F32).ravel())
    m = bpy.data.materials.new(ob.name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o, e, t = nt.nodes.new('ShaderNodeOutputMaterial'), nt.nodes.new('ShaderNodeEmission'), nt.nodes.new('ShaderNodeVertexColor')
    t.layer_name = 'Col'
    nt.links.new(t.outputs[0], e.inputs[0])
    nt.links.new(e.outputs[0], o.inputs[0])
    me.materials.clear()
    me.materials.append(m)


def reduce(ob, n, name):
    """a light copy with n triangles; the quadric error keeps folds and features by itself"""
    lo = ob.copy()
    lo.data = ob.data.copy()
    lo.name = name
    bpy.context.scene.collection.objects.link(lo)
    m = lo.modifiers.new('d', 'DECIMATE')
    m.ratio = n / count(lo)
    m.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = lo
    with bpy.context.temp_override(object=lo, active_object=lo, selected_objects=[lo]):
        bpy.ops.object.modifier_apply(modifier='d')
    lo.data.shade_smooth()
    return lo


def count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# ---------- build ----------
bpy.ops.wm.read_factory_settings(use_empty=True)
pairs = []           # (low, high, kind, texel weight, cage)
for name, make, n, kind, w in (
        ('robe', robe, 12200, 'copper', 1.0),
        ('feet', feet, 700, 'copper', .8),
        ('arm', arm, 1700, 'copper', 1.35),
        ('lefthand', lefthand, 1300, 'copper', 1.35),
        ('head', head, 6400, 'copper', 2.5),
        ('flame', flame, 620, 'gold', 1.2)):
    if ONLY and name not in ONLY:
        continue
    hi = make().mesh(name + '_hi')
    if LOOK:
        paint(hi, kind)
        continue
    lo = reduce(hi, n, name)
    print('PART', name, 'high', count(hi), 'low', count(lo), flush=True)
    pairs.append((lo, hi, kind, w, .14 if name in ('robe', 'feet', 'head') else .07))
for make, kind, w, cage in ((crown, 'copper', 1.7, .30), (rays, 'copper', 1.2, .03), (tablet, 'copper', 1.7, .12), (torch, 'copper', 1.3, .08), (plinth, 'copper', .7, .03), (pedestal, 'granite', .62, .22)):
    if ONLY and make.__name__ not in ONLY:
        continue
    lo, hi = None if LOOK else make(False), make(True)
    if LOOK:
        paint(hi, kind)
        continue
    print('PART', lo.name, 'high', count(hi), 'low', count(lo), flush=True)
    pairs.append((lo, hi, kind, w, cage))
if LOOK:   # the sculpture alone, for judging the forms
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'look.blend'), compress=False)
    sys.exit(0)
total = sum(count(p[0]) for p in pairs)
print('TOTAL', total, flush=True)

scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 1
scene.render.bake.use_selected_to_active = True
scene.render.bake.margin = 6
scene.render.bake.use_clear = False
imgs = {k: bpy.data.images.new(k, SIZE, SIZE, float_buffer=k != 'normal', alpha=False) for k in ('colour', 'ao', 'normal')}
for k, im in imgs.items():
    im.colorspace_settings.name = 'Non-Color'
    im.generated_color = (.5, .5, 1, 1) if k == 'normal' else (*lin('#78b39c'), 1) if k == 'colour' else (.8, .8, .8, 1)     # what a missed ray leaves

mats = {}
for kind, rough, metal in (('copper', .78, 0), ('gold', .30, .25), ('granite', .90, 0)):
    m = mats[kind] = bpy.data.materials.new('liberty_' + kind)
    m.use_nodes = True
    bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal

# unwrap everything into one square, giving the face the most room
for lo, hi, kind, w, cage in pairs:
    lo.data.materials.clear()
    lo.data.materials.append(mats[kind])
    while lo.data.color_attributes:
        lo.data.color_attributes.remove(lo.data.color_attributes[0])
    lo.data.uv_layers.new(name='uv')
for o in bpy.context.view_layer.objects:
    o.select_set(False)
los = [p[0] for p in pairs]
for lo in los:
    lo.select_set(True)
bpy.context.view_layer.objects.active = los[0]
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0, area_weight=.4)
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.average_islands_scale()
bpy.ops.object.mode_set(mode='OBJECT')
for lo, hi, kind, w, cage in pairs:
    uv = lo.data.uv_layers[0].data
    a = np.empty(len(uv) * 2, F32)
    uv.foreach_get('uv', a)
    uv.foreach_set('uv', a * w)
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.select_all(action='SELECT')
bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.0022, shape_method='CONCAVE')
bpy.ops.object.mode_set(mode='OBJECT')
print('UV done', flush=True)

for lo, hi, kind, w, cage in pairs:
    paint(hi, kind)
    m = lo.data.materials[0]
for lo in los:
    lo.hide_render = True


def bake(kind_, im, samples):
    scene.cycles.samples = samples
    for m in mats.values():
        nt = m.node_tree
        n = nt.nodes.get('bake') or nt.nodes.new('ShaderNodeTexImage')
        n.name = 'bake'
        n.image = im
        nt.nodes.active = n
    for lo, hi, kind, w, cage in pairs:
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        lo.hide_render = False
        hi.select_set(True)
        lo.select_set(True)
        bpy.context.view_layer.objects.active = lo
        bpy.ops.object.bake(type=kind_, cage_extrusion=cage, max_ray_distance=cage * 2.6, margin=6, use_selected_to_active=True, use_clear=False, normal_space='TANGENT')
        lo.hide_render = True


bake('EMIT', imgs['colour'], 1)
print('BAKED colour', flush=True)
bake('NORMAL', imgs['normal'], 1)
print('BAKED normal', flush=True)
scene.world = bpy.data.worlds.new('w')
scene.world.light_settings.distance = 3.2
bake('AO', imgs['ao'], 16 if FAST else 48)
print('BAKED ao', flush=True)


def px(im):
    a = np.empty(SIZE * SIZE * 4, F32)
    im.pixels.foreach_get(a)
    return a.reshape(SIZE, SIZE, 4)


col, ao = px(imgs['colour'])[..., :3], px(imgs['ao'])[..., 0]
# a light blur takes the grain out of the shade
ao = sum(np.roll(np.roll(ao, i, 0), j, 1) for i in (-1, 0, 1) for j in (-1, 0, 1)) / 9
shade = np.clip(ao * 1.10, 0, 1) ** 1.25
dark = np.array([.42, .50, .50])
col = col * (dark + (1 - dark) * shade[..., None])
srgb = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-9) ** (1 / 2.4) - .055)
final = bpy.data.images.new('liberty_colour', SIZE, SIZE, alpha=False)
final.pixels.foreach_set(np.concatenate([np.clip(srgb, 0, 1), np.ones((SIZE, SIZE, 1))], 2).astype(F32).ravel())
tex = {}
os.makedirs(OUT, exist_ok=True)
for name, im, q in (('colour', final, 88), ('normal', imgs['normal'], 90)):
    p = os.path.join(OUT, f'liberty_{name}.jpg')
    scene.render.image_settings.file_format = 'JPEG'
    im.file_format = 'JPEG'
    im.filepath_raw = p
    im.save(quality=q)
    tex[name] = bpy.data.images.load(p)
tex['normal'].colorspace_settings.name = 'Non-Color'
for m in mats.values():
    nt = m.node_tree
    nt.nodes.remove(nt.nodes['bake'])
    bs = nt.nodes['Principled BSDF']
    c, n, nm = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeNormalMap')
    c.image, n.image = tex['colour'], tex['normal']
    nt.links.new(c.outputs[0], bs.inputs['Base Color'])
    nt.links.new(n.outputs[0], nm.inputs['Color'])
    nt.links.new(nm.outputs[0], bs.inputs['Normal'])

for lo, hi, *_ in pairs:
    bpy.data.objects.remove(hi)
for o in los:
    o.hide_render = False
    o.select_set(True)
bpy.context.view_layer.objects.active = los[0]
bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
ob.name = ob.data.name = 'HD_LIBERTY'
low = min(v.co.z for v in ob.data.vertices)
k = 2.5 / (46.05 - low)
ob.data.transform(Matrix.Scale(k, 4) @ Matrix.Translation((0, 0, -low)))
ob.data.update()
path = os.path.join(OUT, 'HD_LIBERTY.glb')
bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_yup=True, export_tangents=False, export_image_format='AUTO', export_animations=False, export_skins=False, export_morph=False, export_materials='EXPORT')
for f in ('colour', 'normal'):
    os.remove(os.path.join(OUT, f'liberty_{f}.jpg'))
d = ob.dimensions
print('DONE HD_LIBERTY tris', count(ob), 'size %.2f %.2f %.2f' % tuple(d), 'bytes', os.path.getsize(path), flush=True)
