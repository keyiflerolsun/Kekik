# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""İçe aktarmada takma ad yok (`import x as y`, `from x import a as b`): ad gerçek adıyla okunur. Ad çakışması bizim tarafta açıklayıcı
adla, kütüphane ya da yerleşik adla çakışma modül nitelikli erişimle çözülür (`from redis import exceptions` → `exceptions.ConnectionError`,
`from paket.belgeler import pdf` → `pdf.text.read`). Kütüphanenin kendi belgesindeki ad (`CONVENTIONAL`) gerçek adıdır. `with … as` ve
`except … as` kapsam dışıdır.

`Kekik.http`nin verdiği ad curl_cffi'den alınmaz: istemci değişirse değişiklik tek yerde kalır. Aynı dosyada kendi oturumunu açan ya da
curl_cffi'nin başka adını kullanan kod serbesttir."""

from .depo import files, of_type
import ast

# Modül ve ad birlikte: başka modüle verilen `np` takma addır
CONVENTIONAL = {("numpy", "np"), ("pandas", "pd"), ("matplotlib.pyplot", "plt")}

# Kekik.http'nin curl_cffi'den aktardığı adlar (testi var); modül burada yüklenmez, denetim curl_cffi kurulu olmadan da koşar
HTTP_NAMES   = {
    "Response",
    "Headers",
    "Cookies",
    "RequestException",
    "HTTPError",
    "ConnectionError",
    "ConnectTimeout",
    "Timeout",
    "CurlInfo",
    "CurlMime",
    "CurlOpt",
    "DNSError",
    "SSLError",
    "ProxyError",
    "InvalidSchema",
    "InvalidURL"
}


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


def client_names(nodes):
    """curl_cffi'den alınan ve `Kekik.http`nin de verdiği adlar; dosya curl_cffi'den başka bir şey de alıyorsa boş."""
    names = [
        name.name for node in nodes for name in node.names
        if (node.module or "" if isinstance(node, ast.ImportFrom) else name.name).split(".")[0] == "curl_cffi"
    ]

    return names if HTTP_NAMES.issuperset(names) else []


def direct_client_names():
    """Dosya başına curl_cffi'den alınan ortak ad sayısı."""
    return {path : len(names) for path in files(".py") if (names := client_names(of_type(path, ast.Import, ast.ImportFrom)))}
