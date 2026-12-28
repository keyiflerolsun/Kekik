# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from pathlib import Path

def satir_ekle(dosya_adi: str, eklenecek_metin: str) -> None:
    """İstenen dosyanın sonuna verilen metni satır olarak ekler; klasör yoksa açılır."""
    satirlar_ekle(dosya_adi, [eklenecek_metin])

def satirlar_ekle(dosya_adi: str, eklenecek_metinler: list[str]) -> None:
    """İstenen dosyanın sonuna verilen listeyi satır satır ekler; klasör yoksa açılır."""
    yol = Path(dosya_adi)
    yol.parent.mkdir(parents=True, exist_ok=True)

    with yol.open("a+b") as dosya:
        # Dolu dosyanın son satırı kapanmamışsa önce o kapanır
        if eklenecek_metinler and dosya.tell():
            dosya.seek(-1, 2)
            if dosya.read(1) != b"\n":
                dosya.write(b"\n")

        dosya.write("\n".join(eklenecek_metinler).encode("utf-8"))

def satir_sil(dosya: str, metin: str) -> None:
    """Metnin geçtiği satırları ve boş satırları dosyadan siler."""
    yol      = Path(dosya)
    satirlar = yol.read_text(encoding="utf-8").splitlines(keepends=True)
    yol.write_text("".join(satir for satir in satirlar if metin not in satir and satir != "\n"), encoding="utf-8")
