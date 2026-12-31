# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from ipaddress import ip_address, ip_network

# Proxy başlıklarının (Cf-Connecting-Ip, X-Forwarded-For) okunduğu bağlantı ağları: yerel adres, özel ağ (proxy ya da tünel başka
# makinedeyse yerel ağdan bağlanır) ve docker adres havuzu (tünel kabı host adresinden gelir, bağlantı ağ geçidinden görünür).
TRUSTED_PROXIES = tuple(
    ip_network(network) for network in ("127.0.0.0/8", "::1/128", "10.0.0.0/8", "172.20.0.0/14", "fd00:dead:beef::/48")
)


def trusted_proxy(address: str) -> bool:
    """Adres güvenilen proxy ağında mı; adres olmayan değer (boş, "testclient") güvenilmez."""
    try:
        ip = ip_address(address)
    except ValueError:
        return False

    # Çift yığınlı dinlemede IPv4 bağlantısı ::ffff:a.b.c.d olarak gelir.
    ip = getattr(ip, "ipv4_mapped", None) or ip

    return any(ip in network for network in TRUSTED_PROXIES)


def request_ip(request) -> str:
    """İsteğin istemci adresi. Proxy başlıkları yalnız güvenilen proxy'den gelen bağlantıda okunur; X-Forwarded-For sağdan okunur,
    ilk güvenilmeyen adım istemcidir. Öteki bağlantıda soket adresidir."""
    peer = request.client.host if request.client else ""
    if not trusted_proxy(peer):
        return peer

    if cf_ip := request.headers.get("Cf-Connecting-Ip", "").strip():
        return cf_ip

    hops = [hop.strip() for hop in request.headers.get("X-Forwarded-For", "").split(",") if hop.strip()]

    return next((hop for hop in reversed(hops) if not trusted_proxy(hop)), hops[0] if hops else peer)
