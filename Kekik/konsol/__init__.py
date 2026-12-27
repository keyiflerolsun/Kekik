# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Olay günlüğü: terminal, konsol.log ve konsol.jsonl'a tek yoldan yazım (`konsol.log`). İçe aktarılınca yakalanmayan istisna için
`sys.excepthook` kurulur; sinyallere dokunulmaz. Paket kökü (Kekik) bu modülü içe aktarmaz: yalnız isteyen uygulama yükler."""

from .sayi   import SEPARATORS, thousands
from .gunluk import request_text, record
from .konsol import konsol, Konsol, LEVELS, KutuphaneKaydi, failure, hata_yakala
from .sure   import Sureler
