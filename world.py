import math, numpy as np
from engine import *
from sprites import draw_char, CAST, X0, X1, Y0, Y1, pose_hands
RNG = np.random.RandomState(5)
UCOL = ['#e8352f', '#ff8a1c', '#ffd21f', '#2fae55', '#12b4c8', '#2672e8', '#8e3fd0', '#f0468c']

# ---------- umbrellas ----------
_um = {}
def umbrella(col, col2=None, open=1.0, R=0.62, pole=1.0, panels=10):
    key = (col, col2, round(open, 3), R, pole, panels)
    if key in _um: return _um[key]
    col2 = col2 or '#%02x%02x%02x' % tuple(int(c * 255 * 0.84) for c in rgb(col))
    ro = 0.075 + (R - 0.075) * open; D = 0.72 - 0.50 * open if open < 1 else 0.22
    D = max(0.2, D * (R / 0.62)) ; apex = pole + 0.04
    top, under = [], []
    for p in range(panels):
        tris = []
        rings = []
        for k in range(4):
            u = k / 3; r = ro * math.sin(u * 1.25) / math.sin(1.25); y = apex - D * (1 - math.cos(u * 1.25)) / (1 - math.cos(1.25))
            pts = []
            for j in range(3):
                a = 2 * math.pi * (p + j / 2) / panels
                sc, dy = (0.93, 0.03 * open) if (j == 1 and k == 3) else (1.0, 0.0)
                pts.append((r * sc * math.cos(a), y + dy, r * sc * math.sin(a)))
            rings.append(pts)
        for k in range(3):
            for j in range(2):
                a, b, c, d = rings[k][j], rings[k + 1][j], rings[k + 1][j + 1], rings[k][j + 1]
                if k == 0: tris += [a, b, c]
                else: tris += [a, b, c, a, c, d]
        colr = col if p % 2 == 0 else col2
        top.append(flat(tris, colr))
        under.append(flat([(x, y - 0.006, z) for x, y, z in tris], rgb(colr) * (0.93 if p % 2 == 0 else 0.86)))
        a = 2 * math.pi * p / panels
        under.append(cyl((0, apex - D * 0.9, 0), (rings[3][0][0] * 0.96, rings[3][0][1], rings[3][0][2] * 0.96), 0.006, 0.006, '#6a4a3a', 4, False))
    wood = '#8a5528'
    stick = cat(cyl((0, -0.06, 0), (0, apex, 0), 0.017, 0.017, wood, 7), cyl((0, apex, 0), (0, apex + 0.09, 0), 0.016, 0.002, wood, 6),
                cyl((0, -0.06, 0), (0.035, -0.125, 0), 0.022, 0.022, wood, 7), cyl((0.035, -0.125, 0), (0.095, -0.115, 0), 0.022, 0.022, wood, 7),
                cyl((0.095, -0.115, 0), (0.11, -0.055, 0), 0.022, 0.022, wood, 7))
    _um[key] = (cat(*top), cat(*under), stick); return _um[key]
def add_umbrella(fr, pos, col, col2=None, open=1.0, R=0.62, pole=1.0, rot=None, scale=1.0, stick=True):
    top, under, st = umbrella(col, col2, open, R, pole)
    o = fr.n = fr.n + 1
    fr.add(xf(top, rot, pos, scale), NOCAST if False else 0, obj=o)
    fr.add(xf(under, rot, pos, scale), UNLIT | NOCAST, obj=o)
    if stick: fr.add(xf(st, rot, pos, scale), 0, obj=o)

_closed = {}
def closed_umbrella(col):
    if col not in _closed:
        d = rgb(col) * 0.8
        _closed[col] = cat(cyl((0, 0.16, 0), (0, 0.50, 0), 0.03, 0.085, col, 7, False), cyl((0, 0.50, 0), (0, 0.98, 0), 0.085, 0.012, col, 7, False),
                           cyl((0, 0.48, 0), (0, 0.54, 0), 0.092, 0.092, d, 7, False), cyl((0, 0.0, 0), (0, 0.2, 0), 0.017, 0.017, '#8a5528', 5),
                           cyl((0, 0, 0), (0.05, -0.05, 0), 0.022, 0.022, '#8a5528', 5), cyl((0.05, -0.05, 0), (0.1, 0.0, 0), 0.022, 0.022, '#8a5528', 5),
                           cyl((0, 0.98, 0), (0, 1.06, 0), 0.01, 0.004, '#8a5528', 4))
    return _closed[col]
def pile(n, spread, seed=1, tilt=0.45, base=(0, 0, 0), scale=1.0):
    r = np.random.RandomState(seed); out = []
    for i in range(n):
        p = (base[0] + r.uniform(-spread[0], spread[0]), base[1] + r.uniform(0, spread[1]), base[2] + r.uniform(-spread[2], spread[2]))
        R = Ry(r.uniform(0, 6.28)) @ Rz(r.uniform(-tilt, tilt)) @ Rx(r.uniform(-tilt, tilt))
        out.append(xf(closed_umbrella(UCOL[r.randint(8)]), R, p, scale * r.uniform(0.9, 1.1)))
    return cat(*out)

# ---------- plants ----------
def palm(x, z, h=5.2, lean=0.5, seed=0):
    r = np.random.RandomState(seed); m = []; prev = np.array([x, 0, z], float)
    for i in range(1, 8):
        u = i / 7; p = np.array([x + lean * u * u, h * u, z])
        m.append(cyl(prev, p, 0.17 - 0.07 * (i - 1) / 7, 0.17 - 0.07 * u, '#8d6a45' if i % 2 else '#7c5b3a', 8)); prev = p
    top = prev
    for k in range(8):
        a = 2 * math.pi * k / 8 + r.uniform(-0.2, 0.2); d = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-d[2], 0, d[0]])
        pts = [top + d * (2.0 * u) + np.array([0, 0.9 * math.sin(u * 2.4) - 1.0 * u * u, 0]) for u in np.linspace(0, 1, 6)]
        for i in range(5):
            w0, w1 = 0.34 * math.sin(math.pi * (i / 5) * 0.9 + 0.2), 0.34 * math.sin(math.pi * ((i + 1) / 5) * 0.9 + 0.2)
            if i == 4: w1 = 0.01
            col = '#3f9a3c' if k % 2 else '#56ac3e'
            m.append(flat([pts[i] - s * w0, pts[i], pts[i + 1], pts[i] - s * w0, pts[i + 1], pts[i + 1] - s * w1], col))
            m.append(flat([pts[i], pts[i] + s * w0, pts[i + 1] + s * w1, pts[i], pts[i + 1] + s * w1, pts[i + 1]], rgb(col) * 0.86))
    for k in range(4): m.append(sphere(top + [0.14 * math.cos(k * 1.7), -0.12, 0.14 * math.sin(k * 1.7)], 0.13, '#b98a2e', 8, 6))
    return cat(*m)
def banana(x, z, seed=1, col='#4fae3a'):
    r = np.random.RandomState(seed); m = [cyl((x, 0, z), (x, 1.15, z), 0.1, 0.07, '#7fa84a', 8)]
    for k in range(6):
        a = 2 * math.pi * k / 6 + r.uniform(-0.3, 0.3); d = np.array([math.cos(a), 0, math.sin(a)]); s = np.array([-d[2], 0, d[0]])
        base = np.array([x, 1.05, z]); pts = [base + d * 1.15 * u + np.array([0, 1.1 * math.sin(u * 2.2) - 0.35 * u, 0]) for u in np.linspace(0, 1, 6)]
        W_ = [0.03, 0.23, 0.29, 0.26, 0.17, 0.01]
        for i in range(5):
            c = col if k % 2 else '#68bd45'
            m.append(flat([pts[i] - s * W_[i], pts[i], pts[i + 1], pts[i] - s * W_[i], pts[i + 1], pts[i + 1] - s * W_[i + 1]], c))
            m.append(flat([pts[i], pts[i] + s * W_[i], pts[i + 1] + s * W_[i + 1], pts[i], pts[i + 1] + s * W_[i + 1], pts[i + 1]], rgb(c) * 0.84))
    return cat(*m)
def tree(x, z, leaf=1.0, col='#3f9440', seed=3, s=1.0):
    r = np.random.RandomState(seed); wood = '#7a5238'
    m = [cyl((x, 0, z), (x, 1.7 * s, z), 0.24 * s, 0.17 * s, wood, 9)]
    ends = [(-1.1, 2.9, 0.2), (0.2, 3.4, -0.3), (1.2, 2.8, 0.3), (-0.4, 2.7, 0.8), (0.6, 2.6, -0.8)]
    for e in ends:
        p = np.array([x + e[0] * s, e[1] * s, z + e[2] * s]); mid = np.array([x + e[0] * 0.45 * s, 2.2 * s, z + e[2] * 0.45 * s])
        m.append(cyl((x, 1.55 * s, z), mid, 0.13 * s, 0.09 * s, wood, 7)); m.append(cyl(mid, p, 0.09 * s, 0.04 * s, wood, 7))
        m.append(cyl(mid, mid + np.array([e[2] * 0.5, 0.5, e[0] * 0.3]) * s, 0.05 * s, 0.015 * s, wood, 5))
    if leaf > 0.02:
        for i, e in enumerate(ends + [(0, 3.0, 0.4), (-0.7, 3.3, -0.1), (0.8, 3.3, 0.1)]):
            rr = (0.78 + 0.18 * r.rand()) * s * min(1, max(0, leaf * 1.6 - 0.6 * (i / 8)))
            if rr > 0.05: m.append(sphere((x + e[0] * s, e[1] * s + 0.15, z + e[2] * s), rr, rgb(col) * (0.9 + 0.2 * r.rand()), 11, 7, (1.1, 0.82, 1.1)))
    return cat(*m)

# ---------- buildings ----------
def hip_roof(x, z, y, w, d, rise, col, ov=0.45):
    a, b = w / 2 + ov, d / 2 + ov; rl = d * 0.22; m = []; c = rgb(col)
    base = [(x - a, y, z + b), (x + a, y, z + b), (x + a, y, z - b), (x - a, y, z - b)]; R1 = (x, y + rise, z + rl); R2 = (x, y + rise, z - rl)
    faces = [(base[0], base[1], R1, R1), (base[1], base[2], R2, R1), (base[2], base[3], R2, R2), (base[3], base[0], R1, R2)]
    rows = 7
    for p0, p1, q1, q0 in faces:
        p0, p1, q1, q0 = map(lambda v: np.array(v, float), (p0, p1, q1, q0))
        for i in range(rows):
            u0, u1 = i / rows, (i + 1) / rows
            A = p0 + (q0 - p0) * u0; B = p1 + (q1 - p1) * u0; C = p1 + (q1 - p1) * u1; D = p0 + (q0 - p0) * u1
            m.append(flat([A, B, C, A, C, D], c * (1.0 if i % 2 == 0 else 0.86)))
    m.append(cyl(R1, R2, 0.07, 0.07, c * 0.7, 6))
    for i in range(4): m.append(cyl(base[i], base[(i + 1) % 4], 0.06, 0.06, c * 0.66, 5))
    for i, R in ((0, R1), (1, R1), (2, R2), (3, R2)): m.append(cyl(base[i], R, 0.045, 0.045, c * 0.72, 5))
    return cat(*m)
def house(x, z, face, wall, roof, w=3.4, d=4.2, h=2.3, door=True, porch=True):
    m = [box((x, 0.09, z), (w + 0.25, 0.18, d + 0.25), '#8e8178'), box((x, h / 2 + 0.1, z), (w, h - 0.2, d), wall),
         box((x, h + 0.02, z), (w + 0.1, 0.12, d + 0.1), '#6a4430'), hip_roof(x, z, h + 0.06, w, d, 1.3, roof)]
    fx = x + face * (w / 2 + 0.015)
    if door:
        m += [box((fx, 0.95, z), (0.05, 1.62, 0.92), '#f3e4c8'), box((fx + face * 0.02, 0.9, z), (0.05, 1.5, 0.76), '#7a4424'),
              box((fx + face * 0.05, 0.9, z), (0.03, 1.3, 0.04), '#5a2f18'), sphere((fx + face * 0.08, 0.92, z + 0.25), 0.04, '#f0c040', 8, 6)]
    for dz in (-1.35, 1.35):
        m += [box((fx, 1.3, z + dz), (0.05, 0.86, 0.9), '#fbf1dc'), box((fx + face * 0.02, 1.3, z + dz), (0.05, 0.7, 0.74), '#33507a'),
              box((fx + face * 0.05, 1.3, z + dz), (0.02, 0.7, 0.05), '#fbf1dc'), box((fx + face * 0.05, 1.3, z + dz), (0.02, 0.05, 0.74), '#fbf1dc'),
              box((fx + face * 0.06, 1.3, z + dz - 0.56), (0.05, 0.84, 0.2), '#2f8f7a'), box((fx + face * 0.06, 1.3, z + dz + 0.56), (0.05, 0.84, 0.2), '#2f8f7a'),
              box((fx + face * 0.06, 0.82, z + dz), (0.12, 0.08, 0.98), '#6a4430')]
    if porch:
        px = fx + face * 0.85
        for dz in (-d / 2 + 0.15, d / 2 - 0.15):
            m += [cyl((px, 0, z + dz), (px, 1.96, z + dz), 0.065, 0.065, '#7a4a28', 8), box((px, 0.1, z + dz), (0.2, 0.2, 0.2), '#8e8178')]
        a, b = np.array((fx, h - 0.05, z - d / 2)), np.array((fx, h - 0.05, z + d / 2)); c, e = np.array((px + face * 0.25, 1.9, z + d / 2)), np.array((px + face * 0.25, 1.9, z - d / 2))
        m.append(flat([a, b, c, a, c, e], rgb(roof) * 0.92)); m.append(box((px + face * 0.25, 1.88, z), (0.08, 0.1, d + 0.06), '#6a4430'))
    return cat(*m)
def fence(x, z0, z1, gaps=()):
    m = []; z = z0
    while z < z1:
        if not any(a < z < b for a, b in gaps):
            m.append(cyl((x, 0, z), (x, 0.66, z), 0.035, 0.035, '#c9a24e', 6)); m.append(cyl((x, 0.64, z), (x, 0.69, z), 0.045, 0.045, '#8a6a2c', 6))
            if not any(a < z + 0.5 < b for a, b in gaps) and z + 0.55 < z1:
                for y in (0.25, 0.5): m.append(cyl((x, y, z), (x, y, z + 0.55), 0.024, 0.024, '#b89040', 5))
        z += 0.55
    return cat(*m)
def tufts(n, seed=8):
    r = np.random.RandomState(seed); m = []
    for i in range(n):
        side = -1 if r.rand() < 0.5 else 1; x = side * r.uniform(2.35, 3.5); z = r.uniform(-30, 9)
        for k in range(5):
            dx, dz = r.uniform(-0.09, 0.09), r.uniform(-0.09, 0.09)
            m.append(cyl((x + dx, 0, z + dz), (x + dx * 2.2, r.uniform(0.14, 0.32), z + dz * 2.2), 0.022, 0.001, '#8fae3e' if k % 2 else '#a9b74a', 4, False))
    return cat(*m)
def rocks(n, seed=11):
    r = np.random.RandomState(seed); m = []
    for i in range(n):
        side = -1 if r.rand() < 0.5 else 1; x = side * r.uniform(1.9, 3.3); z = r.uniform(-24, 9); s = r.uniform(0.04, 0.13)
        m.append(sphere((x, s * 0.4, z), s, r.choice(['#b09a86', '#8f7c70', '#c4ac90']), 7, 5, (1.2, 0.7, 1.0)))
    return cat(*m)

_static = None
def static_world():
    global _static
    if _static is not None: return _static
    items = []
    walls = ['#f6dfae', '#9ed3c2', '#f4b393', '#f0e2c8', '#b9c8ee', '#f7d36e']
    roofs = ['#c4512f', '#a9432e', '#d0662f', '#8f3d34']
    k = 0
    for z in (5.0, -9.5, -15.5, -21.5, -27.5):
        items.append(house(-6.4, z, 1, walls[k % 6], roofs[k % 4])); k += 1
    for z in (-8.0, -14.5, -21.0, -27.0):
        items.append(house(6.5, z, -1, walls[(k + 2) % 6], roofs[(k + 1) % 4])); k += 1
    items.append(house(6.9, 4.8, -1, walls[3], roofs[2]))
    # warung
    w = [box((4.55, 0.48, -1.2), (0.7, 0.96, 2.6), '#2f8f7a'), box((4.55, 0.99, -1.2), (0.86, 0.08, 2.76), '#c98a4a'), box((5.9, 1.2, -1.2), (0.12, 2.4, 3.0), '#f6e2b8')]
    for dz in (-1.45, 1.45): w += [cyl((4.2, 0, -1.2 + dz), (4.2, 2.35, -1.2 + dz), 0.06, 0.06, '#7a4a28', 8), cyl((5.85, 0, -1.2 + dz), (5.85, 2.7, -1.2 + dz), 0.06, 0.06, '#7a4a28', 8)]
    for y in (1.35, 1.85):
        w.append(box((5.75, y, -1.2), (0.22, 0.05, 2.7), '#7a4a28'))
        for i in range(9): w.append(cyl((5.72, y + 0.02, -2.35 + i * 0.29), (5.72, y + 0.28, -2.35 + i * 0.29), 0.09, 0.09, ['#e8352f', '#ffd21f', '#2672e8', '#ff8a1c'][(i + int(y)) % 4], 8))
    for i in range(8):
        z0, z1 = -2.8 + i * 0.4, -2.8 + (i + 1) * 0.4; c = '#e8352f' if i % 2 == 0 else '#fff4de'
        w.append(flat([(3.65, 2.18, z0), (3.65, 2.18, z1), (5.95, 2.75, z1), (3.65, 2.18, z0), (5.95, 2.75, z1), (5.95, 2.75, z0)], c))
        w.append(flat([(3.65, 2.18, z0), (3.65, 2.18, z1), (3.65, 1.98, (z0 + z1) / 2)], c))
    items.append(cat(*w))
    # gate
    g = []
    for sx in (-3.3, 3.3):
        g += [box((sx, 0.2, -33), (1.0, 0.4, 1.0), '#8e8178'), box((sx, 2.2, -33), (0.7, 3.9, 0.7), '#b4553c'), box((sx, 4.25, -33), (0.95, 0.24, 0.95), '#f0e2c8'), cyl((sx, 4.36, -33), (sx, 4.95, -33), 0.34, 0.02, '#b4553c', 8)]
    g.append(box((0, 3.75, -33.1), (6.0, 0.75, 0.25), '#6a4430')); items.append(cat(*g))
    items += [palm(-8.6, -3.5, 5.8, -0.6, 1), palm(8.8, -10.5, 6.4, 0.7, 2), palm(-9.5, -18, 5.2, 0.5, 3), palm(9.2, 1.0, 5.6, -0.8, 4), palm(-8.4, 9.0, 6.0, 0.9, 5), palm(8.2, -25, 5.8, 0.4, 6)]
    items += [banana(-4.0, 2.2, 1), banana(3.7, -4.6, 2), banana(-3.9, -7.2, 3), banana(4.2, -17.8, 4), banana(-4.1, -24, 5), banana(4.3, 2.6, 6)]
    items += [fence(-3.15, -31, 9, ((-4.2, -1.8),)), fence(3.15, -31, 9, ((-3.0, 0.7),))]
    items += [tufts(190), rocks(150)]
    _static = items; return items

def backdrop(green):
    m = []
    r = np.random.RandomState(21)
    for i, (x, z, rx, h) in enumerate([(-40, -68, 22, 8), (-12, -80, 26, 9), (26, -72, 20, 7), (50, -62, 22, 10), (-58, -45, 20, 9), (55, -30, 18, 8), (-55, -10, 18, 7)]):
        m.append(sphere((x, -1.0, z), 1.0, mixc(green, '#5b86a8', 0.25 + 0.1 * (i % 3)), 20, 10, (rx, h, 9)))
    m.append(cyl((13, 0, -118), (13, 40, -118), 52, 5.5, '#6f86b4', 28, False)); m.append(cyl((13, 40, -118), (13, 43.5, -118), 5.5, 3.0, '#8a9cc4', 20))
    for i in range(70):
        side = -1 if r.rand() < 0.5 else 1; x = side * r.uniform(11, 30); z = r.uniform(-46, 6)
        m.append(sphere((x, r.uniform(0.6, 1.3), z), r.uniform(0.9, 1.7), mixc(green, '#2f7040', r.uniform(0.2, 0.8)), 8, 6, (1, 0.85, 1)))
    return cat(*m)

def add_world(fr, M, leaves=1.0, trees=True):
    green = M['grass']
    fr.add(quad((-75, 0, 45), (75, 0, 45), (75, 0, -130), (-75, 0, -130), green, False), GROUND | NOLINE | NOCAST)
    fr.add(quad((-2.45, 0.004, 45), (2.45, 0.004, 45), (2.45, 0.004, -70), (-2.45, 0.004, -70), M['dirt'], False), GROUND | NOLINE | NOCAST)
    for sx in (-2.45, 2.45):
        fr.add(box((sx, 0.015, -12), (0.16, 0.03, 100), mixc(M['dirt'], '#fff0d0', 0.35)), NOLINE | NOCAST)
    for m in static_world(): fr.add(m, SOFT)
    fr.add(backdrop(green), NOLINE | NOCAST | SOFT)
    if trees:
        leafcol = mixc('#3f9440', '#c08a2c', 1 - leaves)
        for x, z, s, sd in [(-4.6, -12.6, 1.0, 3), (4.9, -11.2, 0.95, 4), (-5.0, -19, 1.05, 5), (5.2, -23.8, 1.0, 6), (-8.5, 3.2, 1.15, 7)]:
            fr.add(tree(x, z, leaves, leafcol, sd, s), SOFT)
    for txt, pos, w_, h_ in [('DESA SUMBER KERING', (0, 3.75, -32.9), 5.4, 0.62)]:
        fr.add(quad((pos[0] - w_ / 2, pos[1] - h_ / 2, pos[2]), (pos[0] + w_ / 2, pos[1] - h_ / 2, pos[2]), (pos[0] + w_ / 2, pos[1] + h_ / 2, pos[2]), (pos[0] - w_ / 2, pos[1] + h_ / 2, pos[2]), '#ffffff'),
               UNLIT, sign_tex(txt, w_, h_, '#2f6f5e', '#fff4d6'))

def add_sign(fr, text, pos, w, h, bg='#fff2cf', fg='#8e1f1a', yaw=0.0, post=True, scale=1.0, roll=0.0):
    x, y, z = pos; R = Ry(yaw) @ Rz(roll); s = scale
    q = quad((-w / 2, -h / 2, 0.041), (w / 2, -h / 2, 0.041), (w / 2, h / 2, 0.041), (-w / 2, h / 2, 0.041), '#ffffff')
    o = fr.n = fr.n + 1
    fr.add(xf(q, R, pos, s), UNLIT, sign_tex(text, w, h, bg, fg), obj=o)
    fr.add(xf(box((0, 0, 0), (w + 0.06, h + 0.06, 0.07), '#7a4a28'), R, pos, s), 0, obj=o)
    if post and y - h / 2 > 0.05: fr.add(cyl((x, 0, z - 0.05), (x, y - h / 2 * s, z - 0.05), 0.04, 0.04, '#7a4a28', 6), 0)

# ---------- characters ----------
class Actor:
    def __init__(s, base, right, up, fwd, scale): s.base, s.r, s.u, s.f, s.s = base, right, up, fwd, scale
    def at(s, x, y, front=0.06): return s.base + s.r * (x * s.s) + s.u * (y * s.s) + s.f * front
_tid = [200]
def reset_textures(): _tid[0] = 200
def put_char(fr, cam, name, pos, size=1.0, lean_cam=0.0, shadow=True, **pose):
    base = np.asarray(pos, float); s = CAST[name]['scale'] * size
    right = norm((cam.r[0], 0, cam.r[2])); toward = norm((-cam.f[0], 0, -cam.f[2]))
    up = norm(np.array([0, 1.0, 0]) * (1 - lean_cam) + cam.u * lean_cam)
    mid = base + up * 0.9 * s; z = (mid - cam.eye) @ cam.f
    act = Actor(base, right, up, toward, s)
    act.hands = pose_hands(pose.get('arms', 'idle'), pose.get('bob', 0.0), pose.get('wig', 0.0))
    if z < 0.3: return act
    px = (H / 2) / (cam.th * z) * s
    sc = cam.project(mid)
    if sc is None or sc[0] < -px * 1.3 or sc[0] > W + px * 1.3: return act
    ppm = int(clamp(px * 1.05, 80, 1500))
    img, hands = draw_char(name, ppm, **pose)
    tid = _tid[0]; _tid[0] += 1; set_texture(tid, img)
    q = [base + right * (X0 * s) + up * (Y0 * s), base + right * (X1 * s) + up * (Y0 * s), base + right * (X1 * s) + up * (Y1 * s), base + right * (X0 * s) + up * (Y1 * s)]
    fr.add(quad(*q, '#ffffff'), SPRITE | ATEST | NOLINE, tid)
    if shadow:
        ring = []; c = base + np.array([0, 0.012, 0])
        for i in range(20):
            a, b = i / 20 * 6.2832, (i + 1) / 20 * 6.2832
            ring += [c, c + np.array([math.cos(a) * 0.34 * s, 0, math.sin(a) * 0.2 * s]), c + np.array([math.cos(b) * 0.34 * s, 0, math.sin(b) * 0.2 * s])]
        fr.add(flat(ring, '#2a1424'), BLEND | UNLIT | NOCAST | NOLINE, alpha=0.30)
    act.hands = hands
    return act

def disc(fr, pos, r, col, alpha, n=16, up=None, right=None, flags=BLEND | UNLIT | NOCAST | NOLINE):
    pos = np.asarray(pos, float); right = np.array([1.0, 0, 0]) if right is None else right; up = np.array([0, 1.0, 0]) if up is None else up
    ring = []
    for i in range(n):
        a, b = i / n * 6.2832, (i + 1) / n * 6.2832
        ring += [pos, pos + (right * math.cos(a) + up * math.sin(a)) * r, pos + (right * math.cos(b) + up * math.sin(b)) * r]
    fr.add(flat(ring, col), flags, alpha=alpha)
def coin(r=0.09):
    return cat(cyl((0, 0, -0.014), (0, 0, 0.014), r, r, '#f6b81e', 16), cyl((0, 0, 0.012), (0, 0, 0.019), r * 0.68, r * 0.68, '#ffd94a', 14))
def celengan(broken=0.0):
    """clay rooster money box; broken 0..1 splits it into flying shards"""
    c = '#c7683c'
    body = [sphere((0, 0.27, 0), 0.25, c, 16, 11, (1.15, 1.0, 0.95)), sphere((0.22, 0.55, 0), 0.13, c, 12, 9), cyl((0.14, 0.38, 0), (0.22, 0.52, 0), 0.11, 0.09, c, 10),
            cyl((0.33, 0.55, 0), (0.43, 0.53, 0), 0.045, 0.002, '#f2b02c', 8), sphere((0.2, 0.69, 0), 0.05, '#d8342c', 8, 6), sphere((0.25, 0.70, 0), 0.045, '#d8342c', 8, 6),
            sphere((0.15, 0.67, 0), 0.04, '#d8342c', 8, 6), sphere((0.27, 0.59, 0.11), 0.022, '#201018', 8, 6), cyl((-0.22, 0.34, 0), (-0.40, 0.62, 0), 0.09, 0.01, '#9c4a2c', 8),
            box((0, 0.525, 0), (0.16, 0.012, 0.035), '#3a1810'), cyl((0, 0, 0), (0, 0.05, 0), 0.18, 0.15, '#a8512e', 12)]
    for k in range(7): body.append(sphere((-0.17 + 0.06 * k, 0.2 + 0.03 * (k % 3), 0.235 - 0.004 * (k - 3) ** 2), 0.022, '#f4e0b8', 6, 5))
    return cat(*body)
