# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""İstek middleware'i ve istek kaydı belgesi; IP konumu `konum.py`, kayıtlardan bot trafiği grafiği `bot.bot_chart`.

`add_request_logging(app, record=...)` her isteği konsola yazar; `record` verilirse kaydı (`request_document` biçiminde) ona verir.
Uygulamaya özgü fark parametredir: uzun süreli yollar (`long_paths`), günlüğe yazılmayan yollar (`skip_paths`) ve istekler (`skip`),
kayda eklenen alanlar (`fields`), süre sınırı (`timeout`) ve IP konumu (`location`)."""

from fastapi           import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from time              import time
from user_agents       import parse
from collections.abc   import Awaitable, Callable
from Kekik.konsol      import konsol, failure, request_text
from .bot              import detect_bot
from .gorev            import spawn_task
from .istemci          import request_ip
from .konum            import ip_location, location_parts, asn_of
from .zaman            import datetime_now
import asyncio, re

LONG_PATHS   = ("/upload", "/download", "/export", "/import", "/backup")
SKIP_PATHS   = ("/favicon.ico", "/static", "/webfonts", "/manifest.json", "com.chrome.devtools.json")
TIMEOUT      = 30
LONG_TIMEOUT = 120
HEALTH_PATH  = "/api/v1/health"
BODY_LIMIT   = 256 * 1024

# Bu adlardaki alanın değeri günlüğe ve kayda yazılmaz: `current_password`, `csrf_token`, `api_key`, `apiKey`, Telegram `initData`.
# `key` yalnız sözcük sonunda sayılır: `keyword` bir arama alanıdır.
SECRET_FIELDS = re.compile(r"password|parola|[sş]ifre|token|secret|initdata|key(?:$|[_-])", re.IGNORECASE)


def request_document(log: dict, detay: dict[str, str], parsed_ua, ua: str) -> dict:
    """İstek kaydının şeması: panel sorguları (`bot_chart`) bu alanları okur. `timestamp` ISO metindir; kayıt deposu tarihe çevirir.
    `detay` `ip_location` sonucudur; ağ numarası bilinirse `asn` (`AS15169`) alanı eklenir."""
    is_bot, bot_name = detect_bot(parsed_ua, ua)
    return {
        "method"      : log["method"],
        "url"         : log["url"],
        "status_code" : log["kod"],
        "duration"    : round(log["sure"], 2),
        "ip"          : log["ip"],
        "konum"       : " | ".join(location_parts(detay)),
        "device"      : str(log["cihaz"]),
        "is_bot"      : is_bot,
        "bot_name"    : bot_name,
        "params"      : log["veri"],
        "timestamp"   : datetime_now().isoformat(),
        **({"asn" : asn} if (asn := asn_of(detay)) else {}),
    }


def masked_data(veri):
    """İstek verisinin günlüğe ve kayda yazılan kopyası: sır taşıyan alanların (`SECRET_FIELDS`) değeri `***`. İstek kaydını kendisi
    yazan uygulama `request.state.veri`'yi bundan geçirir."""
    if isinstance(veri, dict):
        return {ad : "***" if SECRET_FIELDS.search(str(ad)) else masked_data(deger) for ad, deger in veri.items()}

    return [masked_data(deger) for deger in veri] if isinstance(veri, list) else veri


async def _request_data(request: Request) -> dict:
    # Gövde yalnız boyu bildirilmiş, küçük JSON ya da form isteğinde okunur: dosya yüklemesi ve ham akış belleğe alınmaz, MCP akışı
    # hiç okunmaz.
    if veri := dict(request.query_params):
        return veri

    if request.url.path.startswith("/mcp"):
        return {}

    try:
        boy = int(request.headers.get("Content-Length", ""))
    except ValueError:
        return {}

    if not 0 < boy <= BODY_LIMIT:
        return {}

    tur = request.headers.get("Content-Type", "").split(";")[0].strip().lower()
    if tur not in ("application/json", "application/x-www-form-urlencoded"):
        return {}

    try:
        # Önce gövde önbelleğe alınır: `form()` akışı önbelleğe almadan tüketir, rota da formu boş okurdu.
        await request.body()
        if tur == "application/json":
            return await request.json()

        return dict(await request.form())
    except Exception:
        pass

    return {}


def add_request_logging(
    app        : FastAPI,
    record     : Callable[[dict], Awaitable] | None                           = None,
    long_paths : tuple[str, ...]                                              = (),
    skip_paths : tuple[str, ...]                                              = (),
    skip       : Callable[[Request, Response], bool] | None                   = None,
    fields     : Callable[[Request, Response], Awaitable[dict | None]] | None = None,
    timeout    : float | None                                                 = TIMEOUT,
    api_keys   : bool                                                         = True,
    location   : bool                                                         = True,
    unrecorded : tuple[str, ...]                                              = (),
    path       : Callable[[Request], str] | None                              = None,
):
    """Her isteği süresi, IP'si, cihazı, konumu ve verisiyle konsola yazan middleware; `record` verilirse kaydı ona da verir (yolu
    `unrecorded` öneklerinden biriyle başlayan istek, ör. yönetim sayfaları, kaydedilmez). İstek `timeout` sn'de (yolu `LONG_PATHS` ya
    da `long_paths` içeriyorsa `LONG_TIMEOUT` sn'de) yanıtlanmazsa 504 döner; `timeout=None` süre sınırını uygulamaya bırakır (kendi
    süre ve hata sayfası katmanı olan uygulama). `/mcp` akış uzun sürebileceği için süreye girmez, gövdesi okunmaz ve yalnız 400 ve
    üstü yanıtı yazılır; MCP aracı çağrısı uygulamaya iç istek olarak (host `fastapi`) gelir ve `MCP » <operation_id>` satırıyla
    yazılır. Yolu `SKIP_PATHS` ya da `skip_paths` içeren ve `skip(request, response)` doğru olan istek günlüğe yazılmaz.
    `fields(request, response)` (async, yanıt döndükten sonra arka planda) döndürdüğü alanları günlüğe ekler ya da var olanın yerine
    koyar (`veri`, `method`; satıra `account`, `total`). `api_keys` açıkken `X-API-Key` taşıyan istekte geçerli anahtarın kimlik adı
    (`request.state.cred_name`), reddedilende anahtarın maskeli başı yazılır; anahtar doğrulamayan uygulama kapatır. `location=False` IP
    konumunu kapatır: istemcinin adresi dış sağlayıcılara sorulmaz, satırın ve kaydın konumu boş kalır. Konteyner sağlık denetimi (yerel
    adresten `HEALTH_PATH`) konsola yazılmaz. Hata yanıtının açıklaması `hata`da; `ups` eski istemciler için durur. Parola, token ve anahtar
    alanlarının (`SECRET_FIELDS`) değeri `***` yazılır; `request.state.veri` maskesizdir, uygulama oradan okur. `path(request)` günlüğe ve
    kayda yazılan yolu döndürür; yanıttan sonra çağrılır, eşleşen rota `request.scope["route"]`tadır (eşleşme yoksa anahtar bulunmaz).
    Yol önekine bakan ayarlar isteğin kendi yolunu okur."""
    uzun_yollar = LONG_PATHS + tuple(long_paths)
    atlanan     = SKIP_PATHS + tuple(skip_paths)
    yazilan     = path or (lambda request: request.url.path)

    @app.middleware("http")
    async def istek_kaydi(request: Request, call_next):
        baslangic          = time()
        request.state.veri = await _request_data(request)

        parsed_ua = None
        try:
            ua_header = request.headers.get("User-Agent")
            parsed_ua = parse(ua_header)
            cihaz     = ua_header if str(parsed_ua).split("/")[2].strip() == "Other" else parsed_ua
        except Exception:
            cihaz = request.headers.get("User-Agent")

        log = {
            "id"     : request.headers.get("X-Request-ID") or "",
            "method" : request.method,
            "url"    : str(request.url).rstrip("?").split("?")[0],
            "veri"   : masked_data(request.state.veri),
            "kod"    : None,
            "sure"   : None,
            "ip"     : request_ip(request),
            "cihaz"  : cihaz,
            "host"   : request.url.hostname,
        }

        yol  = request.url.path
        mcp  = yol.startswith("/mcp")
        sure = None if mcp or timeout is None else LONG_TIMEOUT if any(p in yol for p in uzun_yollar) else timeout
        try:
            async with asyncio.timeout(sure) as sinir:
                response = await call_next(request)

            log["kod"] = response.status_code if response else 502
            if not response:
                response = JSONResponse(status_code=502, content={"ups" : "Yanıt Gelmedi..", "hata" : "Yanıt alınamadı, tekrar deneyin."})
        except TimeoutError as exc:
            log["kod"] = 504
            response   = JSONResponse(status_code=504, content={"ups" : "Zaman Aşımı..", "hata" : "İstek zaman aşımına uğradı, tekrar deneyin."})
            # Sınır dolmadıysa süreyi uygulamanın kendi çağrısı (dış servis) aşmıştır: sınır değil, hatanın yeri yazılır.
            neden = {"sınır" : f"{sure} sn"} if sinir.expired() else failure(exc)
            konsol.log("İstek zaman aşımı", {"yol" : yazilan(request), "süre" : f"{time() - baslangic:.2f} sn", **neden}, "hata")
        except asyncio.CancelledError:
            log["kod"] = 499
            konsol.log("İstemci bağlantıyı kapattı", {"yol" : yazilan(request)}, "uyari")

            raise
        except Exception as exc:
            if isinstance(exc, RuntimeError) and "No response returned" in str(exc):
                konsol.log("Yanıt yok", {"yol" : yazilan(request)}, "uyari")
                return Response(status_code=204)

            log["kod"] = 500
            response   = JSONResponse(status_code=500, content={"ups" : "Sunucu Hatası..", "hata" : "Sunucu hatası, tekrar deneyin."})
            konsol.log("Beklenmeyen hata", {"yol" : yazilan(request), **failure(exc)}, "hata")

        # Başarılı MCP isteğinin satırı aracın kendi iç isteğidir; akışın kendisi yalnız hatada yazılır.
        if (mcp and log["kod"] < 400) or any(p in yol for p in atlanan) or (skip and skip(request, response)):
            return response

        log["sure"] = time() - baslangic
        # Geçerli anahtarda kimlik adı, reddedilen anahtarda (401/403/429) maskeli anahtar gösterilir.
        if api_keys and (api_key := request.headers.get("X-API-Key")):
            log["cred"] = getattr(request.state, "cred_name", None) or f"{api_key[:12]}… ✗"

        if log["host"] == "fastapi":
            log["mcp"] = getattr(request.scope.get("route"), "operation_id", None) or yazilan(request)

        kayit = None if yol.startswith(unrecorded) else record
        spawn_task(_write(log, request, response, parsed_ua, kayit, fields, location, path))

        return response


def _forwarded_url(url: str, request: Request) -> str:
    proto = request.headers.get("X-Forwarded-Proto")
    return proto + url.removeprefix(request.url.scheme) if proto else url


async def _write(log: dict, request: Request, response: Response, parsed_ua, record, fields, location, path):
    if _forwarded_url(log["url"], request) == f"http://127.0.0.1:{request.url.port}{HEALTH_PATH}":
        return

    if path:
        log["url"] = str(request.url.replace(path=path(request), query=""))

    url = _forwarded_url(log["url"], request)

    if log.get("mcp"):
        url = f"MCP » {log['mcp']}"

    # Uygulamanın alanları (oturumdan hesap gibi) arka planda okunur: yanıtı geciktirmez; okunamazsa satır temel alanlarla yazılır.
    if fields:
        try:
            if ek := await fields(request, response):
                log.update(ek)
        except Exception as hata:
            konsol.log("İstek alanları okunamadı", {"hata" : f"{type(hata).__name__}: {hata}"}, "hata")

    detay = await ip_location(log["ip"]) if location else {}
    konum = location_parts(detay)
    konsol.log(request_text(
        url, log["method"], log["kod"], log["sure"], log["ip"], log["cihaz"],
        data  = log["veri"], request_id = log["id"], location = konum, cred = log.get("cred"), account = log.get("account"),
        total = log.get("total"), location_note = None if konum else detay.get("hata"), asn = asn_of(detay),
    ), prepared=True)

    if record is None:
        return

    try:
        await record(request_document(log, detay, parsed_ua, request.headers.get("User-Agent", "")))
    except Exception as hata:
        konsol.log("İstek günlüğü kaydedilemedi", {"hata" : f"{type(hata).__name__}: {hata}"}, "hata")
