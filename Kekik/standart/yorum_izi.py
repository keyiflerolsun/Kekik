# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Yorumda iç süreç izi: yorum "neden"i anlatır; kullanıcının karar, istek, bulgu ve onay etiketi, yılsız gün-ay takvim etiketi,
göreli zaman ("üç gün önce", "dün") ve parantezli madde kodu ("(K13)", "madde T19") koda girmez: iz commit mesajındadır, ölçüm
sayısı ve gerekçe yorumda kalır. Yıllı tarih (verinin ve örneğin günü) iz değildir; tırnak içindeki metin biçim örneğidir, okunmaz.
Projenin kendi iz kalıpları (ekip ve iş adları) ayardan gelir (`team_traces`); `calendar` dosyalarında gün-ay sayılmaz (yasal günler).

Okunan yorumlar: Python `#` ve belge dizgisi, JS `//` ve `/* */`, CSS `/* */`, HTML ve Jinja `<!-- -->` ile `{# #}`, TOML, sh,
YAML, conf ve Dockerfile `#`. Markdown belgedir, okunmaz. Dosya başına iz sayısı."""

from .depo   import cached, all_files, text, setting, scan, scanned, of_type
from pathlib import Path
import ast, re, tokenize

MONTHS  = "Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık|Oca|Şub|Mar|Nis|May|Haz|Tem|Ağu|Eyl|Eki|Kas|Ara"
DAY     = rf"[\s,]+\d{{1,2}}\s+(?:{MONTHS})\b"
GENERAL = (
    # Kullanıcı etiketi ardındaki günle tek izdir: gün-ay kalıbından önce denenir
    rf"\b[Kk]ullanıcı\s+(?:kararı|isteği|bulgusu|onayı)\b(?:{DAY})?",
    # Parantez etiketi tarihle ya da tek başına: "(kullanıcı isteklerine yer bırak)" iz değildir
    rf"\([Kk]ullanıcı(?:{DAY}|\s*[),:])",
    r"\b[Kk]ullanıcı:",
    # Madde kodu parantezde ya da "madde" ile: çıplak harf-sayı model ve norm adıdır (T14, D2)
    r"\((?:[DKLT]\d{1,3})\)|\bmadde\s+[DKLT]\d{1,3}\b",
    # Göreli zaman okunduğu güne göre kayar: verinin günü yıllı yazılır
    r"\b(?:\d+|[Bb]ir|[İi]ki|[Üü]ç|[Dd]ört|[Bb]eş|[Aa]ltı|[Yy]edi)\s+(?:gün|hafta|ay)\s+önce\b",
    r"\b[Dd]ün\b|\b[Gg]eçen\s+(?:hafta|ay)\b|\b[Aa]yın\s+\d{1,2}\b",
    rf"(?<![\"'\d])\b\d{{1,2}}\s+(?:{MONTHS})\b(?!\s+\d{{4}}\b)",
)
DATE    = re.compile(rf"\d{{1,2}}\s+(?:{MONTHS})")
BLOCK   = re.compile(r"/\*.*?\*/", re.S)
LINE    = re.compile(r"(?<![:\"'\w\\])//[^\n]*")
MARKUP  = re.compile(r"\{#.*?#\}|<!--.*?-->", re.S)
QUOTED  = re.compile(r'"[^"\n]*"')
HASH    = re.compile(r"(?:^|(?<=\s))#(?![!{])[^\n]*", re.M)
OWNERS  = (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)
KINDS   = {
    ".py"    : "python", ".js"   : "script", ".mjs" : "script", ".css" : "sheet", ".html" : "markup", ".j2" : "markup",
    ".jinja" : "markup", ".toml" : "hash", ".sh" : "hash", ".yml" : "hash", ".yaml" : "hash", ".conf" : "hash",
}


@cached
def pattern():
    """Genel kalıplar ve projenin `team_traces` kalıpları tek düzenli ifadede; genel kalıplar önce denenir."""
    return re.compile("|".join((*GENERAL, *setting("team_traces"))))


def docstrings(owners):
    return [doc for node in owners if (doc := ast.get_docstring(node, clean=False))]


def python_comments(source):
    try:
        found = scan(source)[1]
        tree  = ast.parse(source)
    except (SyntaxError, tokenize.TokenError):
        return []

    return [*found, *docstrings(node for node in ast.walk(tree) if isinstance(node, OWNERS))]


def comments(path, source):
    name = Path(path).name
    kind = "hash" if name == "Dockerfile" else KINDS.get(Path(path).suffix)
    match kind:
        case "python": return python_comments(source)
        case "script": return BLOCK.findall(source) + LINE.findall(BLOCK.sub("", source))
        case "sheet":  return BLOCK.findall(source)
        case "markup": return MARKUP.findall(source)
        case "hash":   return HASH.findall(source)

    return []


def matches(found, calendar=False):
    """Yorumlardaki izler; `calendar` dosyasında yalnız gün-ay olan iz sayılmaz."""
    hits = [hit for comment in found for hit in pattern().findall(QUOTED.sub('""', comment))]
    return [hit for hit in hits if not (calendar and DATE.fullmatch(hit))]


def traces(path, source, calendar=False):
    """Verilen metnin yorumlarındaki izler; `path` yalnız türü söyler."""
    return matches(comments(path, source), calendar)


def file_comments(path):
    """İzlenen dosyanın yorumları; Python'da ortak ağaç ve sözcük geçişi kullanılır."""
    if path.endswith(".py"):
        return [*scanned(path)[1], *docstrings(of_type(path, *OWNERS))]

    return comments(path, readable(path))


def readable(path):
    """İzlenen metin dosyası; ikili ya da UTF-8 olmayan dosya okunmaz."""
    try:
        return text(path)
    except (UnicodeDecodeError, OSError):
        return ""


def comment_traces():
    """Dosya başına yorumdaki iç süreç izi sayısı."""
    calendar = set(setting("calendar"))
    found    = {}
    for path in all_files():
        if Path(path).suffix in KINDS or Path(path).name == "Dockerfile":
            if count := len(matches(file_comments(path), path in calendar)):
                found[path] = count

    return found
