"""XMAS-01 (Claude Opus 5.6, 2026-12-24): nine Christmas objects the shelf did not have, modelled from nothing (no third-party mesh or texture).

  blender -b --factory-startup -P tools/blender/christmas_v1.py -- <outdir> [ID ...]

Santa, reindeer, sleigh, fireplace, snow globe, nutcracker, nativity, poinsettia, stocking. Colours are painted per face and soft contact
shade is baked into them, so each object needs only a few materials. Everything faces glTF +Z (Blender -Y) and stands on z = 0.
"""
import bpy, sys, math, os, random
from contextlib import contextmanager
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
args = sys.argv[sys.argv.index('--') + 1:]
OUT, ONLY = args[0], args[1:]
sys.argv = sys.argv[:sys.argv.index('--') + 1] + [OUT, '-']   # figures_v703 builds nothing for the name '-'
import figures_v703 as F
from build_v703 import Build
V, TAU = Vector, 2 * math.pi
RED, DEEP, GREEN, PINE, GOLD, SNOW, CREAM = '#c4262e', '#9c1b25', '#2f7a4b', '#22593a', '#e0ad3a', '#fbf9f4', '#f3e6cd'
WOOD, DARKWOOD, INK = '#a26b3d', '#6b4227', '#2b2320'
SKIN, TAN = '#f1cdb0', '#dfae85'
GLASS, GLOW, SHINE = 'glass', 'glow', 'shine'


def rot(x=0, y=0, z=0):
    return Matrix.Rotation(z, 3, 'Z') @ Matrix.Rotation(y, 3, 'Y') @ Matrix.Rotation(x, 3, 'X')


def spline(P, per=6, closed=False):
    """Catmull-Rom through points of any dimension"""
    P = [list(p) for p in P]
    n = len(P)
    Q = [P[-1]] + P + [P[0], P[1]] if closed else [[2 * a - c for a, c in zip(P[0], P[1])]] + P + [[2 * a - c for a, c in zip(P[-1], P[-2])]]
    res = []
    for i in range(1, len(Q) - 2):
        last = not closed and i == len(Q) - 3
        for k in range(per + (1 if last else 0)):
            t = k / per
            w = (-.5 * t + t * t - .5 * t ** 3, 1 - 2.5 * t * t + 1.5 * t ** 3, .5 * t + 2 * t * t - 1.5 * t ** 3, -.5 * t * t + .5 * t ** 3)
            res.append([sum(Q[i - 1 + m][d] * w[m] for m in range(4)) for d in range(len(P[0]))])
    return res


def curve(tab, x):
    """smooth table lookup: rows are (x, a, b, ...)"""
    if x <= tab[0][0]:
        return tab[0][1:]
    for i in range(len(tab) - 1):
        if x <= tab[i + 1][0]:
            p, q = tab[i], tab[i + 1]
            h = q[0] - p[0]
            t = (x - p[0]) / h
            res = []
            for d in range(1, len(p)):
                s = (q[d] - p[d]) / h
                a = ((p[d] - tab[i - 1][d]) / (p[0] - tab[i - 1][0]) + s) / 2 if i else s
                c = ((tab[i + 2][d] - q[d]) / (tab[i + 2][0] - q[0]) + s) / 2 if i + 2 < len(tab) else s
                res.append((2 * t ** 3 - 3 * t * t + 1) * p[d] + (t ** 3 - 2 * t * t + t) * h * a + (3 * t * t - 2 * t ** 3) * q[d] + (t ** 3 - t * t) * h * c)
            return res
    return tab[-1][1:]


class Kit(Build):
    def __init__(self):
        super().__init__()
        self.T, self.c, self.k, self.detail = Matrix.Identity(4), [], [], 1

    @contextmanager
    def group(self, at=(0, 0, 0), r=None, scale=1):
        old = self.T
        self.T = old @ Matrix.Translation(V(at)) @ (r or Matrix.Identity(3)).to_4x4() @ Matrix.Diagonal((scale, scale, scale, 1))
        yield
        self.T = old

    def add(self, verts, faces, col, rough=.7, smooth=True):
        n = len(self.v)
        self.v += [self.T @ V(p) for p in verts]
        self.f += [[i + n for i in f] for f in faces]
        self.c += col if isinstance(col, list) else [col] * len(faces)
        self.k += [rough if isinstance(rough, str) else min((.25, .5, .8), key=lambda q: abs(q - rough))] * len(faces)
        self.s += [smooth] * len(faces)

    def fine(self, r):
        """small parts get fewer sides"""
        return self.detail * min(1, max(.5, (r * self.T.to_scale().x / .062) ** .5))

    def ball(self, at, r, col, rot=None, s=16, n=10, rough=.7, shape=None):
        f = self.fine(r if isinstance(r, (int, float)) else max(r))
        super().ball(at, r, col, rot, max(6, round(s * f)), max(4, round(n * f)), rough, shape)

    def tube(self, path, radii, col, s=16, per=5, flat=1, rough=.7, end=1):
        f = self.fine(max(radii))
        super().tube(path, radii, col, max(5, round(s * f)), max(2, round(per * f)), flat, rough, end)

    def lathe(self, prof, col, at=(0, 0, 0), s=28, sx=1, sy=1, rot=None, rough=.7, wave=None):
        if not wave:
            s = max(8, round(s * self.fine(max(q[0] for q in prof))))
        super().lathe(prof, col, at, s, sx, sy, rot, rough, wave)

    def sweep(self, P, R, col, s=14, per=5, closed=False, side=None, rough=.7, fur=0, freq=0, end=1, paint=None, wave=None, twist=0):
        """solid along a smooth path; R entries are a radius or (along side, across); side fixes the orientation; fur roughens it"""
        P = [V(p) for p in P]
        R = [r if isinstance(r, (tuple, list)) else (r, r) for r in (R if isinstance(R, list) else [R] * len(P))]
        fur, freq = fur * .72, (freq or 1.5 / max(max(r) for r in R)) * .70
        if not paint:
            f = self.fine(max(max(r) for r in R)) / (self.detail if fur and self.T.to_scale().x > .6 else 1)
            s, per = max(4, round(s * f)), max(2, round(per * f)) if per > 1 else 1
        full = spline([list(p) + list(r) for p, r in zip(P, R)], per, closed)
        pts, rad = [V(q[:3]) for q in full], [q[3:] for q in full]
        n = len(pts)
        dirs = [((pts[(i + 1) % n] - pts[i - 1]) if closed else pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized() for i in range(n)]
        if end and not closed:
            caps = [(math.sin(t), math.cos(t)) for t in ((1.42, 1.08, .70, .34) if s > 16 else (1.36, .85, .40) if s > 9 else (1.1, .5))]
            head = [(pts[0] - dirs[0] * min(rad[0]) * end * o, q) for o, q in caps]
            tail = [(pts[-1] + dirs[-1] * min(rad[-1]) * end * o, q) for o, q in caps[::-1]]
            r0, r1 = rad[0], rad[-1]
            pts = [p for p, _ in head] + pts + [p for p, _ in tail]
            rad = [(r0[0] * q, r0[1] * q) for _, q in head] + rad + [(r1[0] * q, r1[1] * q) for _, q in tail]
            dirs = [dirs[0]] * len(caps) + dirs + [dirs[-1]] * len(caps)
        a = V(side) if side else (dirs[0].orthogonal() if abs(dirs[0].x) > .9 else V((1, 0, 0)))
        rings = []
        for i, (p, r, d) in enumerate(zip(pts, rad, dirs)):
            a = V(side) if side else a
            a = (a - d * a.dot(d)).normalized()
            o = d.cross(a)
            ring = []
            for j in range(s):
                u = TAU * j / s + twist * i
                g = wave(u, i) if wave else 1
                q = p + (a * math.cos(u) * r[0] + o * math.sin(u) * r[1]) * g
                if fur:
                    q += (q - p) * fur * noise.noise(q * freq)
                ring.append(q)
            rings.append(ring)
        m = len(rings)
        vs = [q for ring in rings for q in ring]
        rows = range(m if closed else m - 1)
        fs = [[i * s + j, i * s + (j + 1) % s, (i + 1) % m * s + (j + 1) % s, (i + 1) % m * s + j] for i in rows for j in range(s)]
        cols = [paint(i, j) for i in rows for j in range(s)] if paint else [col] * len(fs)
        if not closed:
            vs += [sum(rings[0], V()) / s, sum(rings[-1], V()) / s]
            q, t, b = len(vs) - 2, len(vs) - 1, (m - 1) * s
            fs += [[q, (j + 1) % s, j] for j in range(s)] + [[t, b + j, b + (j + 1) % s] for j in range(s)]
            cols += [paint(0, j) if paint else col for j in range(s)] + [paint(m - 2, j) if paint else col for j in range(s)]
        self.add(vs, fs, cols, rough)

    def hoop(self, at, d, R, r, col, s=10, n=20, squash=1, **kw):
        """ring around the direction d"""
        d = V(d).normalized()
        a = (V((1, 0, 0)) - d * d.x).normalized() if abs(d.x) < .9 else (V((0, 1, 0)) - d * d.y).normalized()
        o = d.cross(a)
        self.sweep([V(at) + a * math.cos(TAU * i / n) * R + o * math.sin(TAU * i / n) * R * squash for i in range(n)], r, col, s=s, per=kw.pop('per', 2), closed=True, side=d, **kw)

    def rbox(self, at, size, col, r=.02, R=None, rough=.7, soft=1, cut=(1, 1, 1)):
        """box with rounded edges; at = centre"""
        h = [v / 2 for v in size]
        r = min([r] + [v * .98 for v in h])
        arc = [0, .45, 1] if soft > 1 and self.fine(r * 2) > .5 else [0, 1]
        L = [[-a + r * c for c in arc] + [(a - r) * (2 * i / n - 1) for i in range(1, n)] + [a - r * c for c in arc[::-1]] for a, n in zip(h, cut)]   # cut: extra rows so the baked shade stays local
        R, seen, vs, fs = R or Matrix.Identity(3), {}, [], []

        def vert(p):
            key = tuple(round(q, 6) for q in p)
            if key not in seen:
                inner = V([max(-a + r, min(a - r, q)) for a, q in zip(h, p)])
                d = V(p) - inner
                seen[key] = len(vs)
                vs.append(V(at) + R @ (inner + d.normalized() * r if d.length > 1e-9 else inner))
            return seen[key]
        for ax in range(3):
            u, w = (ax + 1) % 3, (ax + 2) % 3
            for sign in (-1, 1):
                for i in range(len(L[u]) - 1):
                    for j in range(len(L[w]) - 1):
                        q = []
                        for a, b in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)):
                            p = [0, 0, 0]
                            p[ax], p[u], p[w] = sign * h[ax], L[u][a], L[w][b]
                            q.append(vert(p))
                        fs.append(q if sign > 0 else q[::-1])
        self.add(vs, fs, col, rough)

    def tile(self, at, size, col, r=.012, R=None, rough=.85):
        """brick or plank set into something: worn front edges, no back"""
        x, y, z = (v / 2 for v in size)
        R = R or Matrix.Identity(3)
        ring = lambda g, d: [V(at) + R @ V((a * (x - g), d, c * (z - g))) for a, c in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        vs = ring(0, y) + ring(0, r - y) + ring(r * .35, r * .35 - y) + ring(r * 1.2, -y)
        self.add(vs, [[i * 4 + j, i * 4 + (j + 1) % 4, (i + 1) * 4 + (j + 1) % 4, (i + 1) * 4 + j] for i in range(3) for j in range(4)] + [[12, 13, 14, 15], [3, 2, 1, 0]], col, rough)

    def plate(self, pts, thick, col, at=(0, 0, 0), R=None, bevel=.01, rough=.7, holes=()):
        """flat shape (points in x, z) with rounded edges, thickness along y"""
        cu = bpy.data.curves.new('plate', 'CURVE')
        cu.dimensions, cu.fill_mode = '2D', 'BOTH'
        cu.extrude, cu.bevel_depth, cu.bevel_resolution, cu.offset = thick / 2 - bevel, bevel, 1, -bevel
        for loop in (pts, *holes):
            sp = cu.splines.new('POLY')
            sp.points.add(len(loop) - 1)
            for q, p in zip(sp.points, loop):
                q.co = (p[0], p[1], 0, 1)
            sp.use_cyclic_u = True
        ob = bpy.data.objects.new('plate', cu)
        bpy.context.scene.collection.objects.link(ob)
        bpy.context.view_layer.update()
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
        bm.verts.index_update()
        stand, R = Matrix.Rotation(math.pi / 2, 3, 'X'), R or Matrix.Identity(3)
        self.add([V(at) + R @ (stand @ v.co) for v in bm.verts], [[v.index for v in f.verts] for f in bm.faces], col, rough)
        bm.free()
        bpy.data.objects.remove(ob)

    def leaf(self, at, d, up, long, wide, col, droop=.2, fold=.15, nv=7, nu=4, thick=.004, point=1.0, rough=.7, vein=None, teeth=0):
        """leaf or petal: grows from `at` along d, bends away from `up`"""
        d = V(d).normalized()
        up = (V(up) - d * V(up).dot(d)).normalized()
        sd = d.cross(up)
        top, low = [], []
        for i in range(nv + 1):
            t = i / nv
            w = wide * math.sin(math.pi * min(1, t ** .8 * .96 + .04)) ** (.75 * point)
            if teeth and 0 < i < nv:
                w *= 1.22 if i % 2 else .74
            for j in range(nu + 1):
                u = j / nu * 2 - 1
                p = V(at) + d * long * (t - .12 * droop * t * t) + sd * u * w + up * (fold * abs(u) * w - droop * long * t * t)
                top.append(p)
                low.append(p - up * thick * (1.6 - abs(u)))
        w, k = nu + 1, len(top)
        fs = [[i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j] for i in range(nv) for j in range(nu)]
        cols = [col] * (nv * nu)
        fs += [[k + q for q in f[::-1]] for f in fs]
        cols += cols
        rim = [j for j in range(w)] + [i * w + nu for i in range(1, nv + 1)] + [nv * w + j for j in range(nu - 1, -1, -1)] + [i * w for i in range(nv - 1, 0, -1)]
        fs += [[rim[q], k + rim[q], k + rim[(q + 1) % len(rim)], rim[(q + 1) % len(rim)]] for q in range(len(rim))]
        self.add(top + low, fs, cols + [col] * len(rim), rough)
        if vein:
            self.sweep([V(at) + d * long * (t - .12 * droop * t * t) - up * (droop * long * t * t - .002) for t in (.03, .35, .7, .93)], [.0045 * wide / .08, .004 * wide / .08, .003 * wide / .08, .001], vein, s=4, per=1, end=0, rough=rough)

    def export(self, name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.v, [], self.f)
        kinds = sorted(set(self.k), key=str)
        for kind in kinds:
            m = bpy.data.materials.new(f'{name}_{kind}')
            m.use_nodes = True
            nt = m.node_tree
            p = nt.nodes['Principled BSDF']
            p.inputs['Roughness'].default_value = {GLASS: .06, SHINE: .3, GLOW: .8}.get(kind, kind)
            if kind == GLASS:
                p.inputs['Base Color'].default_value = (.86, .94, 1, 1)
                p.inputs['Alpha'].default_value = .10
                m.surface_render_method, m.use_backface_culling = 'BLENDED', True
            elif kind == SHINE:
                p.inputs['Base Color'].default_value, p.inputs['Alpha'].default_value = (1, 1, 1, 1), .62
                m.surface_render_method, m.use_backface_culling = 'BLENDED', True
            else:
                a = nt.nodes.new('ShaderNodeVertexColor')
                a.layer_name = 'Color'
                nt.links.new(a.outputs['Color'], p.inputs['Base Color'])
                if kind == GLOW:
                    p.inputs['Emission Color'].default_value, p.inputs['Emission Strength'].default_value = (1, .42, .1, 1), .55
            me.materials.append(m)
        me.polygons.foreach_set('material_index', [kinds.index(k) for k in self.k])
        me.polygons.foreach_set('use_smooth', self.s)
        me.validate()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.objects.active = o
        o.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.normals_make_consistent(inside=False)
        bpy.ops.object.mode_set(mode='OBJECT')
        low = min(v.co.z for v in me.vertices)
        for v in me.vertices:
            v.co.z -= low
        me.update()
        # soft contact shade: how much of the sky each vertex sees, near by only
        size = max(max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices) for i in range(3))
        solid = [list(p.vertices) for p in me.polygons if kinds[p.material_index] not in (GLASS, GLOW, SHINE)]
        tree = BVHTree.FromPolygons([v.co for v in me.vertices], solid)
        rng, rays = random.Random(7), []
        while len(rays) < 28:
            q = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))
            if .05 < q.length <= 1:
                rays.append(q.normalized())
        reach, shade = size * .16, []
        for v in me.vertices:
            n, dark = v.normal, 0
            for q in rays:
                d = (q + n * 1.02).normalized()
                hit = tree.ray_cast(v.co + n * size * .0012, d, reach)[3]
                if hit is not None:
                    dark += 1 - hit / reach
            shade.append(1 - .62 * min(1, dark / len(rays) * 1.35))
        ca = me.color_attributes.new('Color', 'BYTE_COLOR', 'CORNER')
        lin = {c: [(int(c[i:i + 2], 16) / 255) ** 2.2 for i in (1, 3, 5)] for c in set(self.c)}
        for p in me.polygons:
            base, glow = lin[self.c[p.index]], kinds[p.material_index] in (GLASS, GLOW, SHINE)
            for li in p.loop_indices:
                k = 1 if glow else shade[me.loops[li].vertex_index]
                ca.data[li].color = (base[0] * k ** .92, base[1] * k, base[2] * k ** 1.04, 1)   # shade turns a little warm
        me.color_attributes.active_color = ca
        me.set_sharp_from_angle(angle=math.radians(52))
        o.modifiers.new('n', 'WEIGHTED_NORMAL').keep_sharp = True
        bpy.ops.export_scene.gltf(filepath=f'{OUT}/{name}.glb', export_format='GLB', use_selection=True, export_apply=True, export_animations=False, export_yup=True, export_vertex_color='MATERIAL')
        dims = [max(v.co[i] for v in me.vertices) - min(v.co[i] for v in me.vertices) for i in range(3)]
        print('DONE', name, 'tris', sum(len(p.vertices) - 2 for p in me.polygons), 'size %.2f %.2f %.2f' % tuple(dims), 'materials', len(kinds), flush=True)


# ---------- shared pieces ----------
def head(b, at, k, skin=SKIN, brow='#5a3d2a', mood='smile', tilt=None):
    """the figure family's face, any size"""
    return b.group(at, tilt, k), lambda: F.face(b, skin, brow, mood)


def bow(b, at, k, col, R=None, tails=True):
    with b.group(at, R, k):
        for x in (-1, 1):
            b.sweep([(x * .10, -.01, .02), (x * .42, -.04, .30), (x * .80, 0, .34), (x * .92, .02, .10), (x * .60, .02, -.04), (x * .12, .01, -.02)], [(.05, .10), (.055, .17), (.055, .20), (.055, .20), (.055, .17), (.05, .10)], col, s=9, per=3, rough=.5)
            if tails:
                b.sweep([(x * .08, -.02, -.02), (x * .26, -.06, -.24), (x * .36, -.03, -.52)], [(.09, .04), (.12, .035), (.16, .03)], col, s=8, per=4, side=(1, 0, 0), rough=.5)
        b.ball((0, -.04, .02), (.17, .13, .15), col, s=14, n=9, rough=.5)


def gift(b, at, size, col, rib, turn=0, R=None):
    """wrapped box standing on `at`"""
    x, y, z = size
    with b.group(at, (R or Matrix.Identity(3)) @ rot(z=turn)):
        e = min(size) * .05
        b.rbox((0, 0, z * .42), (x, y, z * .84), col, e, rough=.5, soft=2)
        b.rbox((0, 0, z * .88), (x * 1.06, y * 1.06, z * .24), col, e, rough=.5, soft=2)
        w = min(x, y) * .19
        for h, zz, g in ((z * .80, z * .41, 1.025), (z * .25, z * .885, 1.085)):
            b.rbox((0, 0, zz), (w, y * g, h), rib, e * .4, rough=.4)
            b.rbox((0, 0, zz), (x * g, w, h), rib, e * .4, rough=.4)
        bow(b, (0, 0, z * 1.05), min(x, y) * .50, rib, rot(x=-.25))


def cane(b, at, k, R=None):
    """candy cane with real spiral stripes"""
    stripe = lambda i, j: RED if j % 9 < 4 else GREEN if j % 9 == 6 else SNOW   # the mesh itself is twisted, so stripes stay clean
    with b.group(at, R, k):
        b.sweep([(0, 0, 0), (0, 0, .35), (0, 0, .70), (.03, 0, .86), (.16, 0, .97), (.30, 0, .90), (.35, 0, .74)], .062, SNOW, s=18, per=6, rough=.25, paint=stripe, twist=.30)


def teddy(b, at, k, R=None, scarf=RED, legs=True):
    fur, pale = '#b27a45', '#ecd2a8'
    with b.group(at, R, k):
        b.ball((0, 0, .30), (.24, .21, .28), fur, s=18, n=12, rough=.8)
        b.ball((0, -.09, .29), (.16, .14, .19), pale, s=14, n=10, rough=.8)
        b.ball((0, -.01, .70), (.24, .22, .22), fur, s=20, n=14, rough=.8)
        b.ball((0, -.17, .65), (.11, .10, .085), pale, s=14, n=9, rough=.8)
        b.ball((0, -.265, .685), (.036, .024, .026), INK, s=10, n=6, rough=.25)
        b.sweep([(-.045, -.255, .625), (0, -.268, .608), (.045, -.255, .625)], .008, INK, s=6, per=3)
        for x in (-1, 1):
            b.ball((x * .19, .02, .87), (.085, .055, .085), fur, s=14, n=9, rough=.8)
            b.ball((x * .19, -.022, .87), (.052, .03, .052), pale, s=10, n=7, rough=.8)
            b.ball((x * .092, -.192, .745), (.024, .016, .030), INK, s=10, n=7, rough=.25)
            b.ball((x * .092 - .007, -.207, .757), .007, SNOW, s=6, n=5, rough=.25)
            if legs:
              b.sweep([(x * .19, -.02, .46), (x * .31, -.08, .36), (x * .33, -.14, .25)], [.075, .078, .072], fur, s=12, per=3, rough=.8)
            if not legs:   # looks out of a sack
                continue
            b.sweep([(x * .13, -.05, .10), (x * .19, -.21, .085), (x * .20, -.30, .11)], [.095, .092, .085], fur, s=12, per=3, rough=.8)
            b.ball((x * .20, -.385, .115), (.060, .018, .062), pale, s=12, n=7, rough=.8)
        b.hoop((0, -.01, .52), (0, 0, 1), .17, (.045, .05), scarf, s=8, n=14)
        bow(b, (0, -.21, .52), .15, scarf)


def shoe(b, x, col, k=1.0, sole=INK, y=0):
    """rounded boot foot standing on z = 0"""
    turn = rot(z=x * .9)
    b.grid([[V((x, y, z)) + turn @ V((math.cos(TAU * j / 26) * .078 * g * k * (1 + .10 * max(0, -math.sin(TAU * j / 26))), (math.sin(TAU * j / 26) * .140 * g - .040 + .03 * (1 - g)) * k, 0)) for j in range(26)] for z, g in ((.02 * k, 1), (.05 * k, 1.02), (.08 * k, .97), (.11 * k, .84), (.135 * k, .60), (.145 * k, .30))], col, .4)
    b.grid([[V((x, y, z)) + turn @ V((math.cos(TAU * j / 26) * .078 * g * k * (1 + .10 * max(0, -math.sin(TAU * j / 26))), (math.sin(TAU * j / 26) * .140 * g - .040) * k, 0)) for j in range(26)] for z, g in ((0, 1.0), (.006 * k, 1.07), (.024 * k, 1.08), (.030 * k, 1.0))], sole, .8)


def mitten(b, at, d, palm, col, k=1.0, thumb=1):
    d = V(d).normalized()
    n = (V(palm) - d * V(palm).dot(d)).normalized()
    w = d.cross(n).normalized() * thumb
    R = Matrix((w, n, d)).transposed()
    if R.determinant() < 0:
        R = Matrix((-w, n, d)).transposed()
    b.ball(V(at) + d * .062 * k, (.056 * k, .036 * k, .078 * k), col, R, s=16, n=11, rough=.8)
    b.sweep([V(at) + w * .035 * k + d * .02 * k, V(at) + w * .070 * k + d * .055 * k, V(at) + w * .078 * k + d * .090 * k], [.024 * k, .024 * k, .020 * k], col, s=10, per=3, rough=.8)


def sack(b, at, k, col='#a87b4c', rope=GOLD, turn=0):
    folds = lambda u, i: 1 + (.024 * math.cos(u * TAU * 7 + 1) + .016 * math.cos(u * TAU * 3)) * min(1, i / 8)
    with b.group(at, rot(z=turn), k):
        prof = spline([(.20, 0), (.27, .05), (.300, .18), (.285, .34), (.232, .47), (.205, .53), (.232, .585), (.262, .635), (.250, .650), (.215, .620), (.185, .55), (.18, .52)], 3)
        b.lathe(prof, col, s=42, wave=folds, rough=.9)
        b.hoop((0, 0, .53), (0, 0, 1), .214, .017, rope, s=8, n=24, wave=lambda u, i: 1 + .18 * math.cos(u + i * 1.6))


def star(n, R, r, turn=0):
    return [(math.sin(turn + math.pi * i / n) * (r if i % 2 else R), math.cos(turn + math.pi * i / n) * (r if i % 2 else R)) for i in range(2 * n)]


def gem_star(b, at, R, thick, col, n=5, r=None, turn=0, M=None, rough=.4):
    """faceted star with a raised centre"""
    ring = star(n, R, r or R * .42, turn)
    vs = [V((x, 0, z)) for x, z in ring] + [V((0, -thick, 0)), V((0, thick, 0))]
    m, M = len(ring), M or Matrix.Identity(3)
    b.add([V(at) + M @ v for v in vs], [[i, (i + 1) % m, m] for i in range(m)] + [[(i + 1) % m, i, m + 1] for i in range(m)], col, rough, smooth=False)


def holly(b, at, k, R=None, berries=3):
    with b.group(at, R, k):
        for a in (-.62, .62, 2.3):
            b.leaf((0, 0, 0), (math.sin(a) * 1, -.10, math.cos(a) * 1 if a < 1 else -.6), (0, -1, 0), .62, .19, '#2c7044', droop=.12, fold=.25, nv=9, nu=4, thick=.02, teeth=1, rough=.4)
        for i in range(berries):
            a = TAU * i / max(1, berries) + .5
            b.ball((math.cos(a) * .095, -.10, math.sin(a) * .095), .088, RED, s=12, n=8, rough=.25)


def pine(b, path, r, n, seed=1, closed=False, per=5, lights=0):
    """fir garland: a dark core with needle tufts, baubles where asked"""
    rng = random.Random(seed)
    pts = [V(p) for p in spline(path, per, closed)]
    b.sweep(path, r * .62, PINE, s=9, per=per, closed=closed, fur=.35, rough=.85)
    tones = ['#2f7a4b', '#276a41', '#3b8a57', '#22593a']
    m = len(pts)
    for i in range(n):
        f = (i + rng.random()) / n * (m if closed else m - 1)
        j, t = int(f) % m, f % 1
        p, q = pts[j], pts[(j + 1) % m]
        d = (q - p).normalized()
        a = rng.random() * TAU
        s1 = d.orthogonal().normalized()
        out = s1 * math.cos(a) + d.cross(s1) * math.sin(a)
        c = p.lerp(q, t)
        tip = c + (out + d * rng.uniform(.1, .9)).normalized() * r * rng.uniform(1.10, 1.55)
        w = r * .23
        s2 = (tip - c).orthogonal().normalized()
        s3 = (tip - c).normalized().cross(s2)
        base = [c + (s2 * math.cos(TAU * v / 4) + s3 * math.sin(TAU * v / 4)) * w for v in range(4)]
        b.add(base + [tip], [[0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4], [3, 2, 1, 0]], rng.choice(tones), .8)
    return pts


def wreath(b, at, R, r, M=None, seed=3):
    with b.group(at, M):
        pine(b, [(math.sin(TAU * i / 12) * R, 0, math.cos(TAU * i / 12) * R) for i in range(12)], r, int(230 * R / .3), seed, True, 2)
        for i in range(9):
            a = TAU * (i + .5) / 9
            b.ball((math.sin(a) * R, -r * .85, math.cos(a) * R), r * (.42 if i % 2 else .34), (RED, GOLD, SNOW)[i % 3], s=12, n=8, rough=.25)
        bow(b, (0, -r * 1.05, -R * .98), r * 2.5, RED)


def sock(b, k, col=RED, trim=GREEN, at=(0, 0, 0), R=None, deco='flakes'):
    """Christmas stocking: opening at the top, toe towards +x, standing on its sole at z = 0"""
    path = [(-.10, 0, 1.00), (-.095, 0, .80), (-.085, 0, .60), (-.070, 0, .42), (-.005, 0, .245), (.13, 0, .165), (.28, 0, .150), (.385, 0, .155)]
    rad = [(.175, .125), (.170, .122), (.162, .118), (.160, .118), (.172, .122), (.146, .122), (.140, .124), (.118, .108)]
    full = spline([list(p) + list(r) for p, r in zip(path, rad)], 7 if k > .6 else 4)
    n, s = len(full) - 1, 30 if k > .6 else 18

    def paint(i, j):   # sweep adds three cap rings in front
        t = (i - 4) / n
        if t > .855:
            return trim
        if t > .815:
            return SNOW if trim != SNOW else GOLD
        if deco == 'stripes' and .10 < t < .56:
            return SNOW if int(t * 26) % 4 == 0 else trim if int(t * 26) % 4 == 2 else col
        return col
    with b.group(at, R, k):
        b.sweep(path, rad, col, s=s, per=7 if k > .6 else 4, rough=.85, end=.8, paint=paint, wave=lambda u, i: 1 + .010 * math.cos(u * 15))
        b.ball((-.075, 0, .175), (.112, .121, .125), trim, s=20, n=12, rough=.85)   # heel patch
        b.sweep([(-.10 + math.cos(TAU * i / 14) * .175, math.sin(TAU * i / 14) * .128, .985) for i in range(14)], (.085, .040), SNOW, s=16, per=5, closed=True, side=(0, 0, 1), fur=.50, freq=24, rough=.9)
        b.hoop((-.265, 0, 1.095), (0, 1, 0), .055, .013, col, s=8, n=14)
        if deco == 'flakes':
            for y in (-1, 1) if k > .6 else (-1,):
                for x, z, r in ((-.09, .74, .062), (-.075, .50, .048)):
                    q = V((x, y * .1235, z))
                    for a in range(3):
                        d = V((math.cos(math.pi * a / 3 + .52), 0, math.sin(math.pi * a / 3 + .52)))
                        b.sweep([q - d * r, q + d * r], .0075, SNOW, s=6, per=3, rough=.8)
                        for e in (-1, 1) if k > .6 else ():
                            for g in (-.9, .9):
                                b.sweep([q + d * e * r * .55, q + rot(y=g) @ d * e * r * .92], .0055, SNOW, s=5, per=2, rough=.8)


def flame(b, at, h, w, turn=0):
    """three nested tongues, each a little brighter"""
    for k, col in ((1, '#f0662a'), (.74, '#fba53a'), (.46, '#ffe08a')):
        with b.group(at, rot(z=turn)):
            y = -w * .92 * (1 - k)
            b.sweep([(0, y, .02 * h), (w * .10, y, h * .22 * k), (-w * .06, y, h * .55 * k), (w * .14, y, h * .82 * k), (w * .05, y, h * k)], [w * .40 * k, w * .55 * k, w * .42 * k, w * .18 * k, w * .02], col, s=12, per=4, rough=GLOW, end=.6)


def candle(b, at, h, r, col=SNOW, lit=True):
    x, y, z = at
    b.lathe([(r * .94, 0), (r, h * .05), (r, h * .94), (r * .90, h), (r * .62, h * .985)], col, at, s=18, rough=.5)
    for a, l in ((.4, .34), (2.3, .22), (4.4, .40)):
        b.sweep([(x + math.cos(a) * r * .98, y + math.sin(a) * r * .98, z + h * .96), (x + math.cos(a) * r * 1.02, y + math.sin(a) * r * 1.02, z + h * (1 - l))], [r * .15, r * .22], col, s=7, per=3, rough=.5)
    b.sweep([(x, y, z + h * .97), (x + r * .05, y, z + h + r * .45)], r * .09, INK, s=5, per=2)
    if lit:
        flame(b, (x, y, z + h + r * .25), r * 2.6, r * 1.1)


# ---------- the nine objects ----------
def santa(b):
    b.detail = .62
    tab = [(.46, .262, .236, 0), (.56, .262, .240, -.004), (.68, .276, .262, -.020), (.80, .286, .272, -.030), (.92, .268, .246, -.022), (1.04, .228, .186, -.004), (1.13, .190, .136, .004), (1.19, .130, .098, .006), (1.225, .072, .068, .008)]

    def on(az, z, off=0):
        rx, ry, cy = curve(tab, z)
        return V((math.sin(az) * (rx + off), -math.cos(az) * (ry + off) + cy, z))
    b.grid([[on(TAU * j / 40, .46 + .765 * i / 26) for j in range(40)] for i in range(27)], RED, .85)
    ring = lambda z, off: [on(TAU * j / 24, z, off) for j in range(24)]
    b.sweep(ring(.475, .010), .046, SNOW, s=12, per=4, closed=True, fur=.45, freq=24, rough=.9)
    b.sweep([on(0, z, .006) for z in (.49, .60, .72, .84, .96, 1.08, 1.15)], [(.040, .026)] * 7, SNOW, s=12, per=7, side=(1, 0, 0), fur=.45, freq=24, rough=.9)
    b.sweep(ring(.752, .008), [(.040, .016)] * 24, '#2a2326', s=10, per=2, closed=True, side=(0, 0, 1), rough=.4)
    q = on(0, .752, .030)
    b.sweep([q + V((x * .062, 0, z * .054)) for x, z in ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))], .0125, GOLD, s=8, per=3, closed=True, rough=.25)
    b.sweep([q + V((-.056, -.004, 0)), q + V((.012, -.012, 0))], .009, GOLD, s=7, per=2, rough=.25)
    for z in (.875, .975, 1.07):
        b.ball(on(0, z, .034), (.019, .011, .019), GOLD, s=12, n=7, rough=.25)
    # legs and boots
    for x in (-1, 1):
        b.sweep([(x * .115, 0, .50), (x * .122, -.004, .42), (x * .125, 0, .34)], [.112, .104, .086], DEEP, s=18, per=4, rough=.85)
        b.sweep([(x * .125, .004, .29), (x * .125, .006, .18), (x * .126, .004, .08)], [.094, .086, .080], '#2a2326', s=20, per=4, rough=.4)
        shoe(b, x * .128, '#2a2326', 1.12)
        b.hoop((x * .125, .003, .295), (0, 0, 1), .090, .036, SNOW, s=10, n=14, per=3, fur=.45, freq=26, rough=.9)
        b.sweep([(x * .125 + math.sin(t) * .087, -math.cos(t) * .087 + .004, .13) for t in (-1.2, -.6, 0, .6, 1.2)], [(.010, .006)] * 5, '#4a3f42', s=6, per=2, side=(0, 0, 1), rough=.4)
    # arms: one waves, one rests on the sack
    for pts, palm, th in ((((.175, .004, 1.115), (.290, -.010, 1.050), (.385, -.045, 1.075), (.435, -.075, 1.200), (.455, -.085, 1.290)), (0, -1, 0), 1), (((-.175, .004, 1.115), (-.290, -.020, 1.000), (-.355, -.060, .880), (-.430, -.110, .800), (-.485, -.130, .755)), (.1, .2, -1), -1)):
        b.sweep(pts, [.092, .098, .088, .080, .076], RED, s=20, per=5, rough=.85)
        w, d = V(pts[-1]), (V(pts[-1]) - V(pts[-2])).normalized()
        b.hoop(w + d * .006, d, .064, .034, SNOW, s=10, n=12, per=3, fur=.45, freq=26, rough=.9)
        mitten(b, w + d * .010, d, palm, GREEN, 1.18, th)
    # head
    k = 1.0
    F.face(b, SKIN, '#f4efe4', 'grin')
    H = F.HEAD
    for x in (-1, 1):   # heavier brows
        b.sweep([F.on_head(x * .18, 1.30, 1.03), F.on_head(x * .38, 1.235, 1.05), F.on_head(x * .60, 1.33, 1.03)], [.013, .019, .008], '#fbf8f0', s=9, per=4, rough=.9)
    b.ball(F.on_head(0, 1.77, 1.045), (.032, .032, .028), '#e9a792', s=14, n=9, rough=.6)
    F.shell(b, '#f7f3ea', 62, 100, 122, thick=1.06, ripple=.014, locks=26, rough=.9)
    white = '#f9f6ee'
    # beard: one carved volume, its grooves drift sideways as they fall
    nu, nv = 72, 14
    span = 1.62

    def lock(u, t, back=False):
        az = u * span
        c = max(0, math.cos(az * .93))
        z0 = -.095 - .012 * c + .115 * abs(u) ** 1.5
        ln = .05 + .33 * c ** .85
        r = .196 + (.072 * math.sin(math.pi * min(1, .10 + t * .86)) - .070 * t) * (.35 + .65 * c)
        g = .5 + .5 * math.cos(az * 15 + 1.1 * math.sin(t * 5.2 + abs(az)) * (1 if u > 0 else -1))
        r += .015 * (g ** .6 - .5) * min(1, t * 6) - (.060 if back else 0) * (1 - t * .7)
        tip = .028 * g * t ** 2
        return H + V((math.sin(az) * r * (1 - .20 * t * t), -math.cos(az) * r - .012 - .018 * t, z0 - ln * t - tip))
    vs = [lock(j / nu * 2 - 1, i / nv, bk) for bk in (False, True) for i in range(nv + 1) for j in range(nu + 1)]
    w, q0 = nu + 1, (nu + 1) * (nv + 1)
    fs = [[i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j] for i in range(nv) for j in range(nu)]
    rim = [j for j in range(w)] + [i * w + nu for i in range(1, nv + 1)] + [nv * w + j for j in range(nu - 1, -1, -1)] + [i * w for i in range(nv - 1, 0, -1)]
    b.add(vs, fs + [[q0 + q for q in f[::-1]] for f in fs] + [[rim[q], q0 + rim[q], q0 + rim[(q + 1) % len(rim)], rim[(q + 1) % len(rim)]] for q in range(len(rim))], white, .9)
    b.sweep([F.on_head(-.17, 1.985, 1.035), F.on_head(0, 2.045, 1.045), F.on_head(.17, 1.985, 1.035)], [.006, .012, .006], '#b0483f', s=9, per=4)
    for x in (-1, 1):
        b.sweep([F.on_head(x * .02, 1.86, 1.07), F.on_head(x * .20, 1.90, 1.12), F.on_head(x * .42, 1.98, 1.13), F.on_head(x * .62, 1.90, 1.12), F.on_head(x * .70, 1.76, 1.13)], [.022, .034, .030, .018, .005], SNOW, s=12, per=5, rough=.9)
    # hat
    b.sweep([(0, .022, 1.612), (0, .028, 1.690), (.018, .036, 1.770), (.095, .042, 1.838), (.190, .032, 1.812), (.245, .012, 1.722)], [(.205, .205), (.172, .176), (.118, .125), (.080, .085), (.055, .058), (.034, .034)], RED, s=28, per=6, rough=.85, end=.12, wave=lambda u, i: 1 + .018 * math.cos(u * 3 + i * .5))
    b.sweep([V((math.sin(TAU * i / 18) * .206, -math.cos(TAU * i / 18) * .203 + .020, 1.606 + .024 * math.cos(TAU * i / 18))) for i in range(18)], .048, SNOW, s=12, per=4, closed=True, fur=.45, freq=24, rough=.9)
    b.ball((.250, .006, 1.677), .062, SNOW, s=22, n=14, rough=.9, shape=lambda p: p * (1 + .22 * noise.noise(p * 3.2)))
    # sack
    sack(b, (-.60, .02, 0), 1.0, '#9b6f43')
    gift(b, (-.50, .02, .53), (.17, .15, .19), GREEN, GOLD, .3, rot(y=.18))
    gift(b, (-.685, .05, .565), (.15, .14, .20), RED, SNOW, -.3, rot(y=-.25))
    teddy(b, (-.60, -.09, .46), .36, rot(x=.12), GREEN, False)
    cane(b, (-.63, .14, .50), .46, rot(y=-.10, z=.4))


def reindeer(b):
    fur, pale, dark, horn = '#a06a3f', '#ead3ae', '#5b3a25', '#d9b98a'
    tab = [(-.44, .080, .105, .945), (-.36, .150, .180, .925), (-.20, .185, .212, .895), (0, .185, .205, .880), (.20, .190, .205, .890), (.36, .168, .185, .905), (.46, .090, .110, .925)]

    def on(a, y, off=0):
        rx, rz, cz = curve(tab, y)
        return V((math.sin(a) * (rx + off), y, cz + math.cos(a) * (rz + off)))
    rows = [-.44 + .90 * i / 26 for i in range(27)]
    shade = lambda i, j: pale if abs((j + .5) / 40 - .5) < .13 else fur
    vs = [on(TAU * j / 40, y) for y in rows for j in range(40)]
    fs = [[i * 40 + j, (i + 1) * 40 + j, (i + 1) * 40 + (j + 1) % 40, i * 40 + (j + 1) % 40] for i in range(26) for j in range(40)]
    b.add(vs + [on(0, -.44) * .5 + on(math.pi, -.44) * .5 + V((0, -.03, 0)), on(0, .46) * .5 + on(math.pi, .46) * .5 + V((0, .03, 0))], fs + [[1040 + 40, j, (j + 1) % 40] for j in range(40)] + [[1040 + 41, 1040 + (j + 1) % 40, 1040 + j] for j in range(40)], [shade(i, j) for i in range(26) for j in range(40)] + [fur] * 80, .85)
    # legs
    for x in (-1, 1):
        b.sweep([(x * .080, -.27, .96), (x * .102, -.30, .84), (x * .115, -.315, .66), (x * .112, -.300, .46), (x * .112, -.305, .24), (x * .112, -.315, .10)], [(.055, .070), (.080, .102), (.066, .078), (.048, .052), (.036, .038), (.046, .048)], fur, s=16, per=5, rough=.85)
        b.sweep([(x * .070, .285, .985), (x * .100, .315, .860), (x * .122, .335, .68), (x * .118, .385, .47), (x * .115, .375, .26), (x * .115, .345, .10)], [(.060, .085), (.088, .135), (.080, .108), (.050, .058), (.037, .040), (.047, .049)], fur, s=16, per=5, rough=.85)
        for y, xx in ((-.315, .112), (.345, .115)):
            b.sweep([(x * xx, y, .185), (x * xx, y - .002, .115)], [(.043, .046), (.052, .056)], pale, s=14, per=3, rough=.9, fur=.25, freq=30)
            for e in (-1, 1):   # cloven hoof
                b.sweep([(x * xx + e * .024, y - .002, .095), (x * xx + e * .027, y - .022, .030)], [(.028, .046), (.031, .062)], INK, s=12, per=3, end=.45, rough=.4)
    b.sweep([(0, .43, .97), (0, .50, 1.03), (0, .56, 1.07)], [.055, .062, .025], pale, s=12, per=4, fur=.35, freq=20, rough=.9)
    # neck and head
    b.sweep([(0, -.30, .93), (0, -.42, 1.04), (0, -.49, 1.18), (0, -.53, 1.31)], [(.150, .185), (.122, .150), (.100, .116), (.098, .100)], fur, s=22, per=5, rough=.85)
    b.sweep([(0, -.455, .88), (0, -.545, 1.00), (0, -.590, 1.13), (0, -.600, 1.22)], [(.090, .055), (.100, .058), (.080, .045), (.045, .03)], pale, s=16, per=5, fur=.40, freq=17, rough=.95)
    b.sweep([(0, -.48, 1.385), (0, -.57, 1.385), (0, -.69, 1.335), (0, -.80, 1.285), (0, -.85, 1.265)], [(.095, .095), (.122, .118), (.098, .094), (.080, .070), (.066, .056)], fur, s=24, per=5, side=(1, 0, 0), rough=.85)
    b.sweep([(0, -.755, 1.262), (0, -.825, 1.243), (0, -.870, 1.238)], [(.078, .056), (.082, .060), (.064, .044)], pale, s=20, per=4, side=(1, 0, 0), rough=.85)
    b.ball((0, -.905, 1.300), (.052, .048, .047), '#d8232c', s=20, n=14, rough=.25)
    b.ball((-.016, -.942, 1.322), (.012, .008, .010), SNOW, s=8, n=6, rough=.25)
    b.sweep([(-.046, -.872, 1.228), (-.026, -.896, 1.216), (0, -.903, 1.212), (.026, -.896, 1.216), (.046, -.872, 1.228)], .0055, dark, s=6, per=4)
    for x in (-1, 1):
        R = rot(z=x * .95)
        b.ball((x * .103, -.640, 1.405), (.024, .016, .034), INK, R, s=14, n=10, rough=.25)
        b.ball((x * .112, -.660, 1.419), (.008, .006, .010), SNOW, R, s=8, n=6, rough=.25)
        b.sweep([(x * .078, -.662, 1.468), (x * .102, -.622, 1.474), (x * .116, -.585, 1.450)], [.005, .008, .004], dark, s=7, per=3)
        # ear
        b.leaf((x * .095, -.500, 1.440), (x * 1, .12, .22), (0, -1, .15), .185, .062, fur, droop=-.05, fold=.55, nv=8, nu=6, thick=.016, rough=.85)
        b.leaf((x * .110, -.512, 1.443), (x * 1, .12, .22), (0, -1, .15), .135, .038, pale, droop=-.05, fold=.55, nv=6, nu=4, thick=.004, rough=.85)
        # antler
        A = [V(p) for p in ((x * .050, -.515, 1.470), (x * .115, -.470, 1.580), (x * .225, -.425, 1.690), (x * .265, -.430, 1.830), (x * .215, -.470, 1.965))]
        b.sweep(A, [.026, .024, .021, .017, .008], horn, s=11, per=6, rough=.7)
        for p, q, e, r in (((x * .100, -.480, 1.555), (x * .120, -.590, 1.640), (x * .105, -.650, 1.720), .017), ((x * .215, -.428, 1.680), (x * .315, -.440, 1.730), (x * .375, -.465, 1.820), .016), ((x * .262, -.428, 1.800), (x * .340, -.420, 1.880), (x * .360, -.430, 1.965), .014), ((x * .258, -.435, 1.860), (x * .175, -.480, 1.885), (x * .130, -.500, 1.940), .011)):
            b.sweep([p, q, e], [r, r * .85, r * .4], horn, s=9, per=5, rough=.7)
        b.hoop((x * .056, -.511, 1.480), (x * .5, .3, .9), .024, .012, dark, s=7, n=10)
    b.sweep([(0, -.57, 1.495), (0, -.625, 1.510), (0, -.665, 1.475)], [.040, .034, .010], fur, s=10, per=4, fur=.4, freq=26, rough=.9)
    # blanket with gold fringe
    n, m = 14, 18
    edge = 1.28
    shell = lambda off: [on(-edge + 2 * edge * j / m, -.13 + .36 * i / n, off) for i in range(n + 1) for j in range(m + 1)]
    w, k = m + 1, (n + 1) * (m + 1)
    fs = [[i * w + j, (i + 1) * w + j, (i + 1) * w + j + 1, i * w + j + 1] for i in range(n) for j in range(m)]
    cols = [GOLD if i in (1, n - 2) or j in (1, m - 2) else RED for i in range(n) for j in range(m)]
    rim = [j for j in range(w)] + [i * w + m for i in range(1, n + 1)] + [n * w + j for j in range(m - 1, -1, -1)] + [i * w for i in range(n - 1, 0, -1)]
    b.add(shell(.022) + shell(-.004), fs + [[k + q for q in f[::-1]] for f in fs] + [[rim[q], k + rim[q], k + rim[(q + 1) % len(rim)], rim[(q + 1) % len(rim)]] for q in range(len(rim))], cols + cols + [RED] * len(rim), .85)
    for x in (-1, 1):
        for i in range(10):
            p = on(x * edge, -.115 + .33 * i / 9, .012)
            b.sweep([p, p + V((x * .006, 0, -.045))], [.009, .013], GOLD, s=6, per=2, rough=.5)
        o = (on(x * .80, .05, .5) - on(x * .80, .05)).normalized()
        gem_star(b, on(x * .80, .05, .024), .066, .012, GOLD, M=Matrix((V((0, -x, 0)), o, V((0, -x, 0)).cross(o) * (-1 if V((0, -x, 0)).cross(o).z < 0 else 1))).transposed(), rough=.3)
    # collar with bells
    C = [V((math.sin(TAU * i / 20) * .160, -.440 + .072 * math.cos(TAU * i / 20), 1.005 + math.cos(TAU * i / 20) * .158)) for i in range(20)]
    b.sweep(C, (.030, .014), GREEN, s=10, per=2, closed=True, side=(0, -.8, .4), rough=.6)
    for i in (5, 6, 7, 8, 12, 13, 14, 15):
        a = TAU * i / 20
        p = V((math.sin(a) * .170, -.455 + .080 * math.cos(a), 1.000 + math.cos(a) * .172))
        b.ball(p + V((0, -.025, -.014)), .030, GOLD, s=14, n=10, rough=.25)
        b.sweep([p + V((-.016, -.050, -.026)), p + V((.016, -.050, -.026))], .004, dark, s=5, per=2)
    bow(b, (0, -.600, .930), .150, RED, rot(x=.12))


def sleigh(b):
    top = [(-.62, .30), (-.70, .46), (-.80, .62), (-.86, .74), (-.80, .84), (-.68, .85), (-.61, .77), (-.55, .64), (-.44, .54), (-.24, .50), (0, .50), (.20, .56), (.36, .70), (.48, .90), (.58, 1.06), (.70, 1.12), (.79, 1.05), (.80, .92), (.74, .70), (.68, .48), (.60, .30)]
    out = spline(top, 5)
    shape = [(p[0], p[1]) for p in out] + [(.30, .27), (0, .26), (-.30, .27)]
    # sides: the flat shape lies in y/z, so turn it a quarter
    M = rot(z=math.pi / 2)
    for x in (-1, 1):
        b.plate(shape, .045, RED, (x * .34, 0, 0), M, bevel=.012, rough=.4)
        b.sweep([(x * .34, p[0], p[1]) for p in top], .026, GOLD, s=10, per=5, rough=.3)
        inner = spline([(-.50, .345), (-.62, .47), (-.70, .62), (-.735, .72), (-.70, .765), (-.655, .74), (-.60, .60), (-.46, .47), (-.22, .425), (.02, .425), (.25, .49), (.42, .64), (.55, .87), (.64, .985), (.70, .98), (.71, .88), (.66, .66), (.58, .42), (.50, .345), (0, .325)], 3, True)
        b.sweep([(x * .366, p[0], p[1]) for p in inner[::3]], .008, GOLD, s=6, per=2, closed=True, rough=.3)
        holly(b, (x * .372, .16, .415), .125, rot(z=x * math.pi / 2))
        gem_star(b, (x * .368, .575, .74), .075, .018, GOLD, M=M, rough=.3)
        # runner and its posts
        run = [(.86, .06), (.60, .045), (.20, .040), (-.30, .040), (-.66, .055), (-.92, .150), (-1.055, .33), (-1.045, .51), (-.945, .60), (-.845, .555), (-.835, .455), (-.900, .420)]
        b.sweep([(x * .33, y, z) for y, z in run], [(.030, .020)] * 9 + [(.028, .018), (.024, .016), (.018, .012)], GOLD, s=12, per=6, side=(1, 0, 0), rough=.3)
        for y0, y1 in ((-.40, -.46), (.02, .02), (.44, .52)):
            b.sweep([(x * .33, y0, .30), (x * .345, (y0 + y1) / 2, .19), (x * .33, y1, .06)], [.024, .017, .024], GOLD, s=10, per=4, rough=.3)
            b.ball((x * .342, (y0 + y1) / 2, .19), .030, GOLD, s=12, n=8, rough=.3)
        for y0, y1 in ((-.40, .02), (.02, .44)):
            b.sweep([(x * .33, y0, .115), (x * .33, y0 + .10, .20), (x * .33, (y0 + y1) / 2, .235), (x * .33, y1 - .10, .20), (x * .33, y1, .115)], .011, GOLD, s=8, per=4, rough=.3)
    # floor, curved dash and back, following the side outline
    floor = spline([(-.755, .72), (-.70, .60), (-.62, .44), (-.52, .33), (-.30, .30), (.10, .30), (.50, .32), (.62, .46), (.67, .66), (.71, .90), (.71, 1.03)], 4)
    prev = None
    vs = []
    for off in (0, .028):
        for i, (y, z) in enumerate(floor):
            a, c = floor[max(i - 1, 0)], floor[min(i + 1, len(floor) - 1)]
            d = V((0, c[0] - a[0], c[1] - a[1])).normalized()
            up = V((0, -d.z, d.y)) * off
            vs += [V((x * .33, y, z)) + up for x in (-1, -.5, 0, .5, 1)]
    m = len(floor)
    k = m * 5
    fs = [[i * 5 + j, i * 5 + j + 1, (i + 1) * 5 + j + 1, (i + 1) * 5 + j] for i in range(m - 1) for j in range(4)]
    rim = [j for j in range(5)] + [i * 5 + 4 for i in range(1, m)] + [(m - 1) * 5 + j for j in range(3, -1, -1)] + [i * 5 for i in range(m - 2, 0, -1)]
    b.add(vs, fs + [[k + q for q in f[::-1]] for f in fs] + [[rim[q], rim[(q + 1) % len(rim)], k + rim[(q + 1) % len(rim)], k + rim[q]] for q in range(len(rim))], DEEP, .5)
    b.sweep([(-.33, -.755, .72), (0, -.765, .72), (.33, -.755, .72)], .026, GOLD, s=10, per=4, rough=.3)
    b.sweep([(-.33, .71, 1.04), (0, .73, 1.085), (.33, .71, 1.04)], .030, GOLD, s=10, per=5, rough=.3)
    # driver's bench with a buttoned back
    b.rbox((0, -.09, .43), (.60, .30, .20), DARKWOOD, .02)
    b.rbox((0, -.10, .555), (.61, .33, .10), GREEN, .045, rough=.8, soft=2)
    b.rbox((0, .075, .70), (.61, .09, .34), GREEN, .04, rot(x=-.14), rough=.8, soft=2)
    for x in (-.2, 0, .2):
        for z in (.63, .76):
            b.ball((x, .022 + (z - .70) * .14, z), (.016, .010, .016), GOLD, s=10, n=6, rough=.3)
    # the load
    sack(b, (.06, .40, .32), 1.16, '#a87b4c', turn=.4)
    gift(b, (.16, .34, .94), (.20, .18, .20), RED, GOLD, .35, rot(y=.14, x=.10))
    gift(b, (-.02, .46, .96), (.18, .17, .24), '#3f6fa8', SNOW, -.3, rot(y=-.12))
    teddy(b, (.00, .26, .88), .40, rot(x=.08), RED, False)
    cane(b, (.12, .52, .90), .52, rot(y=.12, z=-.4))
    gift(b, (-.23, .20, .33), (.15, .15, .30), GREEN, SNOW, .1)
    # lanterns on the dash
    for x in (-.27, .27):
        b.sweep([(x, -.79, .76), (x, -.86, .82), (x, -.90, .80)], .010, GOLD, s=7, per=4, rough=.3)
        b.lathe([(.034, 0), (.038, .008), (.030, .014)], GOLD, (x, -.90, .665), s=12, rough=.3)
        b.lathe([(.027, .014), (.031, .05), (.027, .09)], '#ffe08a', (x, -.90, .665), s=12, rough=GLOW)
        b.lathe([(.036, .09), (.038, .098), (.014, .125), (.006, .135)], GOLD, (x, -.90, .665), s=12, rough=.3)
    wreath(b, (0, -.735, .52), .115, .036, rot(x=.42), 5)


def fireplace(b):
    b.detail = .42
    rng = random.Random(4)
    tones = ['#a9553f', '#b5624a', '#9c4b38', '#bd6f55', '#a75a48']
    mortar, stone, wood = '#d8c8b4', '#cbbfae', '#8a5a36'
    b.rbox((0, -.10, .05), (1.80, .92, .10), stone, .025, soft=2, cut=(8, 4, 1))
    b.rbox((0, .16, .72), (1.36, .34, 1.26), mortar, .01)                 # core behind the bricks
    b.rbox((0, .20, 1.80), (1.06, .26, .82), '#efe3d0', .02, soft=2, cut=(8, 1, 7))          # plastered chimney breast
    b.rbox((0, .19, 2.205), (1.16, .34, .050), '#f6ecdc', .016, soft=2)
    b.rbox((0, .195, 2.165), (1.11, .30, .040), '#e6d6bf', .012)
    # brick piers and lintel, individually laid
    W, Hh, D = .205, .092, .50
    face_y = -.02

    def brick(x, z, w, d=.10, y=None, R=None, h=Hh):
        b.tile((x, (face_y if y is None else y) + rng.uniform(-.006, .006), z), (w - .014, d, h - .014), rng.choice(tones), .012, R)
    for r in range(13):
        z = .15 + r * Hh
        cells = [(-.70, -.70 + W), (-.70 + W, -.70 + 2 * W)] if r % 2 == 0 else [(-.70, -.70 + W / 2), (-.70 + W / 2, -.70 + 1.5 * W), (-.70 + 1.5 * W, -.70 + 2 * W)]
        if r < 7:
            for a, c in cells:
                brick((a + c) / 2, z, c - a)
                brick(-(a + c) / 2, z, c - a)
        else:
            spots = [-.70 + (W / 2 if r % 2 else 0) + W * i for i in range(-1, 8)]
            for a in spots:
                a, c = max(a, -.70), min(a + W, .70)
                if c - a < .04:
                    continue
                mid = (a + c) / 2
                if math.hypot(mid / 1.0, (z - .62)) > .425:
                    brick(mid, z, c - a)
        for x in (-1, 1):   # returns along the sides
            for y in ((.09, .26) if r % 2 else (.05, .21, .33)):
                b.tile((x * .695, y, z), (.155 if y < .3 else .06, .05, Hh - .014), rng.choice(tones), .010, rot(z=x * math.pi / 2))
    for i in range(13):   # arch stones
        a = math.pi * (i + .5) / 13
        R = rot(y=math.pi / 2 - a)
        b.tile((math.cos(a) * .355, face_y - .022, .625 + math.sin(a) * .355), (.078, .11, .125), '#d9c6a6' if i != 6 else '#efe0c2', .014, R, rough=.8)
    for x in (-1, 1):
        for r in range(5):
            b.tile((x * .355, face_y - .022, .155 + r * .1), (.125, .11, .090), '#d9c6a6', .014, rough=.8)
    # fire chamber: a dark niche in front of the core
    arch = [(-.30, .10)] + [(-math.cos(math.pi * i / 14) * .30, .625 + math.sin(math.pi * i / 14) * .30) for i in range(15)] + [(.30, .10)]
    b.plate(arch, .012, '#3a2a25', (0, -.018, 0), bevel=.003, rough=.9)
    # fire
    for x, y, z, l, t in ((0, -.17, .150, .40, .10), (-.03, -.09, .160, .42, -.16), (.02, -.13, .225, .36, .22)):
        with b.group((x, y, z), rot(z=t)):
            b.sweep([(-l / 2, 0, 0), (0, .004, .006), (l / 2, 0, 0)], [.040, .043, .039], '#6e452b', s=12, per=4, end=.12, fur=.22, freq=18, rough=.9)
            for e in (-1, 1):
                b.ball((e * (l / 2 + .006), 0, 0), (.004, .031, .031), '#d6a873', s=12, n=6, rough=.8)
    for x, y, h, w, t in ((0, -.12, .40, .20, .2), (-.12, -.10, .27, .15, -.4), (.12, -.11, .30, .15, .6), (.05, -.17, .20, .11, 0)):
        flame(b, (x, y, .20), h, w, t)
    for i in range(9):
        b.ball((rng.uniform(-.20, .20), rng.uniform(-.24, -.10), .112), rng.uniform(.014, .024), '#e2582a', s=7, n=5, rough=GLOW)
    for x in (-.22, .22):   # andirons
        b.sweep([(x, -.235, .105), (x, -.235, .25), (x, -.235, .27)], [.012, .010, .012], '#3a3436', s=8, per=3, rough=.4)
        b.ball((x, -.235, .30), .028, GOLD, s=14, n=10, rough=.3)
    b.sweep([(-.22, -.235, .17), (.22, -.235, .17)], .010, '#3a3436', s=8, per=3, rough=.4)
    # mantel
    b.rbox((0, .08, 1.335), (1.46, .46, .06), wood, .015, soft=2)
    b.rbox((0, .06, 1.392), (1.64, .56, .062), '#9a683f', .020, soft=2, cut=(10, 3, 1))
    for x in (-1, 1):
        b.sweep([(x * .60, -.10, 1.10), (x * .60, -.125, 1.19), (x * .60, -.185, 1.27), (x * .60, -.19, 1.31)], [(.050, .035), (.052, .040), (.056, .040), (.056, .035)], wood, s=12, per=4, side=(1, 0, 0), rough=.7)
    # garland and lights along the mantel
    path = [(-.80, -.225, 1.30), (-.66, -.245, 1.375), (-.44, -.250, 1.300), (-.22, -.250, 1.375), (0, -.255, 1.305), (.22, -.250, 1.375), (.44, -.250, 1.300), (.66, -.245, 1.375), (.80, -.225, 1.30)]
    pts = pine(b, path, .052, 230, 9)
    for i, p in enumerate(pts[1:-1:2]):
        b.ball(p + V((0, -.042, -.006)), .021 if i % 2 else .015, (RED, '#ffd76a', GOLD, SNOW)[i % 4], s=10, n=7, rough=GLOW if i % 4 == 1 else .25)
    for x in (-.66, -.22, .22, .66):
        bow(b, (x, -.305, 1.385), .070, RED)
    # stockings
    for x, col, trim, deco in ((-.47, RED, GREEN, 'flakes'), (0, GREEN, RED, 'stripes'), (.47, RED, SNOW, 'flakes')):
        sock(b, .33, col, trim, (x - .005, -.190, .905) if x else (x, -.225, .895), rot(y=.05), deco)
    # above: wreath, candles, a clock and a little tree
    wreath(b, (0, .050, 1.81), .205, .070, None, 12)
    for x, h in ((-.62, .20), (-.51, .13), (.60, .16)):
        b.lathe([(.050, 0), (.052, .010), (.020, .016), (.016, .030), (.040, .040), (.044, .048), (.034, .050)], GOLD, (x, .04, 1.423), s=18, rough=.3)
        candle(b, (x, .04, 1.468), h, .029, CREAM)
    b.lathe([(.040, 0), (.046, .06), (.036, .064)], '#b5624a', (.44, .04, 1.423), s=14, rough=.7)
    for z, r, h in ((.06, .092, .13), (.13, .074, .11), (.195, .052, .10)):
        b.lathe([(r * .6, z), (r, z + .012), (r * .55, z + h * .55), (.006, z + h)], '#2f7a4b', (.44, .04, 1.423), s=22, rough=.85, wave=lambda u, i: 1 + .10 * math.cos(u * TAU * 7) * (i < 3))
    gem_star(b, (.44, .04, 1.738), .030, .010, GOLD, rough=.3)
    gift(b, (-.68, -.36, .10), (.20, .18, .17), GREEN, GOLD, .3)
    gift(b, (.70, -.34, .10), (.18, .18, .24), '#3f6fa8', SNOW, -.25)
    gift(b, (.56, -.44, .10), (.15, .13, .11), RED, GOLD, .4)


def snowglobe(b):
    # turned base
    b.lathe([(.40, 0), (.435, .012), (.44, .045), (.415, .065), (.405, .085), (.415, .10), (.39, .16), (.355, .215), (.335, .235)], '#7a2a26', s=64, rough=.4)
    b.lathe([(.345, .222), (.380, .236), (.384, .262), (.366, .290), (.358, .318), (.372, .334), (.366, .350), (.335, .356), (.31, .34)], GOLD, s=64, rough=.3)
    b.hoop((0, 0, .058), (0, 0, 1), .432, .012, GOLD, s=8, n=40, rough=.3)
    for i in range(16):
        a = TAU * i / 16
        gem_star(b, (math.sin(a) * .405, -math.cos(a) * .405, .148), .026, .008, GOLD, M=rot(z=a) @ rot(x=.22), rough=.3) if i % 16 not in (0, 1, 15) else None
    b.rbox((0, -.413, .142), (.20, .022, .072), GOLD, .010, rot(x=-.20), rough=.3, soft=2)
    for x in (-.06, 0, .06):
        gem_star(b, (x, -.428, .142), .020, .006, '#7a2a26', M=rot(x=-.20), rough=.4)
    C, R = V((0, 0, .66)), .455
    # snow floor and scene inside
    b.lathe([(math.sqrt(.455 ** 2 - (z - .66) ** 2) * .982, z) for z in (.268, .31, .35, .39, .420)] + [(.36, .440), (.28, .458), (.16, .478), (.02, .485)], SNOW, s=48, rough=.9, wave=lambda u, i: 1 + (.015 * math.cos(u * TAU * 3) if i > 2 else 0))
    with b.group((.06, .05, .465)):   # cottage
        b.rbox((0, 0, .075), (.24, .19, .16), '#b9774a', .008, soft=1)
        for z in (.03, .065, .10, .135):
            for y in (-1, 1):
                b.sweep([(-.130, y * .098, z), (.130, y * .098, z)], .0175, '#a8683f', s=8, per=2, rough=.8)
            for x in (-1, 1):
                b.sweep([(x * .122, -.105, z), (x * .122, .105, z)], .0175, '#b9774a', s=8, per=2, rough=.8)
        gable = [(-.12, .15), (.12, .15), (0, .285)]
        b.plate(gable, .20, '#b9774a', bevel=.005, rough=.8)
        for x in (-1, 1):
            b.rbox((x * .080, 0, .232), (.215, .265, .020), '#7b3a2c', .008, rot(y=x * .845))
            b.rbox((x * .083, 0, .252), (.220, .275, .032), SNOW, .015, rot(y=x * .845), rough=.9, soft=2)
        b.sweep([(0, -.135, .312), (0, 0, .318), (0, .135, .312)], .024, SNOW, s=10, per=4, rough=.9)
        b.rbox((.075, .05, .315), (.045, .045, .11), '#a9553f', .006)
        b.rbox((.075, .05, .375), (.056, .056, .022), SNOW, .010, rough=.9, soft=2)
        b.rbox((-.035, -.116, .060), (.056, .014, .105), '#5e2f22', .006)
        b.ball((-.018, -.126, .058), .005, GOLD, s=8, n=5, rough=.3)
        b.rbox((.058, -.116, .080), (.058, .012, .052), '#ffd76a', .004, rough=GLOW)
        for s, p in (((.066, .014, .007), 0), ((.007, .014, .058), 1)):
            b.rbox((.058, -.120, .080), s, DARKWOOD, .002)
        b.ball((0, -.106, .205), (.020, .006, .020), '#ffd76a', s=14, n=6, rough=GLOW)
        wreath(b, (-.035, -.128, .085), .016, .006, None, 2)

    def fir(x, y, z, k):
        with b.group((x, y, z), None, k):
            b.sweep([(0, 0, -.02), (0, 0, .10)], .030, DARKWOOD, s=8, per=2)
            for i, (h, r, t) in enumerate(((.06, .175, .20), (.17, .145, .18), (.275, .110, .165), (.370, .072, .150))):
                w = lambda u, j, q=i: 1 + .10 * math.cos(u * TAU * 8 + q) * (j < 3)
                b.lathe([(r * .5, h + .012), (r, h), (r * .90, h + .030), (r * .45, h + t * .6), (.008, h + t)], '#2f7a4b' if i % 2 else '#276a41', s=32, rough=.85, wave=w)
                b.lathe([(r * .70, h + .045), (r * .78, h + .058), (r * .50, h + t * .58), (r * .2, h + t * .86), (.004, h + t + .012)], SNOW, s=32, rough=.9, wave=w)
            gem_star(b, (0, 0, .555), .048, .018, GOLD, rough=.3)
    fir(-.185, .06, .455, .72)
    fir(.26, -.02, .435, .44)
    fir(-.05, .24, .455, .56)
    with b.group((-.135, -.175, .455), rot(z=-.2), .17):   # snowman
        b.ball((0, 0, .20), .24, SNOW, s=16, n=12, rough=.9)
        b.ball((0, 0, .53), .175, SNOW, s=16, n=12, rough=.9)
        b.ball((0, 0, .79), .135, SNOW, s=16, n=12, rough=.9)
        b.sweep([(0, -.12, .79), (0, -.24, .775)], [.030, .006], '#e8822e', s=8, per=2)
        for x in (-1, 1):
            b.ball((x * .05, -.122, .83), .019, INK, s=8, n=6, rough=.25)
            b.sweep([(x * .15, 0, .57), (x * .28, -.02, .66), (x * .36, -.02, .74)], [.017, .015, .009], DARKWOOD, s=6, per=3)
        b.hoop((0, 0, .665), (0, 0, 1), .125, .045, RED, s=8, n=14)
        b.sweep([(.05, -.14, .65), (.07, -.19, .52), (.07, -.20, .42)], [(.045, .02)] * 3, RED, s=8, per=3)
        b.lathe([(.16, .885), (.165, .90), (.105, .905), (.10, 1.05), (.02, 1.055)], INK, s=18, rough=.6)
    with b.group((.165, -.225, .450), rot(z=.3)):
        gift(b, (0, 0, 0), (.062, .058, .055), RED, GOLD)
        gift(b, (.062, .035, 0), (.05, .05, .075), GREEN, SNOW, .4)
    rng = random.Random(11)
    n = 0
    while n < 46:   # snow in the air
        p = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-.1, 1))) * R * .90
        if p.length > R * .88 or (p + C - V((.06, .05, .60))).length < .17:
            continue
        b.ball(p + C, rng.uniform(.0055, .0100), SNOW, s=6, n=5, rough=.9)
        n += 1
    low = math.asin((.262 - C.z) / R) if abs((.262 - C.z) / R) < 1 else -1.0
    b.lathe([(math.cos(t) * R, C.z + math.sin(t) * R) for t in [low + (math.pi / 2 - .02 - low) * i / 26 for i in range(27)]], '#ffffff', s=56, rough=GLASS)
    for az, la, w, h in ((-.80, .52, .16, .52), (-.52, .02, .055, .13)):   # window light on the glass
        rows, vs = 18, []
        for i in range(rows + 1):
            t = i / rows * 2 - 1
            half = w * math.sqrt(max(0, 1 - t * t)) * .5
            for j in (-1, 0, 1):
                e, a = la + h * t, az + (half * j) / max(.3, math.cos(la + h * t)) + .10 * t * t
                vs.append(C + V((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * (R * 1.004))
        k = len(vs)
        fs = [[i * 3 + j, i * 3 + j + 1, (i + 1) * 3 + j + 1, (i + 1) * 3 + j] for i in range(rows) for j in range(2)]
        ring = [i * 3 for i in range(rows + 1)] + [i * 3 + 2 for i in range(rows, -1, -1)]
        b.add(vs + [C + (v - C) * .996 for v in vs], fs + [[k + q for q in f[::-1]] for f in fs] + [[ring[q], k + ring[q], k + ring[(q + 1) % len(ring)], ring[(q + 1) % len(ring)]] for q in range(len(ring))], '#ffffff', SHINE)


def nutcracker(b):
    b.detail = .92
    coat, trim, white, black, blue = '#c4262e', GOLD, '#f7f3ea', '#29242a', '#27406e'
    b.lathe([(.36, 0), (.385, .012), (.385, .070), (.365, .090), (.34, .094)], GREEN, s=48, rough=.4)
    b.hoop((0, 0, .046), (0, 0, 1), .384, .011, GOLD, s=8, n=40, rough=.3)
    for x in (-1, 1):
        shoe(b, x * .118, black, 1.08, '#17141a', -.01)
    for x in (-1, 1):
        b.lathe([(.082, .10), (.086, .16), (.080, .24), (.090, .36), (.098, .385), (.098, .40), (.085, .405)], black, (x * .118, .012, 0), s=24, rough=.3)
        b.hoop((x * .118, .012, .392), (0, 0, 1), .095, .011, GOLD, s=7, n=20, rough=.3)
        b.lathe([(.075, .39), (.086, .43), (.092, .55), (.100, .66), (.098, .72)], white, (x * .118, .010, 0), s=24, rough=.5)
        b.sweep([(x * .213, .010, .42), (x * .219, .010, .56), (x * .222, .010, .68)], [(.012, .006)] * 3, GOLD, s=7, per=3, side=(0, 1, 0), rough=.3)
    # coat with a flared skirt
    b.lathe([(.18, .640), (.262, .630), (.268, .645), (.246, .74), (.222, .815), (.218, .84), (.236, .95), (.250, 1.05), (.240, 1.12), (.195, 1.165), (.11, 1.185), (.08, 1.19)], coat, s=48, sy=.80, rough=.4)
    b.hoop((0, 0, .643), (0, 0, 1), .266, .013, GOLD, s=8, n=40, squash=.80, rough=.3)
    b.lathe([(.215, .800), (.236, .802), (.232, .858), (.212, .860)], white, s=48, sy=.82, rough=.4)
    b.rbox((0, -.196, .830), (.085, .020, .075), GOLD, .010, rough=.3, soft=2)
    b.rbox((0, -.206, .830), (.048, .012, .040), white, .006, rough=.4)
    front = lambda x, z: V((x, -.80 * math.sqrt(max(0, curve([(.84, .218), (.95, .236), (1.05, .250), (1.12, .240)], z)[0] ** 2 - x * x)), z))
    b.sweep([front(0, z) + V((0, -.004, 0)) for z in (.87, .94, 1.01, 1.08, 1.12)], [(.052, .010)] * 5, white, s=10, per=4, side=(1, 0, 0), rough=.5)
    for z in (.895, .955, 1.015, 1.075):
        for x in (-1, 1):
            b.ball(front(x * .100, z) + V((x * .003, -.010, 0)), (.0165, .010, .0165), GOLD, s=12, n=7, rough=.25)
        b.sweep([front(x * .1, z) + V((0, -.008, 0)) for x in (-1, -.5, 0, .5, 1)], .0060, GOLD, s=6, per=3, rough=.3)
    b.lathe([(.10, 1.165), (.118, 1.17), (.118, 1.215), (.10, 1.22)], blue, s=30, rough=.4)
    b.hoop((0, 0, 1.213), (0, 0, 1), .116, .008, GOLD, s=7, n=24, rough=.3)
    # arms: turned wood; right hand holds a halberd-like staff, left hand rests on the sword
    for x in (-1, 1):
        b.ball((x * .268, 0, 1.095), (.090, .088, .080), coat, s=20, n=12, rough=.4)
        b.lathe([(.070, 0), (.098, .010), (.104, .022), (.080, .045), (.03, .056)], GOLD, (x * .262, 0, 1.135), s=26, rot=rot(y=x * .30), rough=.3)
        for i in range(14):
            a = TAU * i / 14
            p = V((x * .262, 0, 1.140)) + rot(y=x * .30) @ V((math.cos(a) * .096, math.sin(a) * .096, 0))
            b.sweep([p, p + V((math.cos(a) * .008, math.sin(a) * .008, -.042))], [.009, .010], GOLD, s=6, per=2, rough=.35)
    armR = [(.285, 0, 1.080), (.325, -.020, .960), (.330, -.075, .880), (.318, -.165, .885)]
    armL = [(-.285, 0, 1.080), (-.318, -.004, .960), (-.318, -.020, .840), (-.300, -.045, .740)]
    for pts in (armR, armL):
        b.sweep(pts, [.066, .064, .060, .056], coat, s=18, per=5, rough=.4)
        p, d = V(pts[-1]), (V(pts[-1]) - V(pts[-2])).normalized()
        b.sweep([p - d * .040, p + d * .004], .064, blue, s=18, per=2, end=.2, rough=.4)
        b.hoop(p - d * .040, d, .062, .007, GOLD, s=7, n=18, rough=.3)
        b.ball(p + d * .040, (.046, .046, .046), white, s=16, n=11, rough=.6)
    # staff
    sx, sy = .318, -.222
    b.sweep([(sx, sy, .094), (sx, sy, .80), (sx, sy, 1.52)], .0155, WOOD, s=12, per=4, end=.3, rough=.5)
    for i in range(4):
        b.ball((sx + .012 * (1 if i % 2 else -1), sy - .018, .905 - i * .020 + .012), (.026, .024, .012), white, s=10, n=7, rough=.6)
    b.lathe([(.016, 0), (.030, .012), (.018, .026), (.024, .040), (.036, .085), (.024, .150), (.004, .215)], GOLD, (sx, sy, 1.50), s=18, rough=.25)
    b.plate([(0, .045), (.040, .042), (.068, -.005), (.095, .022), (.108, .070), (.095, .118), (.068, .145), (.040, .098), (0, .095)], .016, '#d8dce2', (sx + .012, sy, 1.41), bevel=.004, rough=.25)
    bow(b, (sx, sy - .022, 1.385), .055, RED)
    # head: painted wooden block with a working jaw
    skin = '#efc4a0'
    b.lathe([(.100, 1.205), (.165, 1.225), (.182, 1.265), (.186, 1.38), (.186, 1.52), (.170, 1.55)], skin, s=40, sy=.94, rough=.4)
    b.rbox((0, -.165, 1.300), (.150, .055, .110), skin, .018, rough=.4, soft=2)                       # jaw
    b.rbox((0, -.190, 1.352), (.130, .014, .040), INK, .006)                                       # mouth
    for i in range(6):
        b.rbox((-.0475 + .019 * i, -.198, 1.362), (.0175, .012, .024), SNOW, .004, rough=.25)
        b.rbox((-.0475 + .019 * i, -.200, 1.338), (.0175, .012, .016), SNOW, .004, rough=.25)
    b.sweep([(0, -.176, 1.462), (0, -.212, 1.430), (0, -.205, 1.408)], [.018, .027, .022], '#e8b08c', s=12, per=4, rough=.4)
    for x in (-1, 1):
        R = rot(z=x * .36)
        b.ball((x * .068, -.163, 1.462), (.030, .012, .034), SNOW, R, s=16, n=10, rough=.25)
        b.ball((x * .066, -.173, 1.460), (.018, .008, .021), '#2d62a0', R, s=14, n=9, rough=.25)
        b.ball((x * .066, -.180, 1.460), (.010, .005, .012), INK, R, s=10, n=7, rough=.25)
        b.ball((x * .060, -.184, 1.468), .0042, SNOW, s=6, n=5, rough=.25)
        b.sweep([(x * .028, -.182, 1.508), (x * .070, -.180, 1.524), (x * .110, -.158, 1.506)], [.009, .012, .006], INK, s=8, per=4)
        b.ball((x * .105, -.150, 1.405), (.027, .010, .023), '#e58f7c', rot(z=x * .62), s=14, n=7, rough=.5)
        b.sweep([(x * .008, -.204, 1.392), (x * .050, -.214, 1.388), (x * .095, -.196, 1.402), (x * .128, -.170, 1.432)], [.013, .018, .013, .004], '#f7f3ea', s=10, per=5, rough=.8)
        b.ball((x * .186, .005, 1.415), (.018, .030, .040), skin, s=12, n=8, rough=.4)
    rng = random.Random(6)
    for i in range(17):   # beard and hair locks
        a = -1.25 + 2.5 * i / 16
        p = V((math.sin(a) * .150, -math.cos(a) * .150 - .020, 1.272 + .035 * abs(a)))
        ln = .185 - .055 * abs(a) + rng.uniform(-.012, .012)
        b.sweep([p, p + V((math.sin(a) * .020, -.020, -ln * .5)), p + V((math.sin(a) * .004, -.008, -ln))], [.024, .025, .006], '#f7f3ea', s=9, per=4, rough=.9)
    for i in range(19):
        a = 1.30 + (TAU - 2.6) * i / 18
        p = V((math.sin(a) * .184, -math.cos(a) * .174, 1.530))
        b.sweep([p, p + V((math.sin(a) * .018, -math.cos(a) * .018, -.12)), p + V((math.sin(a) * .014, -math.cos(a) * .012, -.245))], [.026, .031, .014], '#f7f3ea', s=9, per=4, rough=.9)
    # shako
    b.lathe([(.19, 1.525), (.202, 1.530), (.202, 1.585), (.196, 1.590), (.190, 1.70), (.200, 1.85), (.212, 1.885), (.212, 1.905), (.19, 1.925), (.05, 1.935)], black, s=48, sy=.96, rough=.3)
    for z, r, w in ((1.558, .205, .024), (1.892, .213, .013)):
        b.sweep([(math.cos(TAU * i / 36) * r, math.sin(TAU * i / 36) * r * .96, z) for i in range(36)], (w, .008), GOLD, s=8, per=1, closed=True, side=(0, 0, 1), rough=.3)
    rows = [[V((math.sin(a) * (.198 + e * .070 * math.cos(a * .85)), -math.cos(a) * (.190 + e * .070 * math.cos(a * .85)), 1.533 - .026 * e - o)) for a in [-1.05 + 2.1 * j / 16 for j in range(17)]] for o, es in ((0, (0, .35, .7, 1)), (.012, (1, .7, .35, 0))) for e in es]
    nr = len(rows)
    b.add([p for r in rows for p in r], [[i * 17 + j, i * 17 + j + 1, ((i + 1) % nr) * 17 + j + 1, ((i + 1) % nr) * 17 + j] for i in range(nr) for j in range(16)] + [[i * 17 for i in range(nr)], [i * 17 + 16 for i in range(nr)][::-1]], black, .3)
    gem_star(b, (0, -.196, 1.715), .078, .020, GOLD, n=8, r=.044, rough=.25)
    b.ball((0, -.212, 1.715), (.026, .012, .026), RED, s=14, n=8, rough=.25)
    b.sweep([(-.185, -.075, 1.85), (-.10, -.185, 1.795), (0, -.215, 1.780), (.10, -.185, 1.795), (.185, -.075, 1.85)], .010, GOLD, s=8, per=5, rough=.3, wave=lambda u, i: 1 + .25 * math.cos(u + i * 1.5))
    b.lathe([(.016, 0), (.026, .02), (.018, .045)], GOLD, (0, -.165, 1.900), s=14, rough=.3)
    b.sweep([(0, -.165, 1.93), (0, -.168, 2.02), (0, -.160, 2.11), (0, -.150, 2.17)], [.032, .052, .044, .016], RED, s=16, per=6, fur=.45, freq=26, rough=.9)
    # sword
    b.sweep([(-.345, -.020, .760), (-.372, .010, .50), (-.398, .045, .24)], [(.016, .024), (.014, .021), (.010, .015)], black, s=10, per=4, rough=.3)
    b.sweep([(-.345, -.020, .770), (-.350, -.014, .715)], .024, GOLD, s=10, per=2, end=.3, rough=.3)
    b.sweep([(-.396, .043, .275), (-.400, .048, .225)], [.017, .012], GOLD, s=10, per=2, rough=.3)
    # the lever on the back
    b.sweep([(0, .150, 1.36), (0, .235, 1.28), (0, .285, 1.02), (0, .300, .78)], [(.040, .018), (.038, .020), (.032, .017), (.040, .014)], WOOD, s=12, per=5, side=(1, 0, 0), rough=.5)


def figure_robe(b, at, h, robe, mantle, hair, skin=TAN, kneel=False, turn=0, beard=None, arms='pray', bow_head=0):
    """small robed figure; h is the height of the crown"""
    k = h / 1.70
    with b.group(at, rot(z=turn), k):
        drop = .42 if kneel else 0
        with b.group((0, 0, -drop)):
            if kneel:
                tab = [(.42, .36, .34, .10), (.50, .37, .36, .10), (.62, .30, .30, .06), (.78, .205, .180, .01), (.95, .185, .140, 0), (1.10, .180, .125, 0), (1.18, .125, .090, 0), (1.225, .062, .060, 0)]
            else:
                tab = [(0, .285, .250, .02), (.10, .270, .235, .02), (.40, .225, .190, .01), (.70, .185, .150, 0), (.95, .185, .140, 0), (1.10, .182, .125, 0), (1.18, .125, .090, 0), (1.225, .062, .060, 0)]
            lo = tab[0][0]

            def on(az, z, off=0):
                rx, ry, cy = curve(tab, z)
                g = 1 + .055 * math.cos(az * 8) * max(0, min(1, (.95 - z) / .5))
                return V((math.sin(az) * (rx + off) * g, -math.cos(az) * (ry + off) * g + cy, z))
            b.grid([[on(TAU * j / 34, lo + (1.225 - lo) * i / 12) for j in range(34)] for i in range(13)], robe, .85)
            b.sweep([on(TAU * j / 22, .86, .006) for j in range(22)], (.018, .010), GOLD, s=7, per=2, closed=True, side=(0, 0, 1), rough=.6)
            # mantle: a sheet over the shoulders and back
            nu, nv = 22, 8
            half = lambda t: 2.35 - .25 * t
            vs = [on(math.pi + (j / nu * 2 - 1) * half(i / nv), 1.205 - (1.205 - lo - .02) * i / nv, off) for off in (.030, .008) for i in range(nv + 1) for j in range(nu + 1)]
            w, q0 = nu + 1, (nu + 1) * (nv + 1)
            fs = [[i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j] for i in range(nv) for j in range(nu)]
            rim = [j for j in range(w)] + [i * w + nu for i in range(1, nv + 1)] + [nv * w + j for j in range(nu - 1, -1, -1)] + [i * w for i in range(nv - 1, 0, -1)]
            b.add(vs, fs + [[q0 + q for q in f[::-1]] for f in fs] + [[rim[q], q0 + rim[q], q0 + rim[(q + 1) % len(rim)], rim[(q + 1) % len(rim)]] for q in range(len(rim))], mantle, .85)
            for x in (-1, 1):
                if arms == 'pray':
                    pts = [(x * .165, .0, 1.120), (x * .245, -.050, .960), (x * .160, -.200, .930), (x * .040, -.265, 1.000)]
                elif x > 0:
                    pts = [(x * .165, .0, 1.120), (x * .260, -.050, .980), (x * .300, -.170, .960), (x * .305, -.260, 1.010)]
                else:
                    pts = [(x * .165, .0, 1.120), (x * .250, -.040, .940), (x * .180, -.180, .880), (x * .050, -.235, .920)]
                b.sweep(pts, [.068, .070, .064, .060], robe, s=14, per=4, rough=.85)
                d = (V(pts[-1]) - V(pts[-2])).normalized()
                b.ball(V(pts[-1]) + d * .035, (.030, .030, .048), skin, s=12, n=8, rough=.6)
            with b.group((0, 0, 1.24), rot(x=bow_head)):
                with b.group((0, 0, -1.24)):
                    b.sweep([(0, .008, 1.15), (0, .005, 1.30)], .058, skin, s=14, per=3, rough=.6)
                    F.face(b, skin, hair, 'smile', beard, beard)
                    if beard:
                        F.shell(b, hair, 54, 92, 118, thick=1.06, ripple=.012, locks=24, s=26, n=6)
                        F.shell(b, mantle, 50, 88, 128, thick=1.115, ripple=.004, locks=12, rough=.85, s=26, n=6)
                        b.sweep([F.on_head(TAU * j / 20, math.radians(50 + 16 * (1 - math.cos(TAU * j / 20)) / 2), 1.125) for j in range(20)], .013, GOLD, s=8, per=2, closed=True, rough=.6)
                    else:
                        F.shell(b, hair, 50, 92, 110, thick=1.05, ripple=.010, locks=22, part=.5, s=26, n=6)
                        F.shell(b, mantle, 44, 100, 150, thick=1.125, ripple=.006, locks=16, rough=.85, s=26, n=6)
                        b.sweep([(-.225, .02, 1.42), (-.215, .02, 1.28), (-.15, -.01, 1.18)], [(.03, .09), (.035, .10), (.03, .06)], mantle, s=12, per=4, rough=.85)
                        b.sweep([(.225, .02, 1.42), (.215, .02, 1.28), (.15, -.01, 1.18)], [(.03, .09), (.035, .10), (.03, .06)], mantle, s=12, per=4, rough=.85)
                        b.sweep([(0, .20, 1.45), (0, .20, 1.30), (0, .13, 1.17)], [(.17, .05), (.17, .05), (.15, .04)], mantle, s=14, per=4, side=(1, 0, 0), rough=.85)


def lamb(b, at, k, turn=0):
    with b.group(at, rot(z=turn), k):
        wool = lambda p: p * (1 + .20 * noise.noise(p * 3.6))
        b.ball((0, .02, .20), (.20, .30, .19), '#f6f0e2', s=30, n=20, rough=.95, shape=wool)
        for x in (-1, 1):
            b.sweep([(x * .12, -.20, .10), (x * .13, -.33, .055), (x * .12, -.40, .050)], [.045, .040, .034], '#6d5546', s=10, per=3, rough=.8)
            b.sweep([(x * .12, -.40, .050), (x * .12, -.43, .045)], .036, INK, s=9, per=2, rough=.5)
        b.ball((0, -.29, .40), (.105, .125, .115), '#e9d6bd', s=20, n=14, rough=.8)
        b.ball((0, -.23, .475), (.115, .115, .085), '#f6f0e2', s=20, n=13, rough=.95, shape=wool)
        b.ball((0, -.395, .375), (.058, .045, .046), '#f1e2cd', s=14, n=9, rough=.8)
        b.ball((0, -.436, .392), (.017, .010, .012), '#c98a7c', s=8, n=6, rough=.5)
        for x in (-1, 1):
            b.ball((x * .058, -.392, .428), (.013, .010, .018), INK, s=10, n=7, rough=.25)
            b.leaf((x * .090, -.265, .455), (x * 1, .05, -.25), (0, -1, .3), .125, .040, '#e9d6bd', droop=.25, fold=.4, nv=5, thick=.012, rough=.8)
        b.ball((0, .32, .23), (.05, .06, .05), '#f6f0e2', s=12, n=9, rough=.95, shape=wool)


def nativity(b):
    b.detail = .53
    rng = random.Random(2)
    earth, straw = '#b48d5c', ['#e3bf6c', '#d6ae58', '#edcf86', '#c99f4b']
    b.lathe([(.98, 0), (1.03, .015), (1.03, .055), (.98, .080), (.4, .085)], earth, s=60, sy=.72, rough=.95, wave=lambda u, i: 1 + .018 * math.cos(u * TAU * 5) + .012 * math.cos(u * TAU * 9))

    def beam(p, q, r=.040, col=DARKWOOD):
        p, q = V(p), V(q)
        b.sweep([p, p.lerp(q, .5) + V((rng.uniform(-.008, .008), 0, rng.uniform(-.008, .008))), q], [(r, r * .92)] * 3, col, s=8, per=2, end=.12, fur=.16, freq=9, rough=.9)

    def rod(p, q, r, col):
        d = (q - p).normalized()
        u = d.orthogonal().normalized()
        w = d.cross(u)
        c = [u, w, -u, -w]
        b.add([p + v * r for v in c] + [q + v * r * .6 for v in c], [[i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i] for i in range(4)] + [[3, 2, 1, 0], [4, 5, 6, 7]], col, .9, smooth=False)
    # stable
    for x in (-1, 1):
        beam((x * .76, -.34, .06), (x * .74, -.34, 1.26), .046)
        beam((x * .76, .42, .06), (x * .74, .42, 1.26), .046)
        beam((x * .76, -.40, 1.25), (x * .76, .48, 1.25), .040, WOOD)
        beam((x * .84, -.36, 1.19), (x * -.04, -.36, 1.80), .042, WOOD)
        beam((x * .84, .42, 1.19), (x * -.04, .42, 1.80), .042, WOOD)
        beam((x * .74, -.34, 1.06), (x * .52, -.35, 1.26), .028, WOOD)
    beam((-.82, -.345, 1.265), (.82, -.345, 1.265), .040, WOOD)
    beam((-.82, .42, 1.26), (.82, .42, 1.26), .040, WOOD)
    for i in range(11):   # plank wall behind
        x = -.70 + .14 * i
        b.tile((x, .435, .66 + rng.uniform(-.012, .012)), (.139, .030, 1.20), rng.choice(['#8d5f3a', '#7d5131', '#9a6a41']), .008, rough=.9)
        z = 1.28 + (1.55 - 1.08) * (1 - abs(x) / .80) / 2
        b.tile((x, .435, z + .01), (.139, .028, max(.05, (1.55 - 1.08) * (1 - abs(x) / .80))), rng.choice(['#8d5f3a', '#7d5131', '#9a6a41']), .008, rough=.9)
    a0 = math.atan2(.61, .88)
    for x in (-1, 1):   # thatch: overlapping rows of straw
        for row in range(6):
            t = row / 5
            c = V((x * (.90 - .80 * t), 0, 1.200 + .555 * t))
            R = rot(y=x * a0)
            b.rbox(c + V((0, .03, .030)), (.235, 1.06, .070), straw[row % 2], .030, R, rough=.95, soft=2)
            for i in range(28):
                y = -.50 + 1.06 * (i + rng.random() * .8) / 28
                p = c + V((0, y, .058))
                d = R @ V((x, 0, 0))
                rod(p - d * .15 + V((0, 0, .010)), p + d * rng.uniform(.135, .175) + V((0, rng.uniform(-.02, .02), -.012)), .014, rng.choice(straw))
    b.sweep([(0, -.54, 1.818), (0, .03, 1.832), (0, .60, 1.818)], .060, straw[1], s=12, per=6, fur=.4, freq=16, rough=.95)
    # star
    gem_star(b, (0, -.50, 2.06), .215, .050, '#ffd76a', n=4, r=.058, rough=GLOW)
    gem_star(b, (0, -.50, 2.06), .130, .040, '#ffe59a', n=4, r=.046, turn=math.pi / 4, rough=GLOW)
    b.sweep([(0, -.48, 1.82), (0, -.485, 1.90)], .012, GOLD, s=7, per=2, rough=.4)
    # manger with the child
    with b.group((0, -.20, .08)):
        for y in (-1, 1):
            for e in (-1, 1):
                b.sweep([(e * .17, y * .13, 0), (-e * .13, y * .13, .30)], .022, DARKWOOD, s=8, per=3, end=.2, rough=.9)
        for s in (-1, 1):
            for i in range(3):
                b.rbox((s * (.070 + .040 * i), 0, .175 + .040 * i), (.020, .40, .056), ('#9a6a41', '#8d5f3a', '#a87648')[i], .006, rot(y=s * .75), rough=.9)
        b.rbox((0, 0, .165), (.13, .38, .02), '#8d5f3a', .005)
        b.ball((0, 0, .235), (.145, .200, .060), straw[0], s=18, n=10, rough=.95)
        for i in range(54):
            a, r = rng.random() * TAU, rng.uniform(.4, 1)
            p = V((math.cos(a) * .13 * r, math.sin(a) * .19 * r, .262))
            rod(p, p + V((math.cos(a + rng.uniform(-1, 1)) * .085, math.sin(a + rng.uniform(-1, 1)) * .085, rng.uniform(-.02, .045))), .0055, rng.choice(straw))
        tilt = rot(x=-.42)
        with b.group((0, .02, .300), tilt):
            b.sweep([(0, -.140, -.010), (0, -.080, .012), (0, .010, .018), (0, .075, .012)], [.040, .066, .074, .050], '#fbf6ea', s=18, per=5, rough=.9)
            for y in (-.11, -.06, -.01, .04):
                b.sweep([(math.cos(t) * (.071 - .25 * max(0, -y - .06)), y + .018 * math.sin(t), .016 + math.sin(t) * (.071 - .25 * max(0, -y - .06))) for t in [math.pi * i / 8 for i in range(9)]], .0045, '#dcd0b8', s=5, per=2, rough=.9)
            with b.group((0, .190, .112), rot(x=-.42), .42):
                with b.group(-F.HEAD):
                    F.face(b, SKIN, '#7b5a3c', 'smile')
                    F.shell(b, '#fbf6ea', 58, 96, 126, thick=1.08, ripple=.004, locks=14, rough=.9, s=26, n=6)
            b.hoop((0, .250, .120), (0, .80, -.45), .126, .0065, '#ffd76a', s=7, n=26, rough=GLOW)
    figure_robe(b, (-.40, -.16, .08), .92, '#f0e4d2', '#3d6ea8', '#5a3a26', kneel=True, turn=.62, bow_head=.22)
    figure_robe(b, (.44, -.02, .08), 1.00, '#8a6a49', '#6d7f4d', '#4a3123', turn=-.50, beard='#4a3123', arms='staff', bow_head=.18)
    # staff in Joseph's hand
    S = V((.44, -.02, .08)) + rot(z=-.50) @ (V((.305, -.300, 0)) * (1.0 / 1.70))
    b.sweep([(S.x, S.y, .085), (S.x + .004, S.y, .45), (S.x, S.y, .88), (S.x + .010, S.y, 1.00), (S.x + .060, S.y - .02, 1.045), (S.x + .100, S.y - .03, 1.000)], .0135, WOOD, s=9, per=5, rough=.8)
    lamb(b, (.02, -.54, .085), .46, -.5)
    lamb(b, (-.66, -.40, .080), .40, .9)
    for i in range(60):   # loose straw on the ground
        a, r = rng.random() * TAU, math.sqrt(rng.random())
        p = V((math.cos(a) * .86 * r, math.sin(a) * .56 * r, .088))
        t = rng.random() * TAU
        rod(p, p + V((math.cos(t) * .07, math.sin(t) * .07, .006)), .0055, rng.choice(straw))
    # lantern on the front beam
    b.sweep([(-.46, -.375, 1.245), (-.46, -.385, 1.165)], .005, INK, s=5, per=2)
    b.lathe([(.030, 0), (.034, .008), (.030, .012)], '#5a4636', (-.46, -.385, 1.050), s=10, rough=.5)
    b.lathe([(.024, .012), (.028, .045), (.024, .08)], '#ffd76a', (-.46, -.385, 1.050), s=10, rough=GLOW)
    b.lathe([(.034, .08), (.030, .092), (.008, .115)], '#5a4636', (-.46, -.385, 1.050), s=10, rough=.5)


def poinsettia(b):
    rng = random.Random(8)
    # pot wrapped in gold foil with a ribbon
    b.lathe([(.20, 0), (.215, .008), (.235, .10), (.262, .25), (.275, .33), (.300, .352), (.310, .385), (.292, .392), (.262, .355), (.250, .33)], '#dba63a', s=80, rough=.3, wave=lambda u, i: 1 + (.022 * math.cos(u * TAU * 13) * max(0, min(1, (i - 2) / 4)) if i < 9 else 0))
    b.lathe([(.248, .32), (.10, .345), (.02, .35)], '#4a3324', s=30, rough=.95)
    b.sweep([(math.sin(TAU * i / 26) * .262, -math.cos(TAU * i / 26) * .262, .195) for i in range(26)], (.030, .010), RED, s=8, per=2, closed=True, side=(0, 0, 1), rough=.5)
    bow(b, (0, -.285, .200), .165, RED)
    heads = [((0, -.01, .800), (0, -.10, 1), 1.12), ((-.235, -.120, .665), (-.62, -.42, .9), .92), ((.235, -.135, .660), (.62, -.46, .9), .94), ((-.165, .185, .690), (-.42, .55, .95), .88), ((.200, .165, .695), (.55, .48, .95), .90), ((.01, -.290, .590), (.02, -.95, .72), .80)]
    for at, up, k in heads:
        at, up = V(at), V(up).normalized()
        b.sweep([(at.x * .25, at.y * .25, .33), (at.x * .55, at.y * .55, .33 + (at.z - .33) * .55), at], [.016, .014, .011], '#4f7d3b', s=8, per=4, rough=.7)
        a0 = rng.random() * TAU
        s1 = up.orthogonal().normalized()
        s2 = up.cross(s1)
        for n, long, wide, lift, col, off in ((6, .270, .084, .10, '#b51f2a', -.012), (6, .215, .070, .42, '#cd2a33', .004), (5, .140, .046, .85, '#dc3f43', .014)):
            for i in range(n):
                a = a0 + TAU * (i + .5 * (n == 6 and lift > .2)) / n + rng.uniform(-.10, .10)
                d = s1 * math.cos(a) + s2 * math.sin(a) + up * (lift + rng.uniform(-.06, .06))
                b.leaf(at + up * off, d, up, long * k * rng.uniform(.93, 1.06), wide * k, col, droop=.20, fold=.26, nv=6, nu=4 if n == 6 else 2, thick=.0035, point=1.15, rough=.7, vein='#e8686a' if col != '#dc3f43' else None)
        for i in range(8):   # the true flowers
            a = i * 2.4
            r = .0125 * math.sqrt(i)
            p = at + up * (.030 - .4 * r) * k + (s1 * math.cos(a) + s2 * math.sin(a)) * r * 1.25 * k
            b.ball(p, .0135 * k, '#7d9c3a', s=9, n=7, rough=.6)
            b.ball(p + up * .0110 * k, .0080 * k, '#f2c53d', s=8, n=6, rough=.4)
    for i in range(24):   # green leaves
        a = TAU * i / 24 * 2.0 + .2 * rng.random()
        z = (.430, .50, .57)[i % 3] + rng.uniform(-.02, .02)
        r = (.15, .13, .10)[i % 3]
        d = V((math.cos(a), math.sin(a), rng.uniform(.02, .34)))
        p = V((math.cos(a) * r, math.sin(a) * r, z))
        b.sweep([(p.x * .3, p.y * .3, z - .03), p], .007, '#5d8a42', s=6, per=2, rough=.7)
        b.leaf(p, d, (0, 0, 1), rng.uniform(.235, .285), .082, rng.choice(['#2f6d3c', '#387a45', '#286034']), droop=.32, fold=.24, nv=6, nu=4, thick=.0035, rough=.55, vein='#7aa865')


def stocking(b):
    sock(b, 1.0, RED, GREEN)
    # presents looking out of the top
    b.lathe([(.150, .93), (.150, 1.0), (.02, 1.01)], DEEP, (-.10, 0, 0), s=24, sy=.72, rough=.9)
    teddy(b, (-.075, -.030, .845), .40, rot(x=.05, z=.1), GREEN, False)
    cane(b, (-.170, .055, .92), .46, rot(y=-.10, z=.2))
    gift(b, (.030, .035, .965), (.115, .10, .16), GREEN, GOLD, .25, rot(y=.20))
    holly(b, (.040, -.150, .985), .115, rot(z=.25))


ALL = {'XM_SANTA': santa, 'XM_REINDEER': reindeer, 'XM_SLEIGH': sleigh, 'XM_FIREPLACE': fireplace, 'XM_SNOWGLOBE': snowglobe, 'XM_NUTCRACKER': nutcracker, 'XM_NATIVITY': nativity, 'XM_POINSETTIA': poinsettia, 'XM_STOCKING': stocking}


def build(objects, only):
    for name in only or objects:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        kit = Kit()
        objects[name](kit)
        kit.export(name)


if __name__ == '__main__':   # holidays_v1.py uses the pieces above
    build(ALL, ONLY)
