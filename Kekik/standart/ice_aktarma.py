# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""İçe aktarmada takma ad yok (`import x as y`, `from x import a as b`): ad gerçek adıyla okunur. Ad çakışması bizim tarafta açıklayıcı
adla, kütüphane ya da yerleşik adla çakışma modül nitelikli erişimle çözülür (`from redis import exceptions` → `exceptions.ConnectionError`,
`from paket.belgeler import pdf` → `pdf.text.read`). Kütüphanenin kendi belgesindeki ad (`CONVENTIONAL`) gerçek adıdır. `with … as` ve
`except … as` kapsam dışıdır."""

from .depo import files, of_type
import ast

# Modül ve ad birlikte: başka modüle verilen `np` takma addır
CONVENTIONAL = {("numpy", "np"), ("pandas", "pd"), ("matplotlib.pyplot", "plt")}


def aliased(node):
    """İçe aktarmanın takma adları."""
    known = CONVENTIONAL if isinstance(node, ast.Import) else ()
    return [name.asname for name in node.names if name.asname and (name.name, name.asname) not in known]


def import_aliases():
    """Dosya başına takma ad sayısı."""
    found = {}
    for path in files(".py"):
        count  = sum(len(aliased(node)) for node in of_type(path, ast.Import, ast.ImportFrom))
        found |= {path : count} if count else {}

    return found
