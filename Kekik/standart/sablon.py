# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Şablon denetimleri: frontend kökündeki (`frontend`) `**/Templates/**/*.j2`, Jinja yorumları (`{# … #}`) atılmış metin; bir de o şablonları
çizen Python ortamı."""

from .depo import files, text, setting, front, under, of_type
import ast, re

COMMENT   = re.compile(r"\{#.*?#\}", re.S)
STYLED    = re.compile(r"\sstyle\s*=\s*[\"']")
SCRIPT    = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.S | re.I)
DATA      = re.compile(r"type\s*=\s*[\"']application/(ld\+)?json[\"']", re.I)
# Şablon durumu ham dizeyle karşılaştırmaz, görünüm bayrak ya da hazır alan taşır Kural yalnız Jinja ifadesinde
# arar ve karşılaştırmanın iki yönünü, `in` listesini ve dizeyle `equalto` sınamasını tanır: yalnız alan adına bağlı kural (`.state ==`) `key ==`,
# `"x" in` ve `selectattr(…, "equalto", "x")` biçimlerini görmezdi. Değişkenle karşılaştırma, var/yok denetimi (`length > 1`) ve dağıtım
# tablosu (`tablo[anahtar]`) serbest.
STATE     = re.compile(
    r"""(==|!=)\s*["']|["']\s*(==|!=)|\b(not\s+)?in\s*[\[(]\s*["']|["']\s+(not\s+)?in\b"""
    r"""|\bis\s+(not\s+)?(equalto|eq|sameas|ne)\b\s*\(?\s*["']|["'](equalto|eq|ne|==|!=)["']\s*,\s*["']"""
)
# Dizeyi şablonda bölmek ya da başını sınamak görünüm mantığıdır: parçalar ve bayrak görünümden gelir.
STRINGS   = re.compile(r"\.(startswith|endswith|split|rsplit|partition|rpartition|find|rfind)\s*\(")
# İkiden büyük sabit dilim sınırı (`[:5]`) görünümün adlı sabitidir: yoksa aynı sayı şablonda ikinci kez ayrı yazılırdı. İlk öğeyi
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
# İfade içindeki string (`{% set x = 'Hesap' %}`, `{{ 'Hata' if … }}`, makro varsayılanı) büyük harfli sözcükle başlıyor ya da iki
# sözcüklü öbek taşıyorsa metindir. Sınıf, anahtar, rota, dosya ve yazı tipi adı (`' is-closed'`, `'SourceSerif4'`) serbest; tek
# küçük harfli sözcük (`' kararı'`) sınıf adından ayrılamaz, kural onu yakalamaz.
LITERAL  = re.compile(r"""(["'])((?:(?!\1).)*)\1""", re.S)
PHRASE  = re.compile(r"^\s*[A-ZÇĞİÖŞÜ][a-zçğıöşü]+\b|[A-Za-zÇĞİÖŞÜçğıöşü]{2,} [A-Za-zÇĞİÖŞÜçğıöşü]{2,}")
# Bütün sözcükleri tireli küçük harf olan öbek (`'kp-sutunlu kp-cift'`) sınıf listesidir, metin değil.
CLASSES = re.compile(r"\s*[a-z][a-z0-9]*(?:-[a-z0-9]+)+(?:\s+[a-z][a-z0-9]*(?:-[a-z0-9]+)+)*\s*")
# Jinja `text.copy` önce sözlüğün yöntemini bulur: metin yerine `<built-in method copy …>` çizilir (Word ↔ UDF). Çağrısız
# erişimde yöntem adı metin anahtarı olamaz; `d.items()` gibi çağrı serbest.
METHODS = re.compile(r"\.(clear|copy|items|keys|get|pop|popitem|update|values|setdefault|fromkeys)\b(?!\s*\()")


def templates():
    return [path for path in files(".j2", front()) if under(path, "/Templates/")] if front() else []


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


def code(html):
    """İfadeler, tırnak içleri boş: `tr('common.copy')` içindeki ad yöntem erişimi değildir."""
    return [LITERAL.sub("''", expression) for expression in JINJA.findall(html)]


def outside_strings(rule):
    return matching(lambda html: any(map(rule, code(html))))


def state_comparisons():
    return expressions(lambda expression: STATE.search(LOOP.sub("", expression)))


def string_methods():
    return outside_strings(STRINGS.search)


def slice_bounds():
    return outside_strings(lambda expression: any(bound and abs(int(bound)) >= 2 for found in SLICE.finditer(expression) for bound in found.groups()))


def number_thresholds():
    return outside_strings(THRESHOLD.search)


def visible_text(html):
    labels  = any(LETTERS.search(value) and "{{" not in value for _, _, value in LABELLED.findall(html))
    phrases = any(PHRASE.search(value) and not CLASSES.fullmatch(value) for expression in JINJA.findall(html) for _, value in LITERAL.findall(expression))

    return labels or phrases or bool(WORDS.search(SILENT.sub("", JINJA.sub("", html))))


def visible_texts():
    """Görünen metin sözlükten gelir; sözlüğü olmayan projede (`template_texts`) şablonun kendi metnidir."""
    return set() if setting("template_texts") else matching(visible_text)


def method_keys(html):
    return any(map(METHODS.search, code(html)))


def dict_method_keys():
    return matching(method_keys)


def unescaped(tree_nodes):
    """Kaçışı ayarlanmamış `Jinja2Templates(…)` sayısı: aynı dosyada `….autoescape = …` yazılan ya da `autoescape=` alan ortam düşülür."""
    calls    = sum(getattr(node.func, "id", getattr(node.func, "attr", "")) == "Jinja2Templates" for node in tree_nodes if isinstance(node, ast.Call))
    written  = [node.attr for node in tree_nodes if isinstance(node, ast.Attribute) and isinstance(node.ctx, ast.Store)]
    settings = [*written, *(node.arg for node in tree_nodes if isinstance(node, ast.keyword))].count("autoescape")

    return max(calls - settings, 0)


def unescaped_environments():
    """`.j2` şablonu olan projede dosya başına kaçışsız şablon ortamı: Starlette'in varsayılanı `.j2` uzantısında HTML kaçışı yapmaz.
    Ortam `Kekik.api.html_templates` ile kurulur."""
    found = {}
    for path in files(".py") if files(".j2") else ():
        count  = unescaped(of_type(path, ast.Call, ast.Attribute, ast.keyword))
        found |= {path : count} if count else {}

    return found
