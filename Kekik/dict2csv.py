# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from csv     import DictWriter
from pathlib import Path

def dict2csv(dosya_adi: str, veriler: list[dict]) -> bool:
    """Sözlükleri CSV'ye yazar; başlıklar ilk sözlüğün anahtarlarıdır. Klasör yoksa açılır, veri yoksa dosya boş kalır."""
    yol = Path(dosya_adi)
    yol.parent.mkdir(parents=True, exist_ok=True)

    with yol.open("w", encoding="utf-8", newline="") as dosya:
        if veriler:
            csv = DictWriter(dosya, fieldnames=veriler[0].keys(), lineterminator="\n")
            csv.writeheader()
            csv.writerows(veriler)

    return True
