import numpy as np, wave
from scipy.signal import butter, sosfilt
SR = 44100; T = 50.4; N = int(SR * T)
L = np.zeros(N, np.float32); R = np.zeros(N, np.float32)
rng = np.random.RandomState(3)
def put(sig, t, g=1.0, pan=0.0):
    i = int(t * SR)
    if i >= N or i < 0: return
    n = min(len(sig), N - i); l = g * (1 - max(0, pan)); r = g * (1 + min(0, pan))
    L[i:i + n] += sig[:n] * l; R[i:i + n] += sig[:n] * r
def tt(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], 'band', fs=SR, output='sos'), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, 'low', fs=SR, output='sos'), x)
def hp(x, f, o=2): return sosfilt(butter(o, f, 'high', fs=SR, output='sos'), x)
def mallet(f, d=0.9, tau=0.28, bright=1.0):
    t = tt(d); s = np.sin(2 * np.pi * f * t) * np.exp(-t / tau) + 0.45 * bright * np.sin(2 * np.pi * f * 3.93 * t) * np.exp(-t / (tau * 0.35)) + 0.16 * bright * np.sin(2 * np.pi * f * 9.2 * t) * np.exp(-t / (tau * 0.12))
    return s * np.minimum(1, t / 0.003)
def bass(f, d=0.4, tau=0.16):
    t = tt(d); return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(4 * np.pi * f * t)) * np.exp(-t / tau) * np.minimum(1, t / 0.006)
def shaker(d=0.09): t = tt(d); return hp(rng.randn(len(t)), 5000) * np.exp(-t / 0.025) * 0.35
def kendang(hi=False):
    t = tt(0.3); f = (200 if hi else 120) * np.exp(-t * 14) + (110 if hi else 62)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / (0.07 if hi else 0.14)) + 0.25 * hp(rng.randn(len(t)), 1500) * np.exp(-t / 0.012)
def pop(pitch=1.0):
    t = tt(0.22); f = (900 * np.exp(-t * 26) + 160) * pitch
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05) + 0.9 * bp(rng.randn(len(t)), 500, 4500) * np.exp(-t / 0.035)) * np.minimum(1, t / 0.002)
def whoosh(d=0.9, lo=300, hi=3500):
    t = tt(d); e = np.sin(np.pi * np.clip(t / d, 0, 1)) ** 2; return bp(rng.randn(len(t)), lo, hi) * e * 0.8
def boing(f0=420, f1=820, d=0.28):
    t = tt(d); f = f0 + (f1 - f0) * np.sin(np.minimum(1, t / d) * np.pi * 0.5) ** 2 * np.exp(-t * 2.0)
    return np.sin(2 * np.pi * np.cumsum(f * (1 + 0.04 * np.sin(2 * np.pi * 28 * t))) / SR) * np.exp(-t / 0.12) * np.minimum(1, t / 0.004)
def ping(f, d=0.5, tau=0.14):
    t = tt(d); return (np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 2.76 * t) * np.exp(-t / 0.05)) * np.exp(-t / tau) * np.minimum(1, t / 0.001)
def thud(f=85, tau=0.09): t = tt(0.3); return (np.sin(2 * np.pi * f * np.exp(-t * 6) * t * 1.0 + 0.0) * np.exp(-t / tau) + 0.5 * lp(rng.randn(len(t)), 600) * np.exp(-t / 0.03))
def drop(): t = tt(0.25); f = 600 + 900 * (1 - np.exp(-t * 40)); return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)
def creak(d=0.7):
    t = tt(d); f = 170 + 140 * np.sin(np.pi * t / d) + 12 * np.sin(2 * np.pi * 14 * t); ph = np.cumsum(f) / SR
    s = 2 * (ph % 1) - 1; return lp(s, 1100) * np.sin(np.pi * t / d) ** 0.6 * 0.5
def crash(d=0.35): t = tt(d); return (bp(rng.randn(len(t)), 900, 7000) * np.exp(-t / 0.09) + 0.6 * lp(rng.randn(len(t)), 300) * np.exp(-t / 0.05)) * 0.9
def smooth(a, b, x): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
tm = np.arange(N) / SR
def gate(a0, a1, b0, b1): return smooth(a0, a1, tm) * (1 - smooth(b0, b1, tm))
beat = 60 / 108.0
C5 = dict(C=523.25, D=587.33, E=659.25, G=783.99, A=880.0, c=1046.5)
SC = [261.63, 293.66, 329.63, 392.0, 440.0, 523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
# ---------- music ----------
M = np.zeros((2, N), np.float32)
def mput(sig, t, g, pan=0.0, sec=None):
    i = int(t * SR)
    if i < 0 or i >= N: return
    n = min(len(sig), N - i); M[0, i:i + n] += sig[:n] * g * (1 - max(0, pan)); M[1, i:i + n] += sig[:n] * g * (1 + min(0, pan))
riff = [5, 7, 8, 7, 5, 4, 3, 4,   5, 5, 7, 8, 9, 8, 7, 5]
bassline = [130.81, 110.0, 87.31, 98.0]
def sectionA(t0, t1, g):
    t = t0; k = 0
    while t < t1 - 0.01:
        step = beat / 2; idx = riff[k % len(riff)]
        mput(mallet(SC[idx], 0.7, 0.2), t, g * 0.45, 0.25 * (-1) ** k)
        if k % 4 == 0: mput(bass(bassline[(k // 8) % 4], 0.5, 0.2), t, g * 0.5)
        if k % 2 == 1: mput(shaker(), t, g * 0.5)
        if t > 4.6 and k % 4 == 0: mput(kendang(k % 8 != 0), t, g * 0.35)
        t += step; k += 1
def sectionB(t0, t1, g):
    t = t0; k = 0; seq = [220.0, 261.63, 329.63, 293.66, 196.0, 246.94]
    while t < t1 - 0.01:
        mput(mallet(seq[k % 6], 1.6, 0.5, 0.6), t, g * 0.32, 0.4 * (-1) ** k)
        if k % 2 == 0: mput(bass(110.0 if (k // 2) % 2 == 0 else 98.0, 1.2, 0.5), t, g * 0.4)
        mput(ping(1800, 0.05, 0.012), t + beat, g * 0.18)
        t += beat * 1.5; k += 1
    tdr = tt(t1 - t0); drone = (np.sin(2 * np.pi * 110 * tdr) + 0.5 * np.sin(2 * np.pi * 164.81 * tdr + 0.4 * np.sin(2 * np.pi * 0.2 * tdr))) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.35 * tdr))
    mput(drone.astype(np.float32), t0, g * 0.16)
def sectionC(t0, t1, g):
    t = t0; k = 0; arp = [5, 7, 9, 7, 5, 7, 8, 10, 7, 8, 9, 7, 8, 9, 10, 9]; bl = [130.81, 130.81, 110.0, 98.0]
    while t < t1 - 0.01:
        step = beat / 2; idx = arp[k % 16]
        mput(mallet(SC[idx], 0.55, 0.18, 1.1), t, g * 0.42, 0.3 * (-1) ** k)
        if k % 2 == 0: mput(mallet(SC[(idx - 3) % 11], 0.5, 0.2), t + step * 0.5, g * 0.2, -0.3)
        if k % 4 in (0, 3): mput(bass(bl[(k // 8) % 4], 0.35, 0.14), t, g * 0.55)
        mput(shaker(), t, g * 0.55 if k % 2 else g * 0.3)
        if k % 4 == 0: mput(kendang(False), t, g * 0.5)
        if k % 4 == 2: mput(kendang(True), t, g * 0.38)
        t += step; k += 1
def sectionD(t0, t1, g):
    t = t0; k = 0; seq = [5, 7, 4, 7, 8, 7, 5, 3]
    while t < t1 - 0.01:
        mput(mallet(SC[seq[k % 8]], 0.9, 0.3), t, g * 0.3, 0.3 * (-1) ** k)
        if k % 4 == 0: mput(bass([130.81, 110.0][(k // 4) % 2], 0.8, 0.3), t, g * 0.4)
        t += beat; k += 1
    tdr = tt(t1 - t0)
    pad = sum(np.sin(2 * np.pi * f * tdr) for f in (130.81, 196.0, 293.66, 329.63)) * 0.25 * (0.8 + 0.2 * np.sin(2 * np.pi * 0.3 * tdr))
    mput(pad.astype(np.float32), t0, g * 0.18)
sectionA(0.0, 18.9, 1.0); sectionB(18.6, 27.3, 1.0); sectionC(27.0, 41.9, 1.0); sectionD(41.7, 50.0, 1.0)
w = np.ones(N, np.float32)
gA = 1.0 * (1 - smooth(18.3, 19.2, tm)); gB = smooth(18.3, 19.2, tm) * (1 - smooth(26.7, 27.6, tm)); gC = smooth(26.7, 27.6, tm) * (1 - smooth(41.4, 42.2, tm)); gD = smooth(41.4, 42.2, tm)
# rebuild with per-section gains: re-render sections separately into buffers
Ms = []
for fn, a, b in ((sectionA, 0.0, 18.9), (sectionB, 18.6, 27.3), (sectionC, 27.0, 41.9), (sectionD, 41.7, 50.0)):
    M[:] = 0; fn(a, b, 1.0); Ms.append(M.copy())
mus = Ms[0] * gA * 0.55 + Ms[1] * gB * 0.8 + Ms[2] * gC * 0.7 + Ms[3] * gD * 0.65
L += mus[0]; R += mus[1]
# ---------- ambience ----------
cic = bp(rng.randn(N), 3600, 5600) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 38 * tm))) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.23 * tm)) * gate(18.7, 19.6, 26.6, 27.4) * 0.13
L += cic.astype(np.float32); R += np.roll(cic, 311).astype(np.float32)
wind = lp(rng.randn(N), 500) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.15 * tm + 1)) * (gate(0.0, 0.5, 18.5, 19.2) * 0.05 + gate(27.0, 27.6, 41.5, 42.2) * 0.04)
L += wind.astype(np.float32); R += np.roll(wind, 200).astype(np.float32)
rain_n = bp(rng.randn(N), 900, 9500) * (0.8 + 0.2 * np.sin(2 * np.pi * 0.6 * tm))
rg = smooth(42.7, 44.0, tm) * 0.22 + smooth(41.9, 42.7, tm) * 0.05
L += (rain_n * rg).astype(np.float32); R += (np.roll(rain_n, 777) * rg).astype(np.float32)
# ---------- sfx ----------
put(pop(0.9), 0.05, 0.9); put(whoosh(1.1, 250, 2600), 0.35, 0.55)
for t, p in ((4.75, 1.0), (5.15, 1.15), (5.6, 0.9), (6.05, 1.2), (7.15, 0.85), (7.75, 1.1)): put(boing(380 * p, 760 * p), t, 0.5, np.random.uniform(-.5, .5))
put(whoosh(0.5, 400, 3000), 8.45, 0.35); put(boing(300, 520), 9.2, 0.35)
put(whoosh(0.45), 12.35, 0.4); put(thud(), 12.95, 0.9); put(crash(), 12.95, 0.85)
for i in range(46): put(ping(rng.uniform(1900, 3900), 0.4, 0.09), 13.0 + (rng.rand() ** 1.6) * 1.6, rng.uniform(0.15, 0.4), rng.uniform(-.8, .8))
for i in range(44): put(thud(rng.uniform(60, 110), 0.05), 14.3 + 0.1 * i + rng.uniform(0, 0.05), 0.16 + 0.1 * (1 - i / 44) * 0.6, rng.uniform(-.6, .6))
for i in range(40): put(thud(rng.uniform(70, 120), 0.04), 15.4 + i * 0.085 + rng.uniform(0, 0.04), 0.3 * (1 - i / 60), rng.uniform(-.6, .6)); put(crash(0.2), 15.4 + i * 0.085, 0.07)
t_ = tt(1.7); put((np.sin(2 * np.pi * np.cumsum(200 + 700 * smooth(0, 1.6, t_)) / SR) * 0.4 * np.sin(np.pi * np.clip(t_ / 1.7, 0, 1))).astype(np.float32), 18.9, 0.35)
for i in range(40): put(bp(rng.randn(int(0.05 * SR)), 2500, 7000) * np.exp(-tt(0.05) / 0.015), 23.4 + rng.rand() * 1.8, 0.25, rng.uniform(-.8, .8))
put(creak(0.75), 27.15, 0.55); put(thud(70), 27.9, 0.35); put(pop(1.0), 28.58, 0.9); put(whoosh(0.6, 500, 4000), 28.4, 0.3)
for i in range(28): put(pop(0.8 + i * 0.025), 29.5 + i * 0.075, 0.5, ((i % 4) - 1.5) / 3)
put(whoosh(1.4, 250, 3000), 31.6, 0.5)
for i in range(18): put(ping(rng.uniform(2200, 3600), 0.35, 0.09), 35.9 + i * 0.1 + rng.uniform(0, .05), rng.uniform(0.2, 0.4), rng.uniform(-.6, .6))
put(boing(520, 960), 35.95, 0.4)
put(whoosh(0.7, 300, 2500), 37.5, 0.3); put(whoosh(0.5, 400, 2800), 39.7, 0.3)
put(drop(), 42.52, 0.7); put(ping(3000, 0.3, 0.08), 42.56, 0.35)
t_ = tt(2.8); th = lp(rng.randn(len(t_)), 140, 3) * np.minimum(1, t_ / 0.2) * np.exp(-t_ / 1.0); put((th * 6).astype(np.float32), 43.2, 0.7)
put(boing(300, 700), 46.1 - 0.4, 0.0); put(boing(350, 1000), 48.05, 0.5)
put(ping(2093, 1.2, 0.4), 48.25, 0.4); put(ping(3136, 1.2, 0.4), 48.32, 0.35)
for k, f in enumerate((523.25, 659.25, 783.99, 1046.5)): put(mallet(f, 1.2, 0.45), 49.55 + k * 0.1, 0.3, (k - 1.5) / 4)
# ---------- master ----------
st = np.stack([L, R]); pk = np.abs(st).max(); st = st / max(pk, 1e-6) * 0.9
fade = np.minimum(1, (T - tm) / 0.4) * np.minimum(1, tm / 0.01); st = st * fade
pcm = (st.T * 32767).astype(np.int16)
with wave.open('bed.wav', 'wb') as f: f.setnchannels(2); f.setsampwidth(2); f.setframerate(SR); f.writeframes(pcm.tobytes())
print('ok', pk)
