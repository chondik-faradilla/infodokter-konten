#!/usr/bin/env python3
"""Rotasi 12 tema konten untuk semua akun Chondik (ditetapkan 9 Des 2026).

  python scripts/tema.py <akun> <YYYY-MM-DD>     tema tiap slot hari itu + aturan isi
  python scripts/tema.py semua <YYYY-MM-DD>      ringkasan semua akun
  python scripts/tema.py --uji

Tema = SUDUT CERITA. Topik, sumber, cek fakta, dan ACC tiap akun tetap berlaku.
File ini disalin sama persis di siapnikah-media, infodokter-konten, optimis-konten.
"""
import datetime
import sys

TEMA = [
    ("Cerita kehidupan yang relate", "kejadian yang sering dialami tetapi jarang dibicarakan"),
    ("Kisah dengan twist", "mulai seperti biasa, akhirnya ada kejutan atau pelajaran tak terduga"),
    ("Realita pahit kehidupan", "kenyataan yang kurang nyaman didengar, tetap sopan dan memberi jalan keluar"),
    ("Sudut pandang yang menyentuh emosi", "keluarga, orang tua, pasangan, anak, pengorbanan"),
    ("Dilema kehidupan", "dua pilihan yang membuat orang berpikir dan ingin berkomentar"),
    ("Surat untuk seseorang", "narator bicara langsung kepada satu orang"),
    ("Psikologi manusia", "mengapa orang berperilaku, menunda, atau memilih begitu"),
    ("Pelajaran dari kegagalan", "kesalahan, keputusan, dan akibatnya; bukan teori motivasi"),
    ("Kisah tokoh dan sejarah", "pelajaran dari tokoh, penemu, atau peristiwa nyata yang bersumber"),
    ("Misteri dan pertanyaan", "buka dengan pertanyaan, jawab bertahap sampai akhir"),
    ("Refleksi dan renungan", "ajak berhenti sejenak dan menilai diri"),
    ("Nasihat yang tidak biasa", "sudut berlawanan dari nasihat umum, dengan alasan yang benar"),
]

# akun: (slot per hari, tema awal, aturan isi)
AKUN = {
    "siapnikah-reels": (["a", "b", "c"], 0, "Kesiapan menikah dan rumah tangga, hangat, islami-friendly. Slot c tetap promo fitur, dibuka dengan sudut tema. Dalil dan riset diverifikasi."),
    "siapnikah-threads": (["1", "2", "3", "4", "5"], 6, "Satu ide, ngobrol, pertanyaan di akhir. Ikuti threads/README.md."),
    "infodokter-reels": (["siang", "malam"], 2, "Semua klaim medis dari sumber resmi. DILARANG mengarang kisah pasien, testimoni, atau menakut-nakuti. Situasi umum pakai 'bayangkan' atau 'banyak orang'; 'banyak orang' hanya bila ada di sumber."),
    "infodokter-threads": (["1", "2", "3"], 8, "Tanpa klaim medis baru. Pertanyaan yang membuat orang mau bercerita."),
    "optimis-reels": (["siang", "sore"], 4, "Pilih BERITA yang cocok dengan tema. Hanya fakta dari sumber: jangan menambah emosi, motif, dialog, atau sebab-akibat sendiri."),
    "optimis-threads": (["1", "2", "3"], 10, "Sama dengan optimis-reels: tema dipakai untuk memilih berita dan pertanyaan penutup, bukan menambah fakta."),
    "3dpotret": (["pagi", "sore"], 3, "Replika tangan dan kaki bayi/anak, bukan wajah. Jangan sebut bahan cetak. Dilarang mengarang testimoni atau kisah pelanggan."),
    "markbro": (["pagi", "sore"], 7, "Untuk pemilik dan tim marketing RS/klinik. Jangan sebut klien, angka tanpa sumber, atau janji hasil."),
    "sunnahfit": (["a"], 5, "Hidup sehat sesuai sunnah. Dalil dan derajat hadis wajib diverifikasi."),
    "chondik": (["a"], 9, "Motivasi dan edukasi pribadi. Jangan mengarang pengalaman hidup Chondik."),
}

UMUM = """Aturan semua akun:
- Judul contoh dari daftar tema hanya inspirasi. Buat judul baru sesuai akun.
- Cerita rekaan harus jelas sebagai ilustrasi ("bayangkan..."), tidak disebut kisah nyata.
- Kalau tema tidak cocok dengan fakta atau sumber, pakai tema berikutnya dan catat alasannya. Jangan memaksa fakta.
- Alur video (porsi durasi): hook 0-6%, masalah yang relate 6-22%, cerita/konflik 22-50%, jawaban/kejutan 50-72%, penutup yang membekas + ajakan bagikan 72-100%.
  Pada video 90 detik: 0-5, 5-20, 20-45, 45-65, 65-90. Durasi mengikuti standar akun masing-masing; jangan mengisi kata kosong.
- Janji di hook harus benar-benar dijawab di video."""

AWAL = datetime.date(2026, 12, 9)


def tema(akun, tgl, i):
    """Nomor tema 0-11. Tiap 12 konten semua tema terpakai sekali; putaran berikutnya digeser satu
    supaya jam yang sama tidak terus mendapat tema yang sama."""
    slot, mulai, _ = AKUN[akun]
    n = (tgl - AWAL).days * len(slot) + i
    return (n + n // 12 + mulai) % 12


def uji():
    for akun, (slot, _, _) in AKUN.items():
        urut = [tema(akun, AWAL + datetime.timedelta(d), i) for d in range(180) for i in range(len(slot))]
        for k in range(0, len(urut) - 11, 12):
            assert len(set(urut[k:k + 12])) == 12, akun
        for k in range(len(urut) - 10):
            assert len(set(urut[k:k + 11])) == 11, akun  # jarak ulang minimal 11 konten
        for i in range(len(slot)):
            assert len(set(urut[i::len(slot)])) == 12, akun  # tiap jam kebagian semua tema
    print("OK: rotasi")


def main(a):
    if a == ["--uji"]:
        return uji()
    if len(a) != 2 or (a[0] != "semua" and a[0] not in AKUN):
        sys.exit(__doc__ + "\nAkun: " + ", ".join(AKUN))
    tgl = datetime.date.fromisoformat(a[1])
    for akun in (AKUN if a[0] == "semua" else [a[0]]):
        slot, _, aturan = AKUN[akun]
        print(f"## {akun} {tgl}")
        for i, s in enumerate(slot):
            t = tema(akun, tgl, i)
            print(f"- slot {s}: tema {t + 1} {TEMA[t][0]} ({TEMA[t][1]})")
        if a[0] != "semua":
            print(f"Aturan akun: {aturan}\n{UMUM}")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
