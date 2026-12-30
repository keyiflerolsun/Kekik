# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

# Kök yalnız çekirdek bağımlılıkla (rich) çalışan yardımcıları yükler. Ek bağımlılık isteyen modüller kendi yoluyla içe aktarılır
# (Kekik.cache, Kekik.Sifreleme …; bağımlılıkları KULLANIM.md'deki eklerde): kök içe aktarılınca kurulu olmayan
# paket aranmaz.
from Kekik.slugify         import slugify
from Kekik.unicode_tr      import unicode_tr
from Kekik.okunabilir_byte import okunabilir_byte
from Kekik.zaman_donustur  import zaman_donustur
from Kekik.same_day        import next_same_day
