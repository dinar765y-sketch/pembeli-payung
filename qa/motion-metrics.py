"""Metrik gerak video — dari L (2026-12-05 05:30).
Metode: ffprobe ukuran -> ffmpeg fps=10, scale lebar 90, grayscale ->
mean abs diff antar-frame berurutan.
  motion        = rata-rata diff
  still_pct     = % frame dengan diff < 0.8 (nyaris diam)
  bigchange_pct = % frame dengan diff > 12 (perubahan gambar besar)
BEDA SKALA dengan QA-P21 (fps=1, lebar 180) — JANGAN bandingkan angkanya
langsung; bandingkan di dalam metode yang sama.
Penggunaan: python3 work/qa/motion-metrics.py <file.mp4> [...]
  --segments "0-7.77,7.77-16.33,..." [--labels "S1,S2,..."]
    = breakdown PER SHOT (P8 restudy, checklist butir 11 — Aturan 26):
      laporkan motion/bigchange/still per segmen + nomor shot paling statis.
      Perilaku default (tanpa --segments) TIDAK berubah.
"""
import argparse
import subprocess, sys
import numpy as np

def metrics(path, fps=10, w=90, t0=None, t1=None):
    sz = subprocess.run(['ffprobe','-v','error','-select_streams','v:0',
        '-show_entries','stream=width,height','-of','csv=p=0:s=x',path],
        capture_output=True,text=True).stdout.strip().strip('x').split('x')
    ow, oh = int(sz[0]), int(sz[1]); h = int(round(oh*w/ow))
    vf = f'fps={fps}'
    if t0 is not None and t1 is not None:
        # trim di grid 10fps (batas snap ke 0,1 dtk — cukup untuk breakdown per shot)
        vf += f',trim=start={t0}:end={t1},setpts=PTS-STARTPTS'
    vf += f',scale={w}:{h},format=gray'
    raw = subprocess.run(['ffmpeg','-v','error','-i',path,'-vf', vf,
        '-f','rawvideo','-'],
        capture_output=True).stdout
    n = len(raw)//(w*h)
    fr = np.frombuffer(raw[:n*w*h],dtype=np.uint8).reshape(n,h,w).astype(float)
    d = np.abs(np.diff(fr,axis=0)).mean(axis=(1,2))
    return {"motion": d.mean(), "still_pct": (d<0.8).mean()*100,
            "bigchange_pct": (d>12).mean()*100}

def fmt(m):
    return f"motion={m['motion']:.1f} bigchange={m['bigchange_pct']:.0f}% still={m['still_pct']:.0f}%"

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="+")
    ap.add_argument("--segments", default=None,
        help='rentang detik per shot, mis. "0-7.77,7.77-16.33"')
    ap.add_argument("--labels", default=None,
        help='label per segmen, mis. "S1,S2" (default: seg-1, seg-2, ...)')
    args = ap.parse_args()
    for p in args.files:
        if not args.segments:
            try:
                print(f"{p}: {fmt(metrics(p))}")
            except Exception as e:
                print(f"{p}: ERROR {e}")
            continue
        segs = [s.split("-") for s in args.segments.split(",")]
        labels = (args.labels.split(",") if args.labels
                  else [f"seg-{i+1}" for i in range(len(segs))])
        rows = []
        for (a, b), lab in zip(segs, labels):
            try:
                m = metrics(p, t0=float(a), t1=float(b))
                rows.append((lab, m))
                verdict = "OK" if (m["motion"] >= 12 and m["bigchange_pct"] >= 35 and m["still_pct"] <= 2) else "GAGAL"
                print(f"{p} [{lab} {a}-{b}s]: {fmt(m)}  {verdict}")
            except Exception as e:
                print(f"{p} [{lab}]: ERROR {e}")
        if rows:
            worst = min(rows, key=lambda r: r[1]["motion"])
            print(f"{p}: shot paling statis = {worst[0]} ({fmt(worst[1])})")
            try:
                print(f"{p} [TOTAL]: {fmt(metrics(p))}")
            except Exception as e:
                print(f"{p} [TOTAL]: ERROR {e}")
