import csv
import getpass
import time

import requests

BASE = "http://127.0.0.1:8000"   # pakai 127.0.0.1, bukan localhost
TIMEOUT = 120                     # lebih dari 120 dtk dihitung GAGAL
FILE_AUDIO = "voice/data_uji/ELF002.mp3"

# 5 pertanyaan berbeda untuk chatbot (RT1..RT5)
CHAT = [
    "Apa itu phishing?",
    "Bagaimana cara mengenali email penipuan?",
    "Apa itu malware dan cara mencegahnya?",
    "Apa bedanya virus dan ransomware?",
    "Bagaimana cara membuat password yang kuat?",
]

# 5 URL BERBEDA (hasil URL disimpan 1 jam, jadi tidak boleh diulang)
URL5 = [
    "https://www.google.com",
    "https://github.com",
    "https://www.wikipedia.org",
    "https://www.tokopedia.com",
    "https://www.detik.com",
]


def ukur(aksi):
    mulai = time.perf_counter()
    try:
        r = aksi()
        ok = r.status_code == 200
    except requests.RequestException:
        ok = False
    return (time.perf_counter() - mulai) * 1000, ok


def kirim_audio(endpoint):
    with open(FILE_AUDIO, "rb") as f:
        return requests.post(f"{BASE}{endpoint}",
                             files={"file": ("uji.mp3", f, "audio/mpeg")},
                             timeout=TIMEOUT)


def jalankan(nama, daftar_aksi, tabel):
    waktu = []
    sel = []
    for aksi in daftar_aksi:
        ms, ok = ukur(aksi)
        if ok:
            waktu.append(ms)
            sel.append(f"{ms/1000:.2f}")
        else:
            sel.append("GAGAL")
    rata = sum(waktu) / len(waktu) if waktu else 0
    print(f"{nama:34} " + " ".join(f"{s:>7}" for s in sel) + f" | rata-rata {rata/1000:6.2f} dtk ({len(waktu)}/{len(daftar_aksi)} berhasil)")
    tabel.append([nama] + sel + [round(rata, 1), len(waktu)])


tabel = []
print(f"{'Aksi':34} " + " ".join(f"{'RT'+str(i):>7}" for i in range(1, 6)) + "   (satuan: detik)")
print("-" * 110)

# 0. Health check (pembanding: harusnya sangat cepat)
jalankan("Health check", [lambda: requests.get(f"{BASE}/", timeout=TIMEOUT)] * 5, tabel)

# 1. Login (opsional, kosongkan email kalau mau dilewati)
email = input("Email akun uji (kosongkan untuk lewati login): ").strip()
if email:
    password = getpass.getpass("Password (tidak ditampilkan): ")
    jalankan("Login",
             [lambda: requests.post(f"{BASE}/auth/login", json={"email": email, "password": password}, timeout=TIMEOUT)] * 5,
             tabel)

# 2. Chatbot
jalankan("Proses chat dengan chatbot",
         [lambda p=p: requests.post(f"{BASE}/chat", json={"message": p, "chat_history": []}, timeout=TIMEOUT) for p in CHAT],
         tabel)

# 3. Verifikasi Link
jalankan("Verifikasi Link",
         [lambda u=u: requests.post(f"{BASE}/verify-link", json={"url": u}, timeout=TIMEOUT) for u in URL5],
         tabel)

# 4. Deteksi suara: panggilan pemanasan dulu (memuat model), dicatat terpisah
ms, ok = ukur(lambda: kirim_audio("/voice/check"))
print(f"\n[Pemanasan] muat model suara pertama kali: {ms/1000:.2f} dtk ({'OK' if ok else 'GAGAL'}) -> dicatat terpisah\n")
jalankan("Deteksi suara (/voice/check)", [lambda: kirim_audio("/voice/check")] * 5, tabel)

# 5. Analisis rekaman lengkap
jalankan("Analisis rekaman (/voice/analyze)", [lambda: kirim_audio("/voice/analyze")] * 5, tabel)

with open("hasil_uji_respons.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["aksi", "RT1", "RT2", "RT3", "RT4", "RT5", "rata_rata_ms", "berhasil"])
    w.writerows(tabel)
print("\nTersimpan di hasil_uji_respons.csv")