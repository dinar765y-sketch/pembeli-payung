# Flat cut-out characters drawn with cv2 (anti-aliased), pose + expression driven.
import cv2, math, numpy as np
INK = (38, 16, 32)
X0, X1, Y0, Y1 = -0.95, 0.95, -0.08, 2.12
CAST = {
 'udin':  dict(head=(255, 231, 202), shirt=(244, 163, 36), pants=(46, 70, 112), scale=1.00),
 'lurah': dict(head=(250, 220, 190), shirt=(176, 154, 96), pants=(86, 72, 50), scale=1.06),
 'sri':   dict(head=(255, 228, 205), shirt=(214, 72, 128), pants=(90, 50, 120), scale=0.97),
 'bayu':  dict(head=(255, 233, 208), shirt=(250, 250, 246), pants=(205, 44, 48), scale=0.76),
 'karto': dict(head=(240, 208, 176), shirt=(132, 78, 46), pants=(70, 62, 74), scale=0.95),
 'nina':  dict(head=(255, 226, 198), shirt=(38, 158, 122), pants=(60, 58, 100), scale=0.94),
 'joko':  dict(head=(246, 214, 184), shirt=(52, 112, 205), pants=(48, 48, 60), scale=1.00),
}
# arm angles (shoulder, elbow) per side, degrees from straight down, positive = outwards
ARMS = {'idle': ((16, 6), (16, 6)), 'umbrella': ((18, 8), (24, 124)), 'point': ((16, 6), (84, 6)), 'belly': ((34, -92), (34, -92)),
        'cheer': ((148, 14), (148, 14)), 'fan': ((20, 10), (44, 128)), 'shrug': ((44, 66), (44, 66)), 'wipe': ((18, 8), (96, 104)),
        'give': ((18, 8), (62, 52)), 'hips': ((46, -96), (46, -96)), 'hold2': ((28, 92), (28, 92)), 'leaf': ((18, 8), (112, 92)),
        'push': ((52, 34), (52, 34)), 'cane': ((16, 6), (28, 22)), 'hug': ((38, -100), (38, -100)), 'up': ((16, 6), (150, 20))}

class Pen:
    def __init__(s, ppm):
        s.k = ppm; s.w = int((X1 - X0) * ppm); s.h = int((Y1 - Y0) * ppm)
        s.im = np.zeros((s.h, s.w, 4), np.uint8)
    def p(s, x, y): return (int(round((x - X0) * s.k * 16)), int(round((Y1 - y) * s.k * 16)))
    def t(s, w): return max(1, int(round(w * s.k)))
    def C(s, c): return (int(c[0]), int(c[1]), int(c[2]), 255)
    def ell(s, x, y, rx, ry, fill=None, ow=0.0, ang=0, a0=0, a1=360, oc=INK):
        ax = (int(rx * s.k * 16), int(ry * s.k * 16))
        if fill is not None: cv2.ellipse(s.im, s.p(x, y), ax, ang, a0, a1, s.C(fill), -1, cv2.LINE_AA, 4)
        if ow > 0: cv2.ellipse(s.im, s.p(x, y), ax, ang, a0, a1, s.C(oc), s.t(ow), cv2.LINE_AA, 4)
    def poly(s, pts, fill=None, ow=0.0, oc=INK):
        q = np.array([s.p(*a) for a in pts], np.int32)
        if fill is not None: cv2.fillPoly(s.im, [q], s.C(fill), cv2.LINE_AA, 4)
        if ow > 0: cv2.polylines(s.im, [q], True, s.C(oc), s.t(ow), cv2.LINE_AA, 4)
    def line(s, pts, w, col=INK):
        q = np.array([s.p(*a) for a in pts], np.int32)
        cv2.polylines(s.im, [q], False, s.C(col), s.t(w), cv2.LINE_AA, 4)
    def limb(s, pts, w, col, ow=0.022):
        s.line(pts, w + 2 * ow, INK); s.line(pts, w, col)

def arm_pts(side, a1, a2, sx):
    sh = (side * sx, 0.80)
    el = (sh[0] + side * 0.215 * math.sin(math.radians(a1)), sh[1] - 0.215 * math.cos(math.radians(a1)))
    ha = (el[0] + side * 0.205 * math.sin(math.radians(a1 + a2)), el[1] - 0.205 * math.cos(math.radians(a1 + a2)))
    return sh, el, ha

def pose_hands(arms, bob=0.0, wig=0.0):
    A = ARMS[arms] if isinstance(arms, str) else arms
    out = []
    for i, side in enumerate((-1, 1)):
        a1, a2 = A[i]
        if side == 1: a2 += wig
        h = arm_pts(side, a1, a2, 0.15)[2]; out.append((h[0], h[1] + bob))
    return out

def face(g, hx, hy, ex, look, kw):
    e = kw.get('expr', 'smile'); blink = kw.get('blink', 0)
    lx = hx + look * 0.085; eyx = (lx - 0.102, lx + 0.108); ey = hy + 0.005
    def brow(i, dy_in, dy_out, y=0.112, w=0.024):
        x = eyx[i]; inner = 1 if i == 0 else -1
        g.line([(x - inner * 0.062, ey + y + dy_out), (x + inner * 0.056, ey + y + dy_in)], w)
    if e in ('laugh', 'joy'):
        for x in eyx: g.ell(x, ey - 0.012, 0.048, 0.044, None, 0.024, 0, 200, 340)
        brow(0, 0.012, -0.004, 0.12); brow(1, 0.012, -0.004, 0.12)
    elif e == 'shock':
        for x in eyx: g.ell(x, ey + 0.01, 0.07, 0.078, (255, 255, 255), 0.018); g.ell(x + look * 0.012, ey + 0.01, 0.018, 0.02, INK)
        brow(0, 0.03, 0.02, 0.135); brow(1, 0.03, 0.02, 0.135)
    elif e in ('smug', 'calm'):
        for x in eyx:
            g.ell(x, ey, 0.03, 0.04, INK, 0, 0, 0, 180); g.line([(x - 0.055, ey), (x + 0.055, ey)], 0.022)
        if e == 'smug': brow(0, -0.012, 0.004, 0.09); brow(1, 0.045, 0.022, 0.095)
        else: brow(0, 0.004, 0.0, 0.1); brow(1, 0.004, 0.0, 0.1)
    elif e in ('tired', 'hot'):
        for x in eyx: g.line([(x - 0.05, ey + 0.008), (x + 0.05, ey - 0.006)], 0.022); g.ell(x, ey - 0.012, 0.022, 0.022, INK, 0, 0, 0, 180)
        brow(0, 0.04, -0.012, 0.095); brow(1, 0.04, -0.012, 0.095)
    else:
        for x in eyx:
            if blink: g.line([(x - 0.036, ey), (x + 0.036, ey)], 0.022)
            else: g.ell(x, ey, 0.030, 0.044, INK); g.ell(x + 0.009, ey + 0.016, 0.009, 0.011, (255, 255, 255))
        if e == 'angry': brow(0, -0.05, 0.02, 0.095, 0.03); brow(1, -0.05, 0.02, 0.095, 0.03)
        elif e in ('sad', 'worry'): brow(0, 0.035, -0.02, 0.1); brow(1, 0.035, -0.02, 0.1)
        elif e == 'grumpy': brow(0, -0.015, 0.004, 0.085, 0.03); brow(1, -0.015, 0.004, 0.085, 0.03)
        else: brow(0, 0.006, 0.0, 0.118); brow(1, 0.006, 0.0, 0.118)
    mx, my = lx + 0.004, hy - 0.13
    talk = kw.get('talk', 0.0)
    if talk > 0.05 and e not in ('laugh', 'joy', 'shock'):
        g.ell(mx, my, 0.052, 0.018 + 0.045 * talk, (96, 28, 40), 0.018)
    elif e in ('laugh', 'joy'):
        op = kw.get('open', 1.0)
        g.ell(mx, my + 0.035, 0.105, 0.035 + 0.075 * op, (96, 28, 40), 0.02, 0, 0, 180)
        g.ell(mx, my + 0.035 - (0.02 + 0.045 * op), 0.05, 0.024 * op + 0.004, (238, 112, 112))
        g.line([(mx - 0.105, my + 0.035), (mx + 0.105, my + 0.035)], 0.022)
    elif e == 'happy':
        g.ell(mx, my + 0.02, 0.075, 0.06, (96, 28, 40), 0.018, 0, 0, 180); g.line([(mx - 0.075, my + 0.02), (mx + 0.075, my + 0.02)], 0.018)
    elif e == 'shock': g.ell(mx, my - 0.01, 0.045, 0.062, (96, 28, 40), 0.018)
    elif e in ('angry', 'sad', 'worry'): g.ell(mx, my - 0.045, 0.07, 0.048, None, 0.022, 0, 205, 335)
    elif e == 'grumpy': g.line([(mx - 0.065, my - 0.012), (mx + 0.06, my - 0.004)], 0.022)
    elif e == 'smug': g.line([(mx - 0.07, my - 0.008), (mx - 0.01, my - 0.02), (mx + 0.05, my - 0.002), (mx + 0.08, my + 0.032)], 0.022)
    elif e in ('tired', 'hot'): g.ell(mx, my - 0.005, 0.05, 0.036, (96, 28, 40), 0.018); g.ell(mx, my - 0.026, 0.026, 0.016, (238, 112, 112))
    else: g.ell(mx, my + 0.03, 0.082, 0.055, None, 0.022, 0, 25, 155)
    if e in ('laugh', 'joy', 'happy', 'smile'):
        for x in (eyx[0] - 0.055, eyx[1] + 0.055): g.ell(x, hy - 0.075, 0.036, 0.022, (244, 150, 140))

def drop(g, x, y, s):
    g.poly([(x, y + 0.075 * s), (x + 0.034 * s, y + 0.005), (x - 0.034 * s, y + 0.005)], (130, 205, 255), 0.012)
    g.ell(x, y, 0.036 * s, 0.036 * s, (130, 205, 255), 0.012)
    g.ell(x, y, 0.03 * s, 0.03 * s, (130, 205, 255)); g.ell(x - 0.01 * s, y + 0.008 * s, 0.008 * s, 0.01 * s, (255, 255, 255))

def draw_char(name, ppm, arms='idle', expr='smile', walk=0.0, phase=0.0, look=0.0, bob=0.0, tilt=0.0, talk=0.0, sweat=0, red=0.0,
              wet=0.0, wig=0.0, blink=0, openm=1.0, cane=None, kneel=0.0):
    c = CAST[name]; g = Pen(ppm)
    st = math.sin(phase) * 0.13 * walk; b = bob + abs(math.cos(phase)) * 0.028 * walk
    hx, hy = tilt * 0.12, 1.17 + b
    shirt, pants, skin = c['shirt'], c['pants'], c['head']
    if red > 0: skin = tuple(int(a * (1 - red) + r * red) for a, r in zip(skin, (238, 98, 80)))
    A = ARMS[arms] if isinstance(arms, str) else arms
    if name == 'sri':  # hijab back
        g.ell(hx, hy - 0.02, 0.385, 0.385, (112, 62, 168), 0.028)
        g.poly([(hx - 0.36, hy - 0.12), (hx + 0.36, hy - 0.12), (0.29, 0.70 + b), (-0.29, 0.70 + b)], (112, 62, 168), 0.028)
    if name == 'nina':
        g.ell(hx + 0.30, hy + 0.02, 0.12, 0.2, (46, 26, 30), 0.024, 28)
    # legs
    for side, s in ((-1, st), (1, -st)):
        hip = (side * 0.085, 0.47 + b); foot = (side * 0.095 + s, 0.055 + max(0, math.sin(phase + (0 if side < 0 else math.pi))) * 0.05 * walk)
        g.limb([hip, foot], 0.052, INK, 0.004)
        g.ell(foot[0] + 0.035 * (1 if s >= 0 else -1) * walk + side * 0.025, foot[1] - 0.01, 0.092, 0.048, (60, 36, 40), 0.018)
    # torso
    bw, tw = (0.245, 0.165) if name == 'lurah' else (0.205, 0.158)
    y0, y1 = 0.40 + b, 0.89 + b
    if name == 'sri':
        g.poly([(-0.23, 0.18 + b), (0.23, 0.18 + b), (0.19, 0.5 + b), (-0.19, 0.5 + b)], pants, 0.026)
        for k in range(-3, 4): g.ell(k * 0.062, 0.27 + b + (k % 2) * 0.05, 0.016, 0.016, (244, 190, 80))
        y0 = 0.44 + b
    torso = [(-bw, y0), (bw, y0), (bw * 1.0, y0 + 0.17), (tw, y1 - 0.03), (tw * 0.6, y1), (-tw * 0.6, y1), (-tw, y1 - 0.03), (-bw, y0 + 0.17)]
    g.poly(torso, shirt, 0.028)
    if name in ('udin', 'lurah', 'karto', 'joko'):
        g.poly([(-bw + 0.012, y0 + 0.012), (bw - 0.012, y0 + 0.012), (bw - 0.02, y0 + 0.11), (-bw + 0.02, y0 + 0.11)], pants)
        g.line([(-bw + 0.012, y0 + 0.115), (bw - 0.012, y0 + 0.115)], 0.018)
    if name == 'udin':
        band = [(-0.168, y1 - 0.03), (-0.07, y1), (0.2, y0 + 0.17), (0.2, y0 + 0.06), (0.13, y0 + 0.07)]
        g.poly(band, (186, 44, 62), 0.018)
        for k in range(1, 6):
            u = k / 6; xa, ya = -0.168 + 0.30 * u, (y1 - 0.03) * (1 - u) + (y0 + 0.07) * u
            g.line([(xa, ya), (xa + 0.085, ya + 0.045)], 0.009, (250, 236, 200))
        g.line([(-0.12, y1 - 0.02), (0.17, y0 + 0.11)], 0.009, (60, 150, 140))
    elif name == 'lurah':
        g.line([(0, y1 - 0.01), (0, y0 + 0.12)], 0.014)
        g.poly([(-0.075, y1 - 0.005), (0, y1 - 0.085), (0.075, y1 - 0.005)], (232, 214, 160), 0.016)
        for sx in (-0.095, 0.095):
            g.poly([(sx - 0.05, y1 - 0.19), (sx + 0.05, y1 - 0.19), (sx + 0.05, y1 - 0.11), (sx - 0.05, y1 - 0.11)], (158, 136, 82), 0.013)
        g.ell(0.095, y1 - 0.105, 0.026, 0.026, (250, 202, 50), 0.012); g.poly([(-0.14, y1 - 0.105), (-0.052, y1 - 0.105), (-0.052, y1 - 0.075), (-0.14, y1 - 0.075)], (40, 40, 52), 0.008)
        g.poly([(-0.04, y0 + 0.085), (0.04, y0 + 0.085), (0.04, y0 + 0.14), (-0.04, y0 + 0.14)], (240, 192, 60), 0.014)
    elif name == 'karto':
        for k in range(14):
            g.ell(-0.14 + (k % 5) * 0.07, y0 + 0.17 + (k // 5) * 0.09, 0.017, 0.024, (238, 190, 96), 0, 45)
        g.line([(0, y1 - 0.02), (0, y0 + 0.12)], 0.012)
    elif name == 'bayu':
        g.poly([(-0.03, y1 - 0.02), (0.03, y1 - 0.02), (0.045, y1 - 0.17), (0, y1 - 0.22), (-0.045, y1 - 0.17)], (205, 44, 48), 0.014)
        g.poly([(-bw + 0.012, y0 + 0.012), (bw - 0.012, y0 + 0.012), (bw - 0.02, y0 + 0.12), (-bw + 0.02, y0 + 0.12)], pants, 0.012)
    elif name == 'joko':
        g.line([(0, y1 - 0.01), (0, y0 + 0.12)], 0.012)
        for k in range(3): g.ell(0.028, y1 - 0.08 - k * 0.09, 0.012, 0.012, (255, 255, 255))
    elif name == 'nina':
        g.ell(0, y1 - 0.0, 0.08, 0.05, skin, 0.016, 0, 0, 180)
    # arms
    hands = []
    for i, side in enumerate((-1, 1)):
        a1, a2 = A[i]
        if side == 1: a2 += wig
        sh, el, ha = arm_pts(side, a1, a2, tw * 0.98)
        sh, el, ha = [(p[0], p[1] + b) for p in (sh, el, ha)]
        g.limb([sh, el, ha], 0.052, INK, 0.004)
        g.limb([sh, ((sh[0] + el[0] * 2) / 3, (sh[1] + el[1] * 2) / 3)], 0.082, shirt)
        hands.append(ha)
    # head
    g.ell(hx, hy, 0.312, 0.300, skin, 0.030)
    g.ell(hx - 0.09, hy + 0.13, 0.11, 0.055, tuple(min(255, int(v * 1.035) + 4) for v in skin), 0, -25)
    face(g, hx, hy, 0, look, dict(expr=expr, talk=talk, blink=blink, open=openm))
    lx = hx + look * 0.085
    if name == 'udin':
        g.poly([(hx - 0.305, hy + 0.07), (hx - 0.29, hy + 0.21), (hx - 0.17, hy + 0.31), (hx + 0.02, hy + 0.345), (hx + 0.19, hy + 0.30), (hx + 0.295, hy + 0.18), (hx + 0.305, hy + 0.06),
                (hx + 0.24, hy + 0.17), (hx + 0.1, hy + 0.205), (hx + 0.04, hy + 0.17), (hx - 0.05, hy + 0.215), (hx - 0.2, hy + 0.18)], (48, 28, 30), 0.024)
        g.poly([(hx - 0.01, hy + 0.33), (hx + 0.04, hy + 0.47), (hx + 0.14, hy + 0.43), (hx + 0.09, hy + 0.41), (hx + 0.11, hy + 0.31)], (48, 28, 30), 0.022)
    elif name == 'lurah':
        g.poly([(hx - 0.25, hy + 0.17), (hx + 0.25, hy + 0.17), (hx + 0.20, hy + 0.41), (hx + 0.05, hy + 0.385), (hx - 0.20, hy + 0.41)], (36, 34, 50), 0.028)
        g.line([(hx - 0.235, hy + 0.215), (hx + 0.235, hy + 0.215)], 0.012, (96, 90, 120))
        g.poly([(lx, hy - 0.058), (lx + 0.075, hy - 0.045), (lx + 0.155, hy - 0.10), (lx + 0.07, hy - 0.095), (lx, hy - 0.08),
                (lx - 0.07, hy - 0.095), (lx - 0.155, hy - 0.10), (lx - 0.075, hy - 0.045)], (46, 28, 30), 0.012)
    elif name == 'sri':
        g.ell(hx, hy + 0.015, 0.345, 0.335, None, 0.075, 0, 180, 360, (112, 62, 168))
        g.ell(hx, hy + 0.015, 0.382, 0.372, None, 0.022, 0, 180, 360)
        g.ell(hx, hy + 0.015, 0.308, 0.298, None, 0.018, 0, 190, 350)
        g.ell(hx + 0.2, hy + 0.27, 0.034, 0.034, (250, 204, 60), 0.012)
    elif name == 'bayu':
        g.ell(hx, hy + 0.12, 0.29, 0.23, (205, 44, 48), 0.026, 0, 180, 360)
        g.poly([(hx - 0.29, hy + 0.12), (hx + 0.29, hy + 0.12), (hx + 0.42 * (1 if look >= 0 else -1), hy + 0.09), (hx + 0.29 * (1 if look >= 0 else -1), hy + 0.155)], (205, 44, 48), 0.02)
        g.line([(hx - 0.29, hy + 0.12), (hx + 0.29, hy + 0.12)], 0.022)
    elif name == 'karto':
        for side in (-1, 1): g.ell(hx + side * 0.285, hy + 0.06, 0.075, 0.13, (232, 232, 228), 0.022, side * 15)
        for x in (lx - 0.105, lx + 0.11): g.ell(x, hy + 0.005, 0.082, 0.08, None, 0.014)
        g.line([(lx - 0.023, hy + 0.01), (lx + 0.028, hy + 0.01)], 0.012)
        g.poly([(lx - 0.13, hy - 0.10), (lx - 0.03, hy - 0.058), (lx + 0.035, hy - 0.058), (lx + 0.135, hy - 0.10), (lx + 0.02, hy - 0.092)], (236, 236, 232), 0.012)
    elif name == 'nina':
        g.poly([(hx - 0.31, hy + 0.03), (hx - 0.27, hy + 0.24), (hx - 0.1, hy + 0.34), (hx + 0.12, hy + 0.33), (hx + 0.28, hy + 0.21), (hx + 0.31, hy + 0.03),
                (hx + 0.2, hy + 0.16), (hx - 0.02, hy + 0.2), (hx - 0.2, hy + 0.13)], (46, 26, 30), 0.024)
    elif name == 'joko':
        g.ell(hx, hy + 0.17, 0.27, 0.2, (206, 170, 104), 0.026, 0, 180, 360)
        g.ell(hx, hy + 0.17, 0.39, 0.055, (206, 170, 104), 0.024)
        g.line([(hx - 0.26, hy + 0.215), (hx + 0.26, hy + 0.215)], 0.032, (140, 60, 44))
    # extras
    if sweat:
        drop(g, hx - 0.33, hy + 0.05 - (phase * 0.03 % 0.12), 1.0)
        drop(g, hx + 0.34, hy + 0.13 - ((phase * 0.04 + 0.06) % 0.14), 0.85)
        if sweat > 1: drop(g, lx + 0.19, hy + 0.2, 0.7); drop(g, lx - 0.21, hy - 0.1 - (phase * 0.05 % 0.1), 0.75)
    if wet > 0:
        for k in range(5):
            x = hx - 0.24 + k * 0.12; drop(g, x, hy - 0.2 - ((phase * 0.11 + k * 0.37) % 0.18), 0.62)
        g.line([(hx - 0.2, hy + 0.22), (hx - 0.23, hy + 0.1)], 0.018, (46, 28, 30)); g.line([(hx + 0.15, hy + 0.2), (hx + 0.17, hy + 0.08)], 0.018, (46, 28, 30))
    for i, ha in enumerate(hands):
        g.ell(ha[0], ha[1], 0.058, 0.058, (255, 255, 255), 0.022)
    if name == 'karto' and (cane is None or cane):
        h = hands[1]; g.limb([(h[0], h[1] + 0.03), (h[0] + 0.06, 0.03)], 0.028, (150, 98, 52), 0.012); g.ell(h[0], h[1], 0.058, 0.058, (255, 255, 255), 0.022)
    return g.im, hands
