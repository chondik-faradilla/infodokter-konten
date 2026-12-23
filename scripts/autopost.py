"""
INFODOKTER.ID autopost: IG Reels + Facebook Page + Threads (teks).

Dipanggil GitHub Actions 2x sehari (slot "siang" 11.30 WIB, "malam" 19.00 WIB).
Mencari folder antrean/<YYYY-MM-DD>-<slot>/ untuk hari ini (WIB); kalau tidak ada,
memakai konten cadangan tertua di antrean/cadangan-*/ supaya akun tidak pernah kosong.

Isi tiap folder konten:
  video.mp4        Reels 9:16
  cover.jpg        cover Reels
  caption.txt      caption IG/FB (sudah termasuk tagar)
  threads.txt      teks Threads (opsional)

Secrets yang dibaca dari environment (tidak pernah dicetak):
  META_TOKEN        token system user infodokter-bot
  THREADS_TOKEN     token Threads (opsional)
  THREADS_USER_ID   id akun Threads (opsional)

Status posting dicatat di status.json di folder konten, supaya tidak ada posting ganda.
"""
import json
import re
import os
import sys
import time
import pathlib
import datetime
import urllib.error
import urllib.parse
import urllib.request

GRAPH = "https://graph.facebook.com/v21.0"
THREADS = "https://graph.threads.net/v1.0"
ROOT = pathlib.Path(__file__).resolve().parent.parent
QUEUE = ROOT / "antrean"
CONFIG = json.loads((ROOT / "config.json").read_text(encoding="utf-8"))
WIB = datetime.timezone(datetime.timedelta(hours=7))
DRY_RUN = os.environ.get("DRY_RUN") == "1"


def call(method, url, **params):
    data = urllib.parse.urlencode(params).encode() if method == "POST" else None
    if method == "GET":
        url = f"{url}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, data=data, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        try:
            err = json.load(e).get("error", {})
        except Exception:
            err = {"message": str(e)}
        raise RuntimeError(err.get("message", "error tidak diketahui")) from None


def public_url(path: pathlib.Path) -> str:
    rel = path.relative_to(ROOT).as_posix()
    return f"{CONFIG['public_base_url'].rstrip('/')}/{urllib.parse.quote(rel)}"


SLOT_JAM = {"siang": (11, 30), "malam": (19, 0)}
MUNDUR_HARI = 2  # konten bertanggal yang terlewat maks 2 hari ke belakang masih diposting


def jadwal(folder: pathlib.Path):
    """Waktu tayang folder <YYYY-MM-DD>-<slot> (WIB), atau None bila namanya bukan format itu."""
    m = re.fullmatch(r"(\d{4}-\d{2}-\d{2})-(siang|malam)", folder.name)
    if not m:
        return None
    tgl = datetime.date.fromisoformat(m.group(1))
    jam, menit = SLOT_JAM[m.group(2)]
    return datetime.datetime(tgl.year, tgl.month, tgl.day, jam, menit, tzinfo=WIB)


def pick_folder(slot: str) -> pathlib.Path | None:
    now = datetime.datetime.now(WIB)
    terjadwal = os.environ.get("EVENT_NAME") == "schedule"
    main = QUEUE / f"{now:%Y-%m-%d}-{slot}"
    # Jadwal GitHub bisa telat berjam-jam: run terjadwal hanya memakai folder hari ini
    # bila jam tayangnya sudah lewat, supaya konten tidak naik lebih awal.
    if main.is_dir() and (not terjadwal or jadwal(main) <= now):
        if done(main):
            print(f"{main.name} sudah terposting lebih awal. Tidak ada yang perlu diposting.")
            return "SELESAI"
        return main
    # Konten bertanggal yang terlewat (run telat/tidak jalan), yang tertua dulu.
    batas = now - datetime.timedelta(days=MUNDUR_HARI)
    terlewat = sorted(
        (p for p in QUEUE.iterdir() if p.is_dir() and jadwal(p) and batas <= jadwal(p) <= now and not done(p)),
        key=jadwal,
    )
    if terlewat:
        print(f"Konten {main.name} tidak ada atau belum jadwalnya, memakai konten terlewat {terlewat[0].name}")
        return terlewat[0]
    spares = sorted(p for p in QUEUE.glob("cadangan-*") if p.is_dir() and not done(p))
    if spares:
        print(f"Konten {main.name} tidak ada, memakai cadangan {spares[0].name}")
        return spares[0]
    return None


def load_status(folder):
    f = folder / "status.json"
    return json.loads(f.read_text()) if f.exists() else {}


def save_status(folder, status):
    (folder / "status.json").write_text(json.dumps(status, indent=2, ensure_ascii=False))


def done(folder):
    s = load_status(folder)
    need = ["instagram", "facebook"] + (["threads"] if (folder / "threads.txt").exists() and os.environ.get("THREADS_TOKEN") else [])
    return all(k in s for k in need)


def page_token(user_token):
    return call("GET", f"{GRAPH}/{CONFIG['page_id']}", fields="access_token", access_token=user_token)["access_token"]


def post_instagram(folder, token, caption):
    ig = CONFIG["ig_user_id"]
    params = dict(media_type="REELS", video_url=public_url(folder / "video.mp4"),
                  caption=caption, share_to_feed="true", access_token=token)
    if (folder / "cover.jpg").exists():
        params["cover_url"] = public_url(folder / "cover.jpg")
    container = call("POST", f"{GRAPH}/{ig}/media", **params)["id"]
    for _ in range(40):  # tunggu Instagram selesai memproses video, maks ~10 menit
        st = call("GET", f"{GRAPH}/{container}", fields="status_code,status", access_token=token)
        if st.get("status_code") == "FINISHED":
            break
        if st.get("status_code") == "ERROR":
            raise RuntimeError(f"Instagram gagal memproses video: {st.get('status')}")
        time.sleep(15)
    else:
        raise RuntimeError("Instagram terlalu lama memproses video")
    return call("POST", f"{GRAPH}/{ig}/media_publish", creation_id=container, access_token=token)["id"]


def post_facebook(folder, ptoken, caption):
    res = call("POST", f"{GRAPH}/{CONFIG['page_id']}/videos",
               file_url=public_url(folder / "video.mp4"), description=caption, access_token=ptoken)
    return res.get("id")


def post_threads(text):
    tok = os.environ["THREADS_TOKEN"].strip()
    uid = (os.environ.get("THREADS_USER_ID") or "").strip() or call("GET", f"{THREADS}/me", fields="id", access_token=tok)["id"]
    c = call("POST", f"{THREADS}/{uid}/threads", media_type="TEXT", text=text, access_token=tok)["id"]
    time.sleep(10)
    return call("POST", f"{THREADS}/{uid}/threads_publish", creation_id=c, access_token=tok)["id"]


def main():
    slot = sys.argv[1] if len(sys.argv) > 1 else ("siang" if datetime.datetime.now(WIB).hour < 15 else "malam")
    if not CONFIG.get("aktif", False) and not DRY_RUN:
        print("Autopost belum diaktifkan (config.json: aktif=false). Tidak ada yang diposting.")
        return
    forced = os.environ.get("FOLDER", "").strip()
    folder = (QUEUE / forced) if forced else pick_folder(slot)
    if folder == "SELESAI":
        return
    if forced and not folder.is_dir():
        print(f"Folder {forced} tidak ditemukan."); sys.exit(1)
    if not folder:
        # Bukan error: cukup peringatan, supaya tidak muncul email "Run failed".
        print("::warning::Antrean kosong: tidak ada konten untuk diposting.")
        return

    caption = (folder / "caption.txt").read_text(encoding="utf-8").strip()
    status = load_status(folder)
    print(f"Memposting {folder.name} (slot {slot})")
    if DRY_RUN:
        print("DRY_RUN: tidak memposting. Video:", public_url(folder / "video.mp4"))
        return

    token = os.environ["META_TOKEN"].strip()
    errors = []

    if "instagram" not in status:
        try:
            status["instagram"] = post_instagram(folder, token, caption)
            print("Instagram OK")
        except Exception as e:
            errors.append(f"Instagram: {e}")
        save_status(folder, status)

    if "facebook" not in status:
        try:
            status["facebook"] = post_facebook(folder, page_token(token), caption)
            print("Facebook OK")
        except Exception as e:
            errors.append(f"Facebook: {e}")
        save_status(folder, status)

    tfile = folder / "threads.txt"
    if tfile.exists() and os.environ.get("THREADS_TOKEN") and "threads" not in status:
        try:
            status["threads"] = post_threads(tfile.read_text(encoding="utf-8").strip())
            print("Threads OK")
        except Exception as e:
            errors.append(f"Threads: {e}")
        save_status(folder, status)

    if errors:
        print("GAGAL:\n- " + "\n- ".join(errors))
        sys.exit(1)


if __name__ == "__main__":
    main()
