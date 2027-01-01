# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from Kekik.http  import SyncHttpClient
from dataclasses import dataclass, field
from pathlib     import Path
import yaml

ZORUNLU = ("API_ID", "API_HASH")
GET_ME  = "https://api.telegram.org/bot{token}/getMe"


@dataclass(frozen=True)
class Ayar:
    """AYAR.yml'nin `Telegram` bölümü ve isteğe bağlı `MONGO_DB`. Bota özgü öteki bölümler `ham`'dadır. Bot `BOT_TOKEN`, userbot
    (kişi hesabı) telethon `STRING_SESSION`'ı ile girer; ikisinden biri zorunludur."""
    api_id         : int
    api_hash       : str
    bot_token      : str | None      = None
    string_session : str | None      = None
    yetkili        : tuple[int, ...] = ()
    zorunlu_kanal  : str | None      = None
    log_id         : int | None      = None
    mongo_db       : str | None      = None
    ham            : dict            = field(default_factory=dict, repr=False)

    @classmethod
    def oku(cls, yol: str | Path = "AYAR.yml") -> "Ayar":
        """Eksik zorunlu anahtarda `ValueError` yalnız anahtar adını söyler; değer hiçbir iletiye girmez."""
        ham      = yaml.safe_load(Path(yol).read_text("utf-8")) or {}
        telegram = ham.get("Telegram") or {}
        if eksik := [anahtar for anahtar in ZORUNLU if not telegram.get(anahtar)]:
            raise ValueError(f"{yol}: Telegram bölümünde eksik anahtar: {', '.join(eksik)}")

        if not telegram.get("BOT_TOKEN") and not telegram.get("STRING_SESSION"):
            raise ValueError(f"{yol}: Telegram bölümünde BOT_TOKEN ya da STRING_SESSION gerekir")

        return cls(
            api_id         = int(telegram["API_ID"]),
            api_hash       = str(telegram["API_HASH"]),
            bot_token      = str(telegram["BOT_TOKEN"]) if telegram.get("BOT_TOKEN") else None,
            string_session = str(telegram["STRING_SESSION"]) if telegram.get("STRING_SESSION") else None,
            yetkili        = tuple(int(uye_id) for uye_id in telegram.get("YETKILI") or ()),
            zorunlu_kanal  = telegram.get("ZORUNLU_KANAL") or None,
            log_id         = int(telegram["LOG_ID"]) if telegram.get("LOG_ID") else None,
            mongo_db       = ham.get("MONGO_DB") or None,
            ham            = ham,
        )


def kullanici_adi(bot_token: str) -> str:
    """Botun kullanıcı adı (Bot API `getMe`). Hata iletisi token'ı içermez."""
    try:
        with SyncHttpClient("Kekik", timeout=15) as http:
            yanit = http.get(GET_ME.format(token=bot_token))

        yanit.raise_for_status()
        veri = yanit.json()
    except Exception as hata:
        raise RuntimeError(f"Bot kullanıcı adı alınamadı (getMe): {type(hata).__name__}") from None

    if not veri.get("ok") or not (veri.get("result") or {}).get("username"):
        raise RuntimeError("Bot kullanıcı adı alınamadı (getMe): token geçersiz")

    return veri["result"]["username"]
