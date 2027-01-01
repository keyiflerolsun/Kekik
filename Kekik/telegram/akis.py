# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""İşleyici kaydı ve hepsinin geçtiği tek akış: yetki, günlük, zorunlu kanal, işleyicinin gövdesi, yakalanmayan hata."""

from telethon        import events
from telethon.errors import MessageNotModifiedError
from Kekik.konsol    import konsol
from .stats          import Stats
from asyncio         import CancelledError
from contextlib      import suppress
from contextvars     import ContextVar
from functools       import wraps
from dataclasses     import dataclass

HATA_KARTI   = "⚠️ Bir sorun oluştu. Birkaç dakika sonra yeniden deneyin."
ARAMA_HATASI = "❌ Bir Hata Oluştu"  # satır içi aramanın sonuç listesinin üstünde
UYARI_BOYU   = 200  # Telegram düğmenin uyarı penceresinde daha uzun yazıyı kabul etmez

_bekleme = ContextVar("bekleme", default=None)  # işleyicinin `bekle` ile yazdığı mesaj; aynı olayın öteki işleyicisine geçmez


@dataclass(frozen=True)
class Kural:
    """Dekoratörün akışa bıraktığı koşullar. `yanitli` işleyici düşünce üyeye hata kartı yazılır. `sayilan` işleyici
    kullanım sayılarına girer, `ad` orada görünen addır (yoksa işlevin adı)."""

    yetkili : bool | str = False
    kanal   : bool       = False
    gunluk  : bool       = True
    yanitli : bool       = True
    sayilan : bool       = True
    ad      : str | None = None


class Akis:
    """`Bot`'un işleyici kaydı. Dekoratörler işlevi olduğu gibi döndürür; kayıtlar `Bot.yukle` ile istemciye bağlanır."""

    def __init__(self, hata_karti: bool = True):
        self._hata_karti = hata_karti
        self._kayitlar   = []
        self.stats       = Stats()

    def _kaydet(self, olay, kural: Kural):
        def isaretle(islev):
            @wraps(islev)
            async def isle(event):
                await self._isle(event, islev, kural)

            self._kayitlar.append((isle, olay))

            return islev

        return isaretle

    def komut(
        self,
        *adlar   : str,
        ozel     : bool       = False,
        yetkili  : bool | str = False,
        kanal    : bool       = False,
        degersiz : bool       = False,
        suzgec                = None,
        gunluk   : bool       = True
    ):
        """`/ad değer` yazılınca koşar: `@bot.komut("ara", "bul")`. Değer `event.pattern_match[1]`'dedir (yoksa None).

        `ozel` yalnız özel sohbette, `yetkili` yalnız AYAR.yml'deki yetkililerde, `kanal` yalnız ZORUNLU_KANAL üyelerinde koşturur. Yetkisize
        yanıt verilmez; `yetkili` metinse o yazılır.
        `degersiz` komut, yanında yazı varken çalışmaz. `suzgec` olayı alıp evet ya da hayır diyen ek koşuldur. Bot kendi yazdığı mesajı,
        userbot başkasının yazdığını komut saymaz."""
        for ad in adlar:  # aynı ad üyeye de açıksa üyenin komutudur
            self._adlar[ad] = bool(yetkili) and self._adlar.get(ad, True)

        kosullar = [kosul for kosul in ((lambda event: event.is_private) if ozel else None, suzgec) if kosul]
        olay     = events.NewMessage(
            pattern = self.desen(*adlar, degersiz=degersiz),
            func    = (lambda event: all(kosul(event) for kosul in kosullar)) if kosullar else None,
            **{"outgoing" if self.ayar.string_session else "incoming" : True},
        )

        return self._kaydet(olay, Kural(yetkili, kanal, gunluk, ad=f"/{adlar[0]}"))

    def dugme(self, veri: str | None = None, desen: str | None = None, yetkili: bool = False, suzgec=None, gunluk: bool = True, ad: str | None = None):
        """Düğmeye basılınca koşar: verisi `veri`ye eşit olan (`@bot.dugme("yardim")`) ya da `desen`e uyan (`@bot.dugme(desen="^sil:(.+)$")`).
        Desenin grupları `event.pattern_match`'tedir ve bayttır. Yetkili olmayana uyarı penceresi açılır.
        `ad` kullanım sayılarında görünen addır: `ad="rastgele düğmesi"`."""
        if (veri is None) == (desen is None):
            raise ValueError("veri ya da desen, yalnız biri verilir")

        return self._kaydet(events.CallbackQuery(data=veri, pattern=desen, func=suzgec), Kural(yetkili, gunluk=gunluk, ad=ad))

    def olay(self, olay, yetkili: bool = False, kanal: bool = False, gunluk: bool = False, yanitli: bool = False, ad: str | None = None):
        """Komut ve düğme dışındaki telethon olayı: `@bot.olay(events.InlineQuery(), gunluk=True, yanitli=True)`. Kanal izleyen gibi
        kimseye yanıt vermeyen işleyici düşünce sohbete bir şey yazılmaz; üyeye yanıt veren `yanitli` yazar. Kullanım sayılarına
        yalnız `yanitli` girer, `ad` orada görünür: `ad="özelden arama"`."""
        return self._kaydet(olay, Kural(yetkili, kanal, gunluk, yanitli, sayilan=yanitli, ad=ad))

    async def bekle(self, event, metin: str = "⌛️"):
        """Uzun süren işin bekleme yanıtını yazıp döndürür. İşleyici düşerse hata kartı bu mesajın yerini alır."""
        return self.beklet(await event.reply(metin))

    def beklet(self, mesaj):
        """İşleyici düşerse hata kartı `mesaj`ın yerini alır: bekleme yazısını var olan mesaja koyan işleyici için. `mesaj`ı döndürür."""
        _bekleme.set(mesaj)
        return mesaj

    async def yurut(self, event, islev) -> None:
        """İşleyicinin gövdesini koşturur. Dönen değeri ya da kendi istisnasını karşılamak isteyen bot bunu ezer."""
        await islev(event)

    async def _isle(self, event, islev, kural: Kural) -> None:
        _bekleme.set(None)
        sayilan = None
        try:
            if kural.yetkili and not await self.yetkili_mi(event):
                if isinstance(kural.yetkili, str):
                    await event.reply(kural.yetkili)

                return

            if kural.sayilan:
                sayilan = self.stats.begin(event, kural.ad or islev.__name__)

            if kural.gunluk:
                await self.log_yolla(event)

            if kural.kanal and not await self.grup_kontrol(event):
                sayilan = None
                return

            await self.yurut(event, islev)
        except events.StopPropagation:
            raise
        except CancelledError:
            sayilan = None
            raise
        except MessageNotModifiedError:
            # Aynı düğmeye ikinci basış: mesaj zaten istenen hâlinde. Yanıtlanmayan düğmede bekleme simgesi döner
            if isinstance(event, events.CallbackQuery.Event):
                with suppress(Exception):
                    await event.answer()
        except Exception as hata:
            if sayilan:
                sayilan.failed = True

            await self._dustu(event, hata, islev.__name__, kural.yanitli)
        finally:
            if sayilan:
                self.stats.end(sayilan)

    async def _dustu(self, event, hata: Exception, isleyici: str, yanitli: bool) -> None:
        """Hata her zaman günlüğe yazılır. Bekleme mesajı varsa kart ona yazılır; yoksa komut yanıtlanır, düğmede uyarı penceresi açılır."""
        kart = self._hata_yaz(hata, event, isleyici)
        with suppress(Exception):
            if bekleyen := _bekleme.get():
                await bekleyen.edit(kart)
            elif not (yanitli and self._hata_karti):
                return
            elif isinstance(event, events.CallbackQuery.Event):
                await event.answer(kart[:UYARI_BOYU], alert=True)
            elif isinstance(event, events.InlineQuery.Event):
                await event.answer([], switch_pm=ARAMA_HATASI, switch_pm_param="hata", cache_time=0)
            elif self.ayar.string_session:
                await event.edit(kart)
            else:
                await event.reply(kart)

    async def hata_log(self, hata: Exception, hedef) -> None:
        """İşleyicinin kendisinin yakaladığı hata: günlüğe yazılır, hedef mesaj hata kartına döner."""
        self.stats.fail()
        kart = self._hata_yaz(hata, hedef)
        with suppress(Exception):
            await hedef.edit(kart)

    def _hata_yaz(self, hata: Exception, hedef, isleyici: str | None = None) -> str:
        """Hatayı konsola ve `hata_kanali`na yazar, sohbete yazılacak kartı döndürür. Hatanın kendisini yalnız yetkili görür."""
        konsol.log("İşleyici hatası", {"işleyici" : isleyici} if isleyici else None, error=hata)
        ayrinti = f"⚠️ **Hata Var !**\n\n🚨 `{type(hata).__name__}`\n\n🔖 __{hata}__"
        if getattr(hedef, "chat_id", None) in self.ayar.yetkili:
            return ayrinti

        if self.hata_kanali:
            self._arkada(self._gunluge_ilet(self.client, ayrinti, kanal=self.hata_kanali))

        return HATA_KARTI
