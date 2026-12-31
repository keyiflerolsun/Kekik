# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Varlık denetimleri: JS dinleyicisi, `matchMedia` kırılımı, dosya adı ve frontend dosyasının boyu."""

from .depo    import all_files, text, setting, front, vendored
from .kirilim import WIDTH, breakpoints, off_scale, scale
import re

# Frontend dosyasının satır sınırı (CSS, JS, şablon): 1.500 satırlık modülde bir bileşenin kuralları dosyanın üç yerine dağılıyordu
# (koyu tema ve dokunmatik blokları sonda). Python'un 250'si kural başına çok satırlı CSS'te bölümü parçalıyor; bölümler 100–450 satır.
FRONT_LIMIT = 800
FRONT       = (".css", ".js", ".j2")
KEBAB       = re.compile(r"_?[a-z0-9]+(-[a-z0-9]+)*")
LISTENER    = re.compile(r"\baddEventListener\s*\(")
MATCHES     = re.compile(r"\bmatchMedia\s*\(")
ABORT       = re.compile(r"\s*['\"`]abort['\"`]")
SIGNAL      = re.compile(r"\b\w*[sS]ignal\??\.$")
QUOTES      = "'\"`"


def owned():
    """Projenin kendi statik varlıkları ve şablonları; üçüncü taraf dosyalar dışarıda."""
    public = [path for path in all_files() if front() and path.startswith(front()) and ("/Static/" in path or "/Templates/" in path)]
    return [path for path in public if not vendored(path)]


def scripts():
    return [path for path in owned() if "/Static/JS/" in path and path.endswith(".js") and not path.endswith(".min.js")]


def arguments(source, start):
    """Açılan parantezden kapanana dek çağrının argüman metni; string'ler ve yorumlar parantez sayılmaz."""
    depth, index, quote = 1, start, None
    while depth and index < len(source):
        char = source[index]
        if quote:
            index += 2 if char == "\\" else 1
            quote  = None if char == quote else quote

            continue

        if source.startswith(("//", "/*"), index):
            end   = "\n" if source[index + 1] == "/" else "*/"
            found = source.find(end, index)
            index = len(source) if found < 0 else found + len(end)

            continue

        quote  = char if char in QUOTES else None
        depth += {"(" : 1, ")" : -1}.get(char, 0)
        index += 1

    return source[start:index - 1]


def unsignalled_listeners():
    """Her `addEventListener` çağrısı seçeneklerinde `signal` taşır (sökülebilir dinleyici); seçenek nesnesi çağrıda yazılır.
    Sinyalin kendi `abort` olayı dinleyicisi sökümün kendisidir: aynı sinyali taşısa abort'ta olaydan önce sökülür, hiç çalışmaz.
    Sayfası yerinde değişmeyen projede (`page_listeners`) dinleyici sayfayla ölür, söküm aranmaz."""
    if setting("page_listeners"):
        return set()

    return {path for path in scripts() if any(unsignalled(text(path), found) for found in LISTENER.finditer(text(path)))}


def unsignalled(source, found):
    call = arguments(source, found.end())
    return "signal" not in call and not (ABORT.match(call) and SIGNAL.search(source, 0, found.start()))


def long_fronts():
    """Satır sınırını (FRONT_LIMIT) aşan CSS, JS ve şablon (frontend dışındaki şablon kökleri `extra_templates` dahil, ör. posta); parça
    bileşen ya da bölüm başına ayrı dosyadır."""
    extra = [path for path in all_files() if path.startswith(tuple(setting("extra_templates")))]
    return {path for path in [*owned(), *extra] if path.endswith(FRONT) and len(text(path).splitlines()) > FRONT_LIMIT}


def file_names():
    """Statik varlık ve şablon adı kebab-case; baştaki `_` parça şablonu (include) işaretidir."""
    return {path for path in owned() if not KEBAB.fullmatch(path.rpartition("/")[2].split(".")[0])}


def media_queries(path):
    return [arguments(text(path), found.end()) for found in MATCHES.finditer(text(path))]


def js_breakpoints():
    """Genişlikli `matchMedia` yalnız kırılım listesinin dosyasında (`breakpoints`); oradaki sorgular da listede ve projenin sözdiziminde."""
    listed = breakpoints()
    return {path for path in scripts() if any(off_scale(query, listed) if path == scale() else WIDTH.search(query) for query in media_queries(path))}
