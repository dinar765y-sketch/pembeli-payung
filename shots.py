import math, numpy as np
from PIL import Image, ImageDraw
from engine import *
from world import *
from sprites import pose_hands

def ease(t, a, b): return sm(a, b, t)
def cam_move(a, b, u, fov0, fov1=None):
    return Camera(lerp(a[0], b[0], u), lerp(a[1], b[1], u), fov0 + ((fov1 or fov0) - fov0) * u)
def blink(t, ph=0.0): return 1 if ((t + ph) % 2.7) < 0.09 else 0
def talk(t, a, b):
    return (0.25 + 0.75 * abs(math.sin(t * 13.0)) * abs(math.sin(t * 4.3 + 1))) if a <= t < b else 0.0
class S:  # shot result
    def __init__(s, cam, M, focus=(0, 0, 0), ext=13.0, ink=0.75): s.cam, s.M, s.focus, s.ext, s.ink, s.over = cam, M, focus, ext, ink, []

def umb_in_hand(fr, act, col, col2=None, open=1.0, tilt=0.24, pole=1.08, R=0.62, hand=1, front=0.07):
    h = act.hands[hand]; p = act.at(h[0], h[1], front)
    side = 1 if hand else -1
    B = np.column_stack([act.r, act.u, act.f]).astype(np.float32)
    rot = B @ Rz(tilt * side) @ Rx(-0.04)
    add_umbrella(fr, p, col, col2, open, R, pole, rot, act.s)
    return p

def bundle(fr, base, s=1.0, sway=0.0):
    """huge stack of folded umbrellas carried on the back"""
    r = np.random.RandomState(4); out = []
    for i in range(46):
        layer = i // 16; k = (i % 16) / 15 * 2 - 1
        p = (base[0] + k * 0.36 * s + r.uniform(-0.04, 0.04), base[1] + (0.42 + layer * 0.42 + r.uniform(-0.05, 0.08)) * s, base[2] - (0.22 + 0.05 * layer + r.uniform(0, 0.1)) * s)
        R = Rz(-k * 0.55 + r.uniform(-0.12, 0.12) + sway) @ Rx(r.uniform(-0.22, 0.05)) @ Ry(r.uniform(0, 6))
        out.append(xf(closed_umbrella(UCOL[(i * 3 + layer) % 8]), R, p, s * 1.05))
    fr.add(cat(*out), 0)

def udin_house(fr, door=0.0, overflow=0.0):
    x, z = -5.6, -2.6
    fr.add(house(x, z, 1, '#4fa8cc', '#c4452f', door=False), SOFT)
    fx = x + 1.7 + 0.016
    fr.add(box((fx, 0.95, z), (0.05, 1.66, 0.94), '#f3e4c8'), 0)
    fr.add(box((fx + 0.02, 0.9, z), (0.04, 1.52, 0.78), '#2a1620'), 0)
    panel = box((0.0, 0.9, 0.39), (0.05, 1.5, 0.76), '#7a4424')
    knob = sphere((0.05, 0.92, 0.64), 0.04, '#f0c040', 8, 6)
    fr.add(xf(cat(panel, knob), Ry(door * 1.9), (fx + 0.06, 0, z - 0.39)), 0)
    add_sign(fr, 'RUMAH UDIN', (fx + 0.06, 2.02, z), 1.0, 0.24, '#2f6f5e', '#fff4d6', yaw=math.pi / 2, post=False)
    if overflow > 0:
        r = np.random.RandomState(9); out = []
        def put(p, R, i, s=1.0): out.append(xf(closed_umbrella(UCOL[i % 8]), R, p, s))
        n = int(230 * overflow)
        for i in range(230):
            kind = i % 5
            a = r.rand(); b = r.rand(); c = r.rand(); d = r.rand()
            if i >= n: continue
            if kind in (0, 1):   # porch heap
                put((fx + 0.1 + a * 0.9, 0.05 + c * (0.95 - a * 0.7), z - 1.9 + b * 3.8), Ry(a * 6) @ Rz((d - 0.5) * 2.4) @ Rx((c - 0.5) * 2.0), i, 0.95)
            elif kind == 2:      # bursting from the windows
                wz = z + (-1.35 if i % 2 else 1.35)
                put((fx - 0.25, 1.05 + c * 0.5, wz + (b - 0.5) * 0.55), Rz(-1.57 + (c - 0.5) * 1.2) @ Rx((b - 0.5) * 1.2), i, 0.9 + a * 0.3)
            elif kind == 3:      # on the roof
                xx = fx - 0.1 - a * 1.3; yy = 2.42 + a * 0.85
                put((xx, yy, z - 1.8 + b * 3.6), Ry(c * 6) @ Rz(1.2 + (d - 0.5) * 1.2), i, 0.95)
            else:                # doorway
                put((fx - 0.2, 0.2 + c * 1.35, z + (b - 0.5) * 0.6), Rz(-1.57 + (d - 0.5) * 1.4) @ Rx((a - 0.5) * 1.4), i, 1.0)
        fr.add(cat(*out), 0)

def canopy(fr, t, t0=None, step=0.07, zmin=-30.0, zmax=3.2):
    """umbrellas strung above the road; if t0 is given they bloom row by row from near to far"""
    i = 0; z = zmax
    while z >= zmin:
        o = 1.0 if t0 is None else eob((t - t0 - i * step) / 0.34)
        fr.add(cyl((-2.95, 2.84, z), (2.95, 2.84, z), 0.012, 0.012, '#6a4a3a', 4, False), NOLINE)
        if i % 3 == 0:
            for sx in (-2.95, 2.95): fr.add(cyl((sx, 0, z), (sx, 2.95, z), 0.05, 0.045, '#c9a24e', 7), 0)
        for j, x in enumerate((-1.95, -0.65, 0.65, 1.95)):
            if t0 is None or t - t0 - i * step > 0:
                sway = math.sin(t * 1.6 + i * 0.7 + j) * 0.05
                add_umbrella(fr, (x + (0.28 if i % 2 else -0.1), 2.4 + 0.07 * ((i + j) % 3), z), UCOL[(i * 3 + j * 5) % 8], None, max(0.02, min(o, 1.12)), 0.64, 0.4, Rz(sway) @ Rx(0.06 * math.sin(i + j)), 1.0)
            elif t0 is not None:
                fr.add(xf(closed_umbrella(UCOL[(i * 3 + j * 5) % 8]), Rz(math.pi) , (x + (0.28 if i % 2 else -0.1), 2.85, z), 0.55), 0)
        z -= 1.15; i += 1

def rain(fr, cam, t, amount=1.0, cover=None, zc=0.0):
    r = np.random.RandomState(17); n = int(900 * amount); P = r.rand(n, 4)
    quads = []
    for i in range(n):
        x = P[i, 0] * 11 - 5.5; z = zc + P[i, 1] * 15 - 9.0; y = 6.0 - ((P[i, 2] * 6.0 + t * (7.5 + P[i, 3] * 2)) % 6.0)
        p = np.array([x, y, z])
        if cover and abs(x) < 2.55 and cover[0] < z < cover[1] and y < 2.65: continue
        if np.linalg.norm(p - cam.eye) < 1.4: continue
        w = cam.r * 0.006; d = np.array([0.03, -0.36, 0])
        quads += [p - w, p + w, p + w + d, p - w, p + w + d, p - w + d]
    if quads: fr.add(flat(quads, '#e4efff'), BLEND | UNLIT | NOCAST | NOLINE, alpha=0.55 * min(1, amount * 1.4))
    for i in range(int(46 * amount)):
        u = (t * 2.3 + i * 0.137) % 1.0; k = int(t * 2.3 + i * 0.137)
        h = np.random.RandomState(i * 31 + k)
        x = h.uniform(-3.5, 3.5); z = zc + h.uniform(-6, 4)
        if cover and abs(x) < 2.4 and cover[0] < z < cover[1]: continue
        ring = []; R0, R1 = 0.03 + 0.14 * u, 0.05 + 0.15 * u
        for a in range(12):
            a0, a1 = a / 12 * 6.2832, (a + 1) / 12 * 6.2832
            p = lambda a_, R_: (x + math.cos(a_) * R_, 0.02, z + math.sin(a_) * R_)
            ring += [p(a0, R0), p(a0, R1), p(a1, R1), p(a0, R0), p(a1, R1), p(a1, R0)]
        fr.add(flat(ring, '#eaf4ff'), BLEND | UNLIT | NOCAST | NOLINE, alpha=0.7 * (1 - u))

def dust(fr, cam, center, t, n=26, spread=0.9, seed=2, alpha=0.55, col='#d6a766', size=1.0):
    r = np.random.RandomState(seed)
    for i in range(n):
        a = r.rand() * 6.28 + t * (0.7 + r.rand()); rr = spread * (0.35 + 0.65 * r.rand())
        p = np.array(center) + [math.cos(a) * rr, r.uniform(-0.35, 0.35) + 0.08 * math.sin(t * 3 + i), math.sin(a) * rr * 0.45]
        disc(fr, p, (0.018 + 0.04 * r.rand()) * size, col, alpha, 9, cam.u, cam.r)

def burst(fr, cam, p, u, col='#fff6c0', r=0.8):
    if not 0 < u < 1: return
    for i in range(12):
        a = i / 12 * 6.2832; d = cam.r * math.cos(a) + cam.u * math.sin(a); side = cam.r * -math.sin(a) + cam.u * math.cos(a)
        a0 = p + d * r * (0.45 + 0.65 * u); a1 = p + d * r * (0.75 + 0.75 * u)
        fr.add(flat([a0 - side * 0.015, a1, a0 + side * 0.015], col), BLEND | UNLIT | NOCAST | NOLINE, alpha=1 - u)

def sparkle_leaves(fr, t, n, center, spread, seed=3):
    r = np.random.RandomState(seed)
    for i in range(n):
        x0, z0 = r.uniform(-spread, spread), r.uniform(-spread * 0.7, spread * 0.7); ph = r.rand() * 6
        y = center[1] - ((t * (0.55 + 0.4 * r.rand()) + r.rand() * 3.2) % 3.2)
        p = np.array([center[0] + x0 + 0.25 * math.sin(t * 2.2 + ph), y, center[2] + z0])
        if y < 0.03: p[1] = 0.03
        R = Ry(t * 2 + ph) @ Rz(math.sin(t * 3 + ph) * 1.1) @ Rx(0.7 * math.sin(t * 2.4 + ph))
        s = 0.09 + 0.05 * r.rand()
        leaf = np.array([(-s, 0, 0), (0, 0, s * 0.55), (s, 0, 0), (-s, 0, 0), (s, 0, 0), (0, 0, -s * 0.55)], np.float32) @ R.T + p
        fr.add(flat(leaf, ['#c9852c', '#a86a24', '#d9a93a', '#8f9a34'][i % 4]), 0)

# ====================================================================== shots
def s01a(fr, t, d):
    M = mood('pagi'); M['dry'] = 0.65
    pos = (0.0, 0, 2.0)
    u = ease(t, 0.5, 1.62)
    cam = cam_move(((0.03, 1.78, 5.55), (0.03, 1.7, 2.0)), ((0.12, 1.16, 7.25), (0.02, 1.12, 2.0)), u, 40, 41)
    add_world(fr, M)
    bundle(fr, pos)
    op = 0.05 + 0.95 * eob(t / 0.34)
    a = put_char(fr, cam, 'udin', pos, arms='umbrella', expr='smug' if t > 1.0 else 'smile', blink=blink(t))
    umb_in_hand(fr, a, '#e8352f', '#ffd21f', op, tilt=0.26, pole=1.12, R=0.66)
    burst(fr, cam, a.at(0.03, 1.8, 0.35), (t - 0.05) / 0.4, '#ffffff', 0.75)
    return S(cam, M, (0, 0, 1))

def s01b(fr, t, d):
    M = mood('pagi'); M['dry'] = 0.65
    u = t / d
    z = -0.6 + 2.7 * u
    cam = cam_move(((1.25, 0.55, 6.5), (-0.05, 1.18, 0.6)), ((0.75, 0.72, 6.9), (-0.02, 1.15, 1.7)), ease(t, 0, d), 43)
    add_world(fr, M)
    udin_house(fr)
    ph = t * 8.5
    bundle(fr, (0, abs(math.sin(ph)) * 0.025, z), 1.08, 0.035 * math.sin(ph))
    a = put_char(fr, cam, 'udin', (0, 0, z), size=1.04, arms='hug', expr='happy', walk=1.0, phase=ph)
    add_sign(fr, 'TOKO PAYUNG|STOK HABIS!', (-1.55, 1.05, 0.7), 1.25, 0.62, yaw=0.3)
    sk = cyl((1.55, 0, 3.0), (1.55, 0.5, 3.0), 0.05, 0.05, '#c9a24e', 8); fr.add(sk, 0)
    dust(fr, cam, (0, 0.12, z - 0.1), t, 14, 0.55, 5, 0.4)
    return S(cam, M, (0, 0, 1))

def s02(fr, t, d):
    M = mood('pagi'); M['dry'] = 0.65
    u = ease(t, 0, d)
    cam = cam_move(((-0.15, 0.82, 8.3), (0.0, 1.0, 1.2)), ((0.12, 0.9, 7.1), (0.0, 1.02, 1.2)), u, 40)
    add_world(fr, M)
    hop = lambda ph: abs(math.sin(t * 9 + ph)) * 0.04
    op = lambda ph: 0.55 + 0.45 * abs(math.sin(t * 11 + ph))
    put_char(fr, cam, 'joko', (0.12, 0, 0.1), arms='cheer', expr='laugh', bob=hop(2), openm=op(2), wig=10 * math.sin(t * 12))
    put_char(fr, cam, 'sri', (-0.82, 0, 1.25), arms='belly', expr='laugh', bob=hop(0), tilt=-0.3 + 0.15 * math.sin(t * 7), openm=op(0))
    put_char(fr, cam, 'karto', (0.86, 0, 1.2), arms='cane', expr='laugh', bob=hop(1.3), tilt=0.2 * math.sin(t * 8), openm=op(1))
    put_char(fr, cam, 'bayu', (-0.06, 0, 2.25), arms='point', expr='laugh', bob=hop(2.6) * 1.8, openm=op(3), look=0.5, wig=8 * math.sin(t * 14))
    r = S(cam, M, (0, 0, 1))
    r.over += [('ha', cam, (-0.95, 1.95, 1.3), t - 0.15, -8), ('ha', cam, (0.95, 1.92, 1.2), t - 0.55, 10), ('ha', cam, (0.1, 2.25, 0.1), t - 1.0, -4), ('ha', cam, (-0.6, 0.62, 2.6), t - 1.45, -12)]
    return r

def s03a(fr, t, d):
    M = mood('pagi'); M['dry'] = 0.65
    cam = cam_move(((-0.95, 0.38, 4.75), (0.0, 1.16, 1.5)), ((-0.55, 0.5, 4.2), (0.0, 1.14, 1.5)), ease(t, 0, d), 44)
    add_world(fr, M)
    put_char(fr, cam, 'sri', (-1.25, 0, -0.7), arms='shrug', expr='laugh', bob=abs(math.sin(t * 8)) * 0.03)
    put_char(fr, cam, 'joko', (1.15, 0, -0.9), arms='point', expr='laugh', look=-0.5, bob=abs(math.sin(t * 8 + 2)) * 0.03)
    put_char(fr, cam, 'lurah', (0, 0, 1.5), arms='belly', expr='laugh', bob=abs(math.sin(t * 10)) * 0.045, tilt=0.22 * math.sin(t * 5), openm=0.6 + 0.4 * abs(math.sin(t * 10)))
    r = S(cam, M, (0, 0, 0.5))
    r.over += [('ha', cam, (0.5, 1.86, 1.6), t - 0.15, 12), ('ha', cam, (-0.52, 1.62, 1.6), t - 0.75, -12)]
    return r

def s03b(fr, t, d):
    M = mood('pagi'); M['dry'] = 0.65
    cam = cam_move(((0.5, 1.12, 3.75), (0.03, 1.13, 1.5)), ((0.28, 1.18, 3.2), (0.02, 1.15, 1.5)), ease(t, 0, d), 36)
    add_world(fr, M)
    put_char(fr, cam, 'lurah', (0, 0, 1.5), arms='shrug' if t > 0.75 else 'hips', expr='smug' if t < 1.65 else 'laugh', talk=talk(t, 0.1, 1.55), look=-0.35,
             tilt=-0.25, openm=0.6 + 0.4 * abs(math.sin(t * 10)))
    dust(fr, cam, (0.0, 1.15, 0.5), t, 34, 1.1, 7, 0.5, size=0.45)
    return S(cam, M, (0, 0, 1))

def s04a(fr, t, d):
    M = mood('pagi')
    cam = cam_move(((-0.55, 1.2, 4.15), (0.04, 1.14, 2.0)), ((-0.2, 1.2, 3.55), (0.03, 1.17, 2.0)), ease(t, 0, d), 38)
    add_world(fr, M)
    bundle(fr, (0, 0, 2.0), 0.96)
    a = put_char(fr, cam, 'udin', (0, 0, 2.0), arms='umbrella', expr='calm' if t < 0.75 else 'smug', look=0.15, tilt=0.15 * ease(t, 0.7, 1.0), blink=blink(t, 2.2))
    h = a.hands[1]; p = a.at(h[0] + 0.01, h[1] - 0.06, 0.09)
    fr.add(xf(closed_umbrella('#2672e8'), Rz(-0.1), p, 1.1), 0)
    burst(fr, cam, a.at(0.28, 1.34, 0.2), (t - 0.85) / 0.45, '#fff2a0', 0.12)
    return S(cam, M, (0, 0, 1))

def s04b(fr, t, d):
    M = mood('pagi')
    cam = cam_move(((0.1, 1.78, 6.0), (0.0, 0.98, 2.2)), ((0.02, 1.6, 5.35), (0.0, 0.98, 2.2)), ease(t, 0, d), 40)
    add_world(fr, M)
    # table
    tb = [box((0, 0.66, 2.75), (1.5, 0.07, 0.62), '#a96a34')]
    for sx in (-0.68, 0.68):
        for sz in (2.5, 3.0): tb.append(box((sx, 0.32, sz), (0.08, 0.64, 0.08), '#7a4a24'))
    fr.add(cat(*tb), 0)
    hit = 0.55
    lift = ease(t, 0.05, 0.4) * (1 - ease(t, 0.45, hit))
    arms = ((18, 8), (30 + 118 * lift + 20 * (t > hit), 20 + 20 * lift)) if t < hit + 0.45 else 'cheer'
    a = put_char(fr, cam, 'udin', (0.12, 0, 2.05), size=1.02, arms=arms, expr='happy' if t > hit else 'calm')
    if t < hit + 0.45:
        h = a.hands[1]; hp = a.at(h[0], h[1], 0.12); ang = -0.9 + 2.0 * ease(t, 0.42, hit)
        head = box((0, 0.3, 0), (0.24, 0.13, 0.13), '#5a5a66'); stick = cyl((0, -0.03, 0), (0, 0.3, 0), 0.022, 0.022, '#8a5528', 6)
        fr.add(xf(cat(head, stick), Rz(ang), hp), 0)
    base = np.array([-0.2, 0.69, 2.85])
    if t < hit:
        fr.add(xf(celengan(), Ry(-0.25), base, 0.92), SOFT)
    else:
        u = t - hit; r = np.random.RandomState(12)
        for i in range(24):
            v = np.array([r.uniform(-1.3, 1.3), r.uniform(0.8, 3.0), r.uniform(-0.4, 0.9)])
            p = base + [0, 0.25, 0] + v * u + np.array([0, -4.5 * u * u, 0]); p[1] = max(p[1], 0.05 if abs(p[0]) > 0.75 else 0.72)
            s = r.uniform(0.07, 0.14)
            fr.add(xf(flat([(-s, 0, 0), (s, -s * 0.3, 0), (0.1 * s, s, 0.02)], '#c7683c'), Rz(u * 7 * r.uniform(-1, 1)) @ Ry(u * 5 * r.uniform(-1, 1)), p), 0)
        for i in range(46):
            tt = u - r.uniform(0, 0.55)
            if tt <= 0: continue
            v = np.array([r.uniform(-0.9, 0.9), r.uniform(1.4, 3.6), r.uniform(-0.2, 0.8)])
            p = base + [0, 0.3, 0] + v * tt + np.array([0, -4.2 * tt * tt, 0]); floor = 0.71 if (abs(p[0]) < 0.75 and 2.44 < p[2] < 3.06) else 0.03
            land = p[1] <= floor; p[1] = max(p[1], floor)
            fr.add(xf(coin(0.075), Rx(1.57) if land else Ry(tt * 9 + i) @ Rz(i), p), 0)
        burst(fr, cam, base + [0, 0.3, 0.3], u / 0.35, '#fff2a0', 0.6)
    # new umbrellas keep arriving behind him
    nb = int(26 * ease(t, 1.1, 2.5))
    r = np.random.RandomState(3)
    for i in range(26):
        x = (-1) ** i * (0.55 + 0.9 * r.rand()); z = 0.5 + r.rand() * 1.0; y = r.rand() * 0.75; rz = r.uniform(-0.5, 0.5)
        if i < nb:
            k = clamp((t - 1.1 - i * 0.052) / 0.22)
            fr.add(xf(closed_umbrella(UCOL[i % 8]), Rz(rz) , (x, y + (1 - k) * 2.2, z), 1.1), 0)
    r_ = S(cam, M, (0, 0, 2), 9)
    money = int(round(850 * (1 - ease(t, hit, 2.1)))) * 1000
    r_.over.append(('money', money, t))
    return r_

def s05(fr, t, d):
    M = mood('pagi')
    u = ease(t, 0.2, d)
    cam = cam_move(((2.5, 1.05, -2.05), (-4.2, 1.5, -2.6)), ((4.6, 3.9, -0.3), (-4.3, 1.65, -2.6)), u, 47, 50)
    add_world(fr, M)
    udin_house(fr, door=0.9, overflow=0.25 + 0.75 * ease(t, 0.0, 2.2))
    a = put_char(fr, cam, 'udin', (-2.45, 0, -2.75), arms='cheer' if t > 1.6 else 'shrug', expr='joy' if t > 1.6 else 'shock', bob=abs(math.sin(t * 7)) * 0.03 * (t > 1.6))
    fr.add(pile(26, (0.35, 0.28, 0.8), 31, 1.5, (-2.2, 0.05, -2.7), 0.9), 0)
    return S(cam, M, (-3.5, 0, -2.6), 9)

def s06a(fr, t, d):
    k = ease(t, 0.0, 1.35)
    M = mood('pagi', 'panas', k); M['sunr'] = 0.03 + 0.04 * k; M['sunv'] = (-0.1, 0.33, -0.94)
    cam = cam_move(((0.4, 1.0, 8.0), (-0.3, 2.9, -2)), ((0.1, 0.8, 7.0), (-0.55, 3.35, -2)), ease(t, 0, d), 50)
    add_world(fr, M, leaves=1.0 - 0.15 * k)
    udin_house(fr, overflow=0.5)
    r = S(cam, M, (0, 0, -2), 16)
    temp = 31 + 13 * ease(t, 0.25, 1.9)
    r.over += [('thermo', temp, t), ('heat', t)]
    return r

def s06b(fr, t, d):
    M = mood('panas')
    cam = cam_move(((0.35, 1.12, 7.3), (0.0, 1.0, 1.3)), ((0.55, 1.1, 5.7), (0.28, 1.05, 1.4)), ease(t, 0, d), 40)
    add_world(fr, M, leaves=0.75)
    put_char(fr, cam, 'joko', (0.02, 0, 0.1), arms='wipe', expr='hot', red=0.45, sweat=2, phase=t * 4, wig=14 * math.sin(t * 6))
    put_char(fr, cam, 'sri', (-0.78, 0, 1.3), arms='fan', expr='hot', red=0.32, sweat=1, phase=t * 4 + 2, wig=26 * math.sin(t * 15), tilt=-0.2)
    put_char(fr, cam, 'karto', (0.75, 0, 1.55), arms='cane', expr='tired', red=0.5, sweat=2, phase=t * 4 + 1, tilt=0.35, bob=-0.05 + 0.012 * math.sin(t * 5))
    a = put_char(fr, cam, 'bayu', (-0.05, 0, 2.45), arms='shrug', expr='hot', red=0.42, sweat=1, phase=t * 4 + 4, bob=-0.03)
    h = put_h = None
    for i in range(14):
        x = -1.6 + i * 0.25; z = 1.0 + (i % 5) * 0.55
        pts = []
        y0 = (t * 0.5 + i * 0.31) % 1.2
        for k in range(8):
            y = y0 + k * 0.07; xx = x + 0.035 * math.sin(k * 1.6 + t * 7 + i)
            pts.append((xx, y, z))
        for k in range(7):
            a0, b0 = np.array(pts[k]), np.array(pts[k + 1]); w = np.array([0.008, 0, 0])
            fr.add(flat([a0 - w, a0 + w, b0 + w, a0 - w, b0 + w, b0 - w], '#fff4d0'), BLEND | UNLIT | NOCAST | NOLINE, alpha=0.38 * (1 - y0 / 1.2))
    return S(cam, M, (0, 0, 1))

def s07a(fr, t, d):
    M = mood('panas')
    u = ease(t, 0, d)
    cam = cam_move(((-1.9, 0.75, 5.6), (0.7, 2.35, -0.8)), ((-1.2, 0.65, 4.9), (0.7, 2.0, -0.8)), u, 48)
    add_world(fr, M, leaves=0.4, trees=False)
    lv = 1.0 - 0.93 * ease(t, 0.05, 1.5)
    fr.add(tree(0.9, -1.0, lv, mixc('#6f8a30', '#c0852c', ease(t, 0, 1)), 9, 1.15), SOFT)
    fr.add(tree(-4.8, -7.0, lv * 0.4, '#b8862c', 5, 1.0), SOFT)
    sparkle_leaves(fr, t + 1.5, 130, (0.9, 3.8, -0.6), 1.9)
    put_char(fr, cam, 'karto', (0.35, 0, 0.7), arms='cane', expr='sad', red=0.4, sweat=1, phase=t * 4, tilt=-0.3, look=0.4, bob=-0.04)
    return S(cam, M, (0.5, 0, 0), 10)

def s07b(fr, t, d):
    M = mood('panas'); M['sun'] = (0.80, 0.56, 0.12); M['fogm'] = 0.4
    u = ease(t, 0, d)
    cam = cam_move(((0.0, 6.4, 8.4), (-0.15, 0.2, 1.4)), ((0.0, 5.3, 6.9), (-0.15, 0.4, 1.4)), u, 44)
    fr.add(quad((-40, 0, 30), (40, 0, 30), (40, 0, -60), (-40, 0, -60), '#d9a066', False), GROUND | NOLINE | NOCAST)
    fr.add(rocks(90, 4), SOFT); fr.add(fence(-3.15, -20, 9), 0); fr.add(fence(3.15, -20, 9), 0)
    pole = cat(cyl((0.98, 0, 1.4), (0.98, 3.0, 1.4), 0.09, 0.08, '#6a4430', 9)); fr.add(pole, 0)
    add_sign(fr, 'TEMPAT|TEDUH', (0.98, 2.7, 1.45), 0.95, 0.6, post=False)
    for i, (n, x) in enumerate((('joko', 0.3), ('sri', -0.42), ('bayu', -1.05))):
        put_char(fr, cam, n, (x, 0, 1.4), size=0.92, lean_cam=0.65, arms='hug', expr='hot' if i != 2 else 'grumpy', red=0.45, sweat=2, phase=t * 5 + i * 2, look=0.6)
    return S(cam, M, (0, 0, 1), 9)

def s08(fr, t, d):
    M = mood('segar')
    door = ease(t, 0.15, 0.75)
    cam = cam_move(((1.7, 1.05, -1.5), (-3.6, 1.15, -2.62)), ((0.85, 1.2, -1.95), (-3.0, 1.38, -2.6)), ease(t, 0.9, d), 43)
    add_world(fr, M)
    udin_house(fr, door=door)
    fr.add(pile(34, (0.12, 1.0, 0.28), 14, 0.3, (-4.05, 0.05, -2.6), 0.9), 0)
    if t > 0.45:
        w = ease(t, 0.55, 1.35); x = -3.72 + 1.62 * w
        pop = 1.55
        a = put_char(fr, cam, 'udin', (x, 0, -2.6), arms='umbrella' if t < 1.4 else ((18, 8), (96, 70)), expr='smile' if t < pop else 'joy', walk=1.0 if 0.55 < t < 1.35 else 0, phase=t * 9)
        op = 0.04 if t < pop else 0.04 + 0.96 * eob((t - pop) / 0.35)
        if t > 1.2:
            p = umb_in_hand(fr, a, '#2672e8', '#ffd21f', op, tilt=0.22, pole=1.06, R=0.68)
            burst(fr, cam, a.at(0.12, 1.85, 0.4), (t - pop - 0.05) / 0.45, '#ffffff', 0.8)
    return S(cam, M, (-2.5, 0, -2.6), 8)

def s09a(fr, t, d):
    M = mood('segar')
    cam = cam_move(((0.35, 0.62, 8.4), (0.0, 2.0, -4.0)), ((-0.15, 0.95, 6.7), (0.0, 2.05, -5.0)), ease(t, 0, d), 52)
    add_world(fr, M)
    udin_house(fr, door=1.0)
    canopy(fr, t, 0.05, 0.075, -29.0, 3.2)
    a = put_char(fr, cam, 'udin', (0.12, 0, 1.4), arms='up', expr='joy', bob=abs(math.sin(t * 6)) * 0.025)
    return S(cam, M, (0, 0, -5), 14)

def s09b(fr, t, d):
    M = mood('segar')
    u = ease(t, 0, d)
    cam = cam_move(((4.6, 7.4, 10.0), (-0.2, 2.2, -5.5)), ((1.0, 11.0, 7.0), (0.0, 1.2, -8.0)), u, 46)
    add_world(fr, M)
    udin_house(fr, door=1.0)
    canopy(fr, t + 9, None, 0, -29.0, 3.2)
    for i, (n, x, z) in enumerate((('udin', 0.2, 5.0), ('sri', -1.0, 6.2), ('joko', 1.2, 6.8), ('bayu', 0.0, 7.5))):
        put_char(fr, cam, n, (x, 0, z - 1.0 * t), lean_cam=0.5, arms='cheer', expr='joy', walk=0.6, phase=t * 8 + i)
    return S(cam, M, (0, 0, -6), 20)

def s10a(fr, t, d):
    M = mood('segar')
    zz = -1.5 + 1.15 * t
    cam = Camera((0.45 - 0.25 * t / d, 1.0, zz + 6.3), (0.0, 1.42, zz), 45)
    add_world(fr, M)
    canopy(fr, t + 9, None, 0, -29.0, 3.2 + 1.15)
    ph = t * 8
    put_char(fr, cam, 'karto', (0.82, 0, zz - 0.7), arms='cane', expr='happy', walk=0.75, phase=ph + 2)
    put_char(fr, cam, 'sri', (-0.62, 0, zz), arms='idle', expr='joy', walk=1, phase=ph, look=0.3)
    put_char(fr, cam, 'bayu', (0.2, 0, zz + 0.55), arms='cheer', expr='joy', walk=1.1, phase=ph + 1, bob=abs(math.sin(t * 8)) * 0.05)
    put_char(fr, cam, 'nina', (0.15, 0, zz - 1.9), arms='idle', expr='smile', walk=1, phase=ph + 4)
    return S(cam, M, (0, 0, zz), 10)

def s10b(fr, t, d):
    M = mood('segar')
    cam = cam_move(((0.2, 1.15, 6.7), (0.0, 1.2, 1.5)), ((0.0, 1.18, 5.9), (0.0, 1.18, 1.5)), ease(t, 0, d), 40)
    add_world(fr, M)
    canopy(fr, t + 9, None, 0, -29.0, 1.0)
    add_sign(fr, 'SEWA PAYUNG|Rp1.000', (0.0, 2.2, 1.0), 1.55, 0.62, '#ffd21f', '#8e1f1a', post=False, scale=0.4 + 0.6 * eob(t / 0.35))
    fr.add(cyl((0, 2.52, 1.0), (0, 2.84, 1.0), 0.012, 0.012, '#6a4a3a', 4), 0)
    u_ = put_char(fr, cam, 'udin', (0.34, 0, 1.6), arms=((18, 8), (40, 70)) , expr='joy' if t > 0.5 else 'happy', look=-0.45, bob=abs(math.sin(t * 8)) * 0.02)
    s_ = put_char(fr, cam, 'sri', (-0.72, 0, 1.55), arms='give', expr='happy', look=0.55)
    put_char(fr, cam, 'joko', (-0.85, 0, -0.2), arms='idle', expr='smile', look=0.4)
    put_char(fr, cam, 'nina', (0.95, 0, -0.1), arms='cheer', expr='joy', look=-0.4)
    a = s_.at(s_.hands[1][0], s_.hands[1][1], 0.1); h = u_.hands[1]; b = u_.at(h[0], h[1], 0.1)
    for i in range(7):
        k = (t - 0.2 - i * 0.2) / 0.45
        if 0 < k < 1:
            p = lerp(a, b, k) + [0, 0.5 * math.sin(math.pi * k), 0.1]
            fr.add(xf(coin(0.08), Ry(k * 9), p), 0)
    for i in range(int(min(7, max(0, (t - 0.55) / 0.2)))):
        fr.add(xf(coin(0.075), Rx(1.2), b + [0.0, 0.03 + i * 0.028, 0.03]), 0)
    r = S(cam, M, (0, 0, 1))
    for i in range(3):
        r.over.append(('plus', cam, (0.55 + 0.1 * i, 1.5, 1.6), t - 0.65 - i * 0.4))
    return r

QUEUE = [('udin', 3.3), ('sri', 1.9), ('bayu', 0.85), ('karto', -0.2), ('nina', -1.25), ('joko', -2.3), ('lurah', -5.6)]
def queue_scene(fr, cam, t, lurah_expr='grumpy', M=None, leaf=True, lsweat=2, lred=0.5, lwet=0.0, hands=True):
    udin_house(fr, door=1.0)
    for i, (n, z) in enumerate(QUEUE):
        pos = (-0.35, 0, z)
        if n == 'lurah':
            a = put_char(fr, cam, n, pos, arms='leaf' if leaf else 'shrug', expr=lurah_expr, red=lred, sweat=lsweat, wet=lwet, phase=t * 5, tilt=0.1)
            if leaf:
                h = a.hands[1]; hp = a.at(h[0], h[1], 0.1)
                droop = lwet
                leafm = []
                W_ = [0.01, 0.12, 0.17, 0.15, 0.09, 0.005]
                pts = [np.array([-0.62 * u, 0.12 + 0.22 * math.sin(u * 2.6) - droop * 0.5 * u * u, 0]) for u in np.linspace(0, 1, 6)]
                for k in range(5):
                    s = np.array([0, 0, 1.0])
                    leafm.append(flat([pts[k] - s * W_[k], pts[k], pts[k + 1], pts[k] - s * W_[k], pts[k + 1], pts[k + 1] - s * W_[k + 1]], '#4fae3a'))
                    leafm.append(flat([pts[k], pts[k] + s * W_[k], pts[k + 1] + s * W_[k + 1], pts[k], pts[k + 1] + s * W_[k + 1], pts[k + 1]], '#68bd45'))
                leafm.append(cyl((0, 0, 0), (0, 0.13, 0), 0.012, 0.012, '#5a7a2a', 5))
                B = np.column_stack([a.r, a.u, a.f]).astype(np.float32)
                fr.add(xf(cat(*leafm), B @ Rx(0.35), hp + a.u * 0.02), 0)
        elif n == 'udin':
            a = put_char(fr, cam, n, (-0.5, 0, z), arms='umbrella', expr='smile', look=-0.3)
            umb_in_hand(fr, a, '#2672e8', '#ffd21f', 1.0, 0.22, 1.06, 0.6)
        else:
            put_char(fr, cam, n, pos, arms=['give', 'cheer', 'cane', 'idle', 'shrug', 'idle'][i % 6] if n != 'karto' else 'cane', expr=['happy', 'joy', 'smile', 'happy', 'joy', 'smile'][i % 6], phase=t * 4 + i,
                     bob=abs(math.sin(t * 3 + i)) * 0.02, look=0.35 if hands else 0)

def s11a(fr, t, d):
    M = mood('segar'); M['sun'] = (0.62, 0.72, 0.30)
    z = 2.9 - 6.1 * ease(t, 0.05, d)
    cam = Camera((3.05, 1.12, z), (-0.35, 1.05, z - 0.25), 50)
    add_world(fr, M)
    canopy(fr, t + 9, None, 0, -3.9, 3.2)
    queue_scene(fr, cam, t, M=M)
    add_sign(fr, 'ANTRE DI SINI', (-1.6, 1.85, 2.4), 1.2, 0.36, yaw=math.pi / 2)
    return S(cam, M, (-0.5, 0, z), 9)

def s11b(fr, t, d):
    M = mood('segar'); M['sun'] = (0.62, 0.72, 0.30); M['tint'] = (1.07, 0.98, 0.90)
    u = ease(t, 0.0, 1.5)
    cam = cam_move(((3.3, 0.95, -5.3), (-0.35, 1.12, -5.55)), ((1.95, 1.12, -5.65), (-0.35, 1.16, -5.62)), u, 42)
    add_world(fr, M)
    canopy(fr, t + 9, None, 0, -3.9, 3.2)
    queue_scene(fr, cam, t, 'grumpy' if t < 1.2 else 'angry', M)
    return S(cam, M, (-0.5, 0, -5), 9)

LZ = -5.6
def s12a(fr, t, d):
    k = ease(t, 0.15, 1.4)
    M = mood('segar', 'hujan', k * 0.85); M['wet'] = 0.3 * k
    cam = cam_move(((2.15, 1.2, LZ + 0.02), (-0.35, 1.17, LZ + 0.0)), ((1.6, 1.23, LZ + 0.02), (-0.35, 1.2, LZ + 0.0)), ease(t, 0, d), 38)
    add_world(fr, M)
    canopy(fr, t + 9, None, 0, -3.9, 3.2)
    hit = 0.72
    queue_scene(fr, cam, t, 'grumpy' if t < hit else 'shock', M, lsweat=1 if t < hit else 0, lred=0.5 * (1 - ease(t, hit, 1.3)))
    nose = np.array([-0.35, 1.145 * 1.06, LZ]) + cam.r * 0.015 - cam.f * 0.25
    if 0.12 < t < hit:
        u = (t - 0.12) / (hit - 0.12); p = nose + np.array([0, 1.0 * (1 - u * u), 0])
        fr.add(cat(sphere(p, 0.045, '#5fc0ff', 14, 10), cyl(p + [0, 0.02, 0], p + [0, 0.13, 0], 0.04, 0.001, '#5fc0ff', 14, False)), UNLIT | NOCAST)
        disc(fr, p + cam.r * -0.012 + cam.u * 0.012 - cam.f * 0.05, 0.012, '#ffffff', 0.95, 10, cam.u, cam.r)
    if t >= hit:
        v = t - hit
        burst(fr, cam, nose, v / 0.4, '#9fdcff', 0.14)
        for i in range(7):
            a = -0.2 + i * 0.58; p = nose + cam.r * math.cos(a) * v * 0.55 + cam.u * (math.sin(a) * v * 0.7 - 1.8 * v * v)
            if v < 0.45: fr.add(sphere(p, 0.016, '#7fd0ff', 8, 6), UNLIT | NOCAST)
    if t > 1.0: rain(fr, cam, t, ease(t, 1.0, 1.5) * 0.5, None, LZ)
    r = S(cam, M, (-0.5, 0, LZ), 7)
    if t >= hit: r.over.append(('tes', cam, (-0.35, 1.78, LZ + 0.33), t - hit))
    return r

def s12b(fr, t, d):
    M = mood('hujan')
    cam = cam_move(((0.5, 1.2, 7.0), (0.0, 1.38, 0.0)), ((0.2, 1.6, 8.8), (0.0, 1.35, 0.0)), ease(t, 0, d), 47)
    add_world(fr, M)
    udin_house(fr, door=1.0)
    canopy(fr, t + 9, None, 0, -20.0, 0.9)
    hop = lambda p: abs(math.sin(t * 8 + p)) * 0.06
    put_char(fr, cam, 'sri', (-0.9, 0, 0.2), arms='cheer', expr='joy', bob=hop(0))
    put_char(fr, cam, 'bayu', (-0.2, 0, 0.7), arms='cheer', expr='joy', bob=hop(1) * 1.6)
    put_char(fr, cam, 'karto', (0.85, 0, 0.15), arms='up', expr='joy', bob=hop(2), cane=False)
    put_char(fr, cam, 'joko', (0.22, 0, -0.7), arms='cheer', expr='joy', bob=hop(3))
    a = put_char(fr, cam, 'lurah', (0.5, 0, 3.3), arms='hug', expr='sad', wet=1.0, phase=t * 6, tilt=0.2, bob=-0.035)
    rain(fr, cam, t, 1.0, (-20.0, 1.5), 1.0)
    return S(cam, M, (0, 0, 1), 11)

def s13a(fr, t, d):
    M = mood('hujan'); M['tint'] = (0.93, 0.95, 1.0)
    cam = cam_move(((-0.45, 1.12, 5.2), (0.03, 1.35, 2.0)), ((-0.2, 1.17, 4.35), (0.05, 1.34, 2.0)), ease(t, 0, d), 40)
    add_world(fr, M)
    canopy(fr, t + 9, None, 0, -20.0, -2.0)
    a = put_char(fr, cam, 'udin', (0, 0, 2.0), arms='umbrella', expr='smug', talk=talk(t, 0.2, 1.75), look=0.4, tilt=-0.18)
    umb_in_hand(fr, a, '#2672e8', '#ffd21f', 1.0, 0.24, 1.1, 0.7)
    rain(fr, cam, t, 0.8, None, 1.0) if False else rain(fr, cam, t, 0.7, None, -1.5)
    return S(cam, M, (0, 0, 2), 8)

def s13b(fr, t, d):
    M = mood('hujan'); M['tint'] = (0.93, 0.95, 1.0); M['sunc'] = (0.32, 0.34, 0.40)
    cam = cam_move(((0.0, 1.22, 7.3), (0.0, 1.27, 2.0)), ((0.0, 1.2, 6.45), (0.0, 1.24, 2.0)), ease(t, 0, d), 40)
    add_world(fr, M)
    canopy(fr, t + 9, None, 0, -20.0, -2.0)
    pay = ease(t, 1.1, 1.4)
    u = put_char(fr, cam, 'udin', (-0.55, 0, 2.0), arms='umbrella', expr='smug' if t < 1.55 else 'joy', look=0.55, bob=abs(math.sin(t * 7)) * 0.02 * (t > 1.55))
    umb_in_hand(fr, u, '#2672e8', '#ffd21f', 1.0, 0.2, 1.08, 0.62)
    l = put_char(fr, cam, 'lurah', (0.62, 0, 2.05), arms=((16, 6), (62, 52)) if t > 1.1 else 'hug', expr='shock' if t < 0.9 else 'grumpy', wet=1.0, phase=t * 6, look=-0.55, tilt=0.12, bob=-0.025)
    if t > 1.25:
        h = l.hands[1]; p = l.at(h[0] - 0.02, h[1] + 0.09, 0.12)
        bill = quad((-0.14, -0.07, 0), (0.14, -0.07, 0), (0.14, 0.07, 0), (-0.14, 0.07, 0), '#ffffff')
        fr.add(xf(bill, np.column_stack([l.r, l.u, l.f]).astype(np.float32) @ Rz(0.15), p), UNLIT, sign_tex('Rp5.000', 0.28, 0.14, '#e8c88a', '#6a2f10'))
    add_sign(fr, 'HARGA NAIK!|Rp5.000', (0.05, 2.42, 1.7), 1.35, 0.6, '#e8352f', '#fff4d6', post=False, scale=max(0.01, eob((t - 0.25) / 0.35)), roll=0.05 * math.sin(t * 3))
    rain(fr, cam, t + 3, 0.75, None, 0.5)
    return S(cam, M, (0, 0, 2), 8)

SHOTS = [(0.0, s01a), (1.7, s01b), (4.6, s02), (7.0, s03a), (8.7, s03b), (10.8, s04a), (12.4, s04b), (15.2, s05), (18.6, s06a), (20.9, s06b),
         (23.4, s07a), (25.2, s07b), (27.0, s08), (29.4, s09a), (31.6, s09b), (33.8, s10a), (35.7, s10b), (37.6, s11a), (39.8, s11b), (41.8, s12a),
         (43.3, s12b), (45.6, s13a), (47.8, s13b)]
END = 50.4
DISSOLVE = {15.2, 18.6, 27.0, 33.8}
