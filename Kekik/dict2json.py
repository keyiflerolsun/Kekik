# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from pathlib import Path
import json

def dict2json(sozluk: dict, liste_key: str, dosya_adi: str) -> bool:
    """
    Verilen `sözlük` tipli veriyi ilgili `anahtar`a göre `hedef dosya`ya yazar.

    Parametreler
    ------------
        >>> sozluk    (dict) # Yazılması İstenen Veri
        >>> liste_key (str)  # Sıralanması İstenen Anahtar
        >>> dosya_adi (str)  # Yazılması İstenen Json Dosya Yolu

    Kullanım
    --------
    ```
    dict2json(
        sozluk = {
            'id'            : 1,
            'kullanici_adi' : "@keyiflerolsun",
            'ad_soyad'      : "Ömer Faruk Sancak"
        },
        liste_key = "kullanici_id",
        dosya_adi = "kullanicilar.json"
    )
    ```

    Dönüt
    -----
        >>> bool
    """
    yol     = Path(dosya_adi)
    veriler = json.loads(yol.read_text(encoding="utf-8")) if yol.is_file() else []
    if any(kisi[liste_key] == sozluk[liste_key] for kisi in veriler):
        return False

    # Metin dosya açılmadan önce hazırlanır: JSON'a çevrilemeyen değerde eski kayıtlar silinmez
    metin = json.dumps(sorted([*veriler, sozluk], key=lambda kisi: kisi[liste_key]), indent=2, ensure_ascii=False)
    yol.write_text(metin, encoding="utf-8")

    return True
