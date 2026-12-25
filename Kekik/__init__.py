# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

# Kök yalnız çekirdek bağımlılıkla (rich) çalışan yardımcıları yükler. Ek bağımlılık isteyen modüller kendi yoluyla içe aktarılır
# (Kekik.Domain2IP, Kekik.cache, Kekik.Sifreleme …; bağımlılıkları KULLANIM.md'deki eklerde): kök içe aktarılınca kurulu olmayan
# paket aranmaz.
from Kekik.slugify         import slugify
from Kekik.unicode_tr      import unicode_tr
from Kekik.link_islemleri  import link_ayikla, youtube_link_mi
from Kekik.okunabilir_byte import okunabilir_byte
from Kekik.zaman_donustur  import sure2saniye, zaman_donustur
from Kekik.dict2json       import dict2json
from Kekik.txt_fetis       import satir_ekle, satirlar_ekle, satir_sil
from Kekik.csv2dict        import csv2dict
from Kekik.dict2csv        import dict2csv
from Kekik.dosya2set       import dosya2set
from Kekik.Nesne           import Nesne
from Kekik.terminal_baslik import terminal_baslik
