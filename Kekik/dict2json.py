# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import os, json

def dict2json(sozluk:dict, liste_key:str, dosya_adi:str) -> bool:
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
    veriler = []
    if os.path.isfile(dosya_adi):
        with open(dosya_adi, encoding="utf-8") as gelen_json:
            veriler = json.load(gelen_json)

        if sozluk[liste_key] in [kisi[liste_key] for kisi in veriler]:
            return False

    essiz = [dict(ogeler) for ogeler in {tuple(kisi.items()) for kisi in [*veriler, sozluk]}]
    # Metin dosya açılmadan önce hazırlanır: JSON'a çevrilemeyen değerde eski kayıtlar silinmez
    metin = json.dumps(sorted(essiz, key=lambda kisi: kisi[liste_key]), indent=2, ensure_ascii=False)
    with open(dosya_adi, mode="w", encoding="utf-8") as dosya:
        dosya.write(metin)

    return True
