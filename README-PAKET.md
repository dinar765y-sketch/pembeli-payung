# README-PAKET — PEMBELI PAYUNG (render full via GitHub Actions)

## Kenapa bukan render lokal
Terukur lokal (8 frame uji): CPU 1.17–2.51 dtk/frame (rata-rata 1.60 dtk CPU/frame),
wall 5.2–48.1 dtk/frame karena VM 1.5 CPU lagi dipakai banyak lane paralel (load >40).
Full = 1512 frame → ±40 menit CPU murni single-thread, wall lokal saat ini berjam-jam.
Di GitHub: 12 chunk paralel × 126 frame → tiap chunk ±2–6 menit render + setup.

## Isi paket (pembeli-payung-paket.zip)
- world.py, shots.py, video.py, engine.py, sprites.py, renderer.cpp, audio.py,
  render_chunk.py, BACA.txt (path hardcoded /home/claude/vid sudah diganti relatif)
- vo_final.mp3 (narasi TTS H + bed audio.py ducking −8 dB, −14.15 LUFS, 50.4 dtk)
- bed.wav (musik/efek mentah dari audio.py, buat arsip/remix)
- BANDING-19POIN.md, UPLOAD-PACK.md, README-PAKET.md
- qa/motion-metrics.py, qa/contact-sheet-test.jpg, qa/frame-*.jpg (frame uji)
- .github/workflows/render-pembeli-payung.yml + unpack-pembeli-payung.yml

## Cara jalanin (urutan penting)
1. Buat repo baru, pasang DUA workflow dari zip lewat web UI GitHub dulu
   (`.github/workflows/render-pembeli-payung.yml` dan `unpack-pembeli-payung.yml`).
   Ini wajib: unpack me-reset semua file workflow setelah `git add -A`
   (`git reset -q -- .github/workflows/` + `git checkout -- .github/workflows/`),
   jadi workflow di dalam zip TIDAK akan ter-commit oleh unpack.
2. Upload `pembeli-payung-paket.zip` ke root repo, jalankan workflow
   **unpack-pembeli-payung** (workflow_dispatch). Isi zip ter-commit, zip terhapus.
3. Jalankan workflow **render-pembeli-payung** (workflow_dispatch):
   12 job chunk paralel (126 frame/job, compile renderer.cpp, pip
   numpy+pillow+opencv-python-headless, apt ffmpeg+fonts-noto-core),
   lalu job assemble: concat 12 chunk + mux vo_final.mp3 →
   FINAL-PEMBELI-PAYUNG.mp4, hitung Rule 26, buat contact sheet.
4. Download artifact **FINAL-PEMBELI-PAYUNG** (mp4 + contact-sheet.jpg +
   qa-report.txt). Cek Rule 26 (motion ≥12, bigchange ≥35%, still ≤2%)
   dan lihat contact sheet sebelum upload.

## Catatan teknis
- Font caption: kode minta "Archivo Black", fallback fc-match. Lokal dapat
  Noto Sans; runner dipasang fonts-noto-core biar sama. Caption tetap terbaca
  (stroke tebal). Kalau mau Archivo Black persis, bundel font-nya + sesuaikan engine.py.
- Chunk encode crf 15 veryfast 1080×1920 30fps; assemble `-c:v copy` (tanpa re-encode).
- Audio final AAC 192k dari vo_final.mp3; durasi video & audio sama-sama 50.4 dtk.
