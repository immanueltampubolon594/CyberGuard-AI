import sys
from pathlib import Path

AKAR_VOICE = Path("voice")  # karena terminal posisi di folder backend
FILE_AUDIO = r"C:\FOLDER SEMESTER IT DEL\SEMESTER 5\TA 1\PRAKTIKUM\Dataset Audio\data_uji_778\palsu\palsu_1207.wav"

sys.path.insert(0, str(AKAR_VOICE / "src"))
from authenticity_ft import PendeteksiKeaslian

pendeteksi = PendeteksiKeaslian(folder_model=AKAR_VOICE / "models")
hasil = pendeteksi.periksa(FILE_AUDIO)

print("Hasil deteksi untuk:", FILE_AUDIO)
for k, v in hasil.items():
    print(f"  {k}: {v}")