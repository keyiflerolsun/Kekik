# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.istemci testleri: proxy başlıkları yalnız güvenilen proxy'den gelen bağlantıda okunur."""

from starlette.requests import Request
from Kekik.api          import request_ip, trusted_proxy
import unittest

HEADERS = {"Cf-Connecting-Ip" : "203.0.113.9", "X-Forwarded-For" : "203.0.113.8"}


def request(peer, headers=None):
    scope = {
        "type"    : "http",
        "headers" : [(name.lower().encode(), value.encode()) for name, value in (headers or {}).items()],
        "client"  : (peer, 50000) if peer is not None else None,
    }
    return Request(scope)


class RequestIp(unittest.TestCase):
    def test_dogrudan_baglanti(self):
        # Güvenilmeyen bağlantıda başlıklar okunmaz, soket adresi döner.
        for peer in ("198.51.100.7", "2001:db8::7", "11.0.0.1", "testclient", ""):
            with self.subTest(peer=peer):
                self.assertEqual(request_ip(request(peer, HEADERS)), peer)

    def test_vekil(self):
        for peer in ("172.20.2.1", "::ffff:172.20.2.1", "127.0.0.1", "::1", "fd12:3456::2", "10.20.30.40", "::ffff:10.1.2.3", "172.17.0.1", "192.168.1.1"):
            with self.subTest(peer=peer):
                self.assertEqual(request_ip(request(peer, HEADERS)), "203.0.113.9")

    def test_forwarded_for(self):
        # Sağdan ilk güvenilmeyen adım istemcidir.
        self.assertEqual(request_ip(request("172.20.2.1", {"X-Forwarded-For" : "192.0.2.1, 203.0.113.9"})), "203.0.113.9")
        self.assertEqual(request_ip(request("172.20.2.1", {"X-Forwarded-For" : "203.0.113.9, 172.20.0.3"})), "203.0.113.9")
        self.assertEqual(request_ip(request("172.20.2.1", {"X-Forwarded-For" : "172.20.0.3"})), "172.20.0.3")
        self.assertEqual(request_ip(request("::1", {"X-Forwarded-For" : "2001:db8::9, fd00:dead:beef::3"})), "2001:db8::9")

    def test_basliksiz(self):
        self.assertEqual(request_ip(request("172.20.2.1")), "172.20.2.1")
        self.assertEqual(request_ip(request(None, HEADERS)), "")

    def test_guvenilen_ag(self):
        for address in ("172.16.0.1", "172.31.255.254", "10.255.255.254", "192.168.255.254", "fc00::1", "fdff::1"):
            self.assertTrue(trusted_proxy(address), address)

        for address in ("172.15.255.254", "172.32.0.1", "11.0.0.1", "192.167.1.1", "192.169.1.1", "198.51.100.7", "2001:db8::1", "fe80::1"):
            self.assertFalse(trusted_proxy(address), address)


if __name__ == "__main__":
    unittest.main()
