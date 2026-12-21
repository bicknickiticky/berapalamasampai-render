# BerapaLamaSampai — render stok via GitHub Actions

Motion graphic (peta rute + hewan bergerak + counter sinkron subtitle),
BUKAN video AI. Render jalan di GitHub Actions, bukan PC/VM/pwkt.

## Alur produksi stok
1. Tulis config baru di `configs/<slug>.json` (jarak, kecepatan, matematika jujur, VO lines + timing).
2. Generate VO Gemini TTS voice **Sadaltager** di PC himy (API key tetap di PC, tidak pernah masuk repo),
   simpan base64 ke `vo/<slug>-N.mp3.b64`.
3. Push ke `main` → workflow `render-berapalamasampai` render matrix semua slug,
   hasil commit ke `out/<slug>.mp4` + contact sheet + QC json, juga sebagai artifact.
4. Download `out/<slug>.mp4`, QC visual contact sheet + audio, upload Drive,
   masukkan queue `~/workspace/animal-niche/queue/NN-<slug>/` (video.mp4, caption.txt, pinned.txt, QC.txt).
5. Publish 11:00 WIB harian via autoposter saja (label AI + pinned wajib).

## Stok batch 21 Dec 2026
- `lebah-bandung` — 116 km / 24 km/jam = 4 jam 50 menit nonstop, twist mampir isi nektar.
- `capung-bogor` — 55 km / 16 km/jam cruise = 3 jam 26 menit, twist sprint 54 km/jam.
- `kupu-bandung` — 116 km / 12 km/jam = 9 jam 40 menit, twist migrasi lintas generasi.
