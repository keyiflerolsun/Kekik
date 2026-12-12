# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import re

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
