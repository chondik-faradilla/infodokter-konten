#!/usr/bin/env python3
"""Posting teks Threads Infodokter dari antrean sendiri (tidak menumpang folder reels).

Antrean: threads/queue/<YYYY-MM-DD>-<n>.json   (n = 1..3 -> 11:00, 16:00, 19:00 WIB)
  {"publish_after": "2026-12-09T11:00:00+07:00", "text": "... (<=500 karakter)", "topik": "..."}
Setelah terbit dipindah ke threads/posted/ dengan result + posted_at.

Satu item per run (jarak antarposting terjaga); sisanya diposting pada run berikutnya.
Tidak ada jadwal sendiri di GitHub: workflow threads.yml hanya workflow_dispatch, dipicu Paperclip (pemicu-autopost.py).
Secret yang sudah ada: THREADS_TOKEN; THREADS_USER_ID opsional (diambil dari /me). Token kosong -> antrean dibiarkan utuh.
DRY_RUN=1 -> hanya mencetak, tidak memposting dan tidak memindahkan.
"""
import datetime, glob, json, os, sys, time, urllib.error, urllib.parse, urllib.request

T = "https://graph.threads.net/v1.0"


def call(url, data=None):
    body = urllib.parse.urlencode(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method="POST" if body else "GET")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"{e.code} {e.read().decode()[:400]}")


def jatuh_tempo(antrean, sekarang):
    """Item (berkas, isi) yang publish_after-nya sudah lewat, tertua dulu."""
    due = []
    for f in sorted(antrean):
        item = json.load(open(f, encoding="utf-8"))
        if datetime.datetime.fromisoformat(item["publish_after"]) <= sekarang:
            due.append((f, item))
    return due


def main():
    tok, uid = os.environ.get("THREADS_TOKEN", "").strip(), os.environ.get("THREADS_USER_ID", "").strip()
    dry = os.environ.get("DRY_RUN", "0") == "1"
    now = datetime.datetime.now(datetime.timezone.utc)
    due = jatuh_tempo(glob.glob("threads/queue/*.json"), now)
    if not due:
        print("nothing due"); return 0
    f, item = due[0]
    text = item["text"].strip()[:500]
    if dry:
        print(f"(uji) AKAN memposting {os.path.basename(f)}: {text[:80]}"); return 0
    if tok and not uid:
        try:
            uid = call(f"{T}/me?fields=id,username&access_token={tok}")["id"]
        except Exception as e:
            print("gagal ambil id akun Threads:", e); return 1
    if not (tok and uid):
        print(f"{len(due)} item jatuh tempo, tapi THREADS_TOKEN belum diisi; antrean dibiarkan"); return 0
    try:
        cid = call(f"{T}/{uid}/threads", {"media_type": "TEXT", "text": text, "access_token": tok})["id"]
        time.sleep(4)
        pid = call(f"{T}/{uid}/threads_publish", {"creation_id": cid, "access_token": tok})["id"]
        item["result"] = {"threads": pid}; rc = 0
        print("threads OK", pid)
    except Exception as e:
        msg = str(e)
        print("threads FAILED", msg)
        # token/izin bermasalah -> biarkan di antrean supaya bisa dicoba lagi setelah diperbaiki
        if any(k in msg for k in ("OAuth", "access token", "190", "permission", "401", "403")):
            return 1
        item["result"] = {"threads": f"ERROR: {msg}"}; rc = 1
    item["posted_at"] = now.isoformat()
    os.makedirs("threads/posted", exist_ok=True)
    json.dump(item, open(os.path.join("threads/posted", os.path.basename(f)), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    os.remove(f)
    return rc


if __name__ == "__main__":
    sys.exit(main())
