# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""İstek ara katmanı, istek kaydı belgesi, IP konumu ve bot trafiği grafiği.

`add_request_logging(app, record=...)` her isteği konsola yazar; `record` verilirse kaydı (`request_document` biçiminde) ona verir.
Uygulamaya özgü fark parametredir: uzun süreli yollar (`long_paths`), günlüğe yazılmayan yollar (`skip_paths`) ve istekler (`skip`),
kayda eklenen alanlar (`fields`) ve süre sınırı (`timeout`).
`bot_chart(collection)` kayıtların toplandığı MongoDB koleksiyonundan panel grafiğini üretir."""

from fastapi           import FastAPI, Request
from fastapi.responses import JSONResponse, Response
from datetime          import timedelta, timezone
from ipaddress         import ip_address
from time              import monotonic, time
from user_agents       import parse
from collections.abc   import Awaitable, Callable
from Kekik.konsol      import konsol, request_text
from .ag               import global_request
from .bot              import detect_bot
from .gorev            import spawn_task, prune_bounded_cache, cache_miss_protection
from .istemci          import request_ip
from .zaman            import datetime_now, to_turkey_time
import asyncio

LONG_PATHS       = ("/upload", "/download", "/export", "/import", "/backup")
SKIP_PATHS       = ("/favicon.ico", "/static", "/webfonts", "/manifest.json", "com.chrome.devtools.json")
UNRECORDED       = ("/admin",)
TIMEOUT          = 30
LONG_TIMEOUT     = 120
HEALTH_PATH      = "/api/v1/health"
LOCATION_TTL     = 60 * 60
LOCATION_LIMIT   = 10_000
# 3 sağlayıcı sırayla denenir; en kötü durumda kayıt ~4,5 sn gecikir (arka planda).
LOCATION_TIMEOUT = 1.5
BODY_LIMIT       = 256 * 1024


# Sırayla denenir: ip-api dakikada 45 istekle sınırlı, aşınca öteki sağlayıcılara düşülür. Sağlayıcı başına ad, adres, "kayıt yok"
# yanıtı ve alanların (`_FIELDS` sırasıyla) yanıttaki adı.
_FIELDS                                              = ("ulke", "il", "ilce", "isp", "sirket", "host")
_PROVIDERS                                           = (
    (
        "ip-api.com",
        "http://ip-api.com/json/{ip}?fields=status,country,regionName,city,isp,org,as",
        lambda veri: veri.get("status") == "fail",
        ("country", "regionName", "city", "isp", "org", "as"),
    ),
    ("ipapi.co", "https://ipapi.co/{ip}/json/", lambda veri: bool(veri.get("error")), ("country_name", "region", "city", "org", "org", "asn")),
    ("ipinfo.io", "https://ipinfo.io/{ip}/json", lambda veri: "bogon" in veri or not veri.get("country"), ("country", "region", "city", "org", "org", "org")),
)
_LOCATIONS : dict[str, tuple[float, dict[str, str]]] = {}


@cache_miss_protection
async def _locate(ip: str) -> dict[str, str]:
    # Sağlayıcı hatası yutulmaz: hepsi düşerse nedenleri istek satırının konum alanına yazılır.
    nedenler = []
    for ad, adres, kayit_yok, alanlar in _PROVIDERS:
        try:
            veri = (await global_request.fetch(adres.format(ip=ip), timeout=LOCATION_TIMEOUT)).json()
        except Exception as hata:
            nedenler.append(f"{ad}: {type(hata).__name__}")
            continue
        if kayit_yok(veri):
            nedenler.append(f"{ad}: kayıt yok")
            continue
        return {alan : veri.get(kaynak) or "" for alan, kaynak in zip(_FIELDS, alanlar, strict=True)}
    return {"hata" : "Konum bulunamadı (" + "; ".join(nedenler) + ")"}


async def ip_location(ip: str) -> dict[str, str]:
    """IP'nin ülke, il, ilçe, isp, şirket ve ağ (host) bilgisi; bulunamazsa nedeniyle `{"hata": ...}` (`Yerel IP`, `Geçersiz IP`,
    `Konum bulunamadı (<sağlayıcı>: <neden>; …)`). Başarılı sonuç süreçte bir saat tutulur; başarısız sonuç tutulmaz (tek bir geçici
    sağlayıcı hatası IP'yi bir saat konumsuz bırakmasın). Aynı IP'nin eş zamanlı soruları tek dış sorguda birleşir. Yerel ya da
    geçersiz IP dışarı sorulmaz: ip-api boş IP'de sunucunun kendi konumunu döner."""
    if (kayit := _LOCATIONS.get(ip)) and kayit[0] > monotonic():
        return kayit[1]
    try:
        if not ip_address(ip).is_global:
            return {"hata" : "Yerel IP"}
    except ValueError:
        return {"hata" : "Geçersiz IP"}

    veri = await _locate(ip)
    if "hata" not in veri:
        _LOCATIONS.pop(ip, None)
        _LOCATIONS[ip] = (monotonic() + LOCATION_TTL, veri)
        prune_bounded_cache(_LOCATIONS, LOCATION_LIMIT)
    return veri


def _location(detay: dict[str, str]) -> tuple[str, ...]:
    if "hata" in detay or not detay.get("ulke"):
        return ()
    il   = detay["il"].replace(" Province", "")
    ilce = detay["ilce"]
    return (detay["ulke"], il, *([ilce] if il != ilce else []), " ".join(detay["host"].split()[1:4]))


def _asn(detay: dict[str, str]) -> str | None:
    # Üç sağlayıcının ağ alanı da "AS<numara> <ad>" ile başlar; konum metni adı yazar, numarayı ayrı alan taşır.
    ilk = (detay.get("host") or "").split()[:1]
    return ilk[0] if ilk and ilk[0][:2] == "AS" and ilk[0][2:].isdigit() else None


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
        "konum"       : " | ".join(_location(detay)),
        "device"      : str(log["cihaz"]),
        "is_bot"      : is_bot,
        "bot_name"    : bot_name,
        "params"      : log["veri"],
        "timestamp"   : datetime_now().isoformat(),
        **({"asn" : asn} if (asn := _asn(detay)) else {}),
    }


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
    record     : Callable[[dict], Awaitable] | None = None,
    long_paths : tuple[str, ...] = (),
    skip_paths : tuple[str, ...] = (),
    skip       : Callable[[Request, Response], bool] | None = None,
    fields     : Callable[[Request, Response], Awaitable[dict | None]] | None = None,
    timeout    : float | None = TIMEOUT,
    api_keys   : bool = True,
):
    """Her isteği süresi, IP'si, cihazı, konumu ve verisiyle konsola yazan ara katman; `record` verilirse kaydı ona da verir (yönetim
    sayfaları `/admin` kaydedilmez). İstek `timeout` sn'de (yolu `LONG_PATHS` ya da `long_paths` içeriyorsa `LONG_TIMEOUT` sn'de)
    yanıtlanmazsa 504 döner; `timeout=None` süre sınırını uygulamaya bırakır (kendi süre ve hata sayfası katmanı olan uygulama).
    `/mcp` akış uzun sürebileceği için süreye girmez, gövdesi okunmaz ve yalnız 400 ve üstü yanıtı yazılır; MCP aracı çağrısı
    uygulamaya iç istek olarak (host `fastapi`) gelir ve `MCP » <operation_id>` satırıyla yazılır. Yolu `SKIP_PATHS` ya da
    `skip_paths` içeren ve `skip(request, response)` doğru olan istek günlüğe yazılmaz. `fields(request, response)` (async, yanıt döndükten
    sonra arka planda) döndürdüğü alanları günlüğe ekler ya da var olanın yerine koyar (`veri`, `method`; satıra `account`, `total`). `api_keys` açıkken
    `X-API-Key` taşıyan istekte geçerli anahtarın kimlik adı (`request.state.cred_name`), reddedilende anahtarın maskeli başı
    yazılır; anahtar doğrulamayan uygulama kapatır. Konteyner sağlık denetimi (yerel adresten `HEALTH_PATH`) konsola yazılmaz."""
    uzun_yollar = LONG_PATHS + tuple(long_paths)
    atlanan     = SKIP_PATHS + tuple(skip_paths)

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
            "veri"   : request.state.veri,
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
            yanit      = call_next(request)
            response   = await (asyncio.wait_for(yanit, timeout=sure) if sure else yanit)
            log["kod"] = response.status_code if response else 502
            if not response:
                response = JSONResponse(status_code=502, content={"ups" : "Yanıt Gelmedi.."})
        except asyncio.TimeoutError:
            log["kod"] = 504
            response   = JSONResponse(status_code=504, content={"ups" : "Zaman Aşımı.."})
            konsol.log("İstek zaman aşımı", {"yol" : yol, "sınır" : f"{sure} sn"}, "hata")
        except asyncio.CancelledError:
            log["kod"] = 499
            konsol.log("İstemci bağlantıyı kapattı", {"yol" : yol}, "uyari")
            raise
        except RuntimeError as exc:
            if "No response returned" in str(exc):
                konsol.log("Yanıt yok", {"yol" : yol}, "uyari")
                return Response(status_code=204)
            raise
        except Exception as exc:
            log["kod"] = 500
            response   = JSONResponse(status_code=500, content={"ups" : "Sunucu Hatası.."})
            konsol.log("Beklenmeyen hata", {"yol" : yol, "hata" : f"{type(exc).__name__}: {exc}"}, "hata")

        # Başarılı MCP isteğinin satırı aracın kendi iç isteğidir; akışın kendisi yalnız hatada yazılır.
        if (mcp and log["kod"] < 400) or any(p in yol for p in atlanan) or (skip and skip(request, response)):
            return response

        log["sure"] = time() - baslangic
        # Geçerli anahtarda kimlik adı, reddedilen anahtarda (401/403/429) maskeli anahtar gösterilir.
        if api_keys and (api_key := request.headers.get("X-API-Key")):
            log["cred"] = getattr(request.state, "cred_name", None) or f"{api_key[:12]}… ✗"
        if log["host"] == "fastapi":
            log["mcp"] = getattr(request.scope.get("route"), "operation_id", None) or yol
        spawn_task(_write(log, request, response, parsed_ua, record, fields))
        return response


async def _write(log: dict, request: Request, response: Response, parsed_ua, record, fields):
    proto = request.headers.get("X-Forwarded-Proto")
    url   = log["url"].replace(request.url.scheme, proto) if proto else log["url"]
    if url == f"http://127.0.0.1:{request.url.port}{HEALTH_PATH}":
        return
    if log.get("mcp"):
        url = f"MCP » {log['mcp']}"

    # Uygulamanın alanları (oturumdan hesap gibi) arka planda okunur: yanıtı geciktirmez; okunamazsa satır temel alanlarla yazılır.
    if fields:
        try:
            if ek := await fields(request, response):
                log.update(ek)
        except Exception as hata:
            konsol.log("İstek alanları okunamadı", {"hata" : f"{type(hata).__name__}: {hata}"}, "hata")

    detay    = await ip_location(log["ip"])
    location = _location(detay)
    konsol.log(request_text(
        url, log["method"], log["kod"], log["sure"], log["ip"], log["cihaz"],
        data  = log["veri"], request_id = log["id"], location = location, cred = log.get("cred"), account = log.get("account"),
        total = log.get("total"), location_note = None if location else detay.get("hata"),
    ), prepared=True)

    if record is None or any(p in log["url"] for p in UNRECORDED):
        return
    try:
        await record(request_document(log, detay, parsed_ua, request.headers.get("User-Agent", "")))
    except Exception as hata:
        konsol.log("İstek günlüğü kaydedilemedi", {"hata" : f"{type(hata).__name__}: {hata}"}, "hata")


async def bot_chart(collection, days: int = 7) -> dict:
    """Bot trafiği grafiği (`request_document` kayıtlarından): son `days` gün için en çok gelen 10 botun günlük serisi, toplamları ve
    bugünün (Türkiye saati) saatlik bot dağılımı. `collection` asenkron MongoDB koleksiyonudur. Aynı botun yazım farkları ("Curl",
    "curl") tek seridir; gösterilen ad serinin en yeni yazımıdır."""
    start_date  = datetime_now() - timedelta(days=days)
    today_start = to_turkey_time(datetime_now()).replace(hour=0, minute=0, second=0, microsecond=0).astimezone(timezone.utc)
    bots        = {"is_bot" : True, "bot_name" : {"$ne" : None}}

    async def aggregate(pipeline: list, length: int | None, **options) -> list:
        return await (await collection.aggregate(pipeline, **options)).to_list(length=length)

    daily_pipeline  = [
        {"$match" : {"timestamp" : {"$gte" : start_date}, **bots}},
        {
            "$group" : {
                "_id"   : {
                    "date"     : {"$dateToString" : {"format" : "%Y-%m-%d", "date" : "$timestamp", "timezone" : "Europe/Istanbul"}},
                    "bot_name" : {"$toLower" : "$bot_name"},
                },
                "count" : {"$sum" : 1},
            }
        },
        {"$sort" : {"_id.date" : 1}},
    ]
    top_pipeline    = [
        {"$match" : {"timestamp" : {"$gte" : start_date}, **bots}},
        {"$group" : {"_id" : {"key" : {"$toLower" : "$bot_name"}, "name" : "$bot_name"}, "count" : {"$sum" : 1}, "last" : {"$max" : "$timestamp"}}},
        {"$group" : {"_id" : "$_id.key", "count" : {"$sum" : "$count"}, "names" : {"$push" : {"last" : "$last", "name" : "$_id.name"}}}},
        {"$sort"  : {"count" : -1, "_id" : 1}},
        {"$limit" : 10},
    ]
    hourly_pipeline = [
        {"$match" : {"timestamp" : {"$gte" : today_start}, **bots}},
        {"$group" : {"_id" : {"$hour" : {"date" : "$timestamp", "timezone" : "Europe/Istanbul"}}, "count" : {"$sum" : 1}}},
        {"$sort"  : {"_id" : 1}},
    ]
    async with asyncio.TaskGroup() as tg:
        # Satır sayısı pencereyle sınırlı (gün × bot); kesilirse aynı günün botlarından rastgele biri düşer.
        daily_task  = tg.create_task(aggregate(daily_pipeline, None))
        top_task    = tg.create_task(aggregate(top_pipeline, 10, allowDiskUse=True))
        hourly_task = tg.create_task(aggregate(hourly_pipeline, 24))

    top_bots = top_task.result()
    names    = {bot["_id"] : max(bot["names"], key=lambda n: n["last"])["name"] for bot in top_bots}
    labels   = [to_turkey_time(datetime_now() - timedelta(days=days - i - 1)).strftime("%Y-%m-%d") for i in range(days)]
    series   = {bot["_id"] : dict.fromkeys(labels, 0) for bot in top_bots}
    for row in daily_task.result():
        if (seri := series.get(row["_id"]["bot_name"])) is not None and row["_id"]["date"] in seri:
            seri[row["_id"]["date"]] = row["count"]

    datasets = []
    for key, seri in series.items():
        data = [seri[date] for date in labels]
        datasets.append({"name" : names[key], "data" : data, "total" : sum(data)})

    return {
        "labels"              : labels,
        "datasets"            : datasets,
        "top_bots"            : [{"name" : names[bot["_id"]], "count" : bot["count"]} for bot in top_bots],
        "hourly_distribution" : [{"hour" : row["_id"], "count" : row["count"]} for row in hourly_task.result()],
    }
