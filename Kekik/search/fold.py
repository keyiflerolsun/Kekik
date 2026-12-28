# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from unicodedata import combining, normalize
import re

WORD   = re.compile(r"[^\W_]+")
QUOTES = str.maketrans("’‘", "''")  # telefon klavyesi kesmeyi kıvrık yazar


def fold(text: str) -> str:
    """İşaretsiz küçük harf ("Işık Âlemi" → "isik alemi"); boşluk ve noktalama kalır, kıvrık kesme düzleşir."""
    return "".join(char for char in normalize("NFKD", text.translate(QUOTES).replace("ı", "i")).lower() if not combining(char))


def lower(text: str) -> str:
    """Türkçe küçük harf ("IŞIK İzi" → "ışık izi"); işaretler kalır, kıvrık kesme düzleşir."""
    return normalize("NFC", text).translate(QUOTES).replace("İ", "i").replace("I", "ı").lower()


def words(text: str) -> list[str]:
    """Noktalamasız sözcükler; kesme sözcüğü bölmez ("Ali'nin evi" → "Alinin", "evi")."""
    return WORD.findall(re.sub("['’‘]", "", text))
