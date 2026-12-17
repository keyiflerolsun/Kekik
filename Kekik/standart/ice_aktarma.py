# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""İçe aktarmada takma ad yok (`import x as y`, `from x import a as b`): ad gerçek adıyla okunur. Ad çakışması bizim tarafta açıklayıcı
adla, kütüphane ya da yerleşik adla çakışma modül nitelikli erişimle çözülür (`from redis import exceptions` → `exceptions.ConnectionError`,
`from paket.belgeler import pdf` → `pdf.text.read`). `with … as` ve `except … as` kapsam dışıdır."""

from .depo import files, of_type
import ast


def aliased(node):
    """İçe aktarmanın takma adları."""
    return [name.asname for name in node.names if name.asname]


def import_aliases():
    """Dosya başına takma ad sayısı."""
    found = {}
    for path in files(".py"):
        count  = sum(len(aliased(node)) for node in of_type(path, ast.Import, ast.ImportFrom))
        found |= {path : count} if count else {}
    return found
