# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Testte mutlak duvar saati eşiği: bir `assert` içinde saat okuması (`perf_counter`, `monotonic`, `time.time`, `loop.time`
ya da bunlardan türeyen ad) sabitle sıralanır (`<`, `>=` …). Sabit sayı, sayıya bağlanan ad ya da BÜYÜK_HARFLİ addır. İki
ölçümün oranı (`a / b < 8`) karmaşıklık ölçüsüdür, serbesttir. Saat okuması yalnız zaman aşımı argümanı ya da bekleme
döngüsünün koşulu olarak kullanılıyorsa (asılı kalma koruması) `assert`'e girmez, denetime de girmez. Ad türetmesi dosya
düzeyindedir: iki testte aynı ad biri saatle biri sayıyla bağlanırsa saat sayılır."""

from .depo import files, text, of_type, is_test
import ast, re

CLOCKS = {"perf_counter", "perf_counter_ns", "monotonic", "monotonic_ns", "process_time", "time"}
LOOPS  = {"loop", "get_running_loop", "get_event_loop"}
# Saat adı geçmeyen dosyada saat okuması olamaz; ağaç yalnız adı geçen dosyada yürünür.
NAMED  = re.compile(r"perf_counter|monotonic|process_time|\btime\(")


def clock_call(node):
    match node:
        case ast.Call(func=ast.Name(id=name)):
            return name in CLOCKS
        case ast.Call(func=ast.Attribute(attr="time", value=ast.Name(id=owner) | ast.Call(func=ast.Name(id=owner) | ast.Attribute(attr=owner)))):
            return owner == "time" or owner in LOOPS
        case ast.Call(func=ast.Attribute(attr=name)):
            return name in CLOCKS - {"time"}

    return False


def reads_clock(node, timed):
    return any(clock_call(inner) or isinstance(inner, ast.Name) and inner.id in timed for inner in ast.walk(node))


def constant(node, numbers):
    # Alt simge değeriyle yargılanır (`LIMITS["x"]` sabittir); anahtar (`"x"`, `key`) eşiğin değeri değildir.
    keys   = {id(inner) for sub in ast.walk(node) if isinstance(sub, ast.Subscript) for inner in ast.walk(sub.slice)}
    leaves = [inner for inner in ast.walk(node) if isinstance(inner, ast.Name | ast.Constant | ast.Call | ast.Attribute) and id(inner) not in keys]
    number = lambda leaf: isinstance(leaf, ast.Constant) and isinstance(leaf.value, int | float)
    named  = lambda leaf: isinstance(leaf, ast.Name) and (leaf.id.isupper() or leaf.id in numbers)

    return bool(leaves) and all(number(leaf) or named(leaf) for leaf in leaves)


def ratio(node, timed):
    return isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and reads_clock(node.left, timed) and reads_clock(node.right, timed)


def names(path):
    """Saatten türeyen adlar (`started = perf_counter()`, `elapsed[n].append(perf_counter() - start)`, saat okuması döndüren
    yardımcı `def timed(step)`) ve sayıya bağlanan adlar. Yardımcı çoklu dönüşlüyse açılan ad konumuyla eşlenir: `laws, spent =
    timed(...)` yalnız `spent`'i saate bağlar."""
    timed, numbers, shapes, size = set(), set(), {}, -1
    while size != len(timed) + len(numbers):
        size = len(timed) + len(numbers)
        for node in of_type(path, ast.FunctionDef, ast.AsyncFunctionDef):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Return) and inner.value is not None and reads_clock(inner.value, timed):
                    timed.add(node.name)
                    if isinstance(inner.value, ast.Tuple):
                        shapes[node.name] = inner.value.elts

        for node in of_type(path, ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Call):
            match node:
                case ast.Assign(targets=[ast.Tuple(elts=elts)], value=ast.Call(func=ast.Name(id=name))) if len(shapes.get(name, ())) == len(elts):
                    pairs = list(zip(elts, shapes[name]))
                case ast.Call(func=ast.Attribute(attr="append" | "extend", value=owner), args=[value]):
                    pairs = [(owner, value)]
                case ast.Assign(targets=targets, value=value):
                    pairs = [(target, value) for target in targets]
                case ast.AugAssign(target=target, value=value) | ast.AnnAssign(target=target, value=value):
                    pairs = [(target, value)]
                case _:
                    continue

            for target, value in pairs:
                bound = {inner.id for inner in ast.walk(target) if isinstance(inner, ast.Name)}
                if value is not None and reads_clock(value, timed):
                    timed |= bound
                elif value is not None and constant(value, numbers):
                    numbers |= bound

    return timed, numbers


def compares_clock(node, timed, numbers):
    """Eşik sıralama karşılaştırmasıdır (`<`, `>=` …); sahte saatle eşitlik (`== 100`) belirlenimlidir."""
    if not all(isinstance(op, ast.Lt | ast.LtE | ast.Gt | ast.GtE) for op in node.ops):
        return False

    operands = [node.left, *node.comparators]

    return any(reads_clock(side, timed) and not ratio(side, timed) for side in operands) and any(constant(side, numbers) for side in operands)


def clock_threshold(path):
    asserts = of_type(path, ast.Assert) if NAMED.search(text(path)) else []
    if not asserts:
        return False

    timed, numbers = names(path)

    return any(compares_clock(inner, timed, numbers) for node in asserts for inner in ast.walk(node.test) if isinstance(inner, ast.Compare))


def clock_thresholds():
    return {path for path in files(".py") if is_test(path) and clock_threshold(path)}
