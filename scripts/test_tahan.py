# Uji penanda tahan tanpa jaringan: python -B scripts/test_tahan.py
import datetime
import json
import pathlib
import shutil
import tempfile

import autopost as a

a.QUEUE = pathlib.Path(tempfile.mkdtemp())
hari = datetime.datetime.now(a.WIB).strftime("%Y-%m-%d")


def buat(nama, status):
    f = a.QUEUE / nama
    f.mkdir()
    (f / "status.json").write_text(json.dumps(status))
    return f


buat("cadangan-1", {"tahan": "cek ulang"})
c2 = buat("cadangan-2", {})
assert a.pick_folder("siang") == c2
utama = buat(f"{hari}-siang", {"tahan": True})
assert a.pick_folder("siang") == "SELESAI"
(utama / "status.json").write_text("{}")
assert a.pick_folder("siang") == utama
shutil.rmtree(a.QUEUE)
print("OK: tahan")
