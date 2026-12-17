# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .seri import day_window, hourly_counts
import asyncio, re

# User-Agent'ta tam sözcük olarak (harf duyarsız) geçtiğinde isteği bot sayan kalıplar ve her kalıbın tek adı: aynı bot hangi
# yazımla gelirse gelsin aynı adla (aynı istatistik serisiyle) kaydedilir. Sıra eşleşme önceliğidir (uzun kalıp kısasından önce).
# Uygulama kütüphaneleri (iOS CFNetwork, Android okhttp) listede yok: gerçek okurun uygulama isteğidir.
BOT_UA_PATTERNS = {
    "googlebot"           : "Googlebot",
    "bingbot"             : "bingbot",
    "yandexbot"           : "YandexBot",
    "baiduspider"         : "Baiduspider",
    "duckduckbot"         : "DuckDuckBot",
    "slurp"               : "Yahoo! Slurp",
    "applebot"            : "Applebot",
    "facebookexternalhit" : "facebookexternalhit",
    "twitterbot"          : "Twitterbot",
    "linkedinbot"         : "LinkedInBot",
    "ahrefsbot"           : "AhrefsBot",
    "semrushbot"          : "SemrushBot",
    "mj12bot"             : "MJ12bot",
    "dotbot"              : "DotBot",
    "petalbot"            : "PetalBot",
    "bytespider"          : "Bytespider",
    "gptbot"              : "GPTBot",
    "claudebot"           : "ClaudeBot",
    "anthropic"           : "Anthropic",
    "headlesschrome"      : "HeadlessChrome",
    "headless"            : "Headless",
    "phantomjs"           : "PhantomJS",
    "phantom"             : "PhantomJS",
    "selenium"            : "Selenium",
    "puppeteer"           : "Puppeteer",
    "playwright"          : "Playwright",
    "python-requests"     : "python-requests",
    "python-urllib"       : "Python-urllib",
    "python-httpx"        : "python-httpx",
    "httpx"               : "python-httpx",
    "aiohttp"             : "aiohttp",
    "go-http-client"      : "Go-http-client",
    "http-client"         : "http-client",
    "curl"                : "curl",
    "wget"                : "Wget",
    "java"                : "Java",
    "axios"               : "axios",
    "node-fetch"          : "node-fetch",
    "undici"              : "undici",
    "postmanruntime"      : "PostmanRuntime",
    "postman"             : "PostmanRuntime",
    "insomnia"            : "Insomnia",
    "httpie"              : "HTTPie",
    "spider"              : "Spider",
    "crawler"             : "Crawler",
    "scraper"             : "Scraper",
}

_BOT_UA = re.compile(r"\b(?:" + "|".join(map(re.escape, BOT_UA_PATTERNS)) + r")\b", re.IGNORECASE)

# user_agents'ın ad bulamadığında verdiği genel aileler: ad sayılmaz.
_GENERIC_FAMILIES = {"other", "unknown", "bot", "generic"}

def detect_bot(parsed_ua, ua_string: str) -> tuple[bool, str | None]:
    """İsteğin bot olup olmadığını ve adını yalnız User-Agent'tan döndürür: user_agents ayrıştırması (`parsed_ua.is_bot`) ya da
    bilinen kalıplardan biri. Ad eşleşen kalıbın tablodaki adıdır ("Googlebot", "curl"); yoksa user_agents'ın ailesi, o da yoksa "Bot".
    Konum ve ağ (veri merkezi, VPN) bakılmaz: VPN'li okur bot değildir."""
    match = _BOT_UA.search(ua_string or "")
    name  = BOT_UA_PATTERNS[match.group(0).lower()] if match else None

    # parsed_ua user_agents nesnesidir; Kekik o kütüphaneye bağlanmaz, alan yoksa bu sinyal atlanır.
    try:
        parsed_bot = bool(parsed_ua.is_bot)
        family     = parsed_ua.browser.family if parsed_bot and parsed_ua.browser else None
    except Exception:
        parsed_bot, family = False, None

    if not (parsed_bot or match):
        return False, None

    if not name and family and family.lower() not in _GENERIC_FAMILIES:
        name = family

    return True, name or "Bot"


async def bot_chart(collection, days: int = 7) -> dict:
    """Bot trafiği grafiği (`request_document` kayıtlarından): son `days` gün için en çok gelen 10 botun günlük serisi, toplamları ve
    son 24 saatin (Türkiye saati) saatlik bot dağılımı. `collection` asenkron MongoDB koleksiyonudur. Aynı botun yazım farkları ("Curl",
    "curl") tek seridir; gösterilen ad serinin en yeni yazımıdır."""
    start_date, labels = day_window(days)
    bots               = {"is_bot" : True, "bot_name" : {"$ne" : None}}

    async def aggregate(pipeline: list, length: int | None, **options) -> list:
        return await (await collection.aggregate(pipeline, **options)).to_list(length=length)

    daily_pipeline = [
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
    top_pipeline   = [
        {"$match" : {"timestamp" : {"$gte" : start_date}, **bots}},
        {"$group" : {"_id" : {"key" : {"$toLower" : "$bot_name"}, "name" : "$bot_name"}, "count" : {"$sum" : 1}, "last" : {"$max" : "$timestamp"}}},
        {"$group" : {"_id" : "$_id.key", "count" : {"$sum" : "$count"}, "names" : {"$push" : {"last" : "$last", "name" : "$_id.name"}}}},
        {"$sort"  : {"count" : -1, "_id" : 1}},
        {"$limit" : 10},
    ]
    async with asyncio.TaskGroup() as tg:
        # Satır sayısı pencereyle sınırlı (gün × bot); kesilirse aynı günün botlarından rastgele biri düşer.
        daily_task  = tg.create_task(aggregate(daily_pipeline, None))
        top_task    = tg.create_task(aggregate(top_pipeline, 10, allowDiskUse=True))
        hourly_task = tg.create_task(hourly_counts(collection, bots))

    top_bots = top_task.result()
    names    = {bot["_id"] : max(bot["names"], key=lambda n: n["last"])["name"] for bot in top_bots}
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
        "hourly_distribution" : hourly_task.result(),
    }
