# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Telethon botlarının ortak iskeleti: AYAR.yml okuması, istemci ve eklenti yükleme, üye veritabanı (TinyDB ya da MongoDB, aynı
şema), olay günlüğü, yetki ve zorunlu kanal denetimi. Komutlar botun `Robot/Plugins` klasöründedir."""

from .ayar     import Ayar
from .gorunum  import olay_satiri
from .uye      import tam_ad, duz_metin, nick_ver, mansiyon, kullanici_bilgi, sohbet_adi, kanal_uyesi_mi, arama_mi, dilimleyici, sayfa, link_butonlari, data_buttons
from .veri     import UyeDB, TinyUyeDB, MongoUyeDB, AtomikJSON, dosya_yaz
from .konum    import Adres, konum_adresi
from .sohbet   import dinle, dinleniyor_mu, dinleme_iptal
from .transfer import fast_download, fast_upload
from .bot      import Bot, HATA_KARTI
