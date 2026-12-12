# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Telethon botlarının ortak iskeleti: AYAR.yml okuması, istemci ve eklenti yükleme, üye veritabanı (TinyDB ya da MongoDB, aynı
şema), olay günlüğü, yetki ve zorunlu kanal denetimi. Komutlar botun `Robot/Plugins` klasöründedir."""

from .ayar import Ayar
from .uye  import tam_ad, nick_ver, mansiyon, kullanici_bilgi, dilimleyici, link_butonlari
from .veri import UyeDB, TinyUyeDB, MongoUyeDB
from .bot  import Bot
