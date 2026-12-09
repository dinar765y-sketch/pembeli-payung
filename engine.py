import ctypes, math, numpy as np
from PIL import Image, ImageDraw, ImageFont
W, H = 1080, 1920
import os
lib = ctypes.CDLL(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'librender.so'))
lib.set_texture.argtypes = [ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_void_p]
lib.begin_frame.argtypes = [ctypes.c_void_p]
lib.draw.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_float]
lib.render.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_int]
UNLIT, ATEST, BLEND, NOCAST, NOLINE, GROUND, SPRITE, NOFOG, SOFT = 1, 2, 4, 8, 16, 32, 64, 128, 256
FONT = None
import subprocess
FONT = subprocess.run(['fc-match', '-f', '%{file}', 'Archivo Black'], capture_output=True, text=True).stdout
def font(n): return ImageFont.truetype(FONT, max(4, int(n)))

def rgb(h):
    if isinstance(h, str): return np.array([int(h[i:i+2], 16) / 255 for i in (1, 3, 5)], np.float32)
    return np.asarray(h, np.float32)
def mixc(a, b, t): return rgb(a) * (1 - t) + rgb(b) * t
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def sm(a, b, t):
    u = clamp((t - a) / (b - a)); return u * u * (3 - 2 * u)
def eob(u):  # ease-out-back (pop)
    u = clamp(u); c = 2.2; return 1 + (c + 1) * (u - 1) ** 3 + c * (u - 1) ** 2
def lerp(a, b, t): return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t
def V(*a): return np.array(a, np.float32)
def norm(v): v = np.asarray(v, float); return v / (np.linalg.norm(v) + 1e-9)

def mesh(P, N, col, UV=None):
    P = np.asarray(P, np.float32).reshape(-1, 3, 3); n = len(P)
    m = np.zeros((n, 3, 11), np.float32); m[:, :, 0:3] = P; m[:, :, 3:6] = N
    if UV is not None: m[:, :, 6:8] = np.asarray(UV, np.float32).reshape(-1, 3, 2)
    m[:, :, 8:11] = rgb(col); return m
def flat(P, col, UV=None):
    P = np.asarray(P, np.float32).reshape(-1, 3, 3)
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= (np.linalg.norm(n, axis=1, keepdims=True) + 1e-9)
    return mesh(P, np.repeat(n[:, None, :], 3, 1), col, UV)
def cat(*ms):
    ms = [m for m in ms if m is not None and len(m)]
    return np.concatenate(ms) if ms else np.zeros((0, 3, 11), np.float32)
def quad(a, b, c, d, col, uv=True):  # a=bottom-left b=bottom-right c=top-right d=top-left
    return flat([a, b, c, a, c, d], col, [(0, 1), (1, 1), (1, 0), (0, 1), (1, 0), (0, 0)] if uv else None)
def box(c, s, col):
    x, y, z = c; a, b, d = s[0] / 2, s[1] / 2, s[2] / 2
    p = [(x - a, y - b, z - d), (x + a, y - b, z - d), (x + a, y + b, z - d), (x - a, y + b, z - d),
         (x - a, y - b, z + d), (x + a, y - b, z + d), (x + a, y + b, z + d), (x - a, y + b, z + d)]
    F = [(4, 5, 6, 7), (1, 0, 3, 2), (0, 4, 7, 3), (5, 1, 2, 6), (7, 6, 2, 3), (0, 1, 5, 4)]
    return cat(*[quad(p[i], p[j], p[k], p[l], col) for i, j, k, l in F])
def _basis(d):
    d = norm(d); a = np.array([1.0, 0, 0]) if abs(d[0]) < 0.9 else np.array([0, 1.0, 0])
    u = norm(np.cross(d, a)); v = np.cross(d, u); return d, u, v
def cyl(p0, p1, r0, r1, col, seg=10, caps=True):
    p0 = np.asarray(p0, float); p1 = np.asarray(p1, float); d, u, v = _basis(p1 - p0)
    P = []; N = []
    for i in range(seg):
        a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        na, nb = u * math.cos(a) + v * math.sin(a), u * math.cos(b) + v * math.sin(b)
        q = [p0 + na * r0, p0 + nb * r0, p1 + nb * r1, p1 + na * r1]; nn = [na, nb, nb, na]
        for k in (0, 1, 2, 0, 2, 3): P.append(q[k]); N.append(nn[k])
    m = mesh(P, np.asarray(N, np.float32).reshape(-1, 3, 3), col)
    if caps:
        C = []
        for i in range(seg):
            a, b = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
            na, nb = u * math.cos(a) + v * math.sin(a), u * math.cos(b) + v * math.sin(b)
            if r1 > 0: C += [p1, p1 + na * r1, p1 + nb * r1]
            if r0 > 0: C += [p0, p0 + nb * r0, p0 + na * r0]
        if C: m = cat(m, flat(C, col))
    return m
def sphere(c, r, col, nu=14, nv=9, sc=(1, 1, 1)):
    c = np.asarray(c, float); sc = np.asarray(sc, float); P = []; N = []
    def pt(i, j):
        th = math.pi * j / nv; ph = 2 * math.pi * i / nu
        n = np.array([math.sin(th) * math.cos(ph), math.cos(th), math.sin(th) * math.sin(ph)])
        return c + n * sc * r, norm(n / sc)
    for j in range(nv):
        for i in range(nu):
            q = [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)]
            for k in (0, 1, 2, 0, 2, 3): P.append(q[k][0]); N.append(q[k][1])
    return mesh(P, np.asarray(N, np.float32).reshape(-1, 3, 3), col)
def Rx(a): c, s = math.cos(a), math.sin(a); return np.array([[1, 0, 0], [0, c, -s], [0, s, c]], np.float32)
def Ry(a): c, s = math.cos(a), math.sin(a); return np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]], np.float32)
def Rz(a): c, s = math.cos(a), math.sin(a); return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], np.float32)
def xf(m, R=None, t=(0, 0, 0), s=1.0):
    o = m.copy(); P = o[:, :, 0:3] * np.asarray(s, np.float32)
    if R is not None:
        P = P @ R.T; o[:, :, 3:6] = o[:, :, 3:6] @ R.T
    o[:, :, 0:3] = P + np.asarray(t, np.float32); return o

class Camera:
    def __init__(s, eye, tgt, fov, roll=0.0):
        s.eye = np.asarray(eye, float); s.f = norm(np.asarray(tgt, float) - s.eye)
        r = norm(np.cross(s.f, [0, 1, 0])) if abs(s.f[1]) < 0.999 else np.array([1.0, 0, 0])
        u = np.cross(r, s.f); c, sn = math.cos(roll), math.sin(roll)
        s.r = r * c + u * sn; s.u = u * c - r * sn
        s.th = math.tan(math.radians(fov) / 2); s.asp = W / H
    def project(s, p):
        d = np.asarray(p, float) - s.eye; z = d @ s.f
        if z < 0.05: return None
        x = (d @ s.r) / (z * s.th * s.asp); y = (d @ s.u) / (z * s.th)
        return ((x * 0.5 + 0.5) * W, (0.5 - y * 0.5) * H, z)

class Frame:
    def __init__(s): s.items = []; s.n = 1
    def add(s, m, flags=0, tex=-1, alpha=1.0, obj=None):
        if m is None or not len(m): return
        if obj is None: s.n += 1; obj = s.n
        s.items.append((np.ascontiguousarray(m, np.float32), tex, flags, obj, alpha))

_texcache = {}
def set_texture(i, img):
    a = np.ascontiguousarray(img, np.uint8)
    lib.set_texture(i, a.shape[1], a.shape[0], a.ctypes.data)
_signs = {}
def sign_tex(text, w, h, bg, fg, border='#3a1c22'):
    key = (text, w, h, bg, fg)
    if key in _signs: return _signs[key]
    i = 10 + len(_signs); S = 512 / max(w, h) * 2; pw, ph = int(w * S), int(h * S)
    im = Image.new('RGBA', (pw, ph), bg); d = ImageDraw.Draw(im)
    b = max(6, int(min(pw, ph) * 0.06)); d.rectangle([0, 0, pw - 1, ph - 1], outline=border, width=b)
    lines = text.split('|'); size = ph / len(lines) * 0.62
    while size > 8 and max(d.textlength(l, font=font(size)) for l in lines) > pw * 0.84: size *= 0.94
    step = (ph - 2 * b) / len(lines)
    for k, l in enumerate(lines): d.text((pw / 2, b + step * (k + 0.5)), l, font=font(size), fill=fg, anchor='mm')
    set_texture(i, np.array(im)); _signs[key] = i; return i

def render(frame, P):
    lib.begin_frame(P.ctypes.data)
    for m, tex, flags, obj, alpha in frame.items:
        lib.draw(m.ctypes.data, len(m), tex, flags, obj, alpha)
    out = np.zeros((H, W, 3), np.uint8); lib.render(out.ctypes.data, W, H); return out

MOODS = {
 'pagi':  dict(sun=(0.45, 0.72, 0.52), sunc=(0.74, 0.66, 0.52), skya=(0.52, 0.58, 0.70), gnda=(0.44, 0.34, 0.30), fog='#cfe3f2', fogs=22, foge=95, fogm=0.72,
               top='#2f7fd6', hor='#cdeaf8', sunr=0.030, sunv=(-0.28, 0.30, -0.91), sundc='#fff3b8', cloud=0.75, cloudc='#ffffff', dry=0.55, wet=0.0, tint=(1.0, 0.99, 0.97), sat=1.10, con=1.04, vig=0.10, grass='#93ac4a', dirt='#d3a06c'),
 'panas': dict(sun=(0.25, 0.90, 0.36), sunc=(0.92, 0.72, 0.42), skya=(0.62, 0.52, 0.46), gnda=(0.52, 0.34, 0.22), fog='#ffd9a0', fogs=16, foge=80, fogm=0.75,
               top='#f08a3c', hor='#ffe6a8', sunr=0.062, sunv=(-0.16, 0.34, -0.93), sundc='#fffbe6', cloud=0.0, cloudc='#ffe9c4', dry=1.0, wet=0.0, tint=(1.05, 0.95, 0.84), sat=1.12, con=1.07, vig=0.14, grass='#c9a050', dirt='#e0a25e'),
 'segar': dict(sun=(0.40, 0.78, 0.48), sunc=(0.76, 0.69, 0.55), skya=(0.54, 0.60, 0.72), gnda=(0.46, 0.36, 0.32), fog='#d5e8f4', fogs=24, foge=100, fogm=0.70,
               top='#2577d9', hor='#bfe4fa', sunr=0.032, sunv=(0.30, 0.42, -0.86), sundc='#fff6c8', cloud=0.45, cloudc='#ffffff', dry=0.85, wet=0.0, tint=(1.01, 0.99, 0.96), sat=1.14, con=1.05, vig=0.10, grass='#b79f52', dirt='#d9a066'),
 'hujan': dict(sun=(0.20, 0.92, 0.32), sunc=(0.26, 0.30, 0.38), skya=(0.62, 0.68, 0.82), gnda=(0.38, 0.38, 0.44), fog='#93a6bd', fogs=12, foge=70, fogm=0.80,
               top='#3d4d70', hor='#9fb0c4', sunr=0.0, sunv=(0, 0.5, -0.86), sundc='#ffffff', cloud=1.0, cloudc='#71809d', dry=0.25, wet=1.0, tint=(0.84, 0.89, 0.99), sat=1.06, con=1.05, vig=0.16, grass='#86925a', dirt='#a8825f'),
}
def mood(a, b=None, t=0.0):
    A = MOODS[a]
    if b is None or t <= 0: return dict(A)
    B = MOODS[b]; o = {}
    for k, v in A.items():
        if isinstance(v, str): o[k] = '#%02x%02x%02x' % tuple(int(round(c * 255)) for c in mixc(v, B[k], t))
        else: o[k] = tuple(lerp(v, B[k], t)) if isinstance(v, tuple) else v * (1 - t) + B[k] * t
    return o

def params(cam, M, t, focus=(0, 0, 0), ext=16.0, ink=0.78):
    P = np.zeros(128, np.float32); r, u, f, e = cam.r, cam.u, cam.f, cam.eye
    kx, ky = 1 / (cam.th * cam.asp), 1 / cam.th
    P[0:3] = r * kx; P[3] = -(r @ e) * kx; P[4:7] = u * ky; P[7] = -(u @ e) * ky; P[12:15] = f; P[15] = -(f @ e)
    P[16:19] = e; L = norm(M['sun']); P[19:22] = L; P[22:25] = M['sunc']; P[25:28] = M['skya']; P[28:31] = M['gnda']
    P[31:34] = rgb(M['fog']); P[34] = M['fogs']; P[35] = M['foge']; P[36] = M['fogm']
    lf = -L; lr = norm(np.cross(lf, [0, 0, -1] if abs(lf[1]) > 0.97 else [0, 1, 0])); lu = np.cross(lr, lf); C = np.asarray(focus, float)
    P[37:40] = lr / ext; P[40] = -(lr @ C) / ext; P[41:44] = lu / ext; P[44] = -(lu @ C) / ext; P[45:48] = lf; P[48] = -(lf @ C)
    P[53] = M['dry']; P[54] = M['wet']; P[55:58] = rgb(M['top']); P[58:61] = rgb(M['hor']); P[61] = M['sunr']; P[62:65] = rgb(M['sundc'])
    P[65] = M['cloud']; P[66:69] = rgb(M['cloudc']); P[69] = t; P[70:73] = r; P[73:76] = u; P[76:79] = f; P[79] = cam.th; P[80] = cam.asp
    P[81] = ink; P[82:85] = M['tint']; P[85:88] = norm(M['sunv']); P[88] = M['sat']; P[89] = M['con']; P[90] = M['vig']
    return P
