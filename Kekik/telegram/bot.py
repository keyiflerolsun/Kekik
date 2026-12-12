# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from telethon            import TelegramClient, Button, events, __version__ as telethon_surum
from telethon.sessions   import StringSession
from telethon.errors     import UserNotParticipantError
from Kekik.konsol        import konsol
from Kekik.konsol.gunluk import BLUE, COMMENT, CYAN, GOLD, GREEN, PURPLE, RED, YELLOW
from .ayar               import Ayar, kullanici_adi
from .uye                import mansiyon, kullanici_bilgi
from .veri               import UyeDB, TinyUyeDB, MongoUyeDB
from rich                import box
from rich.console        import Group
from rich.cells          import cell_len
from rich.panel          import Panel
from rich.table          import Table
from rich.text           import Text
from contextlib          import suppress
from itertools           import zip_longest
from pathlib             import Path
import asyncio, importlib, inspect, platform, signal, uvloop


class Bot:
    """Bir Telegram botu: ayar, istemci, üye veritabanı ve eklentiler. Botun `Robot/__init__.py`'si `bot = Bot()` kurar,
    eklentiler `from Robot import bot` ile alır; `basla.py` yalnız `bot.calistir()` çağırır.

    `ad` botun Telegram kullanıcı adıdır: verilmezse açılışta Bot API `getMe` ile token'dan okunur (oturum dosyası açılmadan önce
    gerekir). Dosyalar bu adla: oturum `@<ad>.session`, üye tablosu `@<ad>_DB.json` ya da Mongo'da `<ad>` koleksiyonu. `tablo` TinyDB
    tablosu, eski sınıf adı (varsayılan `<ad>DB`). `db` verilirse üye tablosu yerine o kullanılır (kendi tablosu olan bot).

    AYAR.yml'de `BOT_TOKEN` yerine `STRING_SESSION` varsa userbot (kişi hesabı) kurulur: oturum dosyası yoktur, `ad` verilmezse
    girişte hesabın kullanıcı adından (yoksa id'sinden) alınır; üye tablosu da o an açılır."""

    def __init__(
        self,
        ad: str | None = None,
        ayar: str | Path = "AYAR.yml",
        eklentiler: str | Path = "Robot/Plugins",
        tablo: str | None = None,
        db: UyeDB | None = None
    ):
        self.ayar        = Ayar.oku(ayar)
        self.ad          = ad or (kullanici_adi(self.ayar.bot_token) if self.ayar.bot_token else None)
        self.tablo       = tablo or (f"{self.ad}DB" if self.ad else None)
        self.eklentiler  = Path(eklentiler)
        oturum           = StringSession(self.ayar.string_session) if self.ayar.string_session else f"@{self.ad}"
        self.client      = TelegramClient(oturum, self.ayar.api_id, self.ayar.api_hash)
        self.db          = db or (self._uye_db() if self.ad else None)
        self._baslayinca = []
        self._kapaninca  = []

    def _uye_db(self) -> UyeDB:
        if self.ayar.mongo_db:
            return MongoUyeDB(self.ayar.mongo_db, self.ad)
        return TinyUyeDB(f"@{self.ad}_DB.json", self.tablo)

    # ---- eklentiler

    def eklenti_dosyalari(self) -> list[Path]:
        return sorted(dosya for dosya in self.eklentiler.rglob("*.py") if not dosya.name.startswith("__"))

    @property
    def komutlar(self) -> list[str]:
        """Kullanıcı komutları: `Command` altındaki `_` ile başlamayan eklentiler ve `start`. Yetkiliye iletilen
        mesaj süzgeci bunları komut sayar."""
        komutlar = [dosya.stem for dosya in self.eklenti_dosyalari() if "Command" in dosya.parts and not dosya.stem.startswith("_")]
        return sorted(set(komutlar) | {"start"})

    def yukle(self) -> None:
        """`@events.register` ile işaretli eklenti işleyicilerini istemciye bağlar. Modül adı çalışma dizinine
        göredir (botun kökünden `python basla.py`)."""
        for dosya in self.eklenti_dosyalari():
            modul = importlib.import_module(".".join(dosya.with_suffix("").parts))
            for _, obje in inspect.getmembers(modul, inspect.isfunction):
                if events._get_handlers(obje):
                    self.client.add_event_handler(obje)

    def baslayinca(self, kanca):
        """İstemci bağlandıktan sonra bir kez beklenen eşzamansız kanca (zamanlayıcı kurma gibi); dekoratör olarak da kullanılır."""
        self._baslayinca.append(kanca)
        return kanca

    def kapaninca(self, kanca):
        """İstemci kapanmadan önce beklenen eşzamansız kanca (zamanlayıcıyı iş bitince durdurma, bağlantı kapatma); Ctrl+C ve SIGTERM'de
        de koşar, hatası kapanışı durdurmaz."""
        self._kapaninca.append(kanca)
        return kanca

    def calistir(self) -> None:
        """Ctrl+C ve SIGTERM (docker stop) istemciyi kapatır, iz yığını basılmaz."""
        self.yukle()
        with suppress(KeyboardInterrupt):
            asyncio.run(self._calis(), loop_factory=uvloop.new_event_loop)
        konsol.log(f"@{self.ad} kapandı", level="uyari")

    async def _calis(self) -> None:
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, lambda: asyncio.ensure_future(self.client.disconnect()))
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
                self.ad    = ben.username or str(ben.id)
                self.tablo = self.tablo or f"{self.ad}DB"
                self.db    = self.db or self._uye_db()
            konsol.log(f"@{self.ad} çalışıyor", self._ozet(ben), prepared=self._acilis(ben), mark="🐦", color=GOLD)
            for kanca in self._baslayinca:
                await kanca()
            await self.client.run_until_disconnected()
        finally:
            for kanca in self._kapaninca:
                try:
                    await kanca()
                except Exception as hata:
                    konsol.log("Kapanış kancası düştü", {"kanca" : kanca.__name__, "hata" : f"{type(hata).__name__}: {hata}"}, "hata")
            await self.client.disconnect()

    def _ozet(self, ben) -> dict:
        """Açılış olayının alanları (jsonl ve konsol.log dosyası)."""
        return {
            "id"         : str(ben.id),
            "python"     : platform.python_version(),
            "telethon"   : telethon_surum,
            "veritabanı" : "MongoDB" if isinstance(self.db, MongoUyeDB) else "TinyDB" if isinstance(self.db, TinyUyeDB) else type(self.db).__name__,
            "eklentiler" : [str(dosya.relative_to(self.eklentiler).with_suffix("")) for dosya in self.eklenti_dosyalari()],
        }

    def _acilis(self, ben) -> Panel:
        """Uçbirim görünümü: başlıkta kullanıcı adı ve id, ilk satırda sürümler, altında eklentiler klasör sütunlarında (`_` ile başlayan iç
        işleyiciler soluk; kökteki dosyalar "Genel" sütununda)."""
        ozet      = self._ozet(ben)
        klasorler = {}
        for dosya in self.eklenti_dosyalari():
            parcalar = dosya.relative_to(self.eklentiler).parts
            klasorler.setdefault(parcalar[0] if len(parcalar) > 1 else "Genel", []).append(dosya.stem)

        # Sütunlar uçbirime sığdırılır (docker logs 80 sütun): uzun klasör alt sütunlara bölünür (başlık yalnız ilkinde), sığmayan sütun
        # alta yeni tabloya iner; her bölme yüksekliği denenir, toplam satırı en az olan düzen seçilir. Ad kırpılmaz.
        sigan = konsol.width - 6  # Panel kenarı ve iç boşluğu.

        def genislik(sutun: tuple[str, list[str]]) -> int:
            baslik, adlar = sutun
            return max(cell_len(Text.from_markup(baslik).plain), *(cell_len(f"📂 {ad}") for ad in adlar)) + 3

        def duzen(yukseklik: int) -> list[list[tuple[str, list[str]]]]:
            gruplar, dolu = [[]], 0
            for klasor, adlar in klasorler.items():
                for i in range(0, len(adlar), yukseklik):
                    sutun = (f"{klasor} [{YELLOW}]({len(adlar)})[/]" if i == 0 else "", adlar[i : i + yukseklik])
                    if gruplar[-1] and dolu + genislik(sutun) > sigan:
                        gruplar.append([])
                        dolu = 0
                    gruplar[-1].append(sutun)
                    dolu += genislik(sutun)
            return gruplar

        def satir_sayisi(gruplar: list) -> int:
            return sum(max(len(adlar) for _, adlar in grup) + 3 for grup in gruplar)  # Başlık, çizgi ve ara boşluk.

        en_uzun = max((len(adlar) for adlar in klasorler.values()), default=1)
        gruplar = min((duzen(y) for y in range(1, en_uzun + 1)), key=satir_sayisi)

        tablolar = []
        for grup in gruplar:
            tablo = Table(box=box.SIMPLE_HEAD, show_edge=False, pad_edge=False, header_style=f"bold {PURPLE}", border_style=COMMENT)
            for baslik, _ in grup:
                tablo.add_column(Text.from_markup(baslik), no_wrap=True, overflow="ellipsis")
            for satir in zip_longest(*(adlar for _, adlar in grup), fillvalue=""):
                tablo.add_row(*(Text(f"📂 {ad}" if ad else "", style=COMMENT if ad.startswith("_") else CYAN) for ad in satir))
            tablolar.append(tablo)

        bilgi = Text.from_markup(
            f"[{RED}]Python[/] [{GREEN}]{ozet['python']}[/] [{COMMENT}]·[/] [{BLUE}]telethon[/] [{GREEN}]{ozet['telethon']}[/] [{COMMENT}]·[/] "
            f"[{PURPLE}]{ozet['veritabanı']}[/] [{COMMENT}]·[/] [{YELLOW}]{len(ozet['eklentiler'])}[/] [{CYAN}]eklenti[/]\n"
        )
        return Panel(
            Group(bilgi, *[parca for tablo in tablolar for parca in (tablo, Text(""))][:-1]),
            title        = f"[bold {GOLD}]🐦 @{self.ad}[/] [{COMMENT}]· {ozet['id']}[/]",
            title_align  = "left",
            border_style = COMMENT,
            expand       = False,
            padding      = (0, 2),
        )

    # ---- olay yardımcıları

    async def yetkili_mi(self, event, alert: bool = True) -> bool:
        """Yetkili değilse buton olayına uyarı gösterir."""
        if event.sender_id in self.ayar.yetkili:
            return True
        if hasattr(event, "answer"):
            with suppress(Exception):
                await event.answer("⛔️ Bu işlemi kullanma yetkiniz yok!", alert=alert)
        return False

    async def log_yolla(self, event) -> None:
        """Olayı konsola ve LOG_ID'ye yazar, gönderen insan ise üye tablosuna işler. Inline sorgu her tuşta gelir: yalnız konsola
        yazılır, üye tablosu ve LOG_ID'ye gitmez."""
        inline                        = isinstance(event, events.InlineQuery.Event)
        metin                         = _olay_metni(event)
        uye_id, uye_nick, uye_adi, kisi = await kullanici_bilgi(event)

        chat = None
        with suppress(Exception):
            chat = await event.get_chat()

        if inline:
            sohbet = "INLINE"
        elif not getattr(event, "is_private", True) and chat:
            sohbet = f"@{chat.username}" if getattr(chat, "username", None) else (getattr(chat, "title", None) or "GRUP")
        else:
            sohbet = "PRIVATE"

        if not inline and kisi is not None and not getattr(kisi, "bot", False) and not getattr(kisi, "is_self", False):
            try:
                await self.db.ekle(uye_id, uye_nick, uye_adi)
            except Exception as hata:
                konsol.log("Üye kaydedilemedi", {"id" : str(uye_id), "hata" : f"{type(hata).__name__}: {hata}"}, "uyari")

        kisi_adi = uye_nick or uye_adi
        konsol.log(metin, {"kişi" : kisi_adi, "id" : str(uye_id), "sohbet" : sohbet}, prepared=_olay_satiri(sohbet, uye_id, kisi_adi, metin))

        if self.ayar.log_id and not inline:
            with suppress(Exception):
                await event.client.send_message(
                    self.ayar.log_id,
                    f"**Kullanıcı :** {mansiyon(kisi) if kisi else uye_adi}\n"
                    f"**ID :** `{uye_id}`\n\n"
                    f"**Komut :** `{metin}`\n\n"
                    f"**Sohbet :** __{sohbet}__",
                )

    async def hata_log(self, hata: Exception, hedef) -> None:
        """Hatayı konsola yazar ve hedef mesajı hata kartıyla günceller."""
        konsol.log("İşleyici hatası", {"tür" : type(hata).__name__, "hata" : str(hata)}, "hata")
        with suppress(Exception):
            await hedef.edit(f"⚠️ **Hata Var !**\n\n🚨 `{type(hata).__name__}`\n\n🔖 __{hata}__")

    async def grup_kontrol(self, event) -> bool:
        """ZORUNLU_KANAL üyesi değilse katılım uyarısı gönderir. Denetim başka nedenle düşerse (kanal erişimi) kullanıcı engellenmez."""
        if not (kanal := self.ayar.zorunlu_kanal):
            return True

        try:
            await event.client.get_permissions(f"@{kanal}", event.sender_id)
            return True
        except UserNotParticipantError:
            pass
        except Exception:
            return True

        with suppress(Exception):
            await event.reply(
                f"💬 __Bu komutu kullanabilmek için__ **@{kanal}** __'na katılmanız gerekiyor!__",
                buttons = [Button.url("💬 Katıl", f"https://t.me/{kanal}")],
            )
        return False


def _olay_metni(event) -> str:
    """NewMessage → metin, CallbackQuery → buton verisi, InlineQuery → sorgu."""
    if isinstance(event, events.InlineQuery.Event):
        return f"🔍 {event.text}"
    if veri := getattr(event, "data", None):
        return f"🔘 {veri.decode('utf-8', errors='replace')}"
    return getattr(event, "raw_text", "") or type(event).__name__


def _sutun(deger, genislik: int) -> str:
    """Sabit genişlik; uzun değer `…` ile kırpılır."""
    deger = str(deger)
    return (deger[: genislik - 1] + "…" if len(deger) > genislik else deger).ljust(genislik)


def _olay_satiri(sohbet: str, uye_id, kisi: str, metin: str) -> Text:
    """Uçbirimde olay satırı tablo gibi hizalı: sabit genişlikli sohbet, id ve kişi önde, uzunluğu değişen mesaj en sonda."""
    return Text.assemble(
        ("» ", f"bold {BLUE}"),
        (_sutun(sohbet, 12), PURPLE),
        " ",
        (_sutun(uye_id, 11), COMMENT),
        " ",
        (_sutun(kisi, 20), CYAN),
        " ",
        (" ".join(metin.split()), "bold"),
    )
