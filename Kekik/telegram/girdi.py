# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Bota gelen girdinin günlükteki tek satırlık metni: yazı olduğu gibi, medya simgesi, türü ve alt yazısıyla."""

from telethon import events
from .uye     import nick_ver, tam_ad

# Telethon mesajının alanı → simge ve ad. Sıra önemlidir: gif, sesli mesaj, çıkartma ve müzik aynı zamanda belgedir, mekân konumdur.
MEDYA      = {
    "photo"      : ("📷", "Fotoğraf"),
    "video_note" : ("📹", "Görüntülü mesaj"),
    "voice"      : ("🎤", "Ses"),
    "sticker"    : ("🏷", "Çıkartma"),
    "gif"        : ("🎞", "GIF"),
    "video"      : ("🎬", "Video"),
    "audio"      : ("🎵", "Müzik"),
    "document"   : ("📎", "Belge"),
    "venue"      : ("📍", "Mekân"),
    "geo"        : ("📍", "Konum"),
    "contact"    : ("📇", "Kişi kartı"),
    "poll"       : ("📊", "Anket"),
    "dice"       : ("🎲", "Zar"),
    "game"       : ("🎮", "Oyun"),
    "invoice"    : ("🧾", "Fatura"),
}
SURELI     = ("video_note", "voice", "video", "audio")
DUZENLEME  = "✏️"
ILETILEN   = "↪️"
BILINMEYEN = "📦"
SIMGELER   = {"🔘", "🔍", DUZENLEME, BILINMEYEN} | {simge for simge, _ in MEDYA.values()}  # LOG_ID iletisinde 📝 yerine geçenler


def _ayrinti(mesaj, tur: str) -> str:
    """Türün yanına yazılan kısa bilgi. Konumda boştur: adresi `Gunluk` sorar, koordinat günlüğe yazılmaz."""
    dosya = mesaj.file
    if tur in SURELI and dosya and dosya.duration:
        dakika, saniye = divmod(round(dosya.duration), 60)
        return f"{dakika}:{saniye:02}"

    if tur == "sticker":
        return (dosya and dosya.emoji) or ""

    if tur == "document":
        return (dosya and dosya.name) or ""

    if tur == "contact":
        return " ".join(filter(None, (mesaj.contact.first_name, mesaj.contact.last_name)))

    if tur == "venue":
        return mesaj.venue.title or ""

    if tur == "poll":
        return getattr(mesaj.poll.poll.question, "text", None) or ""

    if tur == "dice":
        return f"{mesaj.dice.emoticon} {mesaj.dice.value}"

    return ""


def medya_metni(mesaj) -> str | None:
    """`🎤 Ses 0:07 · alt yazı`; medyası olmayan (bağlantı önizlemesi dahil) mesajda None, tanınmayan türde Telegram'daki adı."""
    if not (medya := getattr(mesaj, "media", None)) or type(medya).__name__ in ("MessageMediaWebPage", "MessageMediaEmpty"):
        return None

    tur       = next((tur for tur in MEDYA if getattr(mesaj, tur, None)), None)
    simge, ad = MEDYA.get(tur, (BILINMEYEN, type(medya).__name__.removeprefix("MessageMedia")))
    baslik    = f"{simge} {ad} {_ayrinti(mesaj, tur)}".strip()

    return f"{baslik} · {mesaj.message}" if mesaj.message else baslik


def iletilen_kaynak(mesaj) -> str | None:
    """Başka yerden iletilen mesajın geldiği yer: herkese açık kanalda gönderinin bağlantısı, yoksa kanalın, grubun ya da kişinin adı."""
    if not (iletme := getattr(mesaj, "forward", None)):
        return None

    if sohbet := iletme.chat:
        nick = nick_ver(sohbet)
        return f"t.me/{nick[1:]}/{iletme.channel_post}" if nick and iletme.channel_post else nick or sohbet.title

    if kisi := iletme.sender:
        return nick_ver(kisi) or tam_ad(kisi)

    return iletme.from_name or "bilinmeyen kaynak"  # Hesabını gizleyenin yalnız görünen adı gelir.


def olay_metni(event) -> str:
    """NewMessage → yazı ya da medya, MessageEdited → `✏️` ve yeni hâli, CallbackQuery → düğme verisi, InlineQuery → sorgu."""
    if isinstance(event, events.InlineQuery.Event):
        return f"🔍 {event.text}"

    if veri := getattr(event, "data", None):
        return f"🔘 {veri.decode('utf-8', errors='replace')}"

    metin = medya_metni(getattr(event, "message", None)) or getattr(event, "raw_text", "") or type(event).__name__

    return f"{DUZENLEME} {metin}" if isinstance(event, events.MessageEdited.Event) else metin
