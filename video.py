import sys, math, time
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from engine import *
import world, shots
INK = (36, 14, 32)
NARR = [
 (0.15, 4.4, "Mang Udin memborong semua payung, padahal sudah tiga tahun tidak turun hujan."),
 (4.8, 6.8, "Satu desa menertawakannya."),
 (7.1, 8.7, "Pak Lurah paling keras."),
 (8.85, 10.7, "\"Mau menadah debu, Din?\""),
 (10.9, 12.3, "Udin cuma senyum."),
 (12.5, 15.1, "Lalu seluruh tabungannya habis untuk payung lagi."),
 (15.35, 18.4, "Rumahnya penuh, sampai menyembul dari jendela."),
 (18.75, 20.9, "Lalu datang kemarau paling ganas."),
 (21.1, 23.3, "Panasnya empat puluh empat derajat."),
 (23.5, 25.1, "Daun rontok, tanah retak,"),
 (25.3, 26.9, "tak ada lagi tempat berteduh."),
 (27.15, 29.2, "Pagi itu, Udin membuka pintunya."),
 (29.5, 33.6, "Satu per satu, ratusan payung mekar di sepanjang jalan desa."),
 (33.9, 35.6, "Semua orang ingin berteduh."),
 (35.8, 37.5, "Sewanya seribu rupiah."),
 (37.75, 39.8, "Dan siapa yang antre paling belakang?"),
 (40.1, 41.6, "Pak Lurah."),
 (41.95, 43.3, "Tepat saat gilirannya... tes."),
 (43.45, 45.5, "Hujan pertama dalam tiga tahun."),
 (45.75, 47.7, "\"Masih mau menadah debu, Pak?\""),
 (48.0, 50.1, "\"Harganya baru saja naik.\""),
]
KEY = {'payung', 'hujan', 'debu', 'Rp1.000'}
def chunks():
    out = []
    for a, b, s in NARR:
        words = s.split(); g = []; cur = []
        for w in words:
            if cur and (len(' '.join(cur + [w])) > 15 or len(cur) >= 3): g.append(cur); cur = []
            cur.append(w)
        if cur: g.append(cur)
        wt = [sum(len(w) + 2 for w in c) for c in g]; tot = sum(wt); t = a
        for c, w in zip(g, wt):
            d = (b - a) * w / tot; out.append((t, t + d, ' '.join(c))); t += d
    return out
CH = chunks()
def tdraw(d, xy, text, size, fill, stroke=0, sfill=INK, anchor='mm'):
    d.text(xy, text, font=font(size), fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sfill)
def caption(img, t):
    for a, b, s in CH:
        if a <= t < b + 0.12:
            sz = 84; k = 1.0 + 0.10 * max(0, 1 - (t - a) / 0.11)
            lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
            tdraw(d, (W / 2, H * 0.735), s, sz * k, (255, 255, 255, 255), 11, (30, 10, 28, 255)); 
            img.alpha_composite(lay); return
def overlays(img, t, over):
    lay = Image.new('RGBA', img.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for o in over:
        k = o[0]
        if k == 'ha':
            _, cam, p, tl, rot = o
            if 0 <= tl < 0.7:
                pr = cam.project(p)
                if pr:
                    s = eob(tl / 0.2); sz = 150 * s * (0.65 + 0.35 * min(1, 5 / pr[2]))
                    tmp = Image.new('RGBA', (700, 360), (0, 0, 0, 0)); dd = ImageDraw.Draw(tmp)
                    tdraw(dd, (350, 180), 'HA!', sz, (255, 220, 40, int(255 * (1 - sm(0.45, 0.7, tl)))), 14, (60, 20, 30, int(255 * (1 - sm(0.45, 0.7, tl)))))
                    tmp = tmp.rotate(rot, resample=Image.BICUBIC); lay.alpha_composite(tmp, (int(pr[0] - 350), int(pr[1] - 180)))
        elif k == 'plus':
            _, cam, p, tl = o
            if 0 <= tl < 0.9:
                pr = cam.project(p)
                if pr:
                    a = int(255 * (1 - sm(0.55, 0.9, tl))); tdraw(d, (pr[0], pr[1] - tl * 160), '+Rp1.000', 62 * eob(tl / 0.15), (255, 230, 70, a), 9, (60, 20, 30, a))
        elif k == 'tes':
            _, cam, p, tl = o
            if 0 <= tl < 1.1:
                pr = cam.project(p)
                if pr:
                    a = int(255 * (1 - sm(0.7, 1.1, tl))); tdraw(d, (pr[0] + 40, pr[1] - tl * 60), 'tes!', 120 * eob(tl / 0.18), (150, 215, 255, a), 13, (20, 40, 80, a))
        elif k == 'money':
            _, amount, tt = o
            x0, y0, x1, y1 = W * 0.12, H * 0.065, W * 0.88, H * 0.165
            d.rounded_rectangle([x0, y0, x1, y1], radius=26, fill=(255, 244, 214, 240), outline=INK + (255,), width=7)
            tdraw(d, (W / 2, y0 + 30), 'TABUNGAN', 34, (130, 60, 30, 255))
            tdraw(d, (W / 2, y0 + 72), 'Rp %s' % format(amount, ',').replace(',', '.'), 54, (200, 40, 36, 255) if amount < 100000 else (40, 120, 60, 255))
        elif k == 'thermo':
            _, temp, tt = o
            cx, top, bot = W * 0.86, H * 0.17, H * 0.52; f = clamp((temp - 28) / 18)
            d.rounded_rectangle([cx - 38, top - 18, cx + 38, bot + 62], radius=38, fill=(255, 248, 232, 245), outline=INK + (255,), width=7)
            d.rounded_rectangle([cx - 15, top, cx + 15, bot], radius=15, fill=(220, 220, 220, 255), outline=INK + (255,), width=4)
            fy = bot - (bot - top) * f
            d.rounded_rectangle([cx - 11, fy, cx + 11, bot + 6], radius=10, fill=(228, 44, 40, 255))
            d.ellipse([cx - 34, bot - 4, cx + 34, bot + 58], fill=(228, 44, 40, 255), outline=INK + (255,), width=6)
            tdraw(d, (cx - 4, bot + 98), '%d°C' % round(temp), 54, (255, 255, 255, 255), 9, (200, 30, 28, 255))
    img.alpha_composite(lay)
def shot_at(t):
    cur = None
    for t0, fn in shots.SHOTS:
        if t >= t0 - 1e-6: cur = (t0, fn)
    return cur
def raw(t):
    t0, fn = shot_at(t); nxt = [a for a, _ in shots.SHOTS if a > t0]; end = nxt[0] if nxt else shots.END
    fr = Frame(); world.reset_textures()
    r = fn(fr, t - t0, end - t0)
    img = render(fr, params(r.cam, r.M, t, r.focus, r.ext, r.ink))
    im = Image.fromarray(img).convert('RGBA'); overlays(im, t, r.over); return im, r
def frame_at(t, final=True):
    im, r = raw(t)
    t0, _ = shot_at(t)
    if t0 in shots.DISSOLVE and t - t0 < 0.2:
        prev, _ = raw(t0 - 1 / 30); a = 1 - (t - t0 + 1 / 30) / 0.2
        im = Image.blend(im, prev, clamp(a))
    if t < 2.6:
        lay = Image.new('RGBA', im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay); a = int(235 * (1 - sm(2.1, 2.6, t)))
        d.rounded_rectangle([40, 50, 350, 118], radius=20, fill=(20, 10, 30, int(a * 0.8)))
        tdraw(d, (195, 84), 'CERITA FIKSI', 36, (255, 255, 255, a)); im.alpha_composite(lay)
    if final: caption(im, t)
    return im.convert('RGB')
if __name__ == '__main__':
    ts = [float(x) for x in sys.argv[2:]]; t_ = time.time()
    ims = [frame_at(x) for x in ts]
    print('s/frame', (time.time() - t_) / len(ts))
    n = len(ims); cols = 6; w, h = 270, 480
    sheet = Image.new('RGB', (cols * w, ((n + cols - 1) // cols) * h), 'white')
    for i, im in enumerate(ims): sheet.paste(im.resize((w, h), Image.LANCZOS), ((i % cols) * w, (i // cols) * h))
    sheet.save(sys.argv[1], quality=90)
