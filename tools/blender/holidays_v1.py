"""HOLIDAY-01 (Claude Opus 5.6, 2026-12-24): twenty objects for the great holidays of Taiwan and the United States, modelled from nothing.

  blender -b --factory-startup -P tools/blender/holidays_v1.py -- <outdir> [ID ...]

Same kit as christmas_v1.py: painted faces, baked contact shade, few materials, front towards glTF +Z (Blender -Y), standing on z = 0.
Chinese characters are drawn stroke by stroke below; no font outline is used.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from christmas_v1 import *

NAVY, LEAF, STONE = '#23406f', '#3f8a4a', '#b9b3a6'
SHI = [[(.20, .98), (.29, .88)], [(.06, .76), (.38, .76), (.05, .44)], [(.24, .60), (.24, 0)], [(.27, .50), (.39, .40)]]
GLYPHS = {
    '春': [[(.22, .90), (.78, .90)], [(.26, .76), (.74, .76)], [(.08, .62), (.92, .62)], [(.50, 1), (.46, .72), (.30, .50), (.05, .35)], [(.55, .62), (.72, .48), (.95, .35)], [(.32, .42), (.32, 0)], [(.32, .42), (.70, .42), (.70, 0)], [(.32, .22), (.70, .22)], [(.32, .03), (.70, .03)]],
    '福': SHI + [[(.46, .95), (.97, .95)], [(.54, .82), (.54, .61)], [(.54, .82), (.89, .82), (.89, .61)], [(.54, .62), (.89, .62)], [(.48, .47), (.48, 0)], [(.48, .47), (.95, .47), (.95, 0)], [(.48, .24), (.95, .24)], [(.715, .47), (.715, .02)], [(.48, .02), (.95, .02)]],
    '平': [[(.14, .92), (.86, .92)], [(.27, .79), (.36, .60)], [(.73, .79), (.64, .60)], [(.04, .48), (.96, .48)], [(.5, .92), (.5, 0)]],
    '安': [[(.5, 1), (.5, .89)], [(.10, .70), (.13, .86), (.89, .86), (.83, .72)], [(.46, .76), (.25, .33), (.50, .20), (.80, .02)], [(.70, .55), (.55, .23), (.15, .01)], [(.03, .52), (.97, .52)]],
    '祖': SHI + [[(.55, .92), (.55, .04)], [(.55, .92), (.87, .92), (.87, .04)], [(.55, .63), (.87, .63)], [(.55, .34), (.87, .34)], [(.44, .03), (.98, .03)]],
    '十': [[(.05, .55), (.95, .55)], [(.5, 1), (.5, 0)]],
}


def glyph(b, c, put, r, col, rough=.5):
    """a brushed character; put maps (x, z) in the unit square to a place on the surface"""
    for line in GLYPHS[c]:
        pts = [V(put(*p)) for p in line]
        for p, q in zip(pts, pts[1:]):
            b.sweep([p, p.lerp(q, .5), q], [r, r * .86, r * .95], col, s=6, per=1, rough=rough)


def flat(x, y, z, k):
    """placement for glyph: centred on (x, z), facing the front"""
    return lambda u, w: (x + (u - .5) * k, y, z + (w - .5) * k)


def band(b, prof, cols, at=(0, 0, 0), s=16, R=None, rough=.5, sx=1, sy=1, wave=None):
    """lathe with one colour per row"""
    s = max(6, round(s * b.fine(max(q[0] for q in prof))))
    Build.lathe(b, prof, [c for c in cols for _ in range(s)] + [cols[0]] * s + [cols[-1]] * s, at, s, sx, sy, R, rough, wave)


def sheet(b, put, nu, nv, col, off=(0, .012, 0), rough=.7):
    """cloth or paper: put(u, v) gives the surface, off is its thickness; col may be a function (u, v)"""
    w = nu + 1
    pts = [V(put(j / nu, i / nv)) for i in range(nv + 1) for j in range(nu + 1)]
    n = len(pts)
    fs = [[i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j] for i in range(nv) for j in range(nu)]
    cs = [col((j + .5) / nu, (i + .5) / nv) if callable(col) else col for i in range(nv) for j in range(nu)]
    rim = [j for j in range(w)] + [i * w + nu for i in range(1, nv + 1)] + [nv * w + j for j in range(nu - 1, -1, -1)] + [i * w for i in range(nv - 1, 0, -1)]
    own = [cs[min(q // w, nv - 1) * nu + min(q % w, nu - 1)] for q in rim]
    b.add(pts + [p + V(off) for p in pts], fs + [[n + q for q in f[::-1]] for f in fs] + [[rim[q], n + rim[q], n + rim[(q + 1) % len(rim)], rim[(q + 1) % len(rim)]] for q in range(len(rim))], cs + cs + own, rough)


def bar(b, p, q, r, col, s=8, rough=.6, r1=None):
    p, q = V(p), V(q)
    b.sweep([p, p.lerp(q, .5), q], [r, (r + (r1 or r)) / 2, r1 or r], col, s=s, per=1, rough=rough, end=.3)


def tassel(b, at, k, col, knot=GOLD):
    x, y, z = at
    b.ball((x, y, z), .030 * k, knot, s=10, n=7, rough=.3)
    band(b, [(.012 * k, .02 * k), (.030 * k, 0), (.034 * k, -.03 * k), (.040 * k, -.18 * k), (.030 * k, -.185 * k)][::-1], [col, col, knot, col], (x, y, z - .02 * k), 14, wave=lambda u, i: 1 + .12 * math.cos(u * TAU * 7))


def flower(b, at, up, k, col, core=GOLD, n=11, rows=2, wide=.30):
    """daisy or chrysanthemum head"""
    at, up = V(at), V(up).normalized()
    s1 = up.orthogonal().normalized()
    s2 = up.cross(s1)
    for q in range(rows):
        for i in range(n):
            a = TAU * (i + q * .5) / n
            d = s1 * math.cos(a) + s2 * math.sin(a) + up * (.15 + .55 * q)
            b.leaf(at + up * .02 * k * q, d, up, k * (1 - .22 * q), k * wide, col if isinstance(col, str) else col[q % len(col)], droop=.18, fold=.2, nv=3, nu=2, thick=.03 * k)
    b.ball(at + up * .08 * k, (.24 * k, .24 * k, .16 * k), core, up.to_track_quat('Z', 'Y').to_matrix(), s=10, n=7, rough=.8)


def rabbit(b, at, k, turn=0, fur=SNOW, inner='#f0b9b5', scarf=None):
    """sitting rabbit, about 1 high at k = 1"""
    with b.group(at, rot(z=turn), k):
        b.ball((0, .06, .24), (.215, .235, .24), fur, s=20, n=14, rough=.8)
        b.ball((0, -.02, .55), (.185, .175, .165), fur, s=22, n=15, rough=.8)
        b.ball((0, .30, .16), .075, fur, s=12, n=9, rough=.8)
        for x in (-1, 1):
            b.sweep([(x * .075, .02, .66), (x * .10, .035, .82), (x * .135, .05, .98)], [(.052, .032), (.066, .034), (.034, .022)], fur, s=12, per=4, side=(1, 0, 0), rough=.8)
            b.sweep([(x * .077, -.008, .70), (x * .10, .006, .82), (x * .128, .024, .94)], [(.024, .012), (.036, .012), (.016, .010)], inner, s=8, per=3, side=(1, 0, 0), rough=.8)
            b.ball((x * .082, -.170, .575), (.022, .014, .030), INK, rot(z=x * .4), s=11, n=8, rough=.25)
            b.ball((x * .082 - .008, -.183, .587), .0075, SNOW, s=6, n=5, rough=.25)
            b.ball((x * .118, -.150, .515), (.026, .010, .017), '#f3b7b0', rot(z=x * .6), s=10, n=6, rough=.8)
            b.ball((x * .036, -.180, .505), (.044, .030, .034), fur, s=12, n=8, rough=.8)
            b.ball((x * .13, -.16, .055), (.075, .135, .055), fur, s=14, n=9, rough=.8)
            b.sweep([(x * .13, -.08, .36), (x * .115, -.19, .30), (x * .06, -.235, .30)], [.055, .050, .044], fur, s=11, per=3, rough=.8)
        b.ball((0, -.208, .530), (.020, .013, .014), '#dc8f8c', s=9, n=6, rough=.5)
        b.sweep([(-.022, -.196, .482), (0, -.204, .476), (.022, -.196, .482)], .0045, '#a5605c', s=5, per=2)
        if scarf:
            b.hoop((0, .005, .415), (0, -.1, 1), .145, (.030, .034), scarf, s=8, n=14)
            bow(b, (0, -.155, .41), .12, scarf)


def cap_hair(b, at, r, col):
    """short hair for the very small heads: a shell set back and up"""
    b.ball(V(at) + V((0, r * .20, r * .20)), (r * 1.04, r * .98, r * 1.0), col, s=16, n=11, rough=.8)


def mini(b, at, r, skin=SKIN, hair=INK, ribbon=None):
    """head for people only a few centimetres high"""
    x, y, z = at
    b.ball(at, (r, r * .98, r * 1.06), skin, s=18, n=12, rough=.6)
    cap_hair(b, at, r, hair)
    for q in (-1, 1):
        b.ball((x + q * r * .36, y - r * .92, z - r * .02), (r * .10, r * .06, r * .14), INK, s=8, n=6, rough=.25)
        b.ball((x + q * r * .56, y - r * .80, z - r * .32), (r * .15, r * .07, r * .10), '#eba994', rot(z=q * .5), s=8, n=5, rough=.8)
        b.ball((x + q * r * .98, y, z - r * .08), (r * .13, r * .2, r * .24), skin, s=8, n=6, rough=.6)
    b.sweep([(x - r * .20, y - r * .90, z - r * .38), (x, y - r * .92, z - r * .46), (x + r * .20, y - r * .90, z - r * .38)], r * .035, '#8e4038', s=5, per=2)
    if ribbon:
        b.hoop((x, y + r * .06, z + r * .40), (0, .30, 1), r * 1.0, (r * .13, r * .06), ribbon, s=6, n=18)


# ---------- Taiwan ----------
def lion(b):
    """southern lion dance: head, cloth body and the legs of two dancers"""
    b.detail = .72
    for y, bend in ((-.40, -.07), (.56, .07)):
        for x in (-1, 1):
            b.sweep([(x * .11, y, .84), (x * .20, y + bend, .47), (x * .19, y + .02, .12)], [.105, .092, .064], RED, s=14, per=4, rough=.8)
            for z, c, g in ((.50, SNOW, .100), (.36, GOLD, .092), (.17, SNOW, .082)):
                b.hoop((x * .195, y + bend * (z - .1) * 2, z), (0, 0, 1), g, .030, c, s=9, n=14, fur=.9, freq=26, rough=.8)
            shoe(b, x * .19, '#2a2326', .95, SNOW, y)
    tones = [GOLD, RED, RED, '#f3e6cd', GREEN, RED, RED]
    b.sweep([(0, -.34, 1.10), (0, .02, 1.15), (0, .38, 1.05), (0, .70, .92), (0, .88, .80)], [(.35, .39), (.38, .40), (.36, .38), (.30, .34), (.13, .18)], RED, s=34, per=8, side=(1, 0, 0), rough=.7,
            paint=lambda i, j: tones[i // 2 % 7], wave=lambda u, i: 1 + .030 * math.cos(u * 11 + i * .9))
    for y, z, r, h in ((-.12, 1.135, .385, 1.03), (.24, 1.105, .385, 1.03), (.56, .98, .345, 1.05)):
        d = V((0, 1, -.32 if y > 0 else 0)).normalized()
        b.hoop((0, y, z), d, r, .036, SNOW, s=9, n=26, squash=h, fur=1.0, freq=22, rough=.8)
    for i in range(7):
        y = -.02 + i * .125
        b.ball((0, y, 1.555 - .02 * i - .055 * max(0, i - 1) ** 1.25), .046, (GOLD, GREEN)[i % 2], s=12, n=8, rough=.5)
    for i in range(9):   # tail plume
        a = (i - 4) * .20
        b.leaf((0, .90, .84), (math.sin(a) * .8, .75, .55 + .3 * math.cos(a)), (0, -.4, 1), .40, .055, (GOLD, SNOW, RED)[i % 3], droop=.55, fold=.3, nv=5, nu=2, thick=.012)
    with b.group((0, -.62, 1.24), rot(x=.10)):
        b.ball((0, .06, .05), (.43, .37, .37), RED, s=30, n=20, rough=.5)
        b.ball((0, -.10, -.20), (.31, .27, .15), '#5a1218', s=20, n=12, rough=.8)
        b.ball((0, -.22, -.03), (.345, .235, .125), GOLD, s=26, n=14, rough=.5)
        lip = [(-.37, .00, -.08), (-.32, -.26, -.10), (-.17, -.43, -.08), (0, -.475, -.07), (.17, -.43, -.08), (.32, -.26, -.10), (.37, .00, -.08)]
        b.sweep(lip, .050, SNOW, s=11, per=6, fur=1.1, freq=20, rough=.8)
        for i in range(9):
            a = (i - 4) * .22
            b.rbox((math.sin(a) * .285, -.05 - math.cos(a) * .345, -.165), (.052, .028, .070), SNOW, .012, rot(z=a), rough=.3)
        b.ball((0, -.17, -.37), (.275, .235, .060), RED, s=22, n=10, rough=.5)
        b.sweep([(p[0] * .80, p[1] * .88, -.36) for p in lip], .042, SNOW, s=10, per=5, fur=1.1, freq=20, rough=.8)
        b.sweep([(0, -.05, -.30), (0, -.25, -.295), (0, -.42, -.335)], [(.10, .025), (.10, .024), (.06, .02)], '#e8737a', s=12, per=4, side=(1, 0, 0), rough=.5)
        b.ball((0, -.43, .085), (.125, .085, .085), '#2f8a5a', s=18, n=12, rough=.3)
        for x in (-1, 1):
            b.ball((x * .10, -.40, .060), (.075, .065, .058), '#2f8a5a', s=14, n=9, rough=.3)
            b.ball((x * .085, -.468, .055), (.024, .012, .018), INK, s=8, n=6, rough=.5)
            e = V((x * .190, -.265, .205))
            b.ball(e, .112, SNOW, s=20, n=14, rough=.25)
            b.hoop(e + V((x * .008, -.018, 0)), (x * .22, -1, .10), .112, .022, GOLD, s=8, n=22, rough=.3)
            b.ball(e + V((x * .012, -.078, .004)), (.062, .042, .066), '#d98c1f', s=14, n=9, rough=.25)
            b.ball(e + V((x * .015, -.098, .004)), (.036, .030, .040), INK, s=12, n=8, rough=.25)
            b.ball(e + V((x * .015 - .014, -.124, .022)), .011, SNOW, s=6, n=5, rough=.25)
            b.sweep([(x * .055, -.340, .285), (x * .170, -.350, .355), (x * .300, -.250, .340), (x * .350, -.150, .260)], [.030, .046, .044, .024], SNOW, s=10, per=5, fur=1.3, freq=22, rough=.8)
            b.sweep([(x * .33, -.16, .04), (x * .41, -.05, .10), (x * .42, .03, -.02), (x * .37, -.04, -.06), (x * .36, -.11, .00)], [.030, .034, .034, .028, .020], GREEN, s=9, per=4, rough=.5)
            b.leaf((x * .34, .10, .27), (x * 1, .10, .42), (0, -1, .2), .30, .105, GOLD, droop=.10, fold=.25, nv=6, thick=.03)
            b.leaf((x * .36, .075, .285), (x * 1, .10, .42), (0, -1, .2), .21, .060, RED, droop=.10, fold=.2, nv=5, thick=.02)
            b.sweep([(x * .33, .11, .24), (x * .50, .13, .27), (x * .64, .14, .38)], [.034, .036, .02], SNOW, s=9, per=4, fur=1.2, freq=24, rough=.8)
            for a, q in ((.16, .54), (.30, .47)):
                b.sweep([(x * a * .7, -.16, .36), (x * a * 1.1, -.24, q - .06), (x * a, -.27, q + .02)], .007, GOLD, s=5, per=3, rough=.3)
                b.ball((x * a, -.275, q + .045), .040, (RED, GREEN)[a > .2], s=12, n=8, rough=.8)
        b.lathe([(.10, 0), (.10, .016), (.085, .024), (.02, .026)], '#dfe9ee', (0, -.292, .315), s=24, rot=rot(x=.92), rough=.25)
        b.hoop((0, -.295, .320), (0, -.80, .60), .102, .020, GOLD, s=8, n=22, rough=.3)
        b.sweep([(0, -.08, .38), (0, -.06, .50), (0, .02, .62)], [.080, .058, .016], GOLD, s=14, per=5, rough=.4, wave=lambda u, i: 1 + .10 * math.cos(i * 2.2))
        for i in range(11):   # beard
            a = (i - 5) * .16
            b.leaf((math.sin(a) * .23, -.06 - math.cos(a) * .27, -.40), (math.sin(a) * .35, -.12, -1), (0, -1, 0), .26 - abs(i - 5) * .014, .040, (SNOW, '#efe6d6')[i % 2], droop=-.12, fold=.3, nv=5, nu=2, thick=.012)


def firecrackers(b):
    """a string of firecrackers on a wooden stand"""
    b.rbox((.06, .02, .035), (.86, .50, .07), DARKWOOD, .02, soft=2)
    b.rbox((.06, .02, .085), (.74, .40, .035), WOOD, .014)
    bar(b, (.38, .02, .10), (.38, .02, 1.78), .032, DARKWOOD, 14, r1=.026)
    b.sweep([(.38, .02, 1.70), (.36, .02, 1.84), (.22, .02, 1.90), (0, .02, 1.89), (-.09, .02, 1.84)], [.028, .028, .026, .024, .016], DARKWOOD, s=12, per=5)
    b.ball((-.095, .02, 1.835), .030, GOLD, s=12, n=8, rough=.3)
    b.sweep([(.38, .02, 1.50), (.29, .02, 1.66), (.17, .02, 1.87)], .014, DARKWOOD, s=8, per=4)
    x0, y0 = -.05, -.02
    bar(b, (x0, .02, 1.88), (x0, y0, 1.60), .008, GOLD, 6)
    # good-luck diamond
    b.plate([(0, .215), (.215, 0), (0, -.215), (-.215, 0)], .035, GOLD, (x0, y0, 1.545), bevel=.010, rough=.4)
    b.plate([(0, .180), (.180, 0), (0, -.180), (-.180, 0)], .040, RED, (x0, y0 - .008, 1.545), bevel=.008, rough=.5)
    glyph(b, '福', flat(x0, y0 - .032, 1.545, .185), .0085, GOLD, .4)
    bar(b, (x0, y0, 1.36), (x0, y0, .26), .012, '#c79a3a', 6)
    rng = random.Random(4)
    for i in range(13):
        z = 1.315 - i * .080
        for j in range(4):
            a = TAU * j / 4 + (TAU / 8 if i % 2 else 0) + rng.uniform(-.09, .09)
            d = V((math.cos(a), math.sin(a), -1.05 + rng.uniform(-.12, .12))).normalized()
            R = d.to_track_quat('Z', 'Y').to_matrix()
            c = V((x0, y0, z)) + V((math.cos(a), math.sin(a), 0)) * .020
            red = (RED, '#d23a35', '#b8222c')[(i + j) % 3]
            band(b, [(.030, 0), (.034, .006), (.034, .024), (.035, .028), (.035, .142), (.034, .146), (.034, .164), (.028, .170)], [GOLD, GOLD, red, red, red, GOLD, GOLD], c, 13, R, .5)
            b.sweep([c + d * .168, c + d * .188 + V((.004, 0, -.004)), c + d * .200 + V((0, .004, -.012))], .0035, '#8a6a3a', s=4, per=1)
    b.sweep([(x0, y0, .28), (x0 + .02, y0, .22), (x0 - .02, y0, .165)], .007, '#8a6a3a', s=5, per=4)
    gem_star(b, (x0 - .02, y0, .155), .055, .030, '#ffd76a', 7, .022, rough=GLOW)
    gem_star(b, (x0 - .02, y0, .155), .038, .036, '#fff0b8', 7, .016, .4, rough=GLOW)
    for i in range(26):   # shreds of red paper
        a, q = rng.random() * TAU, math.sqrt(rng.random())
        p = V((.02 + math.cos(a) * q * .32, .02 + math.sin(a) * q * .16, .106))
        b.rbox(p, (rng.uniform(.025, .05), rng.uniform(.014, .026), .004), rng.choice([RED, '#d23a35', DEEP, GOLD]), .002, rot(x=rng.uniform(-.2, .2), z=a * 3), rough=.8)


def ingot(b, at, k, turn=0, R=None):
    """yuanbao: a boat-shaped piece of gold with a dome in the middle"""
    with b.group(at, (R or Matrix.Identity(3)) @ rot(z=turn), k):
        rings = []
        for rx, ry, z, lift in ((.17, .085, 0, .0), (.21, .105, .012, .01), (.29, .140, .10, .07), (.35, .160, .19, .17), (.355, .160, .205, .19), (.325, .140, .200, .175), (.24, .115, .165, .06), (.15, .10, .160, 0)):
            rings.append([V((math.cos(TAU * j / 30) * rx, math.sin(TAU * j / 30) * ry, z + lift * abs(math.cos(TAU * j / 30)) ** 3)) for j in range(30)])
        b.grid(rings, GOLD, .25)
        b.ball((0, 0, .165), (.165, .108, .125), '#ecc050', s=20, n=12, rough=.25)


def mandarin(b, at, r, leaf=True, seed=0):
    b.ball(at, (r, r, r * .86), '#ef8a24', s=22, n=14, rough=.5, shape=lambda p: p * (1 - .16 * max(0, p.z - .75) / .25 + .012 * noise.noise(p * 7)))
    x, y, z = at
    b.sweep([(x, y, z + r * .74), (x + r * .05, y, z + r * .98)], [r * .09, r * .06], '#5d7a35', s=6, per=2)
    if leaf:
        for a in (.5 + seed, 2.7 + seed):
            b.leaf((x, y, z + r * .80), (math.cos(a), math.sin(a), .35), (0, 0, 1), r * 1.05, r * .30, LEAF, droop=.35, fold=.2, nv=5, thick=.006, vein='#8fbf6c')


def coin(b, at, r, R=None):
    """old copper coin with the square hole"""
    ring = [(math.cos(TAU * i / 22) * r, math.sin(TAU * i / 22) * r) for i in range(22)]
    q = r * .24
    b.plate(ring, r * .18, '#d79d33', at, R, bevel=r * .05, rough=.4, holes=([(q, q), (q, -q), (-q, -q), (-q, q)],))


def redpacket(b):
    """red envelopes, gold ingots, mandarins and coins for the new year"""
    def envelope(at, R, c, col):
        with b.group(at, R):
            b.rbox((0, 0, .50), (.60, .040, 1.0), col, .014, soft=2)
            for z in (.045, .955):
                b.rbox((0, -.021, z), (.53, .006, .014), GOLD, .002, rough=.3)
            for x in (-1, 1):
                b.rbox((x * .258, -.021, .50), (.014, .006, .924), GOLD, .002, rough=.3)
            # flap with a seal
            b.plate([(-.298, .99), (.298, .99), (.298, .86), (.06, .715), (-.06, .715), (-.298, .86)], .012, '#d23a35', (0, -.027, 0), bevel=.003)
            b.lathe([(.062, 0), (.066, .006), (.056, .016), (.01, .018)], GOLD, (0, -.032, .745), s=22, rot=rot(x=math.pi / 2), rough=.3)
            b.hoop((0, -.026, .40), (0, 1, 0), .215, .0065, GOLD, s=6, n=34, rough=.3)
            glyph(b, c, flat(0, -.026, .40, .265), .0125, GOLD, .3)
            for x in (-1, 1):   # cloud scrolls in the lower corners
                b.sweep([(x * .235, -.024, .085), (x * .16, -.024, .085), (x * .13, -.024, .12), (x * .165, -.024, .145), (x * .185, -.024, .115)], .0055, GOLD, s=5, per=4, rough=.3)
    envelope((.17, .16, 0), rot(x=-.20, y=.09, z=-.20), '春', DEEP)
    envelope((-.17, .06, 0), rot(x=-.17, y=-.05, z=.10), '福', RED)
    ingot(b, (.24, -.20, 0), .92, -.25)
    ingot(b, (-.13, -.33, 0), .66, .30)
    mandarin(b, (-.44, -.17, .125), .145)
    mandarin(b, (.53, -.02, .115), .135, True, 1.2)
    for x, y, z, r, a, t in ((.10, -.47, .010, .070, .3, 0), (.20, -.43, .018, .070, .9, .10), (-.36, -.42, .010, .070, 2.0, 0), (.47, -.33, .010, .062, 1.4, 0)):
        coin(b, (x, y, z), r, rot(x=math.pi / 2 + t, z=a))


def skylantern(b):
    """Pingxi sky lantern about to rise from the railway track"""
    rng = random.Random(6)
    b.lathe([(.60, 0), (.62, .02), (.56, .055), (.30, .075), (.02, .08)], '#a79f90', s=40, sy=.70, rough=.95)
    for i in range(110):
        a, q = rng.random() * TAU, math.sqrt(rng.random())
        b.ball((math.cos(a) * q * .57, math.sin(a) * q * .39, .070 - .035 * q), rng.uniform(.022, .038), rng.choice(['#8f887b', '#b4ac9c', '#9c9484', '#7f786c']), rot(z=a), s=7, n=5, rough=.9, shape=lambda p: V((p.x, p.y * .8, p.z * .7)))
    for x in (-.42, -.21, 0, .21, .42):
        b.rbox((x, 0, .105), (.105, .72, .055), DARKWOOD, .010, rough=.9)
    for y in (-.21, .21):
        b.rbox((0, y, .142), (1.10, .060, .020), '#7b6f66', .006, rough=.5)
        b.rbox((0, y, .170), (1.10, .022, .040), '#8d8279', .006, rough=.5)
        b.rbox((0, y, .196), (1.10, .042, .020), '#c8c2ba', .007, rough=.3)
    # the lantern: four paper panels that bulge between their seams, brighter towards the flame
    tab = [(.30, .225), (.36, .245), (.55, .325), (.80, .405), (1.05, .440), (1.25, .425), (1.42, .350), (1.52, .200), (1.55, .06)]
    puff = lambda a: 1 / max(abs(math.cos(a)), abs(math.sin(a))) ** .62
    paper = lambda t: ['#ffd873', '#ffc058', '#fda246', '#f98a3e', '#f4713a', '#ee5b36', '#e84a34', '#e13f34'][min(7, int(t * 8))]
    n, m = 44, 20

    def on(a, z, off=0):
        r = curve(tab, z)[0] + off
        g = puff(a) * (1 + .012 * math.cos(a * 4 + math.pi))
        return V((math.sin(a) * r * g, -math.cos(a) * r * g, z))
    rings = [[on(TAU * (j + .5) / n, .30 + 1.25 * i / m) for j in range(n)] for i in range(m + 1)]
    b.grid(rings, [paper(i / m) for i in range(m) for _ in range(n)] + [paper(0)] * n + [paper(1)] * n, GLOW)
    for q in range(4):   # glued seams
        a = TAU * (q + .5) / 4
        b.sweep([on(a, z, .002) for z in (.31, .45, .65, .90, 1.10, 1.30, 1.44, 1.53)], .009, '#c9402f', s=6, per=3, rough=.8)
    b.sweep([on(TAU * j / 24, .300, .004) for j in range(24)], .014, '#c49a55', s=7, per=2, closed=True, rough=.6)
    for a in (TAU / 8, 3 * TAU / 8):
        bar(b, on(a, .30), on(a + math.pi, .30), .006, '#8d8279', 5)
    b.rbox((0, 0, .290), (.10, .10, .045), '#e8d3a0', .012, rough=.9)
    for a in (TAU / 8, 3 * TAU / 8, 5 * TAU / 8, 7 * TAU / 8):   # held up on bamboo until it is let go
        p = on(a, .30)
        bar(b, p, (p.x * 1.02, p.y * .72, .19), .010, '#c49a55', 7)
    with b.group((0, 0, .195)):
        flame(b, (0, 0, 0), .10, .075)
    for c, z in (('平', 1.105), ('安', .745)):
        def put(u, w, z=z):
            h = z + (w - .5) * .285
            return on((u - .5) * .285 / (curve(tab, h)[0] * 1.02), h, .003)
        glyph(b, c, put, .0125, '#7a1f1c', .8)


def tangyuan(b):
    """lantern festival: a round red lantern over a bowl of red and white rice balls"""
    b.rbox((0, .02, .030), (1.22, .74, .060), DARKWOOD, .022, soft=2)
    b.rbox((0, .02, .066), (1.12, .64, .018), '#8a5a36', .008)
    # stand and lantern
    bar(b, (.44, .16, .07), (.44, .16, 1.34), .026, DARKWOOD, 12)
    b.lathe([(.075, 0), (.080, .02), (.045, .05), (.030, .07)], DARKWOOD, (.44, .16, .07), s=18)
    b.sweep([(.44, .16, 1.28), (.42, .16, 1.42), (.30, .16, 1.46), (.18, .16, 1.42)], [.024, .023, .020, .013], DARKWOOD, s=10, per=5)
    c = V((.17, .16, 1.075))
    bar(b, c + V((.01, 0, .355)), c + V((0, 0, .24)), .006, GOLD, 5)
    n = 48
    prof = [(math.cos(t) * .275, math.sin(t) * .220) for t in [(-1.12 + 2.24 * i / 14) for i in range(15)]]
    rib = lambda u, i: 1 + .030 * abs(math.cos(u * TAU * 8)) - .02
    b.lathe(prof, ['#d8342c' if i % 14 not in (0, 13) else '#b8222c' for i in range(14) for _ in range(n)] + ['#b8222c'] * (2 * n), c, s=n, wave=rib, rough=GLOW)
    for z in (-1, 1):
        band(b, [(.120, -.028), (.128, -.02), (.128, .02), (.120, .028)], [GOLD] * 3, c + V((0, 0, z * .205)), 24, rough=.3)
    glyph(b, '春', lambda u, w: c + V((math.sin((u - .5) * .74) * .286, -math.cos((u - .5) * .74) * .286 * math.cos((w - .5) * .95), (w - .5) * .205)), .0095, GOLD, .3)
    tassel(b, c - V((0, 0, .255)), 1.05, '#d8342c')
    # porcelain bowl
    o = V((-.21, -.07, .075))
    prof = spline([(.10, 0), (.105, .028), (.12, .034), (.20, .085), (.265, .165), (.292, .250), (.298, .285), (.288, .290), (.274, .250), (.24, .180)], 2)
    blue = lambda i: '#2f5fa8' if i in (4, 13, 14) else '#f7f7f2'
    band(b, prof, [blue(i) for i in range(len(prof) - 1)], o, 44, rough=.25)
    for i in range(12):   # painted blossoms round the bowl
        a = TAU * i / 12
        for q in range(5):
            f = TAU * q / 5
            r, z = .246 + .012 * math.sin(f) * .9, .135 + math.sin(f) * .020
            p = o + V((math.cos(a + math.cos(f) * .085) * r, math.sin(a + math.cos(f) * .085) * r, z))
            b.ball(p, (.012, .012, .010), '#2f5fa8', s=6, n=4, rough=.25)
    b.lathe([(.262, .222), (.12, .226), (.01, .226)], '#e9cf96', o, s=34, rough=.25)
    for x, y, k, col in ((-.13, -.08, 1, SNOW), (.02, -.145, 1.02, '#ee8f97'), (.145, -.055, .98, SNOW), (-.055, .035, 1.04, '#ee8f97'), (.090, .075, 1, SNOW), (-.165, .065, .95, '#f3a9ad'), (-.020, .160, .96, SNOW), (.030, -.030, .92, '#fbf9f4')):
        b.ball(o + V((x, y, .238 + (.028 if abs(x) < .06 and abs(y) < .06 else 0))), (.072 * k, .072 * k, .062 * k), col, s=20, n=13, rough=.25)
    rng = random.Random(2)
    for i in range(16):   # osmanthus
        a, q = rng.random() * TAU, .07 + .17 * rng.random()
        b.ball(o + V((math.cos(a) * q, math.sin(a) * q, .232)), (.012, .012, .006), '#f0b429', s=6, n=4, rough=.6)
    b.sweep([o + V(p) for p in ((-.12, -.10, .30), (-.22, -.17, .345), (-.36, -.27, .385))], [(.030, .014), (.022, .012), (.028, .012)], '#f7f7f2', s=10, per=4, rough=.25)
    # a single ball on a saucer with its sesame heart showing
    q = V((.17, -.20, .075))
    b.lathe([(.055, 0), (.06, .008), (.115, .026), (.120, .032), (.110, .034), (.06, .018), (.01, .016)], '#f7f7f2', q, s=28, rough=.25)
    b.hoop(q + V((0, 0, .031)), (0, 0, 1), .115, .0045, '#2f5fa8', s=5, n=28, rough=.25)
    b.ball(q + V((0, .012, .060)), (.062, .058, .050), SNOW, s=18, n=12, rough=.3)
    b.ball(q + V((.0, -.032, .064)), (.034, .020, .028), '#3a2a28', s=12, n=8, rough=.4)


def tomb(b):
    """Tomb Sweeping Day: an ancestor's grave with its curved arms, flowers and paper"""
    rng = random.Random(5)
    b.detail = .85
    b.lathe([(.98, 0), (1.0, .02), (.99, .05), (.95, .062), (.02, .066)], '#a9a08f', s=56, sy=.86, rough=.95)
    b.ball((0, .28, .05), (.66, .50, .46), '#6d9a4c', s=34, n=18, rough=.95, shape=lambda p: V((p.x, p.y, max(p.z, -.05))) * (1 + .035 * noise.noise(p * 5)))
    for i in range(80):
        a, q = rng.random() * TAU, math.sqrt(rng.random()) * .82
        z = .05 + .46 * math.sqrt(max(0, 1 - q * q))
        p = V((math.cos(a) * q * .66, .28 + math.sin(a) * q * .50, z - .01))
        if p.y > .02:
            b.leaf(p, (rng.uniform(-.5, .5), rng.uniform(-.5, .3), 1), (0, -1, .2), rng.uniform(.06, .11), .012, rng.choice(['#5d8a42', '#7fae5a', '#4f7d3b']), droop=.3, fold=.3, nv=3, nu=2, thick=.003)
    for x, y, c, t in ((-.34, .16, '#e8b93a', .4), (.30, .20, '#d8574c', -.5), (-.10, .42, '#6fa3c9', .2), (.16, .46, '#e8b93a', .9), (-.42, .42, '#d8574c', 1.1), (.44, .42, '#74a867', .1)):   # grave paper held down by stones
        q = math.hypot(x / .66, (y - .28) / .50)
        z = .05 + .46 * math.sqrt(max(0, 1 - q * q))
        nrm = V((x / .4356, (y - .28) / .25, max(.05, z - .05) / .2116)).normalized()
        R = nrm.to_track_quat('Z', 'Y').to_matrix() @ rot(z=t)
        b.rbox(V((x, y, z)) + nrm * .012, (.085, .15, .005), c, .002, R, rough=.9)
        b.ball(V((x, y, z)) + nrm * .026, (.030, .026, .018), '#8f887b', R, s=8, n=6, rough=.9)
    # the arms
    for x in (-1, 1):
        b.sweep([(x * .30, .02, .24), (x * .55, -.02, .22), (x * .76, -.20, .17), (x * .80, -.46, .13)], [(.20, .045), (.185, .045), (.135, .045), (.10, .045)], STONE, s=14, per=6, side=(0, 0, 1), rough=.8)
        b.sweep([(x * .30, .02, .435), (x * .55, -.02, .405), (x * .76, -.20, .305), (x * .80, -.46, .225)], [(.022, .064)] * 4, '#8d4a3a', s=10, per=6, side=(0, 0, 1), rough=.6)
        b.rbox((x * .80, -.52, .17), (.14, .14, .34), STONE, .015, rough=.8, soft=2)
        b.rbox((x * .80, -.52, .355), (.18, .18, .035), '#d4cec2', .012, rough=.8)
        b.ball((x * .80, -.52, .420), (.058, .058, .058), '#d4cec2', s=16, n=11, rough=.6)
    # stone
    arch = [(-.27, 0)] + [(-.27 + .27 * (1 - math.cos(math.pi * i / 14)), .56 + .115 * math.sin(math.pi * i / 14)) for i in range(15)] + [(.27, 0)]
    b.plate(arch, .13, '#5b5f63', (0, -.02, .10), bevel=.012, rough=.4)
    inner = [(p[0] * .80, .05 + p[1] * .88) for p in arch]
    b.plate(inner, .02, '#73787c', (0, -.088, .10), bevel=.004, rough=.4)
    for x in (-1, 1):
        b.rbox((x * .325, -.03, .37), (.085, .15, .56), STONE, .014, rough=.8, soft=2)
        flower(b, (x * .325, -.112, .37), (0, -1, 0), .040, '#e3ddd1', '#cfc8ba', 7, 1, .34)
    b.sweep([(-.47, -.04, .70), (-.36, -.04, .715), (0, -.04, .85), (.36, -.04, .715), (.47, -.04, .70)], [(.028, .11), (.035, .13), (.042, .14), (.035, .13), (.028, .11)], '#8d4a3a', s=12, per=6, side=(0, 0, 1), rough=.6)
    glyph(b, '祖', flat(0, -.100, .50, .230), .0125, GOLD, .3)
    flower(b, (0, -.098, .26), (0, -1, 0), .058, GOLD, '#c9962f', 8, 1, .36)
    b.rbox((0, -.20, .085), (.92, .30, .075), '#c7c0b2', .014, rough=.8, soft=2)
    b.rbox((0, -.30, .160), (.60, .22, .10), '#d4cec2', .014, rough=.8, soft=2)
    # incense, fruit, flowers
    o = V((0, -.31, .21))
    b.lathe([(.045, 0), (.062, .012), (.072, .045), (.062, .072), (.070, .085), (.060, .088), (.05, .07)], '#b8893a', o, s=24, rough=.4)
    b.lathe([(.056, .074), (.01, .080)], '#d9d0bd', o, s=16, rough=.95)
    for x in (-1, 0, 1):
        bar(b, o + V((x * .016, 0, .07)), o + V((x * .030, .004, .235)), .0042, '#a8432f', 5)
        b.ball(o + V((x * .030, .004, .238)), .0068, '#ff8a3a', s=6, n=5, rough=GLOW)
    for x in (-1, 1):
        q = V((x * .20, -.315, .21))
        b.lathe([(.05, 0), (.03, .014), (.085, .030), (.090, .036), (.02, .034)], SNOW, q, s=22, rough=.3)
        for i in range(3):
            mandarin(b, q + V((math.cos(i * 2.1 + .5) * .036, math.sin(i * 2.1 + .5) * .036, .064)), .038, False)
        mandarin(b, q + V((0, 0, .118)), .038, False)
        w = V((x * .43, -.28, .12))
        band(b, [(.035, 0), (.055, .02), (.060, .07), (.034, .14), (.044, .175), (.036, .176)], ['#f7f7f2', '#f7f7f2', '#2f5fa8', '#f7f7f2', '#f7f7f2'], w, 22, rough=.3)
        for i in range(6):
            a = TAU * i / 6
            t = w + V((math.cos(a) * (.085 if i else 0), math.sin(a) * .06 - .01, .335 + (i % 3) * .032))
            b.sweep([w + V((0, 0, .15)), w.lerp(t, .6) + V((0, 0, .08)), t], .0055, '#5d8a42', s=5, per=2)
            flower(b, t, (math.cos(a) * .6, -.75 + math.sin(a) * .4, .75), .062, ('#f2c53d', '#fbf9f4', '#e9a93a')[i % 3], '#d99a2b', 9, 2, .24)
        for i in range(4):
            a = TAU * (i + .3) / 4
            b.leaf(w + V((0, 0, .20)), (math.cos(a), math.sin(a), .7), (0, 0, 1), .13, .030, LEAF, nv=4, nu=2)


def dragonboat(b):
    """Dragon Boat Festival: the boat, its drummer and four paddlers on the water"""
    b.detail = .70
    # it runs along x with the head to the left, turned a little to the front
    sea = lambda x, y: .035 * math.sin(x * 7 + y * 3) + .018 * math.sin(y * 11 - x * 3)
    n = 48
    rings = [[V((math.cos(TAU * j / n) * 1.52 * g, math.sin(TAU * j / n) * .56 * g, z + (sea(math.cos(TAU * j / n) * 1.52 * g, math.sin(TAU * j / n) * .56 * g) if top else 0))) for j in range(n)] for g, z, top in ((.97, 0, 0), (1, .02, 0), (1, .07, 1), (.98, .10, 1), (.80, .115, 1), (.60, .115, 1), (.40, .115, 1), (.20, .115, 1))]
    b.grid(rings, '#3f8fb0', .25)
    for s1 in (-1, 1):   # bow wave
        b.sweep([(-1.02, s1 * .06, .135), (-.80, s1 * .23, .150), (-.40, s1 * .32, .135), (.10, s1 * .36, .115)], [(.030, .045), (.030, .050), (.022, .04), (.008, .015)], SNOW, s=9, per=5, side=(0, 0, 1), fur=1.0, freq=16, rough=.8)
    # hull
    tab = [(-1.08, .055, .34, .12), (-.90, .110, .305, .13), (-.55, .165, .285, .15), (0, .185, .280, .155), (.55, .165, .285, .15), (.90, .110, .305, .13), (1.08, .055, .34, .12)]
    cols = [DEEP, RED, RED, GOLD, RED]
    m = 30
    vs, fs, cs = [], [], []
    ang = [(-1, 1), (-.96, .62), (-.78, .28), (-.42, .06), (0, 0), (.42, .06), (.78, .28), (.96, .62), (1, 1), (.90, 1.0), (.80, .60), (0, .38), (-.80, .60), (-.90, 1.0)]
    side = [RED, GOLD, RED, DEEP, DEEP, RED, GOLD, RED, GOLD, '#8a5a36', '#8a5a36', '#8a5a36', '#8a5a36', GOLD]
    for i in range(m + 1):
        x = -1.08 + 2.16 * i / m
        w, top, deep = curve(tab, x)
        vs += [V((x, a * w, top - deep * (1 - h) * 1.35)) for a, h in ang]
    q = len(ang)
    for i in range(m):
        for j in range(q):
            fs.append([i * q + j, i * q + (j + 1) % q, (i + 1) * q + (j + 1) % q, (i + 1) * q + j])
            cs.append(side[j] if side[j] != GOLD or j in (8, 13) or (i // 2) % 2 else '#f0c75a')
    fs += [list(range(q)), [m * q + j for j in range(q)][::-1]]
    cs += [RED, RED]
    b.add(vs, fs, cs, .5)
    for s1 in (-1, 1):   # painted scales
        for i in range(17):
            x = -.80 + i * .10
            w, top, deep = curve(tab, x)
            b.ball((x, s1 * w * .985, top - deep * .45), (.036, .010, .030), (GREEN, GOLD)[i % 2], s=9, n=6, rough=.5)
    # dragon head
    with b.group((-1.06, 0, .36), rot(z=-math.pi / 2)):   # faces -y in here
        b.sweep([(0, .12, -.10), (0, -.02, .02), (0, -.03, .20), (0, -.10, .33)], [.075, .090, .085, .090], GREEN, s=16, per=5, rough=.5)
        b.sweep([(0, .02, -.06), (0, -.085, .06), (0, -.095, .20), (0, -.165, .27)], [(.055, .03)] * 4, '#f0d489', s=10, per=5, side=(1, 0, 0), rough=.5)
        b.ball((0, -.17, .37), (.125, .155, .105), GREEN, s=20, n=13, rough=.5)
        b.ball((0, -.32, .375), (.090, .120, .060), '#3b8a57', s=18, n=11, rough=.5)
        b.ball((0, -.28, .275), (.070, .125, .030), GREEN, s=16, n=9, rough=.5)
        b.ball((0, -.27, .320), (.066, .115, .030), '#8f1f22', s=14, n=8, rough=.6)
        b.sweep([(0, -.24, .305), (0, -.38, .300), (0, -.45, .325)], [(.030, .010), (.028, .010), (.012, .006)], RED, s=8, per=3, side=(1, 0, 0))
        for x in (-1, 1):
            b.ball((x * .045, -.425, .410), (.028, .026, .024), GOLD, s=10, n=7, rough=.4)
            b.ball((x * .078, -.235, .440), (.036, .036, .040), SNOW, s=13, n=9, rough=.25)
            b.ball((x * .092, -.262, .444), (.018, .018, .022), INK, s=9, n=7, rough=.25)
            b.sweep([(x * .045, -.275, .485), (x * .10, -.235, .495), (x * .14, -.17, .475)], [.014, .017, .009], GOLD, s=7, per=3)
            b.sweep([(x * .055, -.11, .455), (x * .085, -.03, .56), (x * .075, .05, .62)], [.020, .016, .007], '#d9a441', s=9, per=4, rough=.4)
            b.sweep([(x * .083, -.02, .555), (x * .125, -.02, .60)], [.011, .005], '#d9a441', s=6, per=2, rough=.4)
            b.sweep([(x * .075, -.40, .365), (x * .15, -.44, .345), (x * .20, -.38, .300)], [.009, .008, .004], GOLD, s=6, per=4)
            b.leaf((x * .11, -.10, .39), (x * 1, .35, .25), (0, -.5, 1), .13, .040, GOLD, nv=4)
            for i in range(3):
                b.ball((x * .058, -.40 + i * .055, .325), (.010, .010, .020), SNOW, s=6, n=5, rough=.3)
        for i in range(9):   # mane
            t = i / 8
            b.leaf((0, -.06 + t * .10, .46 - t * .42), (0, 1, .55 - t * .5), (1, 0, 0), .15, .045, ('#e0632f', GOLD)[i % 2], droop=0, fold=.1, nv=4, nu=2, thick=.014)
    with b.group((1.05, 0, .36)):   # tail
        b.sweep([(-.10, 0, -.10), (.04, 0, .04), (.08, 0, .20), (.03, 0, .34), (.08, 0, .46)], [.070, .072, .056, .036, .014], GREEN, s=14, per=5, rough=.5)
        for i in range(6):
            t = i / 5
            b.leaf((.07 + .01 * i, 0, .06 + t * .34), (1, 0, .6 + t), (0, 1, 0), .14, .045, ('#e0632f', GOLD)[i % 2], droop=0, fold=.1, nv=4, nu=2, thick=.014)

    def sitter(x, y, col, arms, trim=GOLD):
        z = .335
        b.sweep([(x, y, z - .06), (x, y, z + .06), (x, y, z + .20)], [(.062, .056), (.070, .056), (.052, .044)], col, s=13, per=4, side=(0, 1, 0), rough=.8)
        b.hoop((x, y, z + .045), (0, 0, 1), .064, .009, trim, s=5, n=14)
        bar(b, (x, y, z + .20), (x, y, z + .25), .024, SKIN, 8)
        with b.group((x, y, z + .305), rot(z=-math.pi / 2 if x > -.6 else math.pi / 2)):
            mini(b, (0, 0, 0), .066, SKIN, INK, trim if col != GOLD else RED)
        for s1, pts in arms.items():
            b.sweep([(x, y + s1 * .058, z + .175)] + pts, [.026, .023, .020], col if len(pts) < 3 else SKIN, s=8, per=3, rough=.8)
            b.ball(pts[-1], .023, SKIN, s=9, n=7, rough=.6)
    for k, (x, y) in enumerate(((-.20, -1), (.14, 1), (.44, -1), (.70, 1))):   # paddlers
        y0 = y * .065
        hi, lo = V((x - .07, y0 + y * .02, .60)), V((x - .11, y * .235, .335))
        sitter(x, y0, (RED, '#2f7fb0')[k % 2], {-y: [(x - .06, y0 - y * .055, .47), tuple(hi)], y: [(x - .05, y0 + y * .11, .435), tuple(V((x - .092, y * .150, .455)))]})
        d = (lo - hi).normalized()
        bar(b, hi - d * .02, lo + d * .06, .010, '#c89558', 7)
        b.rbox(lo + d * .15, (.065, .014, .20), '#d8a766', .006, Matrix((V((1, 0, 0)), (-d).cross(V((1, 0, 0))), -d)).transposed(), rough=.6)
    band(b, [(.070, 0), (.092, .03), (.098, .08), (.092, .13), (.082, .135)], [GOLD, RED, RED, GOLD], (-.50, 0, .30), 22, rough=.5)   # drum
    b.lathe([(.088, .134), (.080, .142), (.01, .143)], '#f1e3c6', (-.50, 0, .30), s=22, rough=.7)
    sitter(-.68, 0, GOLD, {-1: [(-.63, -.10, .50), (-.575, -.075, .60)], 1: [(-.63, .10, .43), (-.56, .055, .475)]}, RED)
    for y, z in ((-.075, .60), (.055, .475)):
        bar(b, (-.60, y, z - .01), (-.485, y * .6, z + .06 if y < 0 else .452), .008, '#c89558', 6)
        b.ball((-.485, y * .6, z + .06 if y < 0 else .452), .016, RED, s=8, n=6)
    bar(b, (.92, 0, .30), (.92, 0, .92), .010, '#c89558', 7)   # pennant
    sheet(b, lambda u, v: (.925 + u * .30, .022 * math.sin(u * 6), .805 + (.5 - v) * .19 * (1 - .85 * u)), 9, 4, lambda u, v: GOLD if u < .12 or v < .2 or v > .8 else RED, (0, .006, 0))


def person(b, at, h, robe, under, sash, hair, turn=0, woman=False, reach=1, hold=None):
    """small figure in old Chinese dress; h is the height of the crown"""
    k = h / 1.70
    with b.group(at, rot(z=turn), k):
        tab = [(0, .300, .265, .03), (.06, .285, .250, .03), (.40, .215, .180, .01), (.72, .165, .135, 0), (.90, .160, .125, 0), (1.10, .180, .125, 0), (1.18, .125, .090, 0), (1.225, .062, .060, 0)] if woman else \
              [(.10, .235, .200, .01), (.40, .205, .175, .01), (.72, .180, .145, 0), (.90, .178, .135, 0), (1.10, .190, .130, 0), (1.18, .130, .092, 0), (1.225, .064, .062, 0)]
        lo = tab[0][0]

        def on(az, z, off=0):
            rx, ry, cy = curve(tab, z)
            g = 1 + .05 * math.cos(az * 9) * max(0, min(1, (.85 - z) / .6))
            return V((math.sin(az) * (rx + off) * g, -math.cos(az) * (ry + off) * g + cy, z))
        n = 30
        b.grid([[on(TAU * j / n, lo + (1.225 - lo) * i / 13) for j in range(n)] for i in range(14)], [under if abs((j + .5) / n * TAU - math.pi) > 2.72 and i < 7 else robe for i in range(13) for j in range(n)] + [robe] * (2 * n), .8)
        for x in (-1, 1):   # crossed collar
            b.sweep([on(x * .10, .92, .010), on(x * -.18, 1.06, .012), on(x * -.75, 1.185, .012), on(x * -1.9, 1.215, .012)], (.020, .010), under, s=7, per=4, rough=.8)
        b.sweep([on(TAU * j / 18, .885, .010) for j in range(18)], (.040, .012), sash, s=8, per=2, closed=True, side=(0, 0, 1), rough=.6)
        b.sweep([on(.10, .87, .018), on(.12, .66, .020), on(.10, .44, .020)], [(.022, .008), (.026, .008), (.030, .008)], sash, s=7, per=4, side=(1, 0, 0), rough=.6)
        if not woman:
            for x in (-1, 1):
                b.sweep([(x * .085, 0, .22), (x * .085, 0, .05)], .060, '#6b5a49', s=10, per=2, rough=.8)
                shoe(b, x * .085, '#3a302c', .85)
        for x in (-1, 1):   # wide sleeves; the inner arm reaches out
            far = x == reach
            pts = [(x * .160, 0, 1.115), (x * .265, -.060, .985), (x * .345, -.170, 1.000)] if far else [(x * .160, 0, 1.115), (x * .235, -.050, .960), (x * .130, -.190, .945)]
            b.sweep(pts, [.062, .070, .092], robe, s=13, per=5, rough=.8)
            d = (V(pts[2]) - V(pts[1])).normalized()
            b.hoop(V(pts[2]) + d * .010, d, .084, .016, under, s=7, n=14, rough=.8)
            b.ball(V(pts[2]) + d * .080, (.034, .034, .046), SKIN, d.to_track_quat('Z', 'Y').to_matrix(), s=12, n=8, rough=.6)
        b.sweep([(0, .008, 1.15), (0, .005, 1.30)], .054, SKIN, s=12, per=3, rough=.6)
        F.face(b, SKIN, hair, 'smile')
        F.shell(b, hair, 50, 92, 122, thick=1.06, ripple=.010, locks=20, part=.5 if woman else 0, s=26, n=6)
        if woman:
            for x in (-1, 1):
                b.sweep([(x * .10, .05, 1.66), (x * .20, .05, 1.80), (x * .13, .06, 1.90), (x * .05, .06, 1.80), (x * .07, .05, 1.70)], .038, hair, s=10, per=4, rough=.5)
                flower(b, (x * .155, -.075, 1.665), (x * .5, -.7, .6), .046, '#f2a7b5', GOLD, 6, 1, .40)
                b.sweep([(x * .185, .06, 1.40), (x * .20, .07, 1.20), (x * .17, .03, 1.02)], [.030, .026, .010], hair, s=9, per=4, rough=.5)
            b.ball((0, .03, 1.70), (.10, .10, .07), hair, s=14, n=9, rough=.5)
        else:
            b.ball((0, .04, 1.735), (.070, .070, .075), hair, s=14, n=9, rough=.5)
            b.hoop((0, .035, 1.690), (0, 0, 1), .060, .016, sash, s=7, n=14)


def magpies(b):
    """Qixi: the cowherd and the weaver meet on the bridge of magpies"""
    b.detail = .62
    rng = random.Random(9)
    arch = lambda x: .30 + .36 * math.cos(x * 1.30)
    for x, y, r in ((-.94, -.04, .27), (-.74, .13, .24), (-1.12, .10, .17), (-.72, -.19, .17), (.94, -.04, .27), (.74, .13, .24), (1.12, .10, .17), (.72, -.19, .17), (-.45, .02, .13), (.45, .02, .13), (-.24, .06, .085), (.24, .06, .085)):   # clouds
        b.ball((x, y, r * .74), (r, r * .86, r * .74), rng.choice(['#dfe6f3', '#eef2f9', '#e6e3f4']), s=20, n=13, rough=.9, shape=lambda p: p * (1 + .07 * noise.noise(p * 2.4)))
    # the deck lies on the birds' backs
    b.sweep([(x, 0, arch(x) + .056) for x in (-.96, -.66, -.33, 0, .33, .66, .96)], [(.112, .013)] * 7, '#4c5f8f', s=10, per=5, side=(0, 1, 0), rough=.8)

    def bird(x, y, z, face, k, lift):
        with b.group((x, y, z), rot(z=face), k):   # flies towards -y
            b.sweep([(0, .20, 0), (0, .05, -.01), (0, -.12, .01), (0, -.22, .05)], [(.045, .040), (.090, .080), (.078, .072), (.050, .050)], SNOW, s=12, per=4, rough=.6, paint=None)
            b.sweep([(0, .22, .035), (0, .05, .055), (0, -.12, .060), (0, -.22, .085)], [(.045, .025), (.078, .042), (.066, .040), (.045, .030)], INK, s=11, per=4, side=(1, 0, 0), rough=.5)
            b.ball((0, -.265, .085), (.068, .074, .064), INK, s=14, n=10, rough=.5)
            b.sweep([(0, -.325, .080), (0, -.385, .068)], [.020, .006], '#3b3f47', s=8, per=2, rough=.4)
            b.sweep([(0, .20, .02), (0, .36, .03), (0, .52, .015)], [(.040, .014), (.034, .012), (.050, .010)], '#2c5a86', s=8, per=3, side=(1, 0, 0), rough=.4)
            for q in (-1, 1):
                b.ball((q * .046, -.305, .105), .0125, SNOW, s=7, n=5, rough=.25)
                b.ball((q * .050, -.312, .106), .0080, INK, s=6, n=5, rough=.25)
                for i in range(4):
                    b.leaf((q * .06, -.05 + i * .045, .055), (q * 1, .25 + i * .22, lift), (0, 0, 1), .34 - i * .028, .058, ('#2c5a86', INK, SNOW, INK)[i], droop=.25, fold=.1, nv=4, nu=1, thick=.012, rough=.5)
    for i in range(7):
        x = -.90 + i * .30
        for y in (-.150, .150):
            s1 = 1 if y < 0 else -1
            bird(x + (.05 if y > 0 else 0), y, arch(x) - .015, (.30 if x < 0 else -.30) + (0 if y < 0 else math.pi), .72, .34 + rng.uniform(-.08, .08))
    person(b, (-.215, 0, arch(-.2) + .060), .74, '#4f78a8', '#efe6d6', '#8a5a36', '#2b2320', .60, False, 1)
    person(b, (.215, 0, arch(.2) + .060), .72, '#e58aa0', '#fbf3ee', '#8f6fb5', '#2b2320', -.60, True, -1)
    b.plate(heart_shape(.078, 28), .04, '#e2475a', (0, -.02, 1.50), bevel=.013, rough=.4)
    for x, z, r in ((-.32, 1.52, .040), (.33, 1.50, .046), (-.16, 1.64, .030), (.17, 1.65, .034)):
        gem_star(b, (x, .02, z), r, r * .35, '#f4cf5e', 5, rough=.4)
    # a thin silver river of stars holds them up
    b.sweep([(-.80, .23, .30), (-.62, .20, .95), (-.32, .06, 1.42), (0, .02, 1.58), (.32, .06, 1.42), (.62, .20, .95), (.80, .23, .30)], [.010, .010, .009, .009, .009, .010, .010], '#cdd7ee', s=6, per=6, rough=.3)
    bar(b, (0, .02, 1.58), (0, 0, 1.54), .005, '#cdd7ee', 5)


def pudu(b):
    """Ghost Festival: the offering table with incense, fruit, chicken, fish and rice"""
    rng = random.Random(3)
    b.detail = .80
    W, D, H = 1.36, .74, .62
    for x in (-1, 1):
        for y in (-1, 1):
            bar(b, (x * (W / 2 - .06), y * (D / 2 - .06), 0), (x * (W / 2 - .06), y * (D / 2 - .06), H - .04), .032, DARKWOOD, 10)
    b.rbox((0, 0, H - .02), (W, D, .05), DARKWOOD, .012)
    # cloth: top and a hanging front with gold fringe
    b.rbox((0, 0, H + .010), (W + .02, D + .02, .018), RED, .008, rough=.8)
    wave = lambda u: .012 * math.sin(u * 42)
    sheet(b, lambda u, v: ((u - .5) * (W + .02), -D / 2 - .016 + wave(u) * v, H + .012 - v * .40), 42, 5, lambda u, v: GOLD if v > .82 else '#d23a35' if v < .2 else RED, (0, .012, 0), .8)
    for x in (-1, 1):
        sheet(b, lambda u, v: (x * (W / 2 + .016 - .010 * math.sin(u * 24) * v), (u - .5) * (D + .02), H + .012 - v * .40), 20, 4, lambda u, v: GOLD if v > .8 else RED, (-x * .012, 0, 0), .8)
    for i in range(46):
        x = (i / 45 - .5) * W
        bar(b, (x, -D / 2 - .010, H - .385), (x, -D / 2 - .012, H - .445), .0085, '#c9962f', 5)
    for x, c in ((-.29, '平'), (.29, '安')):
        b.lathe([(.125, 0), (.128, .005), (.01, .007)], GOLD, (x, -D / 2 - .020, H - .165), s=30, rot=rot(x=math.pi / 2), rough=.4)
        glyph(b, c, flat(x, -D / 2 - .031, H - .165, .155), .0085, DEEP, .6)
    flower(b, (0, -D / 2 - .026, H - .165), (0, -1, 0), .085, GOLD, '#c9962f', 9, 2, .34)
    z = H + .020
    # incense burner in the middle, front
    o = V((0, -.20, z))
    b.lathe([(.05, 0), (.060, .012), (.050, .024), (.085, .060), (.095, .100), (.082, .130), (.094, .146), (.084, .150), (.07, .125)], '#b8893a', o, s=28, rough=.3)
    b.lathe([(.078, .130), (.01, .138)], '#d9d0bd', o, s=18, rough=.95)
    for x in (-1, 1):
        b.sweep([o + V((x * .088, 0, .085)), o + V((x * .135, 0, .115)), o + V((x * .125, 0, .185)), o + V((x * .092, 0, .150))], .011, '#b8893a', s=7, per=4, rough=.3)
    for x, y in ((-.030, 0), (0, .012), (.030, 0)):
        p, q = o + V((x, y, .13)), o + V((x * 1.6, y * 1.4, .44))
        bar(b, p, q, .0052, '#a8432f', 6)
        b.ball(q, .0085, '#ff8a3a', s=7, n=5, rough=GLOW)
        b.sweep([q + V((0, 0, .01)), q + V((.020 + x * .3, 0, .07)), q + V((-.012 + x * .5, 0, .13)), q + V((.015 + x * .8, 0, .20))], [.004, .008, .007, .001], '#e4e0da', s=6, per=4)
    for x in (-1, 1):   # red candles
        q = V((x * .185, -.225, z))
        b.lathe([(.050, 0), (.052, .010), (.020, .022), (.018, .055), (.036, .066), (.036, .074), (.01, .076)], GOLD, q, s=20, rough=.3)
        candle(b, q + V((0, 0, .072)), .19, .024, RED)

    def plate_(x, y, r, sy=1):
        b.lathe([(r * .55, 0), (r * .58, .008), (r * .95, .024), (r, .030), (r * .94, .032), (r * .55, .014), (.01, .013)], '#f7f7f2', (x, y, z), s=30, sy=sy, rough=.25)
        b.hoop((x, y, z + .030), (0, 0, 1), r * .965, .0055, '#2f5fa8', s=5, n=28, squash=sy, rough=.25)
    # whole chicken
    plate_(0, .10, .185, .85)
    with b.group((0, .10, z + .016)):
        c = '#d99a4a'
        b.ball((0, .015, .080), (.115, .140, .082), c, s=22, n=14, rough=.3)
        for x in (-1, 1):
            b.sweep([(x * .085, -.02, .075), (x * .100, -.10, .075), (x * .055, -.150, .065)], [.045, .036, .018], c, s=11, per=4, rough=.3)
            b.ball((x * .040, -.170, .062), .018, '#f0ddb6', s=8, n=6)
            b.sweep([(x * .10, .06, .110), (x * .128, .0, .100), (x * .110, .07, .080)], [.026, .024, .018], '#c98838', s=9, per=3, rough=.3)
        b.sweep([(0, .13, .11), (0, .165, .17), (0, .125, .225)], [.032, .026, .024], c, s=10, per=4, rough=.3)
        b.ball((0, .105, .245), (.034, .040, .034), c, s=12, n=9, rough=.3)
        b.sweep([(0, .070, .243), (0, .035, .236)], [.013, .004], '#e0ad3a', s=7, per=2)
        for i in range(3):
            b.ball((0, .090 + i * .022, .282 - i * .004), (.008, .013, .015), RED, s=7, n=5)
    # fish
    plate_(.42, -.115, .165, .72)
    with b.group((.42, -.115, z + .045), rot(z=.12)):
        b.sweep([(-.155, 0, 0), (-.10, 0, .004), (-.01, 0, .006), (.08, 0, .004), (.125, 0, .006)], [(.016, .018), (.050, .030), (.064, .036), (.036, .024), (.016, .010)], '#e27a5b', s=16, per=5, side=(0, 1, 0), rough=.3)
        for q in (-1, 1):
            b.leaf((.12, 0, .006), (1, q * .8, .1), (0, 0, 1), .075, .022, '#d4614a', droop=0, nv=4, thick=.006, rough=.4)
        b.ball((-.118, -.016, .030), (.010, .010, .006), SNOW, s=8, n=5, rough=.25)
        b.ball((-.118, -.016, .035), (.005, .005, .004), INK, s=6, n=5, rough=.25)
        for i in range(4):
            b.sweep([(-.075 + i * .038, -.030, .030), (-.065 + i * .038, 0, .039), (-.075 + i * .038, .030, .030)], .0028, '#b9503c', s=4, per=2)
    # fruit in a high dish
    q = V((-.42, -.10, z))
    b.lathe([(.075, 0), (.078, .010), (.028, .028), (.026, .060), (.140, .090), (.148, .100), (.135, .102), (.02, .095)], '#f7f7f2', q, s=30, rough=.25)
    for i in range(6):
        a = TAU * i / 6
        p = q + V((math.cos(a) * .090, math.sin(a) * .090, .142))
        if i % 2:
            mandarin(b, p, .048, False)
        else:
            b.ball(p, (.050, .050, .046), '#c93a34', s=16, n=11, rough=.3, shape=lambda v: v * (1 - .18 * max(0, abs(v.z) - .7) / .3))
            bar(b, p + V((0, 0, .036)), p + V((.006, 0, .062)), .004, DARKWOOD, 5)
    for i in range(3):
        a = TAU * i / 3 + .5
        mandarin(b, q + V((math.cos(a) * .046, math.sin(a) * .046, .212)), .046, i == 0, .3)
    # pineapple ("prosperity comes")
    o = V((-.43, .19, z))
    b.ball(o + V((0, 0, .125)), (.082, .082, .128), '#dc9a2e', s=20, n=15, rough=.6)
    for i in range(7):
        t = -1.05 + i * .35
        for j in range(11):
            a = TAU * (j + .5 * (i % 2)) / 11
            r = .083 * math.cos(t)
            b.ball(o + V((math.cos(a) * r, math.sin(a) * r, .125 + .128 * math.sin(t))), (.016, .016, .013), ('#c07f22', '#e8b04a')[(i + j) % 2], s=6, n=4, rough=.6)
    for q0, n, lift in ((0, 7, .7), (.4, 6, 1.5), (.1, 4, 4)):
        for i in range(n):
            a = TAU * i / n + q0
            b.leaf(o + V((0, 0, .240)), (math.cos(a), math.sin(a), lift), (0, 0, 1), .15, .018, (LEAF, '#5a9a55')[i % 2], droop=.3 / lift, fold=.35, nv=4, nu=2, thick=.004)
    # rice with chopsticks, cups of wine
    for x in (.33, .55):
        o = V((x, .16, z))
        b.lathe([(.042, 0), (.044, .012), (.078, .060), (.088, .100), (.080, .100), (.05, .06)], '#d8453c' if x < .4 else '#2f5fa8', o, s=26, rough=.25)
        b.ball(o + V((0, 0, .092)), (.078, .078, .062), SNOW, s=20, n=12, rough=.9, shape=lambda p: p * (1 + .03 * noise.noise(p * 14)))
        for y in (-.010, .012):
            bar(b, o + V((y, 0, .12)), o + V((y * 1.6 + .02, .02, .285)), .0055, RED, 6)
    for i in range(3):
        o = V((-.10 + i * .10, -.325, z))
        b.lathe([(.020, 0), (.022, .006), (.034, .040), (.030, .040), (.022, .012)], '#f7f7f2', o, s=16, rough=.25)
        b.lathe([(.029, .032), (.004, .033)], '#c9862f', o, s=12, rough=.25)
    # joss money, and little flags in the offerings
    for x, n, t in ((.215, 6, .15), (.245, 3, -.2)):
        for i in range(n if x < .23 else 0):
            b.rbox((x + rng.uniform(-.004, .004), .235, z + .010 + i * .018), (.13, .10, .016), ('#e3c27a', '#d8b465')[i % 2], .003, rot(z=t), rough=.9)
            if i == n - 1:
                b.rbox((x, .235, z + .020 + i * .018), (.060, .055, .004), GOLD, .001, rot(z=t), rough=.3)
    for p, c in (((-.40, .16, z + .24), '#e8b93a'), ((.055, .16, z + .13), RED), ((.44, -.10, z + .06), '#3f8a4a'), ((-.42, -.06, z + .24), '#d8574c')):
        p = V(p)
        bar(b, p, p + V((0, .01, .20)), .0048, '#c49a55', 5)
        sheet(b, lambda u, v: p + V((.004 + u * .125, .010 + .008 * math.sin(u * 5), .195 - .050 + (.5 - v) * .095 * (1 - .92 * u))), 6, 3, c, (0, .004, 0))


def mooncakes(b):
    """Mid-Autumn: mooncakes, pomelo and tea under a full moon, with the jade rabbit"""
    b.detail = .84
    wood = '#8a5a36'
    b.lathe([(.78, 0), (.80, .012), (.80, .055), (.775, .070), (.755, .050), (.02, .048)], wood, s=60, sy=.72, rough=.6)
    for i in range(5):
        y = -.42 + i * .21
        w = .74 * math.sqrt(max(0, 1 - (y / .55) ** 2))
        b.rbox((0, y, .0495), (2 * w, .006, .004), DARKWOOD, .001, rough=.8)
    # moon on a low cloud stand
    b.lathe([(.44, 0), (.455, .012), (.455, .045), (.44, .058), (.02, .066)], '#f6dc8c', (0, .30, .55), s=56, rot=rot(x=math.pi / 2), rough=GLOW)
    b.hoop((0, .27, .55), (0, 1, 0), .452, .016, GOLD, s=7, n=56, rough=.3)
    for x, z, r in ((-.15, .72, .070), (.17, .62, .048), (.05, .80, .035), (-.24, .52, .040)):
        b.lathe([(r, 0), (r * .94, .006), (.005, .007)], '#ecca72', (x, .234, z), s=20, rot=rot(x=math.pi / 2), rough=GLOW)
    for x, r in ((-.42, .115), (-.24, .135), (0, .12), (.24, .135), (.42, .115)):
        b.ball((x, .30, .05 + r * .55), (r * 1.1, r * .62, r * .82), ('#eef2f9', '#dfe6f3')[r > .13], s=18, n=12, rough=.9, shape=lambda p: p * (1 + .05 * noise.noise(p * 2.6)))
    # osmanthus branch across the moon
    b.sweep([(.50, .22, .30), (.42, .21, .56), (.26, .205, .76), (.06, .205, .90)], [.018, .015, .011, .005], DARKWOOD, s=8, per=5, rough=.8)
    rng = random.Random(12)
    for i in range(13):
        t = .25 + .75 * i / 12
        p = V((.50 - .46 * t ** 1.3, .20, .30 + .60 * t ** .85))
        b.leaf(p, (rng.uniform(-.7, .9), -.25, rng.uniform(-.4, .9)), (0, -1, 0), .125, .030, rng.choice([LEAF, '#4f9a55', '#2f6d3c']), droop=.2, fold=.25, nv=4, nu=2, thick=.005)
        for j in range(3):
            b.ball(p + V((rng.uniform(-.03, .03), -.02, rng.uniform(-.03, .03))), .013, '#f5b22e', s=6, n=5, rough=.7)

    def cake(at, r, cut=False, turn=0):
        crust, pale = '#b8702f', '#d6924a'
        n = 60
        lobes = lambda u: 1 + .045 * abs(math.sin(u * 6)) - .02
        with b.group(at, rot(z=turn)):
            a0, a1 = (.55, TAU - .55) if cut else (0, TAU)
            prof = [(.96, 0), (1.0, .05), (1.0, .42), (.97, .50), (.90, .53)]
            if cut:
                k = 44
                ring = lambda f, z, off: [V((math.cos(a0 + (a1 - a0) * j / k - math.pi / 2) * r * f * lobes(a0 + (a1 - a0) * j / k), math.sin(a0 + (a1 - a0) * j / k - math.pi / 2) * r * f * lobes(a0 + (a1 - a0) * j / k), z * r)) for j in range(k + 1)]
                rows = [ring(f, z, 0) for f, z in prof]
                vs = [p for row in rows for p in row] + [V((0, 0, prof[0][1] * r)), V((0, 0, .53 * r))]
                w = k + 1
                m = len(prof)
                q0, q1 = len(vs) - 2, len(vs) - 1
                fs = [[i * w + j, i * w + j + 1, (i + 1) * w + j + 1, (i + 1) * w + j] for i in range(m - 1) for j in range(k)]
                fs += [[q0, j + 1, j] for j in range(k)] + [[q1, (m - 1) * w + j, (m - 1) * w + j + 1] for j in range(k)]
                cs = [crust] * ((m - 1) * k) + [crust] * k + [pale] * k
                fs += [[q0] + [i * w for i in range(m)] + [q1], [q1] + [i * w + k for i in range(m)][::-1] + [q0]]
                cs += ['#6d3b22', '#6d3b22']
                b.add(vs, fs, cs, .5)
                for s1 in (-1, 1):   # salted egg yolk in the cut faces
                    d = V((math.sin(s1 * .55), -math.cos(.55), 0))
                    face = d.cross(V((0, 0, 1))) * s1
                    b.ball(d * r * .30 + V((0, 0, r * .27)) + face * .003, (r * .26, r * .040, r * .19), '#f09a26', rot(z=math.atan2(d.y, d.x)), s=16, n=9, rough=.3)
            else:
                b.grid([[V((math.cos(TAU * j / n) * r * f * lobes(TAU * j / n), math.sin(TAU * j / n) * r * f * lobes(TAU * j / n), z * r)) for j in range(n)] for f, z in prof], [crust] * n + [pale] * n + [crust] * (2 * n) + [crust] * n + [pale] * n, .5)
                b.hoop((0, 0, r * .53), (0, 0, 1), r * .80, r * .030, crust, s=6, n=36)
                for i in range(8):   # stamped flower
                    a = TAU * i / 8
                    p = V((math.cos(a) * r * .42, math.sin(a) * r * .42, r * .53))
                    b.ball(p, (r * .20, r * .105, r * .040), crust, rot(z=a), s=12, n=6, rough=.5)
                    b.ball(V((math.cos(a + TAU / 16) * r * .66, math.sin(a + TAU / 16) * r * .66, r * .53)), (r * .045, r * .045, r * .035), crust, s=7, n=5)
                b.ball((0, 0, r * .53), (r * .13, r * .13, r * .055), crust, s=12, n=6)
    cake((-.12, -.30, .050), .125, True, .15)
    cake((-.37, -.17, .050), .125, turn=.3)
    cake((-.115, -.06, .050), .125, turn=.1)
    cake((-.235, -.115, .118), .125, turn=.5)
    # pomelo
    b.ball((.47, .02, .245), (.180, .180, .205), '#b9c24a', s=30, n=20, rough=.6, shape=lambda p: V((p.x * (1 - .20 * max(0, p.z) ** 1.5), p.y * (1 - .20 * max(0, p.z) ** 1.5), p.z)) * (1 + .012 * noise.noise(p * 9)))
    b.sweep([(.47, .02, .435), (.475, .02, .478)], [.016, .012], '#5d7a35', s=8, per=2)
    for a in (.3, 2.9):
        b.leaf((.475, .02, .455), (math.cos(a), math.sin(a) - .4, .3), (0, 0, 1), .19, .050, LEAF, droop=.4, fold=.2, nv=6, thick=.006, vein='#8fbf6c')
    # tea
    o = V((.13, -.33, .050))
    b.lathe([(.035, 0), (.038, .008), (.062, .055), (.056, .056), (.036, .02)], '#f7f7f2', o, s=22, rough=.25)
    b.lathe([(.054, .046), (.006, .047)], '#b8752f', o, s=16, rough=.25)
    o = V((.315, -.30, .050))
    clay = '#8c4a35'
    b.lathe([(.055, 0), (.075, .012), (.098, .055), (.090, .100), (.055, .122), (.050, .126), (.046, .140), (.02, .150), (.014, .156)], clay, o, s=30, rough=.4)
    b.ball(o + V((0, 0, .164)), .015, clay, s=10, n=7, rough=.4)
    b.sweep([o + V((-.080, -.01, .050)), o + V((-.130, -.015, .078)), o + V((-.155, -.018, .115))], [.022, .015, .010], clay, s=10, per=4, rough=.4)
    b.sweep([o + V((.080, 0, .092)), o + V((.140, 0, .100)), o + V((.148, 0, .050)), o + V((.090, 0, .035))], .011, clay, s=8, per=5, rough=.4)
    rabbit(b, (.13, .02, .050), .42, -.12, scarf=RED)


def doubleten(b):
    """National Day of Taiwan: the Double Ten gate with two flags"""
    b.detail = .64
    b.rbox((0, 0, .035), (1.90, .52, .07), '#c7c0b2', .016, soft=2)
    b.rbox((0, 0, .085), (1.76, .40, .04), '#d9d3c7', .012)
    P = [(-.76, 1.02), (-.36, 1.32), (.36, 1.32), (.76, 1.02)]
    for x, h in P:
        b.lathe([(.090, 0), (.092, .05), (.070, .075), (.066, .09)], '#e3ddd1', (x, 0, .10), s=24)
        b.lathe([(.056, 0), (.056, h - .10)], RED, (x, 0, .16), s=22, rough=.5)
        for z in (.22, h - .06):
            b.hoop((x, 0, z), (0, 0, 1), .058, .012, GOLD, s=7, n=20, rough=.3)
        b.ball((x, 0, h + .06), .062, GOLD, s=14, n=9, rough=.3)
    # beams painted blue and green
    for x0, x1, z in ((-.76, -.36, .90), (.36, .76, .90), (-.36, .36, 1.18), (-.36, .36, .96)):
        w = x1 - x0
        b.rbox(((x0 + x1) / 2, 0, z), (w, .085, .095), '#2c5a86', .010, rough=.6)
        n = max(3, round(w / .12))
        for i in range(n):
            for y in (-1, 1):
                x = x0 + .07 + (w - .14) * i / (n - 1)
                b.plate([(0, .032), (.042, 0), (0, -.032), (-.042, 0)], .010, (GOLD, '#4fa07a')[i % 2], (x, y * .045, z), bevel=.002, rough=.4)

    def roof(x, z, w, d, k):
        """tiled roof with raised corners"""
        nu = 16
        for y in (-1, 1):
            sheet(b, lambda u, v: (x + (u - .5) * w * (1 + .10 * v), y * d * v, z + k * (1 - v) ** 1.5 + .060 * abs(2 * u - 1) ** 3.2 * (.35 + .65 * v)), nu, 5, '#e0a432', (0, 0, -.026), .4)
            for i in range(round(w / .062) + 1):
                u = i / round(w / .062)
                pts = [(x + (u - .5) * w * (1 + .10 * v), y * d * v, z + .006 + k * (1 - v) ** 1.5 + .060 * abs(2 * u - 1) ** 3.2 * (.35 + .65 * v)) for v in (.02, .35, .7, 1.0)]
                b.sweep(pts, .0135, '#c98b25', s=6, per=1, rough=.4)
                b.ball(pts[-1], .018, GOLD, s=6, n=4, rough=.4)
        b.sweep([(x + (u - .5) * w * 1.02, 0, z + k + .012 + .060 * abs(2 * u - 1) ** 3.2) for u in (0, .15, .35, .5, .65, .85, 1)], [(.030, .022)] * 7, GREEN, s=9, per=4, side=(0, 0, 1), rough=.4)
        for s1 in (-1, 1):
            b.sweep([(x + s1 * w * .50, 0, z + k + .06), (x + s1 * w * .535, 0, z + k + .11), (x + s1 * w * .50, 0, z + k + .15)], [.022, .018, .008], GOLD, s=8, per=4, rough=.4)
        for i in range(round(w / .075)):   # brackets
            xx = x + (i + .5 - round(w / .075) / 2) * .072
            b.rbox((xx, 0, z - .040), (.034, d * 1.25, .045), (GREEN, '#2c5a86')[i % 2], .006)
    roof(-.60, 1.06, .56, .20, .13)
    roof(.60, 1.06, .56, .20, .13)
    roof(0, 1.42, .92, .24, .17)
    # the double cross
    b.plate([(-.33, -.115), (.33, -.115), (.33, .115), (-.33, .115)], .05, GOLD, (0, -.030, 1.070 + .0), bevel=.012, rough=.3)
    b.plate([(-.305, -.092), (.305, -.092), (.305, .092), (-.305, .092)], .05, RED, (0, -.040, 1.070), bevel=.010, rough=.5)
    for x in (-.125, .125):
        glyph(b, '十', flat(x, -.068, 1.070, .150), .0140, GOLD, .3)

    def flag(x, s1):
        """the flag of the Republic of China: canton with a white sun of twelve rays"""
        foot, top = V((x, -.20, .10)), V((x + s1 * .13, -.235, 1.02))
        bar(b, foot, top, .013, '#e8e4da', 9, .3)
        b.ball(top + V((0, 0, .022)), .024, GOLD, s=12, n=8, rough=.3)
        d = (top - foot).normalized()
        w, h = .46, .305

        def put(u, v, off=0):   # u from the pole outwards
            return top - d * (.025 + v * h) + V((s1 * u * w, -.012 + .020 * math.sin(u * 7 + .4) * (u + .15) - off, -.045 * u * u))
        sheet(b, put, 20, 12, lambda u, v: NAVY if u < .5 and v < .5 else '#cf2230', (0, .007, 0), .7)
        cu, cv, r = .25, .25, .036
        for e in (-1, 1):   # both sides
            off = .003 if e < 0 else -.010
            at = lambda a, q: put(cu + math.sin(a) * q / w, cv - math.cos(a) * q / h, off)
            for i in range(12):
                a = TAU * i / 12
                tri = [at(a - .20, r * 1.16), at(a + .20, r * 1.16), at(a, r * 1.92)]
                y = V((0, e * .0025, 0))
                b.add([p for p in tri] + [p + y for p in tri], [[0, 1, 2], [3, 5, 4], [0, 3, 4, 1], [1, 4, 5, 2], [2, 5, 3, 0]], SNOW, .7, smooth=False)
            ring = [at(TAU * i / 24, r) for i in range(24)]
            y = V((0, e * .0025, 0))
            b.add(ring + [p + y for p in ring], [list(range(24)), list(range(47, 23, -1))] + [[i, (i + 1) % 24, 24 + (i + 1) % 24, 24 + i] for i in range(24)], SNOW, .7, smooth=False)
    flag(-.62, -1)
    flag(.62, 1)
    for x in (-.55, .55):   # flower beds
        for i in range(6):
            a = TAU * i / 6
            q = V((x + math.cos(a) * .11 * (i % 3 > 0), -.13 + math.sin(a) * .035, .135 + (i % 2) * .018))
            b.ball(q - V((0, 0, .02)), .030, LEAF, s=8, n=6, rough=.9)
            flower(b, q + V((0, 0, .012)), (0, -.5, 1), .036, (RED, '#f2c53d', SNOW)[i % 3], GOLD, 5, 1, .40)
    for x in (-1, 1):
        q = V((x * .185, -.03, .80))
        bar(b, q + V((0, 0, .12)), q + V((0, 0, .08)), .005, GOLD, 5)
        b.ball(q, (.080, .080, .068), '#e0412f', s=22, n=12, rough=GLOW, shape=lambda p: V((p.x, p.y, p.z)) * (1 + .03 * abs(math.cos(math.atan2(p.y, p.x) * 6))))
        for z in (-1, 1):
            b.lathe([(.034, -.010), (.036, 0), (.034, .010)], GOLD, q + V((0, 0, z * .066)), s=14, rough=.3)
        tassel(b, q - V((0, 0, .078)), .62, '#d8342c')


def fireworks(b):
    """New Year's Eve: three bursts over their launching tubes"""
    rng = random.Random(21)
    b.rbox((0, 0, .05), (.92, .46, .10), NAVY, .02, soft=2)
    b.rbox((0, 0, .108), (.84, .38, .020), GOLD, .006, rough=.3)
    tubes = [(-.28, .04, .34, RED, -.16), (0, .06, .46, '#5b3f8f', 0), (.28, .04, .34, '#2f7fb0', .16), (-.14, -.09, .22, GOLD, -.08), (.14, -.09, .22, GREEN, .08)]
    for x, y, h, c, t in tubes:
        with b.group((x, y, .11), rot(y=t)):
            alt = SNOW if c != GOLD else RED
            band(b, [(.066, 0), (.066, h * .2), (.066, h * .28), (.066, h * .62), (.066, h * .70), (.066, h * .92), (.072, h * .92), (.072, h), (.054, h), (.05, h * .8)], [c, alt, c, alt, c, GOLD, GOLD, GOLD, INK], (0, 0, 0), 24)
            gem_star(b, (0, -.066, h * .45), .042, .010, GOLD, rough=.3)
    bursts = [((-.50, .02, 1.42), .40, ('#ff5a4a', '#ffd76a'), 34, -.28, .44), ((.06, .06, 1.98), .47, ('#ffd24a', '#fff2c4'), 44, 0, .56), ((.55, .0, 1.33), .37, ('#58b8ff', '#d6f0ff'), 32, .28, .44)]
    for c, r, (c1, c2), n, x0, z0 in bursts:
        c = V(c)
        p = V((x0, .04, z0))
        b.sweep([p, p.lerp(c, .4) + V((-(c.x - p.x) * .12, 0, .04)), p.lerp(c, .8) + V((-(c.x - p.x) * .05, 0, .03)), c], [.020, .014, .010, .008], '#ffd76a', s=7, per=5, rough=GLOW)
        b.ball(c, r * .10, c2, s=12, n=8, rough=GLOW)
        for i in range(n):
            z = 1 - 2 * (i + .5) / n
            a = i * 2.39996
            d = V((math.cos(a) * math.sqrt(1 - z * z), math.sin(a) * math.sqrt(1 - z * z) * .85, z))
            q = r * (1 if i % 2 else .74)
            e = c + d * q + V((0, 0, -.10 * q))
            b.sweep([c + d * q * .22, c + d * q * .62, e], [.0045, .0070, .0095], c1 if i % 2 else c2, s=5, per=2, rough=GLOW)
            b.ball(e, .021 if i % 2 else .016, c2 if i % 2 else c1, s=8, n=6, rough=GLOW)
    b.rbox((0, -.236, .055), (.50, .010, .058), GOLD, .003, rough=.3)
    for i in range(5):
        gem_star(b, (-.18 + i * .09, -.244, .055), .024, .008, SNOW, rough=.4)


def carnations(b):
    """Mother's Day: a bouquet of carnations with a card"""
    rng = random.Random(15)
    b.detail = .9

    def carnation(at, up, r, tones):
        at, up = V(at), V(up).normalized()
        R = up.to_track_quat('Z', 'Y').to_matrix()
        with b.group(at, R, r):
            b.lathe([(.10, -.75), (.24, -.62), (.27, -.25), (.32, -.10)], '#6f9a58', s=12, rough=.7)
            for q, (rad, z, amp, n) in enumerate(((1.0, .04, .10, 26), (.84, .24, .13, 24), (.64, .42, .15, 20), (.42, .56, .15, 16), (.20, .62, .10, 10))):
                a0 = rng.random() * TAU
                rows = []
                for f, h in ((.16, -.24), (.55, -.08), (.86, .02), (1.0, .06)):
                    rows.append([V((math.cos(TAU * j / n + a0) * rad * f * (1 + (.035 if j % 2 else -.035) * (f > .9)), math.sin(TAU * j / n + a0) * rad * f * (1 + (.035 if j % 2 else -.035) * (f > .9)), z + h + amp * f * f * math.sin(j * TAU * max(3, n // 5) / n + q) + (.028 if j % 2 else -.028) * (f > .9))) for j in range(n)])
                low = [[p + V((0, 0, -.035)) for p in row] for row in rows]
                loop = rows + low[::-1]
                vs = [p for row in loop for p in row]
                m = len(loop)
                fs = [[i * n + j, i * n + (j + 1) % n, (i + 1) % m * n + (j + 1) % n, (i + 1) % m * n + j] for i in range(m) for j in range(n)]
                b.add(vs, fs, [tones[1] if i in (2, 3, 4) else tones[0] for i in range(m) for _ in range(n)], .8)
    # wrapped bunch standing upright
    tones = [('#e8708a', '#f7b4c0'), ('#cf3548', '#ea6a74'), ('#f3a7b8', '#fbdde2')]
    spots = [((0, -.03, 1.12), (0, -.12, 1), 0), ((-.20, -.07, 1.03), (-.42, -.25, 1), 1), ((.20, -.07, 1.04), (.42, -.25, 1), 2), ((-.11, -.21, .955), (-.22, -.72, 1), 2), ((.115, -.21, .95), (.24, -.72, 1), 1), ((-.14, .13, 1.06), (-.3, .4, 1), 0), ((.14, .13, 1.07), (.3, .4, 1), 1), ((-.29, .06, .93), (-.85, .1, 1), 2), ((.29, .06, .93), (.85, .1, 1), 0)]
    for at, up, t in spots:
        at = V(at)
        b.sweep([(at.x * .10, at.y * .10, .20), (at.x * .55, at.y * .55, .62), at - V(up).normalized() * .05], [.012, .011, .010], '#5d8a4c', s=7, per=4)
        carnation(at, up, .135, tones[t])
    for i in range(18):   # greenery and gypsophila
        a = TAU * i / 18 + .1
        d = V((math.cos(a), math.sin(a), 1.3))
        p = V((math.cos(a) * .17, math.sin(a) * .15, .74))
        if i % 2:
            b.leaf(p, d, (0, 0, 1), .36, .030, ('#6f9a58', '#4f8a4a')[i % 4 // 2], droop=.4, fold=.3, nv=5, nu=2, thick=.005)
        else:
            for j in range(4):
                e = p + d.normalized() * rng.uniform(.20, .33) + V((rng.uniform(-.06, .06), rng.uniform(-.06, .06), 0))
                b.sweep([p, p.lerp(e, .6), e], .0035, '#7fa86a', s=4, per=1)
                b.ball(e, .017, SNOW, s=7, n=5, rough=.9)
    # two layers of paper: a cone with a wavy rim, open at the front
    for k, col, off, h in ((0, '#f6e3d2', .0, .88), (1, '#e9b7bd', .020, .74)):
        def put(u, v, off=off, h=h, k=k):
            a = u * TAU * .985 + math.pi / 2
            r = .070 + (.27 + off) * v ** 1.25 + off * .4 + .012 * math.sin(a * 9 + k) * v
            front = max(0, -math.sin(a)) ** 2
            return (math.cos(a) * r, math.sin(a) * r, .03 + v * (h - .20 * front) + .025 * math.sin(a * 5 + k * 2) * v ** 3)
        sheet(b, put, 48, 9, col, (0, 0, -.008), .8)
    b.lathe([(.090, 0), (.095, .02), (.085, .16), (.07, .20)], '#f6e3d2', s=26, rough=.8, wave=lambda u, i: 1 + .05 * math.cos(u * TAU * 11))
    b.hoop((0, 0, .245), (0, 0, 1), .125, (.034, .014), RED, s=8, n=26, rough=.4)
    bow(b, (0, -.150, .25), .21, RED)
    # card
    with b.group((.36, -.20, 0), rot(x=-.22, z=-.25)):
        b.rbox((0, 0, .17), (.30, .014, .34), SNOW, .005, rough=.8)
        b.rbox((0, -.008, .17), (.27, .004, .31), '#fbe9e4', .002, rough=.8)
        heart(b, (0, -.016, .185), .078, .022, '#d8344a')
        for z in (.065, .085):
            b.rbox((0, -.011, z), (.16, .003, .006), '#d99aa2', .001)
    for i in range(5):   # fallen petals
        a = rng.random() * TAU
        b.leaf((-.30 + rng.uniform(-.12, .12), -.22 + rng.uniform(-.09, .09), .012 + i * .001), (math.cos(a), math.sin(a), .15), (0, 0, 1), .075, .030, tones[i % 3][0], droop=.3, fold=.2, nv=4, nu=2, thick=.003)


def heart_shape(k, n=36):
    q = [(math.sin(t) ** 3 * k, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16 * k) for t in [TAU * i / n for i in range(n)]]
    q = [(x, y) if y > -.90 * k else (x, y * .55 - .405 * k) for x, y in q]   # the cusps would bevel into needles
    return [p for i, p in enumerate(q) if i in (0, n // 2) or abs(p[0]) > .075 * k]


def heart(b, at, k, thick, col, R=None, rough=.4):
    b.plate(heart_shape(k, 36 if k > .07 else 22), thick, col, at, R, bevel=min(thick * .45, k * .28), rough=rough)


# ---------- United States ----------
def pumpkin(b):
    """Halloween: a carved lantern in a witch's hat, a small friend and sweets"""
    b.detail = .9
    ribs = lambda a: 1 - .075 * abs(math.sin(a * 5.5)) ** .55 * 0 + .055 * (abs(math.cos(a * 5)) ** .8 - .5)

    def on(a, t, off=0, k=1, c=V((0, 0, 0))):
        """a round the pumpkin from the front, t height angle"""
        r = (.56 * math.cos(t) ** .82 if math.cos(t) > 0 else 0) * ribs(a) + off * math.cos(t)
        dip = .10 * max(0, abs(math.sin(t)) - .80) / .20
        return c + V((math.sin(a) * r, -math.cos(a) * r, .43 + (.43 + off) * math.sin(t) - math.copysign(dip, t))) * k

    def body(c, k, n, m, tone):
        rings = [[on(TAU * j / n, -1.52 + 3.04 * i / m, 0, k, c) for j in range(n)] for i in range(m + 1)]
        b.grid(rings, [tone[0] if abs(math.cos(TAU * (j + .5) / n * 5)) > .35 else tone[1] for i in range(m) for j in range(n)] + [tone[1]] * (2 * n), .5)
    body(V((0, 0, 0)), 1, 100, 24, ('#e8792a', '#cf6420'))

    def cut(lo, hi, a0, a1, n, m=2):
        """an opening between two height curves: dark flesh rim with light behind"""
        for grow, off, col, kind in ((.028, .004, '#7a3512', .8), (0, .010, '#ffcf4a', GLOW)):
            s0, s1 = a0 - grow, a1 + grow
            f = lambda u, v: on(s0 + (s1 - s0) * u, (lo(u) - grow * 1.1) * (1 - v) + (hi(u) + grow * 1.1) * v, off)
            sheet(b, f, n, m, col, (0, .03, 0), kind)
    for x in (-1, 1):   # slanted eyes
        cut(lambda u: .16, lambda u, x=x: .16 + .36 * (1 - abs(u - (.5 - x * -.22)) / (.72 if (u < .5 - x * -.22) == (x < 0) else .72)) * 1.0, x * .40 - .21, x * .40 + .21, 14)
    cut(lambda u: -.02, lambda u: -.02 + .16 * (1 - abs(u * 2 - 1)), -.075, .075, 8)
    tooth = lambda u, q, w: 1 if abs(u - q) < w else 0
    smile = lambda u: -.30 + .30 * (2 * u - 1) ** 2
    cut(lambda u: smile(u) - .17 * (1 - (2 * u - 1) ** 4) + .10 * (tooth(u, .36, .055) + tooth(u, .66, .055)), lambda u: smile(u) + .055 * (1 - (2 * u - 1) ** 4) - .085 * tooth(u, .51, .06), -.70, .70, 50)
    # witch's hat, tipped
    with b.group((.05, .03, .775), rot(y=.20, x=-.08)):
        hat = '#3b2f4f'
        b.lathe([(.56, .030), (.575, .040), (.56, .055), (.30, .062), (.29, .05)], hat, s=52, rough=.8, wave=lambda u, i: 1 + .025 * math.sin(u * TAU * 3 + 1))
        b.sweep([(0, 0, .03), (0, 0, .20), (.02, 0, .40), (.07, 0, .58), (.18, -.01, .70), (.29, -.02, .70)], [.300, .235, .160, .092, .050, .018], hat, s=30, per=6, rough=.8, wave=lambda u, i: 1 + .022 * math.sin(i * 1.1 + math.cos(u) * 1.5))
        b.sweep([(math.sin(TAU * i / 24) * .280, -math.cos(TAU * i / 24) * .280, .105) for i in range(24)], (.045, .016), '#8a4fa8', s=8, per=2, closed=True, side=(0, 0, 1), rough=.5)
        b.rbox((0, -.292, .105), (.135, .030, .125), GOLD, .012, rough=.3)
        b.rbox((0, -.300, .105), (.080, .030, .070), '#8a4fa8', .006, rough=.5)
    # little pumpkin
    c = V((.60, -.32, 0))
    body(c, .36, 60, 14, ('#f0a13a', '#dc8428'))
    b.sweep([c + V((0, 0, .28)), c + V((.01, 0, .335)), c + V((.045, -.01, .365))], [.036, .025, .020], '#6f7a3a', s=9, per=4, rough=.8)
    b.sweep([c + V((.02, 0, .30)), c + V((.12, -.04, .32)), c + V((.18, -.08, .25)), c + V((.24, -.06, .30)), c + V((.25, -.02, .24))], [.010, .009, .008, .006, .004], '#6f8a3a', s=6, per=5)
    b.leaf(c + V((.02, 0, .30)), (-.7, -.6, .25), (0, 0, 1), .19, .075, '#5d8a42', droop=.4, fold=.2, nv=7, teeth=1, thick=.006)
    # bat on the brim side, sweets in front
    with b.group((-.60, -.12, .86), rot(z=.25, y=.12)):
        b.ball((0, 0, 0), (.055, .045, .065), '#3b2f4f', s=14, n=10, rough=.8)
        for x in (-1, 1):
            w = [(0, .03), (.10, .085), (.24, .070), (.275, -.01), (.215, .005), (.17, -.055), (.115, -.015), (.06, -.065), (0, -.03)]
            b.plate([(x * (p + .03), q) for p, q in (w if x > 0 else w)], .016, '#3b2f4f', (0, .01, 0), rot(z=x * .30), bevel=.005, rough=.8)
            b.sweep([(x * .028, 0, .05), (x * .038, 0, .095)], [.020, .004], '#3b2f4f', s=7, per=2, rough=.8)
            b.ball((x * .022, -.042, .015), .011, '#ffd76a', s=7, n=5, rough=.25)
    bar(b, (-.60, -.10, .82), (-.66, -.14, 0), .009, '#3b2f4f', 7)
    for x, y, a, col in ((-.40, -.62, .3, '#8a4fa8'), (-.16, -.68, -.4, '#3f8a4a'), (.18, -.67, .5, RED)):
        with b.group((x, y, .042), rot(z=a)):
            band(b, [(.010, -.055), (.040, -.045), (.044, -.015), (.044, .015), (.040, .045), (.010, .055)], [col, col, SNOW, col, col], R=rot(y=math.pi / 2), s=16, rough=.3)
            for s1 in (-1, 1):
                b.lathe([(.008, .048), (.042, .095), (.038, .097)], col, s=12, rot=rot(y=s1 * math.pi / 2), rough=.3, wave=lambda u, i: 1 + .16 * math.cos(u * TAU * 6))


def turkey(b):
    """Thanksgiving: a turkey with its fan spread, in a pilgrim's hat"""
    b.detail = .9
    body = lambda p: V((p.x, p.y, p.z)) * (1 + .02 * noise.noise(p * 5))
    b.ball((0, .02, .50), (.33, .37, .33), '#7a4a2c', s=32, n=22, rough=.8, shape=body)
    # fan: three rows
    for row, (n, long, wide, y, tones) in enumerate(((17, .80, .088, .30, ('#8a4b2a', '#e9c27a', '#5a3320')), (13, .60, .080, .255, ('#c9672c', '#f0d08a', '#8a3f20')), (9, .42, .072, .215, ('#a8432f', '#e9b04a', '#6b2f1c')))):
        for i in range(n):
            a = (i / (n - 1) - .5) * 3.05
            d = V((math.sin(a), .12, math.cos(a)))
            sd = V((math.cos(a), 0, -math.sin(a)))
            o = V((0, y, .50))

            def put(u, v):
                w = wide * (.42 + .75 * v ** 1.1) * math.sqrt(max(.04, 1 - max(0, (v - .80) / .20) ** 2 * .97))
                return o + d * long * v + sd * (u * 2 - 1) * w + V((0, .018 * (u * 2 - 1) ** 2 + .05 * v * v + (.006 if i % 2 else 0), 0))
            sheet(b, put, 4, 9, lambda u, v: tones[1] if v > .88 else tones[2] if v > .76 else (tones[0] if (int(v * 9) % 2 or row) else '#74402a'), (0, .009, 0), .7)
            b.sweep([o + d * long * t + V((0, .05 * t * t - .002, 0)) for t in (.1, .4, .7, .86)], [.006, .005, .004, .002], '#f0dcb4', s=4, per=1)
    for i in range(46):   # breast feathers
        r = i // 9
        a = (i % 9 - 4) * .30 + (.15 if r % 2 else 0)
        t = .70 - r * .34
        p = V((math.sin(a) * math.cos(t) * .335, .02 - math.cos(a) * math.cos(t) * .375, .50 + math.sin(t) * .335))
        nrm = (p - V((0, .02, .50))).normalized()
        b.leaf(p + nrm * .004, V((nrm.x * .2, nrm.y * .2, -1)), nrm, .125, .055, ('#8a5632', '#9c6239', '#6d4026')[(i + r) % 3], droop=.12, fold=.15, nv=4, nu=2, thick=.008)
    for x in (-1, 1):   # wings
        for i in range(5):
            b.leaf((x * (.30 + .012 * i), -.12 + .045 * i, .60 - .045 * i), (x * .10, .75, -.42 - .05 * i), (x, 0, 0), .34 - .02 * i, .070, ('#6b3d25', '#c9672c', '#e9c27a', '#8a4b2a', '#5a3320')[i], droop=.15, fold=.15, nv=5, thick=.014)
        # legs and feet
        b.ball((x * .13, .02, .235), (.085, .090, .090), '#6d4026', s=14, n=10, rough=.8)
        b.sweep([(x * .13, .01, .20), (x * .135, .0, .10), (x * .135, -.015, .035)], [.030, .024, .026], '#e09a3a', s=9, per=3, rough=.5)
        for a in (-.55, 0, .55):
            b.sweep([(x * .135, -.01, .035), (x * .135 + math.sin(a) * .07, -.01 - math.cos(a) * .08, .030), (x * .135 + math.sin(a) * .125, -.01 - math.cos(a) * .145, .016)], [.022, .019, .010], '#e09a3a', s=8, per=3, rough=.5)
        b.sweep([(x * .135, .0, .035), (x * .135, .075, .018)], [.020, .010], '#e09a3a', s=7, per=2, rough=.5)
    # neck and head
    b.sweep([(0, -.20, .68), (0, -.30, .82), (0, -.31, .95), (0, -.33, 1.05)], [.150, .095, .075, .080], '#7a4a2c', s=18, per=5, rough=.8, wave=lambda u, i: 1 + .03 * math.sin(i * 1.7 + u * 3))
    b.ball((0, -.35, 1.09), (.110, .118, .108), '#b9685a', s=22, n=15, rough=.6)
    b.sweep([(0, -.45, 1.085), (0, -.53, 1.065), (0, -.56, 1.035)], [(.034, .030), (.024, .022), (.006, .006)], '#eab04a', s=10, per=4, rough=.4)
    b.sweep([(.012, -.455, 1.125), (.034, -.505, 1.085), (.040, -.505, 1.010), (.034, -.49, .945)], [.018, .022, .026, .016], RED, s=10, per=4, rough=.4)
    b.sweep([(0, -.435, 1.02), (0, -.425, .95), (0, -.40, .87)], [(.022, .030), (.032, .036), (.018, .022)], RED, s=11, per=4, rough=.4)
    for x in (-1, 1):
        b.ball((x * .062, -.440, 1.120), (.026, .016, .030), SNOW, rot(z=x * .55), s=12, n=8, rough=.25)
        b.ball((x * .064, -.454, 1.120), (.015, .010, .020), INK, rot(z=x * .55), s=10, n=7, rough=.25)
        b.ball((x * .060, -.463, 1.128), .005, SNOW, s=5, n=4, rough=.25)
    # hat
    with b.group((0, -.325, 1.170), rot(x=.10)):
        b.lathe([(.180, 0), (.188, .008), (.184, .020), (.115, .028), (.112, .03), (.090, .170), (.084, .176), (.01, .178)], '#2f2b30', s=34, rough=.7)
        b.sweep([(math.sin(TAU * i / 18) * .110, -math.cos(TAU * i / 18) * .110, .055) for i in range(18)], (.022, .008), SNOW, s=7, per=2, closed=True, side=(0, 0, 1), rough=.6)
        b.rbox((0, -.117, .055), (.058, .014, .056), GOLD, .005, rough=.3)
        b.rbox((0, -.121, .055), (.032, .014, .030), SNOW, .002)
    rng = random.Random(14)
    for i in range(9):   # autumn leaves
        a = -2.7 + i * .27 + rng.uniform(-.1, .1)
        b.leaf((math.cos(a) * rng.uniform(.32, .52), math.sin(a) * rng.uniform(.26, .40), .010 + .002 * i), (rng.uniform(-1, 1), rng.uniform(-1, .4), .10), (0, 0, 1), .16, .060, rng.choice(['#d8742c', '#c94a2c', '#e3a43a']), droop=.25, fold=.2, nv=7, teeth=1, thick=.005, vein='#8a4b2a')


def cornucopia(b):
    """Thanksgiving: the horn of plenty"""
    rng = random.Random(17)
    b.detail = .57
    path = [(.30, -.02, .33), (.52, .06, .36), (.74, .12, .42), (.92, .12, .56), (.98, .08, .74), (.90, .04, .86), (.80, .03, .84)]
    n = 26
    b.sweep(path, [.325, .285, .225, .155, .095, .050, .020], '#b9813f', s=n, per=9, rough=.8, end=0,
            paint=lambda i, j: '#c9924c' if (i // 2 + j // 2) % 2 else '#a8703a', wave=lambda u, i: 1 + (.030 if (i // 2 + int(round(u / TAU * n)) // 2) % 2 else -.012))
    mouth = (V(path[0]) - V(path[1])).normalized()
    b.hoop(V(path[0]) + mouth * .01, mouth, .325, .042, '#8f5c2c', s=9, n=30, rough=.8, wave=lambda u, i: 1 + .22 * math.sin(i * 1.3 + u))
    b.ball(V(path[0]) + mouth * .005, (.31, .31, .03), '#4a2f1c', mouth.to_track_quat('Z', 'Y').to_matrix(), s=26, n=8, rough=.9)

    def gourd(at, r, tone, lobes=9, flat_=.78, R=None):
        x, y, z = at
        k = 50 if r > .12 else 32
        with b.group(at, R):
            b.grid([[V((math.cos(TAU * j / k) * r * math.cos(t) * (1 + .06 * math.cos(TAU * j / k * lobes)), math.sin(TAU * j / k) * r * math.cos(t) * (1 + .06 * math.cos(TAU * j / k * lobes)), r * flat_ * math.sin(t) - math.copysign(r * .16 * max(0, abs(math.sin(t)) - .8) / .2, t))) for j in range(k)] for t in [-1.52 + 3.04 * i / 14 for i in range(15)]], tone, .5)
            b.sweep([(0, 0, r * .60), (r * .05, 0, r * .85), (r * .22, 0, r * 1.02)], [r * .13, r * .10, r * .08], '#6f7a3a', s=8, per=3, rough=.8)
    gourd((-.16, -.16, .195), .235, '#e07b2c', 10, .80, rot(x=.18, y=-.12))
    gourd((-.52, -.12, .115), .135, '#e9b04a', 8, .85, rot(y=-.25))
    b.sweep([(.10, -.40, .085), (.02, -.44, .095), (-.09, -.47, .10), (-.20, -.47, .085), (-.27, -.45, .10)], [.030, .050, .060, .095, .082], '#d99a3a', s=18, per=5, rough=.5)   # squash

    def apple(at, r, col):
        x, y, z = at
        b.ball(at, r, col, s=20, n=14, rough=.3, shape=lambda p: V((p.x, p.y, p.z * .92)) * (1 - .16 * max(0, abs(p.z) - .72) / .28))
        bar(b, (x, y, z + r * .70), (x + r * .12, y, z + r * 1.15), r * .07, DARKWOOD, 5)
        b.leaf((x, y, z + r * .85), (.8, -.3, .4), (0, 0, 1), r * .8, r * .24, LEAF, nv=4, nu=2)
    apple((.20, -.34, .115), .110, '#c9302c')
    apple((-.36, -.33, .100), .100, '#b9c24a')
    apple((.05, -.17, .455), .095, '#d8402f')
    # corn
    for at, R, k in (((-.30, .10, .33), rot(y=-1.20, z=-.35), 1), ((.36, -.52, .075), rot(y=1.50, z=.5), .85)):
        with b.group(at, R, k):
            for i in range(12):
                z = -.155 + i * .029
                r = .062 * math.sqrt(max(.05, 1 - ((z + .02) / .21) ** 2))
                m = 9
                if i < 2:
                    continue   # under the husk
                for j in range(m):
                    a = TAU * (j + .5 * (i % 2)) / m
                    b.ball((math.cos(a) * r, math.sin(a) * r, z), (.0205, .0205, .0165), ('#f2c53d', '#e8b22e', '#f7d566')[(i * 3 + j) % 3], s=6, n=4, rough=.3)
            b.ball((0, 0, 0), (.058, .058, .185), '#e8b22e', s=12, n=9, rough=.5)
            for q in range(5):
                a = TAU * q / 5
                b.leaf((math.cos(a) * .02, math.sin(a) * .02, -.18), (math.cos(a) * .32, math.sin(a) * .32, 1), (math.cos(a), math.sin(a), 0), .26, .055, ('#8fae5a', '#7a9c4a')[q % 2], droop=-.12, fold=.2, nv=5, nu=2, thick=.006)
    # grapes
    for cx, cy, cz, col in ((-.06, -.42, .20, '#6b3f86'), (.13, -.13, .34, '#7d4a98')):
        for i in range(21):
            t = i / 21
            a = i * 2.4
            r = .080 * (1 - t) ** .6
            b.ball((cx + math.cos(a) * r - t * .08, cy + math.sin(a) * r * .7 - t * .05, cz + .02 - t * .14), .031, col if i % 3 else '#8a5aa6', s=10, n=7, rough=.25)
        b.sweep([(cx, cy, cz + .03), (cx + .02, cy, cz + .09)], .008, DARKWOOD, s=5, per=2)
        b.leaf((cx + .01, cy, cz + .06), (.6, -.6, .3), (0, 0, 1), .13, .060, '#5d8a42', droop=.3, nv=6, teeth=1, thick=.005)
    # wheat
    for i in range(7):
        a = -.55 + i * .18
        p0, d = V((.30, .02, .50)), V((-.75 + .10 * math.sin(i * 2.1), .05 + a * .6, .50 + .15 * math.cos(i * 1.7))).normalized()
        e = p0 + d * .46
        b.sweep([p0, p0 + d * .2, e], .006, '#d8b04a', s=5, per=2)
        for j in range(8):
            q = e + d * j * .024
            s1 = d.cross(V((0, 1, .2))).normalized() * (1 if j % 2 else -1)
            b.ball(q + s1 * .012, (.0105, .0105, .021), '#e3bf5c', (d + s1 * .4).to_track_quat('Z', 'Y').to_matrix(), s=6, n=5, rough=.7)
        bar(b, e + d * .18, e + d * .27, .0022, '#e3bf5c', 4)
    for i in range(15):   # leaves under the harvest
        a = math.pi * (.95 + 1.15 * i / 14)
        b.leaf((math.cos(a) * .40 - .08, math.sin(a) * .30 - .12, .012 + .002 * (i % 4)), (math.cos(a), math.sin(a), .12), (0, 0, 1), .23, .085, ('#d8742c', '#c94a2c', '#e3a43a', '#8a9a3a')[i % 4], droop=.25, fold=.2, nv=7, teeth=1, thick=.005, vein='#8a4b2a')
    for x, y in ((.44, -.36), (.50, -.30), (.42, -.27)):   # walnuts
        b.ball((x, y, .042), (.046, .040, .042), '#a8743f', rot(z=x * 9), s=14, n=10, rough=.8, shape=lambda p: p * (1 + .10 * noise.noise(p * 5)))


def easter(b):
    """Easter: a woven basket of painted eggs and the rabbit"""
    b.detail = .86
    rng = random.Random(23)
    n, rows = 44, 11
    prof = lambda t: .36 + .13 * t ** .8
    rings = [[V((math.cos(TAU * j / n) * prof(i / rows) * (1 + (.018 if (i + j // 2) % 2 else -.012)), math.sin(TAU * j / n) * prof(i / rows) * .82 * (1 + (.018 if (i + j // 2) % 2 else -.012)), .02 + .34 * i / rows)) for j in range(n)] for i in range(rows + 1)]
    b.grid(rings, [('#d0a05c' if (i + j // 2) % 2 else '#b98744') for i in range(rows) for j in range(n)] + ['#b98744'] * (2 * n), .8)
    for z, r, c in ((.025, .365, '#a8743a'), (.365, .495, '#a8743a')):
        for ph in (0, math.pi):   # plaited rim
            b.sweep([(math.cos(TAU * i / 40) * (r + .016 * math.cos(i * TAU / 4 + ph)), math.sin(TAU * i / 40) * (r + .016 * math.cos(i * TAU / 4 + ph)) * .82, z + .016 * math.sin(i * TAU / 4 + ph)) for i in range(40)], .017, (c, '#d0a05c')[ph > 0], s=6, per=2, closed=True, rough=.8)
    for ph in (0, math.pi):   # twisted handle
        pts = []
        for i in range(29):
            a = math.pi * i / 28
            c = V((math.cos(a) * .485, 0, .36 + math.sin(a) * .60))
            r = V((math.cos(a), 0, math.sin(a)))
            pts.append(c + r * .017 * math.cos(i * 1.25 + ph) + V((0, 1, 0)) * .017 * math.sin(i * 1.25 + ph))
        b.sweep(pts, .019, ('#a8743a', '#d0a05c')[ph > 0], s=7, per=2, rough=.8)
    bow(b, (-.375, -.045, .735), .17, '#8fc3e8', rot(y=-.75))
    b.lathe([(.465, .33), (.25, .37), (.02, .375)], '#7db25a', s=30, sy=.80, rough=.95)
    for i in range(90):   # paper grass
        a, q = rng.random() * TAU, .20 + .27 * math.sqrt(rng.random())
        p = V((math.cos(a) * q, math.sin(a) * q * .80, .345))
        d = V((math.cos(a) * .7 + rng.uniform(-.6, .6), math.sin(a) * .7 + rng.uniform(-.6, .6), rng.uniform(.3, 1.1)))
        b.leaf(p, d, (0, 0, 1), rng.uniform(.09, .15), .011, rng.choice(['#8fc46a', '#6ba64c', '#a8d482']), droop=.8, fold=.1, nv=3, nu=1, thick=.003)

    def egg(at, R, k, base, a1, a2, kind):
        with b.group(at, R, k):
            m = 16
            pr = []
            for i in range(m + 1):
                t = -math.pi / 2 + math.pi * (i + .02 * (i == 0) - .02 * (i == m)) / m
                pr.append((math.cos(t) * .118 * (1 - .13 * math.sin(t)), math.sin(t) * .158))
            stripe = {0: lambda i: a1 if i in (4, 11) else a2 if i in (7, 8) else base, 1: lambda i: a1 if i in (6, 9) else base, 2: lambda i: (base, a1, base, a2)[i // 2 % 4]}[kind]
            Build.lathe(b, pr, [stripe(i) for i in range(m) for _ in range(26)] + [base] * 52, s=26, rough=.3)
            r = lambda z: .118 * math.sqrt(max(0, 1 - (z / .158) ** 2)) * (1 - .13 * z / .158) + .001
            if kind == 1:
                for i in range(10):
                    a = TAU * i / 10
                    b.ball((math.cos(a) * r(0), math.sin(a) * r(0), 0), .013, a2, s=7, n=5, rough=.3)
                    for z in (-.080, .082):
                        b.ball((math.cos(a + .3) * r(z), math.sin(a + .3) * r(z), z), .010, a1, s=6, n=5, rough=.3)
            elif kind == 0:   # zigzag
                z0 = .055
                b.sweep([(math.cos(TAU * i / 18) * r(z0 + .018 * (-1) ** i), math.sin(TAU * i / 18) * r(z0 + .018 * (-1) ** i), z0 + .018 * (-1) ** i) for i in range(18)], .0055, a2, s=5, per=1, closed=True, rough=.3)
    Y, P, B, G, O, L = '#f7d774', '#f2a7b5', '#8fc3e8', '#a5d6a0', '#f4b183', '#c3a6de'
    egg((-.20, -.20, .425), rot(x=.55, y=-.25), 1, P, SNOW, '#d8688a', 0)
    egg((.03, -.255, .425), rot(x=.70, y=.10), 1, Y, '#e58a4a', SNOW, 1)
    egg((.245, -.165, .425), rot(x=.45, y=.42), 1, B, SNOW, '#3f7fb5', 2)
    egg((.32, .07, .420), rot(x=-.2, y=.65), .95, G, SNOW, '#4f9a55', 0)
    egg((-.34, .02, .420), rot(x=.1, y=-.70), .95, L, SNOW, '#8a5fb5', 1)
    egg((.17, .19, .440), rot(x=-.45, y=.2), .95, O, SNOW, '#d8688a', 2)
    egg((-.42, -.50, .100), rot(x=1.35, y=.3, z=.6), .95, G, '#f7d774', SNOW, 2)
    egg((.40, -.48, .118), rot(x=.25, y=.55), 1, P, '#f7d774', SNOW, 1)
    egg((.215, -.53, .100), rot(x=1.40, z=-.5), .92, B, '#f7d774', SNOW, 0)
    rabbit(b, (-.02, -.01, .300), .56, .08, '#f3ece0', scarf='#8fc3e8')
    for x, y, c in ((-.18, -.50, SNOW), (.02, -.54, '#f7d774'), (-.56, -.30, SNOW), (.56, -.28, '#f2a7b5')):
        b.sweep([(x, y, 0), (x + .005, y, .06)], .007, '#5d8a42', s=5, per=2)
        flower(b, (x + .005, y, .065), (0, -.5, 1), .055, c, '#f0b429', 8, 1, .32)
        for a in (.4, 2.6):
            b.leaf((x, y, .008), (math.cos(a), math.sin(a), .5), (0, 0, 1), .08, .022, LEAF, nv=4, nu=2)


def rose(b, at, up, r, tones=(RED, '#b01f2a', '#d8404a')):
    at, up = V(at), V(up).normalized()
    with b.group(at, up.to_track_quat('Z', 'Y').to_matrix(), r):
        b.lathe([(.12, -.55), (.30, -.42), (.36, -.20)], '#4f7d3b', s=10, rough=.7)
        for i in range(5):
            a = TAU * i / 5
            b.leaf((math.cos(a) * .2, math.sin(a) * .2, -.38), (math.cos(a), math.sin(a), -.15), (0, 0, 1), .75, .13, '#4f7d3b', droop=.5, nv=4, nu=2, thick=.03)
        b.sweep([(math.cos(t * 1.9) * .20 * (1 - t / 8), math.sin(t * 1.9) * .20 * (1 - t / 8), .40 + t * .045) for t in range(8)], [(.16, .05)] * 8, tones[1], s=8, per=3, side=(0, 0, 1), rough=.6)
        for row, (n, rad, h, open_, wide) in enumerate(((3, .26, .62, .05, .36), (4, .42, .56, .16, .42), (5, .60, .46, .36, .48), (6, .78, .32, .62, .50))):
            for i in range(n):
                a0 = TAU * (i + .37 * row) / n

                def put(u, v):
                    a = a0 + (u - .5) * TAU / n * 1.45
                    e = 1 - (abs(u - .5) * 2) ** 3 * .30
                    q = rad * (.35 + .65 * v ** .6) + open_ * v ** 2.2 * .55 + (.05 * (u - .5))
                    return (math.cos(a) * q, math.sin(a) * q, -.22 + (h + .22) * v * e - open_ * .30 * max(0, v - .7) / .3)
                sheet(b, put, 6, 4, tones[(i + row) % 2 * 2] if row < 3 else tones[(i + 1) % 2 * 2], (0, 0, -.045), .6)


def valentine(b):
    """Valentine's Day: roses beside a heart-shaped box of chocolates"""
    b.detail = .74
    # box
    k, at = .46, V((-.22, -.14, 0))
    lay = rot(x=-math.pi / 2)   # plate's z becomes -y ... laid flat with the point to the front
    up = Matrix(((1, 0, 0), (0, 0, 1), (0, -1, 0)))
    b.plate(heart_shape(k, 48), .14, DEEP, at + V((0, 0, .072)), up, bevel=.018, rough=.5)
    b.plate(heart_shape(k * .93, 48), .02, '#f6dcd6', at + V((0, 0, .142)), up, bevel=.004, rough=.8)
    rim = [at + V((x, y, .150)) for x, y in heart_shape(k * .965, 40)]
    b.sweep(rim, .018, RED, s=7, per=1, closed=True, rough=.4)
    dark, milk, white = '#4a2a1c', '#7d4a2c', '#f0dcc0'
    spots = [(-.27, .17, 0), (-.13, .20, 1), (.13, .20, 2), (.27, .17, 0), (-.31, .04, 2), (-.17, .06, 1), (-.02, .08, 0), (.13, .06, 2), (.29, .04, 1), (-.21, -.08, 0), (-.06, -.06, 2), (.09, -.07, 1), (.22, -.09, 0), (-.10, -.20, 1), (.04, -.20, 0), (.0, -.32, 2)]
    for i, (x, y, t) in enumerate(spots):
        p = at + V((x * 1.02, y, .152))
        c, c2 = ((dark, white), (milk, dark), (white, RED))[t]
        b.lathe([(.040, 0), (.062, .018), (.058, .020), (.04, .008)], '#8a4a35', p, s=16, rough=.8, wave=lambda u, i: 1 + .07 * math.cos(u * TAU * 10) * (i in (1, 2)))
        if t == 0:
            b.ball(p + V((0, 0, .030)), (.046, .046, .040), c, s=16, n=11, rough=.3)
            for q in (-1, 0, 1):
                b.sweep([p + V((q * .020 - .012, -.036, .050 - abs(q) * .006)), p + V((q * .020, 0, .072 - abs(q) * .008)), p + V((q * .020 + .012, .036, .050 - abs(q) * .006))], .0045, c2, s=5, per=2, rough=.3)
        elif t == 1:
            b.rbox(p + V((0, 0, .034)), (.076, .076, .052), c, .014, rot(z=.2 * i), rough=.3, soft=2)
            b.ball(p + V((0, 0, .064)), (.017, .017, .012), '#d8a766', s=8, n=6, rough=.6)
        else:
            heart(b, p + V((0, 0, .036)), .050, .044, c, up, .3)
            b.ball(p + V((0, .004, .062)), .011, c2, s=8, n=6, rough=.3)
    # lid leaning behind
    lid = rot(x=-.30, z=.10)
    with b.group((-.30, .30, .435), lid):
        b.plate(heart_shape(.47, 48), .07, RED, bevel=.020, rough=.5)
        b.sweep([(x, -.036, z) for x, z in heart_shape(.40, 40)], .007, GOLD, s=5, per=1, closed=True, rough=.3)
        b.sweep([(-.38, -.040, .22), (0, -.044, -.02), (.26, -.040, -.18)], [(.030, .007)] * 3, '#f3c9cc', s=6, per=3, side=(.5, 0, .8), rough=.4)
        bow(b, (-.06, -.055, .02), .185, '#f3c9cc', rot(y=.4))
    # roses in a vase
    o = V((.42, .10, 0))
    b.lathe([(.090, 0), (.095, .012), (.072, .040), (.105, .150), (.112, .240), (.080, .340), (.074, .390), (.098, .425), (.090, .426), (.07, .39)], '#f7f7f2', o, s=36, rough=.25)
    b.hoop(o + V((0, 0, .365)), (0, 0, 1), .079, (.018, .008), RED, s=7, n=22, rough=.4)
    bow(b, o + V((0, -.095, .365)), .11, RED)
    heart(b, o + V((0, -.110, .195)), .050, .020, '#d8344a')
    for dx, dy, dz, u in ((0, -.05, .84, (0, -.30, 1)), (-.17, -.06, .74, (-.55, -.35, 1)), (.17, -.05, .75, (.55, -.32, 1)), (-.05, .12, .90, (-.12, .20, 1)), (.10, .13, .87, (.28, .28, 1))):
        p = o + V((dx, dy, dz))
        d = V(u).normalized()
        b.sweep([o + V((dx * .15, dy * .15, .38)), o + V((dx * .55, dy * .55, .38 + (dz - .38) * .5)), p - d * .06], [.010, .010, .012], '#4f7d3b', s=7, per=4)
        rose(b, p, u, .125)
        q = o + V((dx * .55, dy * .55, .38 + (dz - .38) * .45))
        for a in (.4, 2.5):
            b.leaf(q, (math.cos(a) + dx * 3, math.sin(a) - .3, .5), (0, 0, 1), .15, .046, ('#3f7a3f', '#4f8a4a')[a > 1], droop=.3, fold=.25, nv=5, teeth=0, thick=.005, vein='#8fbf6c')
    for x, y, c in ((.18, -.42, '#d8344a'), (.36, -.34, '#f3a7b0'), (.52, -.40, '#d8344a')):
        heart(b, (x, y, .016), .048, .026, c, up)


def stpatrick(b):
    """St Patrick's Day: the pot of gold at the end of the rainbow, a green hat and clover"""
    rng = random.Random(27)
    b.detail = .72
    b.lathe([(.98, 0), (1.0, .015), (.97, .05), (.70, .080), (.02, .095)], '#6fa64f', s=54, sy=.52, rough=.95, wave=lambda u, i: 1 + .02 * math.sin(u * TAU * 5))
    # rainbow
    for i, c in enumerate(('#e0453f', '#f08a3a', '#f5cf4a', '#5aae5c', '#4a8fd0', '#8a63b8')):
        r = .93 - i * .052
        b.sweep([(-.20 + math.cos(math.pi * t / 10) * r * .72, .19, .14 + math.sin(math.pi * t / 10) * r * 1.08) for t in range(11)], [(.040, .027)] * 11, c, s=10, per=9, side=(0, 1, 0), rough=.6)
    for x, y, z, r in ((-.86, .16, .17, .15), (-.70, .10, .14, .12), (-.72, .24, .24, .14), (-.95, .22, .12, .10), (-.60, .18, .13, .10)):
        b.ball((x, y, z), (r, r * .8, r * .82), SNOW, s=20, n=13, rough=.9, shape=lambda p: p * (1 + .06 * noise.noise(p * 2.6)))
    # pot
    o = V((.36, .02, .10))
    iron = '#3a3d42'
    b.lathe(spline([(.10, .045), (.21, .07), (.305, .17), (.330, .29), (.290, .40), (.255, .445), (.275, .480), (.300, .492), (.300, .515), (.262, .520), (.235, .47)], 2), iron, o, s=46, rough=.5)
    for a in (-2.2, -.9, 1.57):
        b.sweep([o + V((math.cos(a) * .17, math.sin(a) * .17, .09)), o + V((math.cos(a) * .20, math.sin(a) * .20, -.01))], [.040, .028], iron, s=9, per=2, rough=.5)
    for x in (-1, 1):
        b.hoop(o + V((x * .325, 0, .40)), (0, 1, .1), .055, .014, iron, s=7, n=18, rough=.5)
    b.hoop(o + V((0, 0, .29)), (0, 0, 1), .331, .012, '#54585e', s=6, n=36, rough=.5)
    b.ball(o + V((0, 0, .47)), (.245, .245, .15), GOLD, s=24, n=12, rough=.3)

    def gold(p, R, r=.062):
        b.lathe([(r * .96, -.009), (r, -.006), (r, .006), (r * .96, .009), (r * .80, .009), (r * .78, .006), (.004, .006)], '#ecc050', p, s=18, rot=R, rough=.3)
    for i in range(52):
        t = 1 - (i + .5) / 52
        a = i * 2.39996
        s1 = math.sqrt(max(0, 1 - t * t))
        p = o + V((math.cos(a) * s1 * .245, math.sin(a) * s1 * .245, .475 + .165 * t))
        nrm = V((math.cos(a) * s1, math.sin(a) * s1, t + .5)).normalized()
        gold(p, nrm.to_track_quat('Z', 'Y').to_matrix() @ rot(x=rng.uniform(-.35, .35), y=rng.uniform(-.35, .35)))
    for x, y, z, tx in ((.12, -.34, .092, 0), (.20, -.38, .096, .2), (.50, -.36, .088, 0), (.60, -.30, .086, .1), (.55, -.33, .104, -.15), (.03, -.27, .096, 0)):
        gold((x, y, z), rot(x=tx, y=tx * .5))
    # hat
    with b.group((-.32, -.17, .078), rot(x=.10, y=-.12, z=.15)):
        felt = '#2f8a4a'
        b.lathe([(.315, .018), (.330, .030), (.318, .050), (.20, .058), (.195, .06), (.180, .20), (.200, .335), (.190, .350), (.01, .355)], felt, s=44, rough=.8, wave=lambda u, i: 1 + (.035 * math.cos(u * TAU * 2) if i < 4 else 0))
        b.sweep([(math.sin(TAU * i / 24) * .197, -math.cos(TAU * i / 24) * .197, .105) for i in range(24)], (.036, .011), '#25292d', s=8, per=2, closed=True, side=(0, 0, 1), rough=.5)
        b.rbox((0, -.207, .105), (.110, .022, .100), GOLD, .008, rough=.3)
        b.rbox((0, -.213, .105), (.066, .022, .056), '#25292d', .004)
        for q in range(3):
            a = q * TAU / 3 + .3
            heart(b, (.135 + math.sin(a) * .036, -.190, .215 + math.cos(a) * .036), .034, .016, '#7fd08a', rot(z=.62) @ rot(y=a))
        b.sweep([(.135, -.188, .20), (.142, -.190, .15)], .005, '#7fd08a', s=5, per=2)

    def clover(x, y, h, r, n=3, turn=0):
        c = V((x, y - .02, .075 + h))
        b.sweep([(x, y, .06), (x + .008, y, .07 + h * .5), c], .0075, '#4f8a3f', s=6, per=3)
        for i in range(n):
            a = TAU * i / n + turn
            nrm = V((.10, -.80, .60)).normalized()   # the leaves face forward
            e1 = V((0, 0, 1)).cross(nrm).normalized()
            d = e1 * math.cos(a) + nrm.cross(e1) * math.sin(a)
            M = Matrix((d.cross(nrm), -nrm, d)).transposed()
            heart(b, c + d * r * .88, r * .92, r * .20, ('#3f9a4c', '#4fae5a')[i % 2], M, .6)
    for x, y, h, r, n, t in ((-.02, -.40, .10, .046, 3, .3), (-.62, -.30, .09, .050, 3, 1.0), (.76, -.16, .11, .052, 3, .2), (-.10, -.30, .16, .052, 4, .5), (.70, -.26, .06, .040, 3, .9), (-.72, -.12, .13, .046, 3, .1), (-.52, -.40, .055, .040, 3, .6), (.86, .02, .08, .044, 3, .4)):
        clover(x, y, h, r, n, t)


ALL = {'HD_LION': lion, 'HD_FIRECRACKER': firecrackers, 'HD_REDPACKET': redpacket, 'HD_SKYLANTERN': skylantern, 'HD_TANGYUAN': tangyuan, 'HD_TOMB': tomb, 'HD_DRAGONBOAT': dragonboat,
       'HD_MAGPIE': magpies, 'HD_PUDU': pudu, 'HD_MOONCAKE': mooncakes, 'HD_DOUBLETEN': doubleten, 'HD_FIREWORK': fireworks, 'HD_CARNATION': carnations, 'HD_PUMPKIN': pumpkin, 'HD_TURKEY': turkey,
       'HD_HORN': cornucopia, 'HD_EASTER': easter, 'HD_VALENTINE': valentine, 'HD_STPATRICK': stpatrick}
if __name__ == '__main__':
    build(ALL, ONLY)
