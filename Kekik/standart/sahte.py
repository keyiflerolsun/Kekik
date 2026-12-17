# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""İç sahte: testte iç katmanın yöntemi sahtelenmez. Kök: iç yöntemin dönüş biçimi değişince sahte eski biçimde kalır ve test
yeşil geçer, canlı 500 verir. Sahte yalnız taşıma sınırındadır. Dosya başına sayılır.

Sahtelenen adın yeri sözdizimi ağacından çözülür (içe alma zinciri, modül içe aktarılmaz): sahte, adın bağlandığı modülde ya da
adın tanımlandığı modülde iç katmandaysa sayılır. Modül üzerinden (`store, "read"` → `Libs.store`), dizge yoluyla,
sabit demet üzerindeki döngüyle, `mock.patch` ve `patch.object` ile yapılan sahte de böylece görünür. Değeri sabit (literal) olan
atama sahte değil ayardır (boş jeton, kapalı bayrak) ve sayılmaz."""

from .depo    import cached, files, of_type, tree, root, setting
import ast

# Saat ve uyku: zaman sınırdır, hangi modülde durursa dursun. İç katman (`internal_layers`), taşıma sınırının modül bölümü (`boundary`:
# ağ, veritabanı ve kuyruk istemcisi, posta) ve iç nesnenin taşıma yöntemi (`transport`) projenin ayarındadır.
CLOCK = {"datetime", "time", "sleep", "now", "utc_now", "monotonic", "date", "today"}
# İçe alma zincirinin üst sınırı (barrel → alt modül → tanım).
DEPTH = 8


@cached
def source(module):
    """Modülün depodaki dosyası (paketse `__init__.py`); depo dışı modülde None."""
    base = root() / module.replace(".", "/")
    for path in (base.with_suffix(".py"), base / "__init__.py"):
        if path.is_file():
            return path.relative_to(root()).as_posix()
    return None


def absolute(path, node):
    """`from … import` düğümünün mutlak modülü (göreli içe almada dosyanın paketine göre)."""
    if not node.level:
        return node.module or ""
    package = path.removesuffix(".py").split("/")[:-1]
    base    = package[:len(package) - node.level + 1]
    return ".".join(base + ([node.module] if node.module else []))


@cached
def bindings(path):
    """Dosyanın üst düzeyde içe aldığı adlar: yerel ad → noktalı yol (`from DB.Book import store` → `DB.Book.store`)."""
    names = {}
    for node in tree(path).body:
        if isinstance(node, ast.ImportFrom):
            module = absolute(path, node)
            names |= {alias.asname or alias.name : f"{module}.{alias.name}" for alias in node.names}
        elif isinstance(node, ast.Import):
            names |= {alias.asname or alias.name.split(".")[0] : alias.name if alias.asname else alias.name.split(".")[0] for alias in node.names}
    return names


def origin(dotted, depth=0):
    """Noktalı yolun tanımlandığı modül: depodaki en uzun modül öneki bulunur, kalan ilk ad o modülün içe almasıysa zincir izlenir."""
    parts = dotted.split(".")
    for cut in range(len(parts), 0, -1):
        if path := source(".".join(parts[:cut])):
            break
    else:
        return dotted
    module, rest = ".".join(parts[:cut]), parts[cut:]
    target       = bindings(path).get(rest[0]) if rest else None
    if not target or depth >= DEPTH:
        return module
    return origin(".".join([target, *rest[1:]]), depth + 1)


def dotted(node, names):
    """Sahte hedefinin noktalı yolu: içe alınmış ad (ve öznitelik zinciri), `import_module("…")` ya da dizge."""
    match node:
        case ast.Constant(value=str() as value):
            return value
        case ast.Name(id=name):
            return names.get(name)
        case ast.Attribute(value=base, attr=attr):
            head = dotted(base, names)
            return head and f"{head}.{attr}"
        case ast.Call(func=ast.Name(id="import_module"), args=[ast.Constant(value=str() as value), *_]):
            return value
    return None


def literal(node):
    try:
        ast.literal_eval(node)
    except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
        return False
    return True


def faked(call):
    """Çağrı bir sahteyse `(hedef düğüm, ad düğümü ya da None, değer düğümü ya da None)`: `*.setattr` (monkeypatch, `context()`
    adı), `patch("…")` / `mock.patch("…")`, `patch.object(hedef, "ad")`. Ad düğümü None ise hedef dizgedir ve adı içinde taşır."""
    func, args = call.func, call.args
    new        = next((keyword.value for keyword in call.keywords if keyword.arg in ("value", "new")), None)
    match func:
        case ast.Attribute(attr="setattr") if args:
            if isinstance(args[0], ast.Constant):
                return args[0], None, args[1] if len(args) > 1 else new
            return (args[0], args[1], args[2] if len(args) > 2 else new) if len(args) > 1 else None
        case ast.Attribute(attr="object", value=ast.Name(id="patch") | ast.Attribute(attr="patch")) if len(args) > 1:
            return args[0], args[1], args[2] if len(args) > 2 else new
        case ast.Name(id="patch") | ast.Attribute(attr="patch") if args:
            return args[0], None, args[1] if len(args) > 1 else new
    return None


def internal(path):
    """Sahtelenen noktalı yol iç katmanın yöntemi mi: bağlandığı ya da tanımlandığı modül iç katmanda, ad sınır ve sabit değil."""
    *owner, name = path.split(".")
    kaynak = origin(path)
    # Sınır adı başka modüle içe alınıp orada sahtelenir (`servis.istek` → `cekirdek.http.istek`): tanımlandığı modül de sayılır
    if not owner or name.isupper() or name in CLOCK | set(setting("transport")) or {*path.split("."), *kaynak.split(".")} & set(setting("boundary")):
        return False
    return bool({origin(".".join(owner)).split(".")[0], kaynak.split(".")[0]} & set(setting("internal_layers")))


def fake_paths(call, names, env):
    """Çağrının sahtelediği noktalı yol (değeri sabit atama ve çözülemeyen hedef None). `env`: döngü adı → sabit demet öğesi."""
    found = faked(call)
    if not found:
        return None
    target, name, value = (env.get(node.id, node) if isinstance(node, ast.Name) else node for node in found)
    if value is not None and literal(value):
        return None
    if name is None:
        return dotted(target, names)
    head = dotted(target, names)
    return head and isinstance(name, ast.Constant) and isinstance(name.value, str) and f"{head}.{name.value}" or None


def loop_envs(loop):
    """Sabit demet üzerindeki döngünün her turu için ad → öğe eşlemesi (`for target, name in ((users, "get"), …)`); değilse boş."""
    if not isinstance(loop.iter, (ast.Tuple, ast.List)):
        return []
    names = [loop.target] if isinstance(loop.target, ast.Name) else list(getattr(loop.target, "elts", []))
    if not names or not all(isinstance(name, ast.Name) for name in names):
        return []
    envs = []
    for item in loop.iter.elts:
        values = [item] if len(names) == 1 else list(getattr(item, "elts", []))
        if len(values) != len(names):
            return []
        envs.append({name.id : value for name, value in zip(names, values)})
    return envs


def internal_fake(call, names, env=None):
    """Çağrı iç katmanın yöntemini sahteliyor mu (`names`: dosyanın içe aldığı adlar, `bindings`)."""
    found = fake_paths(call, names, env or {})
    return bool(found) and internal(found)


def file_fakes(path):
    names, counted, count = bindings(path), set(), 0
    for loop in of_type(path, ast.For):
        if envs := loop_envs(loop):
            calls    = [node for node in ast.walk(loop) if isinstance(node, ast.Call)]
            counted |= set(map(id, calls))
            count   += sum(1 for env in envs for call in calls if internal_fake(call, names, env))
    return count + sum(1 for call in of_type(path, ast.Call) if id(call) not in counted and internal_fake(call, names))


def internal_fakes():
    found = {}
    for path in files(".py", ("tests/",)):
        count = file_fakes(path)
        found |= {path : count} if count else {}
    return found
