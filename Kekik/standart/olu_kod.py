# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Ölü kod: hiçbir şablon, betik ya da Python dosyasında geçmeyen CSS sınıfı, başka hiçbir dosyada adı geçmeyen JS dışa aktarımı,
hiçbir yerde adla okunmayan Python modül işlevi. Tüketici depoların (`consumer_files`) dosyaları da kullanım sayılır; CSS sınıfında
projenin tükettiği kitin (`kit_files`) betik ve şablonu da. Çekirdek
işlevler metin alır (standart testindeki örnekler aynı kuralı sınar); wrapper'lar depoyu okur."""

from .depo       import cached, files, text, of_type, tree, setting, front, consumer_files, kit_files, is_test, vendored
from .css        import sheets, plain
from .kirilim    import scale
from collections import Counter
import ast, re

# Kodla kurulan sınıfın öneki: `tone-${…}` (JS), `align-{…}` (f-string), `logo-{{ … }}` ve `"is-" ~ ad` (Jinja), `"x-" + ad`.
PREFIX     = re.compile(r"([A-Za-z][\w-]*-)(?:\$\{|\{\{|\{[A-Za-z_]|[\"']\s*[~+])")
SELECTOR   = re.compile(r"([^{}]+)\{")
CLASS_NAME = re.compile(r"\.(-?[A-Za-z_][\w-]*)")
# `${` sözcüğe katılmaz: sınıfa bitişik eklenen değer (`oge${ek}`) sınıfın kendi adıyla kullanımıdır
WORD       = re.compile(r"(?:[\w-]|\$(?!\{))+")
MINIFIED   = (".min.js", ".min.css")
EXPORTED   = re.compile(r"^export\s+(?:async\s+)?(?:function\*?|const|let|class)\s+([A-Za-z_$][\w$]*)", re.M)


def vocabulary(uses):
    """Kullanım metninin bütün sözcükleri ve kodla kurulan sınıf önekleri; depo metni bir kez taranır."""
    return set(WORD.findall(uses)), tuple(set(PREFIX.findall(uses)))


def unused_classes(sheet, words, prefixes, allowed=frozenset()):
    """`sheet` (yorumsuz CSS) seçicilerindeki sınıflardan kullanım sözcüklerinde (`vocabulary`) bütün sözcük olarak ya da kodla
    kurulan önekle geçmeyenler."""
    found = set()
    for selector in SELECTOR.findall(sheet):
        if not selector.strip().startswith("@"):
            found.update(name for name in CLASS_NAME.findall(selector) if name not in words and not name.startswith(prefixes))

    return found - set(allowed)


def unused_exports(module, others):
    """`module` (JS metni) dışa aktardığı adlardan `others` (öteki dosyaların sözcük sayımı) içinde hiç geçmeyenler: içe aktarma,
    dinamik `import()` ayrıştırması ve standardın metinden okuması kullanım sayılır."""
    return {name for name in EXPORTED.findall(module) if not others[name]}


def unread_functions(defined, loaded):
    """`defined` (adlar) içinden hiçbir Python dosyasında adla okunmayan ve şablonda geçmeyenler (`loaded`: Name/Attribute adları
    ve şablon sözcükleri)."""
    return set(defined) - loaded


def usage_files(*suffixes):
    return [path for suffix in suffixes for path in files(suffix) if not path.endswith(MINIFIED)]


@cached
def consumer_text(*suffixes):
    return "\n".join(
        path.read_text("utf-8", errors="replace") for suffix in suffixes for path in consumer_files(suffix) if not path.name.endswith(MINIFIED)
    )


@cached
def consumer_names():
    """Tüketici depoların Python dosyalarında adla okunan ve içe aktarılan (takma adla da) adlar; ayrıştırılamayan dosya atlanır."""
    loaded = set()
    for path in consumer_files(".py"):
        try:
            nodes = ast.walk(ast.parse(path.read_text("utf-8", errors="replace")))
        except SyntaxError:
            continue

        for node in nodes:
            if isinstance(node, ast.ImportFrom):
                loaded.update(alias.name for alias in node.names)
            elif isinstance(node, (ast.Name, ast.Attribute)):
                loaded.add(node.id if isinstance(node, ast.Name) else node.attr)

    return loaded


def dead_classes():
    uses            = (".j2", ".js", ".mjs", ".py")
    kit             = "\n".join(path.read_text("utf-8") for suffix in (".j2", ".js") for path in kit_files(suffix) if not path.name.endswith(MINIFIED))
    words, prefixes = vocabulary("\n".join([*map(text, usage_files(*uses)), consumer_text(*uses), kit]))

    return {path : len(found) for path in sheets() if (found := unused_classes(plain(path), words, prefixes, setting("allowed_classes").get(path, ())))}


def dead_exports():
    """Ad, dışa aktaran dosya dışında bir yerde geçmeli: bütün depo sayımından dosyanın kendi sayımı düşülür."""
    counted = {path : Counter(WORD.findall(text(path))) for path in usage_files(".js", ".mjs", ".py", ".j2")}
    total   = Counter()
    for words in counted.values():
        total.update(words)

    # Kırılım dosyasının `BREAKPOINTS` dizisini depodaki kod değil, kitin kırılım denetimi okur (`breakpoints` ayarı).
    total.update(["BREAKPOINTS"] if scale() else [])
    total.update(WORD.findall(consumer_text(".js", ".mjs", ".py", ".j2")))
    found   = {}
    for path in files(".js", front()) if front() else ():
        if not vendored(path) and path in counted and (names := unused_exports(text(path), total - counted[path])):
            found[path] = len(names)

    return found


def dead_functions():
    """Modül düzeyi, dekoratörsüz, çift alt çizgisiz işlev; testler kullanım sayılır ama testlerin işlevi denetlenmez. Yayımlanan
    kütüphanenin kullananı depo dışındadır: API belgesinde (`api_doc`) adı geçen işlev kullanılmış sayılır."""
    loaded = set()
    for path in files(".py"):
        loaded.update(node.id for node in of_type(path, ast.Name) if isinstance(node.ctx, ast.Load))
        loaded.update(node.attr for node in of_type(path, ast.Attribute))

    loaded.update(WORD.findall("\n".join([*map(text, usage_files(".j2")), consumer_text(".j2")])), consumer_names())
    loaded.update(WORD.findall(text(setting("api_doc"))) if setting("api_doc") else ())
    found = {}
    for path in files(".py"):
        if is_test(path):
            continue

        defined = {
            node.name
            for node in tree(path).body
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.decorator_list
            and not node.name.startswith("__")
        }
        if names := unread_functions(defined, loaded):
            found[path] = len(names)

    return found
