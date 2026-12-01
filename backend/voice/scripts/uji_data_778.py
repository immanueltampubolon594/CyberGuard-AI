r"""
Uji model di website pada 778 file data uji milik tim fine-tuning (test.csv),
lalu bandingkan dengan hasil Jupyter (TN 296, FP 57, FN 55, TP 370, akurasi 85,6%).

Cara pakai (dari folder backend, venv aktif, PowerShell):
  python voice\scripts\uji_data_778.py "C:\FOLDER SEMESTER IT DEL\SEMESTER 5\TA 1\PRAKTIKUM\Dataset Audio\data_uji_778"
  python voice\scripts\uji_data_778.py "<folder>" --maks 80      (uji cepat, 80 file)
"""

import argparse
import csv
import statistics
import sys
import time
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent          # backend/voice
sys.path.insert(0, str(AKAR / "src"))

from authenticity_ft import PendeteksiKeaslian  # noqa: E402

# Skor dari gambar Jupyter (skor palsu/sintetis)
REF = {
    "asli_2183.wav": 0.966844, "asli_1708.wav": 0.968830, "asli_1752.wav": 0.971875,
    "asli_0036.wav": 0.158369, "asli_2321.wav": 0.317886, "asli_0453.wav": 0.588083,
    "palsu_2479.wav": 0.966709, "palsu_2786.wav": 0.971944, "palsu_0522.wav": 0.885524,
    "palsu_1207.wav": 0.963371, "palsu_0217.wav": 0.945972,
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folder")
    ap.add_argument("--maks", type=int, default=0, help="periksa paling banyak N file (merata)")
    a = ap.parse_args()
    folder = Path(a.folder)

    with open(folder / "test.csv", encoding="utf-8-sig", newline="") as f:
        baris = list(csv.DictReader(f))
    if a.maks:
        langkah = max(1, len(baris) // a.maks)
        baris = baris[::langkah][: a.maks]

    pendeteksi = PendeteksiKeaslian(folder_model=AKAR / "models")

    # (a) Bandingkan dengan skor di Jupyter
    print("\n[A] Pembanding dengan Jupyter (skor palsu)")
    print(f"{'file':16} {'Jupyter':>9} {'Website':>9} {'selisih':>9}")
    for nama, skor_nb in REF.items():
        p = folder / nama.split("_")[0] / nama
        if not p.exists():
            continue
        skor = pendeteksi.periksa(str(p))["skor_sintetis"]
        print(f"{nama:16} {skor_nb:9.4f} {skor:9.4f} {skor - skor_nb:+9.4f}")

    # (b) Seluruh data uji
    print(f"\n[B] Menguji {len(baris)} file ...")
    hasil, waktu, gagal = [], [], 0
    for i, r in enumerate(baris, 1):
        p = folder / r["kelas"] / r["nama"]
        try:
            mulai = time.perf_counter()
            h = pendeteksi.periksa(str(p))
            waktu.append(time.perf_counter() - mulai)
        except Exception as e:
            gagal += 1
            print(f"  GAGAL {r['nama']}: {type(e).__name__}: {e}")
            continue
        benar_label = int(r["label"])                     # 1 = palsu, 0 = asli
        tebak = 1 if h["label"] == "sintetis" else 0
        hasil.append([r["nama"], r["kelas"], r["sumber"] or "(kosong)", benar_label, tebak, h["skor_sintetis"]])
        if i % 50 == 0:
            print(f"  {i}/{len(baris)}")

    tn = sum(1 for x in hasil if x[3] == 0 and x[4] == 0)
    fp = sum(1 for x in hasil if x[3] == 0 and x[4] == 1)
    fn = sum(1 for x in hasil if x[3] == 1 and x[4] == 0)
    tp = sum(1 for x in hasil if x[3] == 1 and x[4] == 1)
    n = len(hasil)
    print("\n" + "=" * 70)
    print(f"File diuji: {n}   gagal: {gagal}   median waktu: {statistics.median(waktu):.2f} dtk")
    print(f"Website : TN {tn}  FP {fp}  FN {fn}  TP {tp}  akurasi {100 * (tn + tp) / n:.1f}%")
    print("Jupyter : TN 296  FP 57  FN 55  TP 370  akurasi 85.6%  (semua 778 file)")

    print(f"\n{'sumber':18} {'kelas':6} {'jumlah':>7} {'benar':>6} {'akurasi':>8}")
    kelompok = {}
    for x in hasil:
        kelompok.setdefault((x[2], x[1]), []).append(x[3] == x[4])
    for (sumber, kelas), v in sorted(kelompok.items()):
        print(f"{sumber:18} {kelas:6} {len(v):7} {sum(v):6} {100 * sum(v) / len(v):7.1f}%")

    keluar = AKAR / "results" / "uji_lokal"
    keluar.mkdir(parents=True, exist_ok=True)
    with open(keluar / "hasil_data_778.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["nama", "kelas", "sumber", "label_benar", "tebakan", "skor_sintetis"])
        w.writerows(hasil)
    print(f"\nDetail tersimpan di {keluar / 'hasil_data_778.csv'}")


if __name__ == "__main__":
    main()