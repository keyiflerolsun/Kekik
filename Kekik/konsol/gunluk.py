# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from logging.handlers import WatchedFileHandler
from datetime         import datetime, timezone
from pathlib          import Path
from rich.markup      import escape
from urllib.parse     import urlsplit
import json, logging, os, re, sys

# İstek satırının terminal görünümü: başlıkta yöntem, durum, süre ve yol (araları eşit ikişer boşluk); altında `│ Etiket : değer`
# ayrıntıları. Renkler yalnız terminaldedir: konsol.log ve jsonl'deki metin renksiz çizilir.
LABEL   = 9
VALUE   = 120  # Parametre değerinin terminaldeki en çok karakteri; jsonl'deki veri alanı kırpılmaz.
# Palet (Dracula) temadan bağımsız sabit renklerdir: Konsol truecolor kullanır.
RED     = "#ff5555"
CORAL   = "#ff875f"
COPPER  = "#d7875f"
GREEN   = "#50fa7b"
LIME    = "#87d700"
MOSS    = "#5faf5f"
TEAL    = "#2dd4bf"
MINT    = "#87ffd7"
YELLOW  = "#f1fa8c"
GOLD    = "#ffd700"
ORANGE  = "#ffb86c"
CYAN    = "#8acefb"
BLUE    = "#60a5fa"
SILVER  = "#94a3b8"
PURPLE  = "#bd93f9"  # Tablo başlıkları.
COMMENT = "#6272a4"  # Zaman damgası, ayraçlar (│ : · | =) ve olay alan etiketleri.
STATUS  = ((500, f"bold {RED}"), (400, f"bold {YELLOW}"), (300, f"bold {CYAN}"), (200, f"bold {GREEN}"))
SLOW    = ((3, f"bold {RED}"), (1, f"bold {YELLOW}"))

# Denetim karakteri (satır sonu, ESC …) günlük alanında görünür kaçışa (`\x0a`) çevrilir: değer satırını ve terminali bozmaz.
CONTROL = re.compile(r"[\x00-\x1f\x7f-\x9f]")


def clean(value, keep=""):
    """Dışarıdan gelen değerin günlükte yazılan biçimi: denetim karakterleri `\\xNN` olur; `keep` içindekiler (ör. çok satırlı olay
    değerinde satır sonu) kalır."""
    return CONTROL.sub(lambda match: match[0] if match[0] in keep else f"\\x{ord(match[0]):02x}", str(value))


def safe(value):
    # İstek satırındaki dış değer: önce denetim karakteri, sonra markup kaçışı (köşeli parantez markup sanılıp yutulmasın).
    return escape(clean(value))


class RequestLine(str):
    """İstek satırının hazır markup metni; jsonl alanları (`fields`) görünümden ayrıştırılmaz, değerlerin kendisinden yazılır: görünüm
    yolu ve süreyi kısaltır, kayıt tam URL'yi ve saniyeyi taşır."""

    def __new__(cls, text, fields):
        line        = super().__new__(cls, text)
        line.fields = fields

        return line


def duration_text(seconds):
    """Süre: 1 ms altı µs, 1 sn altı ms, 1 dakika altı iki haneli sn, üstü "1 dk 30 sn" ve "2 sa 14 dk" (sıfır olan parça yazılmaz). Birim
    yuvarlanmış değere göre seçilir (999,6 µs → 1ms, 999,6 ms → 1.00s, 59,996 sn → 1 dk)."""
    micro = round(float(seconds) * 1_000_000)
    if micro < 1000:
        return f"{micro}µs"

    if (milli := round(micro / 1000)) < 1000:
        return f"{milli}ms"

    if round(micro / 10_000) < 6000:
        return f"{micro / 1_000_000:.2f}s"

    total = round(micro / 1_000_000)
    if total >= 3600:
        total = round(total / 60)
        parts = ((total // 60, "sa"), (total % 60, "dk"))
    else:
        parts = ((total // 60, "dk"), (total % 60, "sn"))

    return " ".join(f"{value} {unit}" for value, unit in parts if value)


def short(value):
    """Parametre değeri tek satır (denetim karakteri kaçar) ve en çok VALUE karakter; fazlası `…` ile kesilir. Sözlük ve liste JSON."""
    text = clean(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str))
    return escape(text if len(text) <= VALUE else text[: VALUE - 1] + "…")


def detail(label, value, color=COMMENT):
    return f"  [{COMMENT}]│[/] [{color}]{label:<{LABEL}}[/] [{COMMENT}]:[/] {value}"


def request_text(
    url,
    method,
    status,
    duration,
    ip,
    device,
    data          = None,
    request_id    = None,
    location      = (),
    account       = None,
    cred          = None,
    total         = None,
    location_note = None,
    error         = None,
    asn           = None
):
    """İstek satırı (`konsol.log(satır, prepared=True)`). `url` `MCP » araç` ise MCP aracı satırıdır: yöntem sütununda MCP, yol
    yerine araç adı. `duration` saniye; `location`: ülke, il, ilçe … ve sonda servis sağlayıcı; yoksa `location_note` (çözülemeyen
    konumun nedeni) gri italik yazılır; `error`: düşen isteğin ya da MCP aracının hatası; `asn` (`AS15169`) yalnız kayıt alanıdır,
    satırda sağlayıcı adı zaten görünür. Dışarıdan gelen her değer bir kez `safe`'ten (ya da `short`'tan) geçer."""
    mcp     = str(url).startswith("MCP » ")
    target  = str(url)[len("MCP » ") :] if mcp else urlsplit(str(url)).path or str(url)
    status  = int(status)
    seconds = float(duration)
    painted = next((color for floor, color in STATUS if status >= floor), f"bold {CORAL}")
    pace    = next((color for floor, color in SLOW if seconds >= floor), f"bold {BLUE}")
    verb    = "MCP" if mcp else clean(method)
    lines   = [
        f"[bold {CORAL}]{escape(verb)}[/]  [{painted}]{status}[/]  [{pace}]{duration_text(seconds)}[/]  [bold {CYAN}]{safe(target)}[/]"
    ]
    if total is not None:
        lines[0] += f"  [{COMMENT}]·[/] [bold {ORANGE}]{total} sonuç[/]"

    if data:
        pairs = data.items() if isinstance(data, dict) else [(None, data)]
        lines.append(detail("Parametre", f" [{COMMENT}]|[/] ".join(
            f"[{LIME}]{safe(key)}[/][{COMMENT}]=[/][{TEAL}]{short(value)}[/]" if key is not None else f"[{TEAL}]{short(value)}[/]"
            for key, value in pairs
        )))

    if account:
        lines.append(detail("Hesap", f"[bold {GOLD}]{safe(account)}[/]"))

    if cred:
        lines.append(detail("Cred", f"[{ORANGE}]{safe(cred)}[/]"))

    client  = [f"[{RED}]{safe(ip)}[/]"] if ip else []
    client += [f"[{MOSS}]{safe(part)}[/]" for part in location[:-1]] + [f"[{SILVER}]{safe(part)}[/]" for part in location[-1:]]
    if not location and location_note:
        client.append(f"[italic {COMMENT}]{safe(location_note)}[/]")

    if client:
        lines.append(detail("İstemci", f" [{COMMENT}]·[/] ".join(client)))

    if device:
        lines.append(detail("Cihaz", f"[{MINT}]{safe(device)}[/]"))

    if request_id:
        lines.append(detail("Takip ID", f"[{COPPER}]{safe(request_id)}[/]"))

    if error:
        lines.append(detail("Hata", f"[bold {RED}]{safe(error)}[/]", RED))

    # Alanlar eski düz metin ayrıştırmasıyla aynı: denetim karakteri kaçmış ve kırpılmamış değerler. Süre mikro saniye kesinliğinde
    # saniye: kayıttan yeniden çizilen satır (`python -m Kekik.konsol`) terminaldekiyle aynı µs/ms değerini gösterir.
    plain    = lambda value: clean(value).strip()
    fields   = {
        "format"  : "mcp_istek" if mcp else "web_istek",
        "url"     : plain(str(url)[len("MCP » ") :] if mcp else url),
        "metod"   : str(method),
        "kod"     : status,
        "sure_sn" : round(seconds, 6),
        "ip"      : plain(ip or ""),
        "cihaz"   : plain(device or ""),
    }
    optional = {
        "istek_id" : request_id,
        "hesap"    : account,
        "veri"     : data,
        "konum"    : " | ".join(clean(part) for part in location) if location else location_note,
        "cred"     : cred,
        "hata"     : error,
        "asn"      : asn,
    }
    fields  |= {name : plain(value) for name, value in optional.items() if value}
    if total is not None:
        fields["sonuc"] = int(total)

    return RequestLine("\n".join(lines), fields)

def file_logger(name, path, pattern):
    # Süreç yalnız ekler; döndürmeyi host'taki logrotate yapar (rename, copytruncate değil). Aynı dosyaya birden çok süreç (web
    # işçileri) yazar: süreç içi döndürme (RotatingFileHandler) birbirinin dosyasını taşıyıp kayıt kaybettirir.
    handler = WatchedFileHandler(path, encoding="utf-8")
    handler.setFormatter(logging.Formatter(pattern))
    logger           = logging.getLogger(name)
    logger.propagate = False
    logger.setLevel(logging.INFO)
    logger.addHandler(handler)

    return logger


def open_logs():
    """KEKIK_LOG_DIR verilmemişse dosya yazılmaz, yalnız terminal: döndürmesi kurulu olmayan yerde dosya sınırsız büyürdü. Değer
    ortamdan okunur: konsolu alan her araç (derleme, betikler) uygulamanın ayarlarını yüklemeden çalışır. Standart girdiden verilen betik
    (`python -`, `python < betik`) uygulamanın ortamında koşsa da uygulama değildir: olayları dosyaya değil yalnız terminale yazılır."""
    if not (folder := os.environ.get("KEKIK_LOG_DIR")) or sys.argv[0] in ("-", ""):
        return None

    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    plain   = file_logger("kekik.konsol", folder / "konsol.log", "%(asctime)s | %(message)s")
    records = file_logger("kekik.konsol.json", folder / "konsol.jsonl", "%(message)s")

    return plain, records


# Kaydı yazan süreç (ör. Docker servisi): aynı günlük dizinini paylaşan süreçlerin satırları ayrılır. Değişken yoksa alan yazılmaz.
KAYNAK = os.environ.get("KEKIK_KAYNAK") or None


def record(text, fields=None):
    """jsonl kaydı: düz metin, varsa kaynak (KEKIK_KAYNAK) ve yapısal alanlar (olayın alanları ya da istek satırının `fields`'ı)."""
    return {"ts" : datetime.now(timezone.utc).isoformat(), "text" : text} | ({"kaynak" : KAYNAK} if KAYNAK else {}) | (fields or {})


def write_logs(logs, row):
    plain, records = logs
    plain.info(row["text"])
    records.info(json.dumps(row, ensure_ascii=False, default=str))
