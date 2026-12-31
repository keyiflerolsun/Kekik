# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Python yazım denetimleri. Her denetim kuralı çiğneyen dosyaların yol kümesini ya da dosya başına ihlal sayısını döner."""

from .depo   import cached, files, text, nodes, of_type, continued
from .css    import sheets
from .varlik import scripts
from .sablon import templates
import ast, re

SOFT_LIMIT = 250
HARD_LIMIT = 300
BODY_LIMIT = 60
LINE_LIMIT = 160
HAND_THOUSANDS = re.compile(r""":,}["']\.replace\(""")


@cached
def uncounted(path):
    """Kod büyüklüğüne girmeyen satırlar: parantez içindeki devam satırı (`depo.continued`) ve boş satır. İkisi de okunurluk içindir."""
    return continued(path) | {number for number, line in enumerate(text(path).splitlines(), 1) if not line.strip()}


def line_count(path):
    return len(text(path).splitlines()) - len(uncounted(path))


def oversized(limit):
    return {path for path in files(".py") if line_count(path) > limit}


def lazy_imports():
    return {path for path in files(".py") if nodes(path)[1]}


def multiline_imports():
    return {path for path in files(".py") if any(node.end_lineno > node.lineno for node in of_type(path, ast.Import, ast.ImportFrom))}


def body_lines(path, node):
    documented = len(node.body) > 1 and isinstance(node.body[0], ast.Expr) and isinstance(getattr(node.body[0].value, "value", None), str)
    body       = node.body[1:] if documented else node.body
    skip       = uncounted(path)

    return sum(number not in skip for number in range(body[0].lineno, node.end_lineno + 1))


def long_functions():
    return {path for path in files(".py") if any(body_lines(path, node) > BODY_LIMIT for node in of_type(path, ast.FunctionDef, ast.AsyncFunctionDef))}


def long_lines():
    """Dosya başına 160 karakteri aşan satır sayısı: Python, CSS, JS (`.min` ve üçüncü taraf dosyalar hariç) ve şablonlar. Python'da
    import satırı sayılmaz (import tek satırda yazılır). Şablon satırı yalnız çıktıyı değiştirmeyen yerde bölünür: öznitelikler
    arası, Jinja etiketi içi ya da sonraki etiketin `{{-`/`{%-` kırpmasıyla."""
    found = {}
    for path in [*files(".py"), *sheets(), *scripts(), *templates()]:
        imports = {node.lineno for node in of_type(path, ast.Import, ast.ImportFrom)} if path.endswith(".py") else set()
        count   = sum(len(line) > LINE_LIMIT and number not in imports for number, line in enumerate(text(path).splitlines(), 1))
        found  |= {path : count} if count else {}

    return found


def repeated_keys(node):
    """Sözlük yazımında birden çok geçen anahtar sayısı: Python sonrakini sessizce yazar, öncekinin değeri kaybolur (bir arama
    metni sözlüğü böyle 500 verdi). Aynı ifade (sabit, ad, `Enum.X`) aynı anahtardır; `**` açılımı sayılmaz."""
    keys = [ast.dump(key) for key in node.keys if key is not None]
    return len(keys) - len(set(keys))


def duplicate_keys():
    """Dosya başına yinelenen sözlük anahtarı sayısı."""
    found = {}
    for path in files(".py"):
        count  = sum(map(repeated_keys, of_type(path, ast.Dict)))
        found |= {path : count} if count else {}

    return found


def hand_thousands():
    """Binlik ayracı elle yazan dosyalar (`:,}` biçiminden sonra virgülü noktaya çeviren `replace`): biçim yalnız
    `Kekik.konsol.thousands`'tan. Elle yazılan biçim bütün string'e uygulanınca metindeki virgülü de noktaya çeviriyordu
    ("(dilekçe, karar, not)" metni "(dilekçe. karar. not)" oldu)."""
    return {path for path in files(".py") if HAND_THOUSANDS.search(text(path))}
