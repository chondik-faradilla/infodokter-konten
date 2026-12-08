"""Uji lokal threads_post.py tanpa jaringan:  python scripts/test_threads.py"""
import datetime, json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import threads_post as tp

d = tempfile.mkdtemp(); os.chdir(d)
os.makedirs("threads/queue")
wib = datetime.timezone(datetime.timedelta(hours=7))
def taruh(nama, jam):
    json.dump({"publish_after": jam.isoformat(), "text": "Halo " + nama, "topik": "t"}, open(f"threads/queue/{nama}.json", "w"))
now = datetime.datetime.now(wib)
taruh("a-1", now - datetime.timedelta(hours=2)); taruh("a-2", now - datetime.timedelta(minutes=5)); taruh("a-3", now + datetime.timedelta(hours=3))
import glob
due = tp.jatuh_tempo(glob.glob("threads/queue/*.json"), datetime.datetime.now(datetime.timezone.utc))
assert [os.path.basename(f) for f, _ in due] == ["a-1.json", "a-2.json"], due  # a-3 belum jatuh tempo
os.environ["DRY_RUN"] = "1"; assert tp.main() == 0 and len(glob.glob("threads/queue/*.json")) == 3  # dry-run tidak memindahkan
os.environ["DRY_RUN"] = "0"; os.environ.pop("THREADS_TOKEN", None)
assert tp.main() == 0 and len(glob.glob("threads/queue/*.json")) == 3  # tanpa token: antrean utuh
os.environ["THREADS_TOKEN"], os.environ["THREADS_USER_ID"] = "x", "1"
panggilan = []
def palsu(url, data=None):
    panggilan.append(url); return {"id": "P1"}
tp.call, tp.time.sleep = palsu, lambda s: None
assert tp.main() == 0
assert not os.path.exists("threads/queue/a-1.json") and os.path.exists("threads/posted/a-1.json") and os.path.exists("threads/queue/a-2.json")  # satu item per run
assert json.load(open("threads/posted/a-1.json"))["result"] == {"threads": "P1"} and len(panggilan) == 2
def gagal_izin(url, data=None): raise RuntimeError("190 OAuthException access token")
tp.call = gagal_izin
assert tp.main() == 1 and os.path.exists("threads/queue/a-2.json")  # masalah token: tetap di antrean
print("OK: threads_post")
