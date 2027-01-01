# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Bota gelen olayların günlüğü: terminalde tek satır, LOG_ID'de bir ileti ve medyanın aslı."""

from telethon            import events
from Kekik.konsol        import konsol
from Kekik.konsol.gunluk import duration_text
from .girdi              import ILETILEN, SIMGELER, iletilen_kaynak, medya_metni, olay_metni
from .gorunum            import olay_satiri
from .konum              import konum_adresi
from .uye                import arama_mi, kullanici_bilgi, mansiyon, sohbet_adi
from collections         import deque
from contextlib          import suppress
from functools           import partial
from time                import monotonic
import asyncio

METIN_SINIRI  = 3500  # Telegram iletisi en çok 4096 karakterdir; kalanı kişi, sohbet ve kaynak satırlarına yeter.
ARAMA_BEKLEME = 5  # Satır içi arama her tuşta gelir; üye bu kadar saniye durunca yazdığı son hâli LOG_ID'ye gider.
SONUC_BEKLEME = 20  # Eklenti bu sürede sonuç bildirmezse aramanın satırı sonuçsuz yazılır.


class Gunluk:
    """`Bot`'un günlüğü. Her kayıt ya hemen terminale ya da arka plan görevine gider; hiçbiri üyenin yanıtını bekletmez."""

    def __init__(self, girdi_gunlugu: bool, sonuc_gunlugu: bool = False):
        self._girdi     = girdi_gunlugu
        self._sonuclu   = sonuc_gunlugu
        self._sonuclar  = {}  # (sohbet, olay) → eklentinin bildireceği sonucu bekleyen arama
        self._yazilan   = deque(maxlen=512)  # son mesajlar ve albümler: aynı mesajı eklenti de yollarsa ikinci kayıt olmaz
        self._gunlukler = set()  # süren kayıtlar; başvurusu tutulmayan görev yarıda silinebilir
        self._aramalar  = {}  # üye → yazmayı bırakmasını bekleyen arama kaydı
        self._kapaniyor = asyncio.Event()

    def _girdileri_bagla(self) -> None:
        """Eklentilerden önce bağlanır: uzun süren ya da düşen eklenti kaydı geciktirmez."""
        if self._girdi:
            for olay in (events.NewMessage, events.MessageEdited):
                self.client.add_event_handler(self.log_yolla, olay(incoming=True, func=self._girdi_mi))

    def _girdi_mi(self, event) -> bool:
        """Üyenin özelden yolladığı mesaj. Botun kendi satır içi sonucu girdi değildir, sorgusu zaten yazılmıştır. Düzenlemede ilerleyen canlı
        konum (saniyeler arayla gelir) ve metni değiştirmeyen iç güncelleme (tepki gibi) yazılmaz."""
        mesaj = event.message
        if not event.is_private or str(mesaj.via_bot_id) == self.ayar.bot_token.split(":")[0]:
            return False

        return not (isinstance(event, events.MessageEdited.Event) and (mesaj.edit_hide or mesaj.geo))

    def _ilk_mi(self, *anahtar) -> bool:
        if anahtar in self._yazilan:
            return False

        self._yazilan.append(anahtar)

        return True

    def _arkada(self, kayit) -> asyncio.Task:
        gorev = asyncio.create_task(kayit)
        self._gunlukler.add(gorev)
        gorev.add_done_callback(self._gunlukler.discard)

        return gorev

    async def log_yolla(self, event) -> None:
        """Olayı konsola ve LOG_ID'ye yazar, gönderen insan ise üye tablosuna işler; medyanın aslı da LOG_ID'ye iletilir. Inline sorgu her
        tuşta gelir: konsola hepsi, LOG_ID'ye yalnız son hâli yazılır, üye tablosuna işlenmez; boş sorgu (kutunun açılması) yazılmaz.
        LOG_ID iletisi arka planda gider, üyenin yanıtı onu beklemez; konumun adresi dışarıdan sorulduğu için konumda bütün kayıt arka
        plandadır."""
        mesaj = getattr(event, "message", None) if isinstance(event, events.NewMessage.Event) else None
        if isinstance(event, events.InlineQuery.Event) and not event.text.strip():
            return

        if self._girdi and mesaj and not self._ilk_mi(event.chat_id, mesaj.id, mesaj.edit_date):
            return

        if mesaj and mesaj.geo:
            self._arkada(self._konumu_yaz(event, mesaj, self._sonucu_bekle(event)))  # adres geç gelir, eklenti sonucu ondan önce bildirebilir
        elif ileti := await self._yaz(event, olay_metni(event), mesaj):
            if isinstance(event, events.InlineQuery.Event):
                self._aramayi_beklet(event, *ileti)
            else:
                self._arkada(self._gunluge_ilet(event.client, *ileti))

    def _aramayi_beklet(self, event, *ileti) -> None:
        """Üyenin yeni sorgusu bekleyen öncekinin yerine geçer. Sonuçların devamı (`offset`) yeni arama değildir."""
        if event.offset:
            return

        if onceki := self._aramalar.get(event.sender_id):
            onceki.cancel()

        self._aramalar[event.sender_id] = self._arkada(self._aramayi_ilet(event, *ileti))

    async def _aramayi_ilet(self, event, *ileti) -> None:
        with suppress(TimeoutError):
            async with asyncio.timeout(ARAMA_BEKLEME):
                await self._kapaniyor.wait()

        del self._aramalar[event.sender_id]
        await self._gunluge_ilet(event.client, *ileti)

    async def _konumu_yaz(self, event, mesaj, arama: tuple | None) -> None:
        adres = await konum_adresi(mesaj.geo.lat, mesaj.geo.long) if hasattr(mesaj.geo, "lat") else None
        # Ayrı görev açılmaz: kapanış yalnız o an süren kayıtları bekler.
        if ileti := await self._yaz(event, " · ".join(filter(None, (olay_metni(event), adres and str(adres)))), mesaj, arama):
            await self._gunluge_ilet(event.client, *ileti)

    async def _yaz(self, event, metin: str, mesaj, arama: tuple | None = None) -> tuple | None:
        """Üye tablosu ve konsol; LOG_ID'ye gidecek ileti ile aslı iletilecek mesajı döner."""
        inline                          = isinstance(event, events.InlineQuery.Event)
        uye_id, uye_nick, uye_adi, kisi = await kullanici_bilgi(event)
        sohbet                          = await sohbet_adi(event)

        if not inline and kisi is not None and not getattr(kisi, "bot", False) and not getattr(kisi, "is_self", False):
            try:
                await self.db.ekle(uye_id, uye_nick, uye_adi)
            except Exception as hata:
                konsol.log("Üye kaydedilemedi", {"id" : str(uye_id)}, "uyari", error=hata)

        kisi_adi = uye_nick or uye_adi
        kaynak   = iletilen_kaynak(mesaj)
        satir    = f"{ILETILEN} {kaynak} · {metin}" if kaynak else metin
        gorunum  = olay_satiri(sohbet, uye_id, kisi_adi, satir)
        yaz      = partial(konsol.log, satir)
        alanlar  = {"kişi" : kisi_adi, "id" : str(uye_id), "sohbet" : sohbet}
        if event.text.strip() if inline else mesaj is not None and arama_mi(event):
            arama = self._sonucu_bekle(event)

        if arama:
            self._arkada(self._sonucla_yaz((event.chat_id, event.id), *arama, yaz, alanlar, gorunum))
        else:
            yaz(alanlar, prepared=gorunum)

        if not self.ayar.log_id:
            return None

        medya = mesaj if medya_metni(mesaj) else None
        # Albüm mesaj mesaj gelir: terminalde her parça bir satır, LOG_ID'de tek ileti ve parçaların aslı (Telegram gruba dakikada ~20 ileti alır).
        if self._girdi and medya and medya.grouped_id and not self._ilk_mi("albüm", medya.grouped_id):
            return None, medya

        # Etiket yerine tek simge: hepsi aynı genişlikte olduğundan değerler alt alta hizalı başlar.
        simge, _, icerik = metin.partition(" ")
        if simge not in SIMGELER:
            simge, icerik = "📝", metin

        if len(icerik) > METIN_SINIRI:  # Sığmayan yazının tamamı, mesajın aslı iletilerek gider.
            icerik, medya = f"{icerik[:METIN_SINIRI]}…", mesaj

        nereden = f"\n{ILETILEN} {kaynak}" if kaynak else ""

        return f"👤 {mansiyon(kisi) if kisi else uye_adi}\n🆔 `{uye_id}`\n{sohbet}{nereden}\n{simge} `{icerik}`", medya

    def _sonucu_bekle(self, event) -> tuple | None:
        """(bildirilecek sonuç, aramanın başı); `sonuc_gunlugu` kapalıysa None."""
        if not self._sonuclu:
            return None

        bekleyen = self._sonuclar[event.chat_id, event.id] = asyncio.get_running_loop().create_future()

        return bekleyen, monotonic()

    def sonuc(self, event, sayi: int) -> None:
        """Aramada ya da gönderilen konumda bulunan sonuç sayısı; `sonuc_gunlugu` açıksa konsol satırına geçen süreyle birlikte yazılır.
        Bildirilmezse satır işleyiciler bitince sonuçsuz yazılır."""
        self.stats.results(sayi)
        if bekleyen := self._sonuclar.pop((event.chat_id, event.id), None):
            bekleyen.set_result((sayi, monotonic()))

    def _sonucsuzu_bagla(self) -> None:
        """Eklentilerden sonra bağlanır: Telethon işleyicileri sırayla bitirir, buraya dek bildirilmeyen sonuç artık gelmez."""
        if self._sonuclu:
            for olay in (events.NewMessage, events.MessageEdited, events.InlineQuery):
                self.client.add_event_handler(self._sonucsuz, olay(func=lambda event: (event.chat_id, event.id) in self._sonuclar))

    async def _sonucsuz(self, event) -> None:
        self.sonuc(event, None)

    async def _sonucla_yaz(self, kimlik: tuple, bekleyen: asyncio.Future, basla: float, yaz, alanlar: dict, gorunum) -> None:
        kapanis = asyncio.create_task(self._kapaniyor.wait())
        await asyncio.wait((bekleyen, kapanis), timeout=SONUC_BEKLEME, return_when=asyncio.FIRST_COMPLETED)
        kapanis.cancel()
        if self._sonuclar.get(kimlik) is bekleyen:  # düzenlenen mesaj aynı kimlikle yeni arama açar
            del self._sonuclar[kimlik]

        sayi, bitis = bekleyen.result() if bekleyen.done() else (None, None)
        olcum       = None
        if sayi is not None:
            sure     = bitis - basla
            alanlar |= {"sonuç" : sayi, "süre_sn" : round(sure, 3)}
            olcum    = f"{sayi} sonuç · {duration_text(sure)}"

        yaz(alanlar, prepared=gorunum, note=olcum)

    async def _gunluge_ilet(self, istemci, metin: str | None, medya=None, kanal: int | None = None) -> None:
        """LOG_ID iletisi (ya da `kanal`a) ve medyalı mesajın aslı."""
        kanal = kanal or self.ayar.log_id
        try:
            if metin:
                await istemci.send_message(kanal, metin)

            if medya:
                await istemci.forward_messages(kanal, medya)
        except Exception as hata:
            konsol.log("Günlük iletisi gönderilemedi", level="uyari", error=hata)
