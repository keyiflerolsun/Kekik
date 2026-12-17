# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from telethon import Button


def tam_ad(entity) -> str:
    """Kullanıcı/sohbet entity'sinden 'Ad Soyad' (veya başlık) üretir."""
    ad   = getattr(entity, "first_name", "") or ""
    soy  = getattr(entity, "last_name", "") or ""
    isim = f"{ad} {soy}".strip()
    return isim or (getattr(entity, "title", None) or "Bilinmiyor")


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


def dilimleyici(liste: list, adet: int = 2) -> list:
    """Buton listesini `adet`'lik satırlara böler."""
    return [liste[i : i + adet] for i in range(0, len(liste), adet)]


def link_butonlari(butonlar: dict, adet: int = 2) -> list:
    """{metin: url} sözlüğünden URL buton matrisi üretir."""
    return dilimleyici([Button.url(metin, url) for metin, url in butonlar.items()], adet)
