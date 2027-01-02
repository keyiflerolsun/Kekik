# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Denetlenen depo: kök, ayar ve git'in izlediği dosyalar. Metin ve sözdizimi ağacı dosya başına bir kez okunur; bütün denetimler
aynı yürüyüşü ve önbelleği paylaşır. Bağlam süreç başına tektir: `open_project` kökü, ayarı ve tüketici depoları değiştirir, bütün
önbellekleri boşaltır; depolar sırayla denetlenir. Kütüphanenin dışa açtığı ad depoda kullanılmasa da tüketicide kullanılır: ölü kod
denetimi tüketici depoların izlenen dosyalarını da kullanım sayar (`consumer_files`)."""

from .ayar       import FILE
from collections import defaultdict
from functools   import cache
from pathlib     import Path
from posixpath   import normpath
from types       import SimpleNamespace
import ast, io, subprocess, tokenize

IMPORTS   = {ast.Import, ast.ImportFrom}
FUNCTIONS = {ast.FunctionDef, ast.AsyncFunctionDef}
CACHES    = []
# protoc'un ürettiği modüller: elle yazılmaz, hiçbir denetim okumaz
GENERATED = ("_pb2.py", "_pb2_grpc.py")
CONTEXT   = SimpleNamespace(root=None, settings={}, consumers=())


def cached(function):
    """Bağlama bağlı önbellek: `open_project` boşaltır."""
    wrapped = cache(function)
    CACHES.append(wrapped)

    return wrapped


def open_project(root, settings, consumers=()):
    CONTEXT.root, CONTEXT.settings, CONTEXT.consumers = Path(root), settings, tuple(map(Path, consumers))
    for wrapped in CACHES:
        wrapped.cache_clear()


def root():
    return CONTEXT.root


def setting(key):
    return CONTEXT.settings[key]


def under(path, *folders):
    """Yol verilen dizinlerden (`/Static/CSS/`) birinin altındadır; dizin proje kökünde de durabilir."""
    return any(folder in f"/{path}" for folder in folders)


@cached
def front():
    """Frontend kökünün öneki (`frontend`); frontend'i olmayan projede boş: frontend denetimleri dosya bulmaz. Yazılmış kökte varlık ve
    şablon yoksa hata verir: yanlış yol, denetim koşmadan temiz görünürdü."""
    if not setting("frontend"):
        return ()

    folder = normpath(setting("frontend"))
    prefix = "" if folder == "." else f"{folder}/"
    if not any(path.startswith(prefix) and under(path, "/Static/", "/Templates/") for path in all_files()):
        raise ValueError(f"{FILE}: frontend altında Static ya da Templates dosyası yok: {setting('frontend')} ({root().name})")

    return (prefix,)


def tracked(repo):
    """Dizinin izlenen dosyaları (`git ls-files`, dizine göre yol); diskte olmayan ve arşivdeki (`archived`) dosya girmez."""
    listed = subprocess.run(["git", "ls-files", "-z"], cwd=repo, capture_output=True, check=True).stdout.decode("utf-8")
    found  = [path for path in listed.split("\0") if path and (repo / path).is_file()]

    return [path for path in found if not any((repo / path).is_relative_to(folder) for folder in setting("archived"))]


@cached
def all_files():
    """İzlenen dosyalar. Disk yürüyüşü derleme çıktısını da (karma adlı woff2, `.min`) denetlerdi:
    derlenen her ağaçta `file-name` düşerdi. İzlenmeyen dosya, öteki worktree ve önbellek böylece girmez; diskte
    olmayan (silinmiş, henüz commit'lenmemiş) dosya atlanır."""
    return tuple(sorted(tracked(root())))


def files(suffix, prefixes=("",)):
    return [path for path in all_files() if path.endswith(suffix) and not path.endswith(GENERATED) and path.startswith(tuple(prefixes))]


def is_test(path):
    """Test dosyası: kökte ya da alt dizinde duran bir `tests/` altındadır."""
    return under(path, "/tests/")


def vendored(path):
    """Üçüncü taraf dosya (`vendor/` ve yazı tipi dizini): yayımlandığı ad ve yazımla durur, projenin kurallarıyla ölçülmez."""
    return under(path, "/vendor/", "/Static/Fonts/")


@cached
def consumer_files(suffix):
    """Tüketici depoların izlenen `suffix` dosyaları (mutlak yol)."""
    return tuple(repo / path for repo in CONTEXT.consumers for path in tracked(repo) if path.endswith(suffix))


@cached
def kit_files(suffix):
    """Projenin tükettiği kitin (`kit`: kurulu paket) `suffix` dosyaları (mutlak yol)."""
    kit = CONTEXT.settings.get("kit")
    return tuple(sorted(kit.rglob(f"*{suffix}"))) if kit else ()


def read_source(path, errors="strict"):
    """Dosyanın metni; listelendikten sonra başka bir sürecin sildiği dosya boş sayılır, denetim yarıda kalmaz."""
    try:
        return path.read_text("utf-8", errors=errors)
    except FileNotFoundError:
        return ""


@cached
def text(path):
    return read_source(root() / path)


def scan(source):
    """Python kaynağının tek sözcük geçişi: parantez içinde başlayan kod satırları ve `#` yorumları."""
    rows, depth, seen, comments = set(), 0, set(), []
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type == tokenize.COMMENT:
            comments.append(tok.string)

        if tok.type in (tokenize.NL, tokenize.NEWLINE, tokenize.COMMENT, tokenize.INDENT, tokenize.DEDENT):
            continue

        if tok.start[0] not in seen:
            seen.add(tok.start[0])
            if depth > 0:
                rows.add(tok.start[0])

        if tok.type == tokenize.OP and tok.string in "([{":
            depth += 1
        elif tok.type == tokenize.OP and tok.string in ")]}":
            depth -= 1

    return frozenset(rows), tuple(comments)


@cached
def scanned(path):
    return scan(text(path))


def continued(path):
    """Çok satıra bölünmüş ifadenin devam satırları: satır sayısı denetimleri bunları saymaz, biçim tercihi (sığmayan parantezde
    her öğe ayrı satır) kod büyüklüğünü şişirmez. Yorum ve metin satırı sayılır."""
    return scanned(path)[0]


def logical(path):
    """Python kaynağı, devam satırları başladıkları satıra eklenmiş hâliyle (kopya blok denetimi biçimden bağımsız)."""
    out, skip = [], continued(path)
    for number, line in enumerate(text(path).splitlines(), 1):
        if number in skip and out:
            out[-1] += " " + line.strip()
        else:
            out.append(line)

    return "\n".join(out)


@cached
def tree(path):
    return ast.parse(text(path), path)


def indexed(root_node):
    """Ağacın düğümleri türüne göre, tek yürüyüşte; `inside` fonksiyon gövdesindeki import'lardır. İfade bağlamı (`ctx`)
    yürünmez: hiçbir denetim okumaz, ağacın büyük bir payıdır."""
    index, inside, stack = defaultdict(list), [], [(root_node, False)]
    while stack:
        node, nested = stack.pop()
        kind         = type(node)
        index[kind].append(node)
        if nested and kind in IMPORTS:
            inside.append(node)

        nested = nested or kind in FUNCTIONS
        for field in node._fields:
            value = getattr(node, field, None)
            if isinstance(value, list):
                stack += [(item, nested) for item in value if isinstance(item, ast.AST)]
            elif isinstance(value, ast.AST) and field != "ctx":
                stack.append((value, nested))

    return index, inside


@cached
def nodes(path):
    return indexed(tree(path))


def of_type(path, *kinds):
    index = nodes(path)[0]
    return [node for kind in kinds for node in index.get(kind, ())]


def module_name(path):
    parts = path.removesuffix(".py").split("/")
    return ".".join(parts[:-1] if parts[-1] == "__init__" else parts)


@cached
def file_set():
    return frozenset(all_files())


@cached
def module_path(module):
    base = module.replace(".", "/")
    return next((path for path in (f"{base}/__init__.py", f"{base}.py") if path in file_set()), None)


def absolute(importer, node):
    """`from ..x import y`'nin mutlak modülü; göreli yol içe aktaran dosyanın paketinden çözülür."""
    if not node.level:
        return node.module

    package = importer.split("/")[:-node.level]

    return ".".join([*package, node.module] if node.module else package)
