# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Üyeye soru sorup yanıtını beklemek. telethon'un `client.conversation()`'ı botun öteki işleyicileriyle çakışıp yanıtı kaçırabilir
(kendi belgesi uyarır); burada yanıtı geçici bir NewMessage işleyicisi yakalar."""

from telethon import events
import asyncio

_beklenen: dict[int, asyncio.Future] = {}


async def dinle(client, uye_id: int, sure: float = 600):
    """Üyenin sıradaki özel mesajı. Süre dolarsa, `dinleme_iptal` çağrılırsa ya da üye zaten dinleniyorsa None: çift basış aynı yanıtı
    iki akışa dağıtmaz. Botun eklentileri önce bağlandığı için aynı mesajı onlar da görür, görmemesi gereken `dinleniyor_mu`'ya bakar."""
    if dinleniyor_mu(uye_id):
        return None

    _beklenen[uye_id] = yanit = asyncio.get_running_loop().create_future()

    async def yakala(event):
        if not yanit.done():
            yanit.set_result(event.message)

    olay = events.NewMessage(chats=uye_id, incoming=True)
    client.add_event_handler(yakala, olay)
    try:
        async with asyncio.timeout(sure):
            return await yanit
    except TimeoutError:
        return None
    finally:
        client.remove_event_handler(yakala, olay)
        del _beklenen[uye_id]


def dinleniyor_mu(uye_id: int) -> bool:
    return uye_id in _beklenen


def dinleme_iptal(uye_id: int) -> bool:
    """Süren beklemeyi bitirir: `dinle` None döner. Bekleme yoksa ya da yanıt geldiyse False."""
    yanit = _beklenen.get(uye_id)
    if yanit is None or yanit.done():
        return False

    yanit.set_result(None)

    return True
