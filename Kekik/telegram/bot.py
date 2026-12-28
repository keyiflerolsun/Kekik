# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from telethon            import TelegramClient, Button, events
from telethon.sessions   import StringSession
from Kekik.konsol        import konsol
from Kekik.konsol.gunluk import GOLD
from .ayar               import Ayar, kullanici_adi
from .bekci              import takilma_bekcisi
from .gorunum            import acilis
from .gunluk             import Gunluk
from .iletim             import Iletim
from .komut              import Komutlar
from .uye                import kanal_uyesi_mi, nick_ver
from .veri               import UyeDB, TinyUyeDB, MongoUyeDB
from contextlib          import suppress
from pathlib             import Path
import asyncio, importlib, inspect, platform, signal, telethon, uvloop

HATA_KARTI      = "⚠️ Bir sorun oluştu. Birkaç dakika sonra yeniden deneyin."
# Kapanışta en çok beklenen süre (sn): önce kanca, sonra günlük iletileri. İkisi Docker'ın 10 saniyelik kapanış süresine sığar.
KAPANIS_BEKLEME = 4
GUNLUK_BEKLEME  = 4


class Bot(Komutlar, Gunluk, Iletim):
    """Bir Telegram botu: ayar, istemci, üye veritabanı ve eklentiler. Botun `Robot/__init__.py`'si `bot = Bot()` kurar,
    eklentiler `from Robot import bot` ile alır; `basla.py` yalnız `bot.calistir()` çağırır.

    `ad` botun Telegram kullanıcı adıdır: verilmezse açılışta Bot API `getMe` ile token'dan okunur (oturum dosyası açılmadan önce
    gerekir). Dosyalar bu adla: oturum `@<ad>.session`, üye tablosu `@<ad>_DB.json` ya da Mongo'da `<ad>` koleksiyonu. `tablo` TinyDB
    tablosu, eski sınıf adı (varsayılan `<ad>DB`). `db` verilirse üye tablosu yerine o kullanılır (kendi tablosu olan bot).

    `tanimsiz_yanit` açıksa özel sohbette karşılığı olmayan komuta yol gösterilir (`_tanimsiz_komut`).

    `girdi_gunlugu` açıksa üyenin özelden yolladığı her şey (yazı, fotoğraf, ses, konum …) eklentisi olmasa da günlüğe yazılır (`Gunluk`).
    Üyeden parola gibi gizli yanıt isteyen bot açmaz. Userbot'ta açılamaz: gelen mesajlar hesabın özel yazışmasıdır.

    `sonuc_gunlugu` açıksa aramanın konsol satırı eklentinin `bot.sonuc(event, sayi)` bildirimini bekler, sonuç sayısı ve süreyle yazılır.

    AYAR.yml'de `BOT_TOKEN` yerine `STRING_SESSION` varsa userbot (kişi hesabı) kurulur: oturum dosyası yoktur, `ad` verilmezse
    girişte hesabın kullanıcı adından (yoksa id'sinden) alınır; üye tablosu da o an açılır."""

    def __init__(
        self,
        ad             : str | None   = None,
        ayar           : str | Path   = "AYAR.yml",
        eklentiler     : str | Path   = "Robot/Plugins",
        tablo          : str | None   = None,
        db             : UyeDB | None = None,
        tanimsiz_yanit : bool         = False,
        girdi_gunlugu  : bool         = False,
        sonuc_gunlugu  : bool         = False
    ):
        self.ayar        = Ayar.oku(ayar)
        if girdi_gunlugu and not self.ayar.bot_token:
            raise ValueError("girdi_gunlugu userbot'ta açılmaz: gelen mesajlar hesabın özel yazışmasıdır")

        self.ad          = ad or (kullanici_adi(self.ayar.bot_token) if self.ayar.bot_token else None)
        self.tablo       = tablo or (f"{self.ad}DB" if self.ad else None)
        self.eklentiler  = Path(eklentiler)
        oturum           = StringSession(self.ayar.string_session) if self.ayar.string_session else f"@{self.ad}"
        # Varsayılan beş denemeden sonra istemci kapanır: 5 dakikalık kopuşta süreç 2. dakikada düşüyor, ağ gelene dek her 10 sn'de yeniden açılıyordu
        self.client      = TelegramClient(oturum, self.ayar.api_id, self.ayar.api_hash, connection_retries=None)
        self.db          = db or (self._uye_db() if self.ad else None)
        self._tanimsiz   = tanimsiz_yanit
        self._baslayinca = []
        self._kapaninca  = []
        self._gorseller  = {}
        Gunluk.__init__(self, girdi_gunlugu, sonuc_gunlugu)

    def _uye_db(self) -> UyeDB:
        if self.ayar.mongo_db:
            return MongoUyeDB(self.ayar.mongo_db, self.ad)

        return TinyUyeDB(f"@{self.ad}_DB.json", self.tablo)

    # ---- eklentiler

    def eklenti_dosyalari(self) -> list[Path]:
        return sorted(dosya for dosya in self.eklentiler.rglob("*.py") if not dosya.name.startswith("__"))

    def yukle(self) -> None:
        """`@events.register` ile işaretli eklenti işleyicilerini istemciye bağlar. Modül adı çalışma dizinine
        göredir (botun kökünden `python basla.py`)."""
        self._girdileri_bagla()
        for dosya in self.eklenti_dosyalari():
            modul = importlib.import_module(".".join(dosya.with_suffix("").parts))
            for _, obje in inspect.getmembers(modul, inspect.isfunction):
                if events._get_handlers(obje):
                    self.client.add_event_handler(obje)

        if self._tanimsiz:
            self.client.add_event_handler(self._tanimsiz_komut, events.NewMessage(incoming=True, func=self.tanimsiz_mi))

        self._sonucsuzu_bagla()

    def baslayinca(self, kanca):
        """İstemci bağlandıktan sonra bir kez beklenen eşzamansız kanca (zamanlayıcı kurma gibi); dekoratör olarak da kullanılır."""
        self._baslayinca.append(kanca)
        return kanca

    def kapaninca(self, kanca, bekleme: float = KAPANIS_BEKLEME):
        """Kapanırken, Telegram bağlantısı açıkken beklenen eşzamansız kanca (süren işi bitirme, bağlantı kapatma); Ctrl+C ve SIGTERM'de
        de koşar. Hata veren ya da `bekleme` saniyede bitmeyen kanca kapanışı durdurmaz."""
        self._kapaninca.append((kanca, bekleme))
        return kanca

    def calistir(self) -> None:
        """Ctrl+C ve SIGTERM (docker stop) istemciyi kapatır, iz yığını basılmaz."""
        self.yukle()
        with suppress(KeyboardInterrupt):
            asyncio.run(self._calis(), loop_factory=uvloop.new_event_loop)

        konsol.log(f"@{self.ad} kapandı", level="uyari")

    async def _calis(self) -> None:
        # Kapanışı da bekler; görevi asyncio.run bitirir. Başvurusu tutulmayan görev yarıda silinebilir.
        self._bekci   = asyncio.create_task(takilma_bekcisi())
        self._kapanis = None
        for sinyal in (signal.SIGTERM, signal.SIGINT):
            asyncio.get_running_loop().add_signal_handler(sinyal, self._kapan)

        try:
            if self.ayar.string_session:
                # start() yetkisiz oturumda telefon sorar; kapta takılmak yerine açıkça düşer.
                await self.client.connect()
                if not await self.client.is_user_authorized():
                    raise RuntimeError("STRING_SESSION geçersiz ya da oturum kapatılmış")
            else:
                await self.client.start(bot_token=self.ayar.bot_token)

            ben                = await self.client.get_me()
            if self.ad is None:
                self.ad    = (nick_ver(ben) or str(ben.id)).removeprefix("@")
                self.tablo = self.tablo or f"{self.ad}DB"
                self.db    = self.db or self._uye_db()

            ozet = self._ozet(ben)
            konsol.log(f"@{self.ad} çalışıyor", ozet, prepared=acilis(self.ad, ozet), mark="🐦", color=GOLD)
            for kanca in self._baslayinca:
                await kanca()

            await self.client.run_until_disconnected()
        finally:
            await self._kapan()

    def _kapan(self) -> asyncio.Task:
        """Kapanışı başlatır; ikinci sinyal ve kopan bağlantı sürmekte olanı bekler, kancalar bir kez koşar."""
        if self._kapanis is None:
            self._kapanis = asyncio.create_task(self._kapat())

        return self._kapanis

    async def _kapat(self) -> None:
        for kanca, bekleme in self._kapaninca:
            try:
                async with asyncio.timeout(bekleme):
                    await kanca()
            except Exception as hata:
                konsol.log("Kapanış kancası düştü", {"kanca" : kanca.__name__, "hata" : f"{type(hata).__name__}: {hata}"}, "hata")

        await self._kopar()

    async def _kopar(self) -> None:
        """Bekleyen günlük iletilerini gönderip bağlantıyı kapatır; süresinde gitmeyen iletiden vazgeçilir."""
        self._kapaniyor.set()
        if self._gunlukler:
            _, kalan = await asyncio.wait(self._gunlukler, timeout=GUNLUK_BEKLEME)
            if kalan:
                konsol.log("Günlük iletileri gönderilemeden kapandı", {"kalan" : len(kalan)}, "uyari")
                for gorev in kalan:
                    gorev.cancel()

                await asyncio.wait(kalan)

        await self.client.disconnect()

    def _ozet(self, ben) -> dict:
        """Açılış olayının alanları (jsonl ve konsol.log dosyası)."""
        return {
            "id"         : str(ben.id),
            "python"     : platform.python_version(),
            "telethon"   : telethon.__version__,
            "veritabanı" : "MongoDB" if isinstance(self.db, MongoUyeDB) else "TinyDB" if isinstance(self.db, TinyUyeDB) else type(self.db).__name__,
            "eklentiler" : [str(dosya.relative_to(self.eklentiler).with_suffix("")) for dosya in self.eklenti_dosyalari()],
        }

    # ---- olay yardımcıları

    async def yetkili_mi(self, event, alert: bool = True) -> bool:
        """Yetkili değilse buton olayına uyarı gösterir."""
        if event.sender_id in self.ayar.yetkili:
            return True

        if hasattr(event, "answer"):
            with suppress(Exception):
                await event.answer("⛔️ Bu işlemi kullanma yetkiniz yok!", alert=alert)

        return False

    async def gorsel_yolla(self, event, gorsel: str | Path, metin: str, buttons=None) -> None:
        """Yerel görseli altyazısıyla (en çok 1024 karakter) yanıtlar. Dosya bir kez yüklenir, sonraki yanıtlar Telegram'daki kopyayı
        kullanır. Kopyanın süresi dolduysa dosya yeniden yüklenir, görsel hiç gönderilemezse metin düz mesaj olarak gider."""
        gorsel = str(gorsel)
        for kaynak in filter(None, (self._gorseller.pop(gorsel, None), gorsel)):
            try:
                mesaj = await event.reply(metin, file=kaynak, buttons=buttons)
            except Exception as hata:
                konsol.log("Görsel gönderilemedi", {"görsel" : gorsel, "hata" : f"{type(hata).__name__}: {hata}"}, "uyari")
            else:
                self._gorseller[gorsel] = mesaj.photo
                return

        await event.reply(metin, buttons=buttons, link_preview=False)

    async def hata_log(self, hata: Exception, hedef) -> None:
        """Hatayı konsola ve LOG_ID'ye yazar, hedef mesajı hata kartıyla günceller. Hatanın kendisini yalnız yetkili görür."""
        konsol.log("İşleyici hatası", {"tür" : type(hata).__name__, "hata" : str(hata)}, "hata")
        ayrinti = f"⚠️ **Hata Var !**\n\n🚨 `{type(hata).__name__}`\n\n🔖 __{hata}__"
        yetkili = hedef.chat_id in self.ayar.yetkili
        if not yetkili and self.ayar.log_id:
            self._arkada(self._gunluge_ilet(hedef.client, ayrinti))

        with suppress(Exception):
            await hedef.edit(ayrinti if yetkili else HATA_KARTI)

    async def grup_kontrol(self, event) -> bool:
        """ZORUNLU_KANAL üyesi değilse katılım uyarısı gönderir."""
        if not (kanal := self.ayar.zorunlu_kanal) or await kanal_uyesi_mi(event.client, kanal, event.sender_id):
            return True

        with suppress(Exception):
            await event.reply(
                f"💬 __Bu komutu kullanabilmek için__ **@{kanal}** __kanalına katılmanız gerekiyor.. Katıldıktan sonra komutu yeniden gönderin.__",
                buttons = [Button.url("💬 Katıl", f"https://t.me/{kanal}")],
            )

        return False
