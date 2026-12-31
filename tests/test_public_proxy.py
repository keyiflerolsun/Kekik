# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Yalnız herkese açık adrese bağlanan istemci (`HttpClient(public_only=True)`), gerçek yerel sunucuyla."""

from contextlib    import asynccontextmanager
from Kekik         import public_proxy
from Kekik.http    import ConnectionError, HttpClient, InvalidURL
from unittest.mock import patch
from urllib.parse  import unquote
import asyncio, os, socket, unittest

PUBLIC  = "1.1.1.1"
PRIVATE = "10.20.30.40"
CONNECT = asyncio.open_connection
RESOLVE = asyncio.base_events.BaseEventLoop.getaddrinfo


class Site:
    """Herkese açık sayılan yerel sunucu. `names` adın sırayla vereceği adres kümeleridir, sonuncusu yinelenir."""

    def __init__(self, **names):
        self.names                             = {name.replace("_", ".") : list(answers) for name, answers in names.items()}
        self.lookups, self.dialed, self.served = [], [], []

    async def resolve(self, loop, host, port, **options):
        if host not in self.names:
            return await RESOLVE(loop, host, port, **options)

        self.lookups.append(host)
        answers = self.names[host]
        found   = answers.pop(0) if len(answers) > 1 else answers[0]

        return [(socket.AF_INET, socket.SOCK_STREAM, 6, "", (address, port)) for address in found]

    async def connect(self, address, port):
        self.dialed.append(address)
        return await CONNECT("127.0.0.1" if address == PUBLIC else address, port)

    async def serve(self, reader, writer):
        head = (await reader.readuntil(b"\r\n\r\n")).decode()
        path = head.split()[1]
        self.served.append((path, "a=1" in head))
        target = unquote(path.partition("?to=")[2])
        status = f"302 Found\r\nSet-Cookie: a=1; Path=/\r\nLocation: {target}" if target else "200 OK"
        writer.write(f"HTTP/1.1 {status}\r\nConnection: close\r\nContent-Length: 2\r\n\r\nok".encode())
        await writer.drain()
        writer.close()

    @asynccontextmanager
    async def open(self):
        server = await asyncio.start_server(self.serve, "127.0.0.1", 0)
        try:
            with (
                patch.object(asyncio.base_events.BaseEventLoop, "getaddrinfo", lambda loop, *args, **options: self.resolve(loop, *args, **options)),
                patch.object(public_proxy, "open_connection", self.connect)
            ):
                async with HttpClient("Deneme", timeout=5, public_only=True) as http:
                    yield http, server.sockets[0].getsockname()[1]
        finally:
            server.close()


class PublicOnly(unittest.IsolatedAsyncioTestCase):
    async def test_ic_adrese_baglanilmaz(self):
        site = Site(ic_test=[[PRIVATE]], karisik_test=[[PUBLIC, PRIVATE]])
        async with site.open() as (http, port):
            for host in (
                "127.0.0.1", "localhost", "2130706433", "0x7f.1", "0.0.0.0", PRIVATE, "172.16.0.1", "192.168.1.1", "100.64.0.0", "169.254.169.254",
                "224.0.0.1", "ic.test", "karisik.test"
            ):
                with self.subTest(host), self.assertRaises(InvalidURL):
                    await http.get(f"http://{host}:{port}/")

        self.assertEqual((site.dialed, site.served), ([], []))

    async def test_ipv6_ve_ipv4_eslemeli_adres_acilmaz(self):
        site = Site()
        async with site.open() as (http, port):
            for host in ("::1", "::ffff:127.0.0.1", "::ffff:7f00:1", "::ffff:10.20.30.40", "::127.0.0.1", "64:ff9b::7f00:1", "fd00::1", "2606:4700::1"):
                with self.subTest(host), self.assertRaises(InvalidURL):
                    await http.get(f"http://[{host}]:{port}/")

        self.assertEqual((site.dialed, site.served), ([], []))

    async def test_denetlenen_adrese_baglanilir(self):
        """Ad ikinci sorguda başka adres verir: bağlantı ilk yanıta gider, yeni bağlantıda ad yeniden denetlenir."""
        site = Site(degisen_test=[[PUBLIC], [PRIVATE]])
        async with site.open() as (http, port):
            self.assertEqual((await http.get(f"http://degisen.test:{port}/a")).status_code, 200)
            self.assertEqual((site.lookups, site.dialed), (["degisen.test"], [PUBLIC]))
            with self.assertRaises(InvalidURL):
                await http.get(f"http://degisen.test:{port}/b")

        self.assertEqual((site.dialed, site.served), ([PUBLIC], [("/a", False)]))

    async def test_yonlendirme_de_denetlenir(self):
        site = Site(site_test=[[PUBLIC]], ic_test=[[PRIVATE]])
        async with site.open() as (http, port):
            root = f"http://site.test:{port}"
            for host in ("127.0.0.1", "ic.test", "[::ffff:127.0.0.1]"):
                with self.subTest(host), self.assertRaises(InvalidURL):
                    await http.get(f"{root}/git?to=http://{host}:{port}/gizli")

            response = await http.get(f"{root}/git?to={root}/son")
            self.assertEqual((response.status_code, response.url), (200, f"{root}/son"))

        self.assertEqual({*site.dialed}, {PUBLIC})
        self.assertEqual([row for row in site.served if not row[0].startswith("/git")], [("/son", True)])

    async def test_vekil_kapiyi_atlatmaz(self):
        site = Site(ic_test=[[PRIVATE]])
        with patch.dict(os.environ, {"NO_PROXY" : "*", "no_proxy" : "*", "http_proxy" : "http://127.0.0.1:9"}):
            async with site.open() as (http, port):
                with self.assertRaises(InvalidURL):
                    await http.get(f"http://ic.test:{port}/")

                for options in ({"proxies" : {}}, {"proxies" : {"all" : "http://127.0.0.1:9"}}, {"proxy" : ""}):
                    with self.subTest(options), self.assertRaises(ValueError):
                        await http.get(f"http://127.0.0.1:{port}/", **options)

        self.assertEqual((site.dialed, site.served), ([], []))

    async def test_ulasilamayan_site_baglanti_hatasidir(self):
        async def fail(*_):
            raise OSError

        site = Site(site_test=[[PUBLIC]])
        async with site.open() as (http, port):
            with patch.object(public_proxy, "open_connection", fail), self.assertRaises(ConnectionError):
                await http.get(f"http://site.test:{port}/", retry_after=0)

        self.assertEqual(site.lookups, ["site.test"] * 2)

    async def test_kapi_istemciyle_kapanir(self):
        async with HttpClient("Deneme", public_only=True) as http:
            port = http._gate.sockets[0].getsockname()[1]

        with self.assertRaises(ConnectionRefusedError):
            await CONNECT("127.0.0.1", port)


class Gate(unittest.IsolatedAsyncioTestCase):
    """Kapının kendisi, SOCKS5 isteğiyle."""

    async def ask(self, address: str, request: bytes):
        reader, writer = await CONNECT("127.0.0.1", int(address.rpartition(":")[2]))
        writer.write(b"\5\1\0" + request)
        self.assertEqual(await reader.readexactly(2), b"\5\0")

        return (await reader.readexactly(10))[1], writer

    async def test_yalniz_tcp_baglantisi_kurulur(self):
        server, address = await public_proxy.start_public_proxy()
        status, writer  = await self.ask(address, b"\5\3\0\1" + socket.inet_aton(PUBLIC) + bytes(2))
        self.assertEqual(status, 2)
        writer.close()
        server.close()

    async def test_istemci_kapatinca_sitenin_baglantisi_da_kapanir(self):
        """Site bağlantıyı kendisi hiç kapatmaz."""
        closed = asyncio.Event()

        async def serve(reader, writer):
            await reader.read()
            closed.set()
            await asyncio.sleep(5)
            writer.close()

        remote = await asyncio.start_server(serve, "127.0.0.1", 0)
        port   = remote.sockets[0].getsockname()[1]
        with patch.object(public_proxy, "public_addresses", return_value=["127.0.0.1"]):
            server, address = await public_proxy.start_public_proxy()
            status, writer  = await self.ask(address, b"\5\1\0\1" + socket.inet_aton("127.0.0.1") + port.to_bytes(2))
            self.assertEqual((status, len(public_proxy._connections)), (0, 1))
            writer.close()
            await asyncio.wait_for(closed.wait(), 2)
            await asyncio.sleep(0.05)
            self.assertEqual(public_proxy._connections, set())

        server.close()
        remote.close()


if __name__ == "__main__":
    unittest.main()
