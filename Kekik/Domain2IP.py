# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from httpx        import Client, HTTPError
from ipaddress    import IPv4Address, IPv4Network
from sys          import argv
from Kekik.konsol import konsol

DOH_URL = "https://cloudflare-dns.com/dns-query"

class Domain2IP:
    def __init__(self, domain: str):
        self.oturum = Client(headers={"accept" : "application/dns-json"})
        self.domain = domain

    def _dns_sorgula(self, domain: str | None, sorgu_turu: str) -> list[dict]:
        try:
            yanit = self.oturum.get(DOH_URL, params={"name" : domain or self.domain, "type" : sorgu_turu})
            yanit.raise_for_status()
            return yanit.json().get("Answer", [])
        except (HTTPError, ValueError) as hata:
            konsol.log("DNS sorgusu düştü", {"alan" : domain or self.domain, "tür" : sorgu_turu, "hata" : f"{type(hata).__name__}: {hata}"}, "hata")
            return []

    def a_kayitlari(self, domain: str | None = None) -> list[dict]:
        return self._dns_sorgula(domain, "A")

    def cname_kayitlari(self, domain: str | None = None) -> list[dict]:
        return self._dns_sorgula(domain, "CNAME")

    def tum_ip_adresleri(self) -> list[str]:
        # A yanıtı CNAME zincirini ve sonundaki adresleri birlikte taşır; type 1 adresin kendisidir
        return sorted({kayit["data"] for kayit in self.a_kayitlari() if kayit["type"] == 1})

    def subnetlere_ayir(self, ip_listesi: list[str], min_ortak_bit: int = 24) -> list[dict]:
        """İlk `min_ortak_bit` biti ortak olan adresleri, hepsini kapsayan en dar ağda toplar; tek kalan adres ağ sayılmaz."""
        gruplar: list[list[IPv4Address]] = []
        for ip in sorted(map(IPv4Address, ip_listesi)):
            if gruplar and _ortak_bit(gruplar[-1][-1], ip) >= min_ortak_bit:
                gruplar[-1].append(ip)
            else:
                gruplar.append([ip])

        return [
            {
                "subnet" : str(IPv4Network((grup[0], _ortak_bit(grup[0], grup[-1])), strict=False)),
                "ipler"  : sorted(map(str, grup)),
            }
            for grup in gruplar if len(grup) > 1
        ]

    @property
    def bilgi(self) -> dict:
        tum_ipler = self.tum_ip_adresleri()
        return {
            "domain"    : self.domain,
            "ipler"     : tum_ipler or None,
            "subnetler" : [ag["subnet"] for ag in self.subnetlere_ayir(tum_ipler)] or None,
        }

def _ortak_bit(ilk: IPv4Address, son: IPv4Address) -> int:
    return 32 - (int(ilk) ^ int(son)).bit_length()

def domain_sorgu():
    print()

    if len(argv) != 2:
        konsol.print("[bold yellow2][!] Lütfen Domain Girin..")
        konsol.print("\n[turquoise2]Örn.: [pale_green1]Domain2IP keyiflerolsun.dev\n")
        return

    konsol.print(Domain2IP(argv[1]).bilgi)

    print()
