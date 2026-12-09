# BANDING-19POIN — PEMBELI PAYUNG (kit kiriman Bos, mesin custom Python/C++)

Dinilai dari 8 frame uji asli yang dirender lokal (t=1.0/5.5/14.0/22.0/30.5/36.5/44.5/49.0,
`qa/frame-*.jpg`, `qa/contact-sheet-test.jpg`) + kode shots.py (23 shot, 0–50.4 dtk).
Render full BELUM jalan (lihat README-PAKET.md) — Rule 26 belum terukur, wajib dicek
dari artifact GitHub (`qa-report.txt` + contact sheet) sebelum upload.

| # | Poin | Referensi/standar | Video ini (terukur/terlihat) | Nilai |
|---|---|---|---|---|
| 1 | Resolusi | 1080×1920 9:16 | 1080×1920, 30fps, 1512 frame, 50.4 dtk | ✅ |
| 2 | Gerak kamera | selalu bergerak | kode per shot pakai cam bergerak (push/pan); belum terverifikasi di video utuh | ⚠️ cek final |
| 3 | Pola kamera | variatif | wide jalan payung, MS grup, CU tabungan/koin, two-shot akhir | ✅ dari stills |
| 4 | Suara | 170–210 wpm, −14 LUFS | TTS H komedi (vg_id_m41 speed 120), 106 kata/50.4 dtk = ±126 wpm runtime (lebih lambat dari standar, tapi timing naskah kiriman memang segitu); vo_final −14.15 LUFS, TP −1.72 | ⚠️ tempo |
| 5 | Caption | besar, terbaca, konsisten | putih stroke hitam ±84px di 73.5% tinggi, chunk 2–3 kata, terbaca di semua frame uji; font fallback Noto Sans (Archivo Black tidak ada di VM/runner) | ✅ |
| 6 | Warna | cerah, kontras | payung warna-warni sangat mencolok; mood pagi→panas oranye→segar→hujan abu | ✅ |
| 7 | Karakter | beda per video, terbaca | 7 cast (Udin, Lurah, Sri hijab, Bayu SD, Karto, Nina, Joko), kostum/rambut beda | ✅ |
| 8 | Kostum | sesuai tema | lurah seragam+peci, anak SD merah-putih, selempang Udin | ✅ |
| 9 | Aksi | full-body+prop, terbaca tanpa caption | hook: Udin bawa belasan payung tertutup + 1 terbuka; koin beterbangan + HUD tabungan; payung mekar sejalan; hujan+genangan; papan harga naik. Di stills aksi/prop terbaca jelas | ✅ stills, ⚠️ motion final |
| 10 | Setting | ≥6 background, tempat berpindah | dominan jalan desa yang sama (gapura DESA SUMBER KERING, rumah, gunung) — variasi dari mood/pencahayaan + payung mekar + hujan; rumah/toko/antre di shot lain (papan RUMAH UDIN, TOKO PAYUNG, ANTRE DI SINI). Risiko monoton tempat lebih tinggi dari standar batch | ⚠️ |
| 11 | Efek | sekunder tiap shot | HA!, +Rp1.000, tes!, HUD tabungan, termometer, keringat, daun/retak (kode), hujan, genangan, koin | ✅ |
| 12 | Ekspresi | jelas | tawa, kepanasan+keringat, smug Udin, lurah sedih/geram basah — semua terbaca | ✅ |
| 13 | Karakter ekstra | bila perlu | warga antre/grup tertawa | ✅ |
| 14 | Scene per shot | 23 shot/50.4 dtk, cut ±2.2 dtk | sesuai ritme referensi (cut 3–6 dtk bahkan lebih rapat); 4 dissolve 0.2 dtk | ✅ |
| 15 | Prop | prop di tangan/foreground | payung (inti cerita) di hampir semua frame uji, koin, papan harga | ✅ |
| 16 | Komposisi | karakter 50–85% tinggi, tak terpotong, lower band ≤10% | hook ±55%, grup ±40%, wide payung ±30% (sengaja skala); beberapa karakter kepotong tepi kiri (t=22, 36.5); band tanah kosong bawah ±20–25% di shot wide/grup | ⚠️ |
| 17 | HD tajam tanpa blur | tajam fg–bg | tajam semua bidang di 8 frame, outline ink tegas, tidak ada DOF blur | ✅ |
| 18 | Ritme cut | rapat, hook kalimat 1 | hook visual+narasi detik 0.15, pertanyaan di 37.75, twist hujan 43.45, punchline 48.0 | ✅ |
| 19 | Grafik HD | papan terbaca utuh | SEWA PAYUNG Rp1.000, HARGA NAIK! Rp5.000, TABUNGAN Rp208.000 terbaca penuh; papan gapura kadang ketutup karakter/HUD | ✅/⚠️ kecil |

Tambahan tema: payung warna-warni = identitas visual + thumbnail; angka harga
(Rp1.000→Rp5.000) jadi punchline visual; label CERITA FIKSI tampil 0–2.6 dtk.

Cacat jujur dari frame uji:
- Band tanah kosong bawah cukup besar di shot wide/grup (t=5.5, 30.5).
- Karakter kiri kepotong tepi di t=22.0 & 36.5; papan gapura ketutup badan/HUD.
- Koin terbang pas nutup mata Udin di t=36.5 (momen sesaat, kemungkinan lucu, bukan rusak).
- Payung mekar terlihat menggantung dari rangka (kait ke bawah) — terbaca sebagai
  atap payung jalan, bukan dipegang orang; masih masuk akal visual.
- Kalimat 18 "Tepat saat gilirannya... tes." tidak muat slot 1.35 dtk walau atempo
  cap 1.35 (hasil 1.50 dtk, lewat 0.15 dtk ke jeda, berakhir persis 43.45 saat
  kalimat 19 mulai — tidak tumpang tindih).
- Rule 26 (motion ≥12, bigchange ≥35%, still ≤2%) BELUM terukur — render full
  belum jalan; workflow GitHub menghitungnya otomatis di qa-report.txt.

Kesimpulan: visual stills di atas rata-rata batch kita (tajam, prop raksasa,
ekspresi/papan terbaca, hook kuat). Kelemahan utama: satu jalan desa dominan,
lower band kosong, tempo narasi lambat dari standar. Layak render full via GitHub.
