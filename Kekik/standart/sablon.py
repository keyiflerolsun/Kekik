# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Şablon denetimleri: ön yüz kökündeki (`frontend`) `**/Templates/**/*.j2`, Jinja yorumları (`{# … #}`) atılmış metin."""

from .depo import files, text, front
import re

COMMENT   = re.compile(r"\{#.*?#\}", re.S)
STYLED    = re.compile(r"\sstyle\s*=\s*[\"']")
SCRIPT    = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.S | re.I)
DATA      = re.compile(r"type\s*=\s*[\"']application/(ld\+)?json[\"']", re.I)
# Şablon durumu ham dizeyle karşılaştırmaz, görünüm bayrak ya da hazır alan taşır Kural yalnız Jinja ifadesinde
# arar ve karşılaştırmanın iki yönünü, `in` listesini ve dizeyle `equalto` sınamasını tanır: alan adına bağlı eski kural (`.state ==`) `key ==`,
# `"x" in` ve `selectattr(…, "equalto", "x")` biçimlerini görmüyordu. Değişkenle karşılaştırma, var/yok denetimi (`length > 1`) ve dağıtım
# tablosu (`tablo[anahtar]`) serbest.
STATE     = re.compile(
    r"""(==|!=)\s*["']|["']\s*(==|!=)|\b(not\s+)?in\s*[\[(]\s*["']|["']\s+(not\s+)?in\b"""
    r"""|\bis\s+(not\s+)?(equalto|eq|sameas|ne)\b\s*\(?\s*["']|["'](equalto|eq|ne|==|!=)["']\s*,\s*["']"""
)
# Dizeyi şablonda bölmek ya da başını sınamak görünüm mantığıdır: parçalar ve bayrak görünümden gelir.
STRINGS   = re.compile(r"\.(startswith|endswith|split|rsplit|partition|rpartition|find|rfind)\s*\(")
# İkiden büyük sabit dilim sınırı (`[:5]`) görünümün adlı sabitidir: aynı sayı şablonda ikinci kez ayrı yazılıyordu. İlk öğeyi
# ayıran `[1:]` ve `[:1]` sınır değildir.
# Döngü başlığındaki sabit liste (`{% for x in ["a", "b"] %}`) karşılaştırma değildir: `in` kuralı başlığın ardından arar.
LOOP      = re.compile(r"\{%-?\s*for\b.*?\bin\b", re.S)
SLICE     = re.compile(r"\[\s*(-?\d*)\s*:\s*(-?\d*)\s*\]")
# Karşılaştırmanın bir yanı ikiden büyük sabit sayı (`length > 6`, `>= 600`, `== 429`): eşik görünümün adlı sabiti ya da bayrağıdır,
# aynı sayı iki yerde yazılmaz. Var/yok ve tek/çok (`> 0`, `> 1`, `<= 1`) eşik değildir.
THRESHOLD = re.compile(r"(?:==|!=|<=|>=|<|>)\s*-?(?:[2-9]|\d{2,})(?:\.\d+)?\b|\b(?:[2-9]|\d{2,})(?:\.\d+)?\s*(?:==|!=|<=|>=|<|>)")
# Görünür metin: en az üç harfli metin düğümü ve düz metinli erişilebilirlik/ipucu öznitelikleri. Jinja ifadesi ve etiketi
# metinden atılır: `>Toplam {{ n }} karar<` gibi ifadeye bitişik metin de sayılır.
JINJA     = re.compile(r"\{\{.*?\}\}|\{%.*?%\}", re.S)
SILENT    = re.compile(r"<(script|style)\b.*?</\1\s*>|<!--.*?-->", re.S | re.I)
WORDS     = re.compile(r">\s*([^<>{}]*[A-Za-zÇĞİÖŞÜçğıöşü]{3,}[^<>{}]*)<")
LABELLED  = re.compile(r"\s(aria-label|title|placeholder|alt)\s*=\s*([\"'])((?:(?!\2).)*)\2", re.S)
LETTERS   = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşü]{3,}")
# İfade içindeki dizge (`{% set x = 'Hesap' %}`, `{{ 'Hata' if … }}`, makro varsayılanı) büyük harfli sözcükle başlıyor ya da iki
# sözcüklü öbek taşıyorsa metindir. Sınıf, anahtar, rota, dosya ve yazı tipi adı (`' is-closed'`, `'SourceSerif4'`) serbest; tek
# küçük harfli sözcük (`' kararı'`) sınıf adından ayrılamaz, kural onu yakalamaz.
LITERAL  = re.compile(r"""(["'])((?:(?!\1).)*)\1""", re.S)
PHRASE  = re.compile(r"^\s*[A-ZÇĞİÖŞÜ][a-zçğıöşü]+\b|[A-Za-zÇĞİÖŞÜçğıöşü]{2,} [A-Za-zÇĞİÖŞÜçğıöşü]{2,}")
# Jinja `text.copy` önce sözlüğün yöntemini bulur: metin yerine `<built-in method copy …>` çizilir (Word ↔ UDF). Çağrısız
# erişimde yöntem adı metin anahtarı olamaz; `d.items()` gibi çağrı serbest.
METHODS = re.compile(r"\.(clear|copy|items|keys|get|pop|popitem|update|values|setdefault|fromkeys)\b(?!\s*\()")


def templates():
    return [path for path in files(".j2", front()) if "/Templates/" in path] if front() else []


def plain(path):
    return COMMENT.sub("", text(path))


def matching(rule):
    return {path for path in templates() if rule(plain(path))}


def inline_styles():
    return matching(STYLED.search)


def inline_scripts():
    return matching(lambda html: any("src=" not in attrs and body.strip() and not DATA.search(attrs) for attrs, body in SCRIPT.findall(html)))


def expressions(rule):
    return matching(lambda html: any(rule(expression) for expression in JINJA.findall(html)))


def state_comparisons():
    return expressions(lambda expression: STATE.search(LOOP.sub("", expression)))


def string_methods():
    return expressions(STRINGS.search)


def slice_bounds():
    return expressions(lambda expression: any(bound and abs(int(bound)) >= 2 for found in SLICE.finditer(expression) for bound in found.groups()))


def number_thresholds():
    return expressions(lambda expression: THRESHOLD.search(expression))


def visible_text(html):
    labels  = any(LETTERS.search(value) and "{{" not in value for _, _, value in LABELLED.findall(html))
    phrases = any(PHRASE.search(value) for expression in JINJA.findall(html) for _, value in LITERAL.findall(expression))
    return labels or phrases or bool(WORDS.search(SILENT.sub("", JINJA.sub("", html))))


def visible_texts():
    return matching(visible_text)


def method_keys(html):
    return any(METHODS.search(expression) for expression in JINJA.findall(html))


def dict_method_keys():
    return matching(method_keys)
