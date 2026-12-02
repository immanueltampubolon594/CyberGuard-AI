"""
Uji model BARU (authenticity_ft.py, kode tim) pada data uji kita: voice/data_uji/label_uji.csv.
Menghitung per sumber: berapa yang benar, berapa suara sintetis LOLOS (dianggap asli),
dan berapa suara asli DITOLAK (dianggap sintetis). Tidak mengubah file apa pun.

Cara pakai (dari folder backend, venv aktif, PowerShell):
  python voice\\scripts\\uji_model_baru.py
  python voice\\scripts\\uji_model_baru.py --maks 10     (paling banyak 10 file per sumber)

Hasil: tabel di layar + voice\\results\\uji_lokal\\hasil_model_baru.csv
"""

import argparse
import csv
import statistics
import sys
import time
from collections import defaultdict
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent          # backend/voice
sys.path.insert(0, str(AKAR / "src"))

from authenticity_ft import PendeteksiKeaslian  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description="Uji model baru pada label_uji.csv")
    ap.add_argument("--maks", type=int, default=0, help="batas file per sumber (0 = semua)")
    ap.add_argument("--label", default=str(AKAR / "data_uji" / "label_uji.csv"))
    a = ap.parse_args()

    per_sumber = defaultdict(list)
    with open(a.label, encoding="utf-8-sig") as f:
        for b in csv.DictReader(f):
            p = Path(b["path"])
            jenis = b["jenis_suara"].strip().lower()
            if jenis in ("asli", "sintetis") and p.is_file():
                per_sumber[(b["sumber"], jenis)].append(p)
    if not per_sumber:
        sys.exit("Tidak ada file yang ditemukan. Periksa kolom path di label_uji.csv.")

    print("Memuat model baru...")
    model = PendeteksiKeaslian(folder_model=AKAR / "models")
    print(f"Model termuat. Ambang skor sintetis: {model.ambang:.4f}\n")

    baris = []   # (sumber, jawaban benar, file, skor sintetis, label model, benar?, detik)
    for (sumber, benar), files in per_sumber.items():
        if a.maks:
            files = files[:a.maks]
        for p in files:
            mulai = time.perf_counter()
            try:
                h = model.periksa(p)
            except Exception as e:
                print(f"GAGAL     {sumber:<17} {p.name}: {type(e).__name__}: {e}")
                continue
            detik = time.perf_counter() - mulai
            skor_sin = h.get("skor_sintetis", 1 - h["skor_asli"])
            cocok = h["label"] == benar
            baris.append((sumber, benar, p.name, round(skor_sin, 4), h["label"], cocok, round(detik, 2)))
            print(f"{benar:<9} {sumber:<17} skor sintetis={skor_sin:.4f} -> {h['label']:<9} "
                  f"{'BENAR' if cocok else 'SALAH'}  {p.name}")

    print("\n" + "=" * 92)
    print(f"{'Sumber':<18}{'jawaban':<10}{'n':>4}{'benar':>9}{'sintetis lolos':>16}"
          f"{'asli ditolak':>14}{'median skor sintetis':>21}")
    for (sumber, benar) in per_sumber:
        d = [b for b in baris if b[0] == sumber and b[1] == benar]
        if not d:
            continue
        ok = sum(b[5] for b in d)
        lolos = sum(1 for b in d if benar == "sintetis" and b[4] == "asli")
        tolak = sum(1 for b in d if benar == "asli" and b[4] == "sintetis")
        median = statistics.median([b[3] for b in d])
        print(f"{sumber:<18}{benar:<10}{len(d):>4}{ok:>6}/{len(d):<3}{lolos:>16}{tolak:>14}{median:>21.4f}")

    if baris:
        ok = sum(b[5] for b in baris)
        print(f"\nTotal benar: {ok}/{len(baris)} ({ok / len(baris):.1%})")
        print(f"Median waktu per file: {statistics.median([b[6] for b in baris]):.2f} detik")

    keluar = AKAR / "results" / "uji_lokal" / "hasil_model_baru.csv"
    keluar.parent.mkdir(parents=True, exist_ok=True)
    with open(keluar, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sumber", "jawaban_benar", "file", "skor_sintetis", "label_model", "benar", "detik"])
        w.writerows(baris)
    print(f"Tersimpan: {keluar}")


if __name__ == "__main__":
    main()
