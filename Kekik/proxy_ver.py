# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from typing       import Literal
from urllib.parse import quote
from Kekik        import dosya2set
from aiohttp      import BasicAuth
from random       import choice

def proxy_ver(
    proxi_txt: str,
    tur: Literal["requests", "aiohttp", "selenium", "httpx"] = "requests"
) -> None | dict[str, str] | tuple[str, BasicAuth | None] | str:
    """Dosyadaki `ip:port` ya da `ip:port:ad:parola` satırlarından rastgele birini `tur`ün beklediği biçimde verir."""
    proxiler = dosya2set(proxi_txt)
    if not proxiler:
        return None

    secim = choice(list(proxiler))
    if tur == "selenium":
        return secim

    match secim.split(":", 3):
        case p_ip, p_port, p_user, p_pass:
            proxi_auth = BasicAuth(p_user, p_pass, "utf-8")
            # "%" olduğu gibi kalır: dosyaya kodlanmış yazılan parola ikinci kez kodlanmaz
            adres      = f"http://{quote(p_user, safe='%')}:{quote(p_pass, safe='%')}@{p_ip}:{p_port}"
        case p_ip, p_port:
            proxi_auth = None
            adres      = f"http://{p_ip}:{p_port}"
        case _:
            return None

    match tur:
        case "aiohttp":
            return f"http://{p_ip}:{p_port}", proxi_auth
        case "requests":
            return {"http" : adres, "https" : adres}
        case "httpx":
            return {"http://" : adres, "https://" : adres}
