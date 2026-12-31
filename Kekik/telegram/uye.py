# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from itertools                      import batched
from telethon                       import Button, events
from telethon.errors                import UserNotParticipantError
from telethon.tl.functions.channels import GetParticipantRequest
from telethon.tl.types              import InlineQueryPeerTypeBotPM, InlineQueryPeerTypeBroadcast, InlineQueryPeerTypeChat, InlineQueryPeerTypeMegagroup, InlineQueryPeerTypePM, InlineQueryPeerTypeSameBotPM, InputWebDocument
from Kekik.konsol                   import konsol
import re

OZEL, KISI, BOT, GRUP, KANAL = ("💬", "PRIVATE"), ("👤", "KİŞİ"), ("🤖", "BOT"), ("👥", "GRUP"), ("📢", "KANAL")

ARAMA_YERI = {
    InlineQueryPeerTypeSameBotPM : OZEL,
    InlineQueryPeerTypePM        : KISI,
    InlineQueryPeerTypeBotPM     : BOT,
    InlineQueryPeerTypeChat      : GRUP,
    InlineQueryPeerTypeMegagroup : GRUP,
    InlineQueryPeerTypeBroadcast : KANAL,
}

TUR_ADLARI = {ad for _, ad in (OZEL, KISI, BOT, GRUP, KANAL, ("🔍", "INLINE"))}


def tam_ad(entity) -> str:
    """Kullanıcı/sohbet entity'sinden 'Ad Soyad' (veya başlık) üretir."""
    ad   = getattr(entity, "first_name", "") or ""
    soy  = getattr(entity, "last_name", "") or ""
    isim = f"{ad} {soy}".strip()

    return isim or (getattr(entity, "title", None) or "Bilinmiyor")


def duz_metin(metin: str | None) -> str:
    """Üyenin yazdığı ad ya da metinden biçim işaretlerini siler; telethon'un Markdown'ında kaçış karakteri yoktur."""
    return re.sub(r"[*_~`\[\]]", "", metin or "").strip()


def nick_ver(entity) -> str | None:
    """@kullanıcıadı döner. Koleksiyon (çoklu) username'lerde `username` boş gelir, `usernames` dolu olur."""
    if getattr(entity, "username", None):
        return f"@{entity.username}"

    for kadi in getattr(entity, "usernames", None) or []:
        if getattr(kadi, "active", None) is not False:
            return f"@{kadi.username}"

    return None


def mansiyon(entity) -> str:
    """Tıklanabilir kullanıcı bağlantısı (telethon'da `.mention` yok)."""
    return nick_ver(entity) or f"[{tam_ad(entity)}](tg://user?id={getattr(entity, 'id', 0)})"


async def kullanici_bilgi(event) -> tuple[int, str | None, str, object]:
    """Olaydan (id, @nick|None, ad, entity|None) döner."""
    try:
        kisi = await event.get_sender()
    except Exception:
        kisi = None

    uye_id = getattr(event, "sender_id", None) or (getattr(kisi, "id", 0) or 0)

    return uye_id, nick_ver(kisi) if kisi else None, tam_ad(kisi) if kisi else "Bilinmiyor", kisi


async def sohbet_adi(event) -> str:
    """Olayın geldiği sohbet: türünün simgesi ve @kullanıcıadı, yoksa başlığı (`👥 @grup`, `📢 Kanal`, özelde `💬 PRIVATE`). Satır içi
    aramada Telegram sohbetin yalnız türünü bildirir; simgenin yanına türün adı yazılır."""
    if isinstance(event, events.InlineQuery.Event):
        return " ".join(ARAMA_YERI.get(type(event.query.peer_type), ("🔍", "INLINE")))

    if getattr(event, "is_private", True):
        return " ".join(OZEL)

    try:
        sohbet = await event.get_chat()
    except Exception:
        sohbet = None

    simge, tur = KANAL if getattr(sohbet, "broadcast", False) else GRUP

    return f"{simge} {nick_ver(sohbet) or getattr(sohbet, 'title', None) or tur}"


async def kanal_uyesi_mi(client, kanal: str, kisi_id: int) -> bool:
    """`get_permissions` kanal adını her çağrıda Telegram'a yeniden sorar; istek nesnesi ilk yanıttan sonra oturumdan okur.
    Denetim başka nedenle düşerse (kanal erişimi, istek sınırı) günlüğe yazılır, kişi üye sayılır: kimse engellenmez."""
    try:
        await client(GetParticipantRequest(f"@{kanal}", kisi_id))
    except UserNotParticipantError:
        return False
    except Exception as hata:
        konsol.log("Kanal üyeliği denetlenemedi", {"kanal" : f"@{kanal}"}, "uyari", error=hata)

    return True


def arama_mi(event) -> bool:
    """Özel sohbete yazılan kısa düz metin mi (`NewMessage(func=arama_mi)`): komut, medya, yanıt, iletilen ve inline'dan gelen mesaj
    arama değildir."""
    metin = (event.raw_text or "").strip()
    return bool(
        event.is_private
        and 2 <= len(metin) <= 64
        and "\n" not in metin
        and metin[0] not in "/!."
        and not (event.message.media or event.message.via_bot_id or event.message.fwd_from or event.is_reply)
    )


def kisalt(metin: str, sinir: int = 4096) -> str:
    """Telegram'ın mesaj sınırına sığmayan metni sonuna noktalar koyarak keser."""
    return metin if len(metin) < sinir else f"{metin[: sinir - 6].strip()}…………"


def kapak(url: str, mime: str = "image/jpeg") -> InputWebDocument:
    """Satır içi arama sonucunun küçük resmi (`thumb=`); Telegram adresi kendisi indirir."""
    return InputWebDocument(url=url, size=0, mime_type=mime, attributes=[])


def dilimleyici(liste: list, adet: int = 2) -> list:
    """Buton listesini `adet`'lik satırlara böler."""
    return [list(satir) for satir in batched(liste, adet)]


def sayfa(liste: list, bas: int, adet: int = 10) -> tuple[list, int]:
    """(`bas`'tan başlayan sayfa, sonraki sayfanın başı); ardında kayıt yoksa sonraki 0'dır."""
    son = bas + adet
    return liste[bas:son], son if len(liste) > son else 0


def link_butonlari(butonlar: dict, adet: int = 2) -> list:
    """{metin: url} sözlüğünden URL buton matrisi üretir."""
    return dilimleyici([Button.url(metin, url) for metin, url in butonlar.items()], adet)


def data_buttons(butonlar: dict, adet: int = 2) -> list:
    """{metin: veri} sözlüğünden veri butonu matrisi üretir."""
    return dilimleyici([Button.inline(metin, str(veri).encode()) for metin, veri in butonlar.items()], adet)
