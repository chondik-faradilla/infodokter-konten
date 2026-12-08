# Antrean Threads Infodokter (terpisah dari reels)

Dulu teks Threads menumpang folder `antrean/<tgl>-<slot>/threads.txt` (maks 2 per hari = jumlah reels).
Sekarang punya antrean sendiri: `threads/queue/<YYYY-MM-DD>-<n>.json`, n = 1..3 -> 11:00, 16:00, 19:00 WIB.

- Isi item: `publish_after` (ISO +07:00), `text` (maks 500 karakter, sudah lolos cek fakta + ACC di laptop), `topik`.
- Pengisi: `paperclip-otak/antre-threads.mjs` (laptop) -> commit ke repo ini.
- Pemosting: `scripts/threads_post.py` lewat workflow `threads.yml` (hanya `workflow_dispatch`, dipicu Paperclip
  `pemicu-autopost.py`; tidak ada cron GitHub baru). Terposting -> pindah ke `threads/posted/`.
- Secret: `THREADS_TOKEN` (wajib), `THREADS_USER_ID` (opsional). Tanpa token, antrean dibiarkan utuh.
- Tahan semua: hapus/kosongkan `threads/queue/`.
