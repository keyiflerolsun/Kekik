# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Bot testleri için ağa çıkmayan bot. Eklenti gerçek kaydından, süzgecinden ve akışından geçer; Telegram'a istek gitmez."""

from telethon          import TelegramClient, events
from telethon.sessions import MemorySession
from .ayar             import Ayar
from .bot              import Bot
from .veri             import UyeDB
from inspect           import unwrap
from types             import SimpleNamespace
from unittest.mock     import AsyncMock, MagicMock, create_autospec

TURLER = (events.CallbackQuery, events.InlineQuery, events.MessageEdited)


def _istemci() -> AsyncMock:
    return AsyncMock(action=MagicMock())  # `async with client.action(...)`


def mesaj(metin: str = "", uye: int = 9, ozel: bool = True, ileti: dict | None = None, **alanlar) -> SimpleNamespace:
    """Üyenin yazdığı mesaj. `ileti` ham mesajın alanlarıdır (`geo`, `media`, `fwd_from` …), `alanlar` olayınkiler."""
    ham = {"id" : 1, "message" : metin, "out" : False} | dict.fromkeys(("media", "geo", "via_bot_id", "fwd_from", "reply_to", "edit_date"))
    return SimpleNamespace(**{
        "raw_text"          : metin,
        "id"                : 1,
        "sender_id"         : uye,
        "chat_id"           : uye if ozel else -1001,
        "is_private"        : ozel,
        "is_reply"          : False,
        "message"           : SimpleNamespace(**ham | (ileti or {})),
        "client"            : _istemci(),
        "reply"             : AsyncMock(),
        "edit"              : AsyncMock(),
        "get_sender"        : AsyncMock(return_value=None),
        "get_reply_message" : AsyncMock(return_value=None),
    } | alanlar)


def dugme(veri: str, uye: int = 9, ozel: bool = True, **alanlar) -> MagicMock:
    """Üyenin bastığı düğme."""
    ham = veri.encode()
    return MagicMock(**{
        "spec"       : events.CallbackQuery.Event,
        "data"       : ham,
        "query"      : MagicMock(data=ham),
        "sender_id"  : uye,
        "chat_id"    : uye if ozel else -1001,
        "is_private" : ozel,
        "client"     : _istemci(),
        "answer"     : AsyncMock(),
    } | alanlar)


def arama(metin: str, offset: str = "", uye: int = 9, **alanlar) -> MagicMock:
    """Üyenin satır içi araması; `builder.article` verilen alanları sözlük olarak döndürür."""
    return MagicMock(**{
        "spec"      : events.InlineQuery.Event,
        "text"      : metin,
        "offset"    : offset,
        "query"     : MagicMock(query=metin),
        "sender_id" : uye,
        "chat_id"   : uye,
        "answer"    : AsyncMock(),
        "builder"   : SimpleNamespace(article=lambda **satir: satir),
    } | alanlar)


async def dagit(bot: Bot, event) -> list[str]:
    """Olayı süzgeci tutan her işleyiciden geçirir, koşanların adını döndürür. Olaylar bu dosyanın `mesaj`, `dugme` ve `arama`
    işlevleriyle kurulur."""
    tur   = next((tur for tur in TURLER if isinstance(event, tur.Event)), events.NewMessage)
    kosan = []
    for isleyici, olay in bot._kayitlar:
        if type(olay) is not tur:
            continue

        await olay.resolve(bot.client)
        if olay.filter(event):
            kosan.append(isleyici.__name__)
            await isleyici(event)

    return kosan


def kayitlar(bot: Bot, islev) -> list[tuple]:
    """Eklentideki `islev`in kayıtları: (ortak akıştan geçen işleyici, telethon olayı)."""
    return [(isleyici, olay) for isleyici, olay in bot._kayitlar if unwrap(isleyici) is unwrap(islev)]


async def kos(bot: Bot, islev, event) -> None:
    """`islev`i ortak akıştan geçirir: yetki, günlük, kanal ve hata kartı işler, telethon süzgecine bakılmaz."""
    isleyici, _ = kayitlar(bot, islev)[0]
    await isleyici(event)


class DenemeBotu(Bot):
    """`sys.modules["Robot"]`ın `bot`u yerine konur: `DenemeBotu(yetkili=(7,))`. AYAR.yml ve oturum dosyası istemez; üye tablosu ile
    `log_yolla` sahtedir, `ham` ayar dosyasının bütünüdür."""

    def __init__(self, ad: str = "deneme_bot", yetkili: tuple[int, ...] = (1,), db: UyeDB | None = None, ham: dict | None = None, **kwargs):
        ayar = Ayar(api_id=1, api_hash="x", bot_token="1:x", yetkili=tuple(yetkili), ham=ham or {})
        super().__init__(ad, ayar, db=db or create_autospec(UyeDB, instance=True), **kwargs)
        self.log_yolla = AsyncMock()

    def _istemci(self) -> TelegramClient:
        return TelegramClient(MemorySession(), self.ayar.api_id, self.ayar.api_hash)

    async def dagit(self, event) -> list[str]:
        return await dagit(self, event)
