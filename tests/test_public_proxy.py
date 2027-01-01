# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Yalnız herkese açık adrese bağlanan istemci (`HttpClient(public_only=True)`), gerçek yerel sunucuyla."""

from contextlib    import asynccontextmanager
from Kekik         import public_proxy
from Kekik.http    import ConnectionError, HttpClient, InvalidURL
from time          import monotonic
from types         import SimpleNamespace
from unittest.mock import patch
from urllib.parse  import unquote
import asyncio, gc, os, socket, struct, unittest, uvloop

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


class Race(unittest.IsolatedAsyncioTestCase):
    """Adı birden çok adrese çözülen site: yanıtsız ya da reddeden adres sağlam olanı bekletmez."""

    async def connect(self, **behaviours):
        """Adres → bağlanma süresi (sn) ya da hata. Kazanan adresi, geçen süreyi ve kapanan bağlantıları döndürür."""
        closed = []

        async def dial(address, _):
            if isinstance(behaviour := behaviours[address], Exception):
                raise behaviour

            try:
                await asyncio.sleep(behaviour)
            except asyncio.CancelledError:
                if address != "gec":
                    raise

            return address, SimpleNamespace(close=lambda: closed.append(address))

        began = monotonic()
        with (
            patch.object(public_proxy, "public_addresses", return_value=[*behaviours]),
            patch.object(public_proxy, "open_connection", dial),
            patch.object(public_proxy, "_NEXT_SECONDS", 0.05),
            patch.object(public_proxy, "_CONNECT_SECONDS", 0.5)
        ):
            address, _ = await public_proxy._connect("site.test", 443)

        elapsed = monotonic() - began
        await asyncio.sleep(0.01)

        return address, elapsed, closed

    async def test_yanitsiz_adres_otekini_bekletmez(self):
        address, elapsed, _ = await self.connect(olu=60, saglam=0)
        self.assertEqual(address, "saglam")
        self.assertLess(elapsed, 0.3)

    async def test_reddeden_adresten_sonra_hemen_oteki_denenir(self):
        address, elapsed, _ = await self.connect(kapali=OSError(), saglam=0)
        self.assertEqual(address, "saglam")
        self.assertLess(elapsed, 0.04)

    async def test_hizli_adres_varken_otekine_gidilmez(self):
        self.assertEqual((await self.connect(ilk=0, ikinci=AssertionError("denenmemeliydi")))[0], "ilk")

    async def test_gec_baglanan_kaybeden_kapanir(self):
        address, _, closed = await self.connect(gec=60, saglam=0)
        self.assertEqual((address, closed), ("saglam", ["gec"]))

    async def test_hicbiri_baglanmazsa_sure_dolunca_duser(self):
        for behaviours in ({"a" : 60, "b" : 60}, {"a" : OSError(), "b" : OSError()}):
            with self.subTest(behaviours), self.assertRaises(OSError):
                await self.connect(**behaviours)


class Gate(unittest.IsolatedAsyncioTestCase):
    """Kapının kendisi, SOCKS5 isteğiyle."""

    async def ask(self, address: str, request: bytes):
        reader, writer = await CONNECT("127.0.0.1", int(address.rpartition(":")[2]))
        writer.write(b"\5\1\0" + request)
        self.assertEqual(await reader.readexactly(2), b"\5\0")

        return (await reader.readexactly(10))[1], writer

    def test_site_kapatinca_istemcinin_baglantisi_da_kapanir(self):
        """Canlıdaki döngüyle (uvloop): boş bağlantı yoklanır, sitenin kapanışı istemciye hemen ulaşır."""
        remotes = []

        async def connect(host, port):
            remotes.append(await CONNECT("127.0.0.1", port))
            return remotes[0]

        async def closing():
            leave = asyncio.Event()

            async def serve(reader, writer):
                await leave.wait()
                writer.close()

            site            = await asyncio.start_server(serve, "127.0.0.1", 0)
            server, address = await public_proxy.start_public_proxy()
            reader, writer  = await CONNECT("127.0.0.1", int(address.rpartition(":")[2]))
            writer.write(b"\5\1\0\5\1\0\1" + socket.inet_aton(PUBLIC) + site.sockets[0].getsockname()[1].to_bytes(2))
            await reader.readexactly(12)
            await asyncio.sleep(0.05)
            sock    = remotes[0][1].get_extra_info("socket")
            options = [sock.getsockopt(*option) for option in (
                (socket.SOL_SOCKET, socket.SO_KEEPALIVE), (socket.IPPROTO_TCP, socket.TCP_KEEPIDLE), (socket.IPPROTO_TCP, socket.TCP_KEEPINTVL)
            )]
            leave.set()
            rest = await asyncio.wait_for(reader.read(), 2)
            writer.close()
            server.close()
            site.close()

            return options, rest

        with patch.object(public_proxy, "_connect", connect):
            self.assertEqual(asyncio.run(closing(), loop_factory=uvloop.new_event_loop), ([1, 45, 45], b""))

    async def test_yalniz_tcp_baglantisi_kurulur(self):
        server, address = await public_proxy.start_public_proxy()
        status, writer  = await self.ask(address, b"\5\3\0\1" + socket.inet_aton(PUBLIC) + bytes(2))
        self.assertEqual(status, 2)
        writer.close()
        server.close()

    def test_vazgecen_istemci_hata_yazdirmaz(self):
        """Canlıdaki döngüyle (uvloop): istemci adresi göndermeden ya da site beklenirken bağlantıyı sıfırlar."""
        errors = []

        async def leave(request: bytes):
            asyncio.get_running_loop().set_exception_handler(lambda _, context: errors.append(context))
            server, address = await public_proxy.start_public_proxy()
            client          = socket.create_connection(("127.0.0.1", int(address.rpartition(":")[2])))
            client.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack("ii", 1, 0))
            client.sendall(b"\5\1\0" + request)
            await asyncio.sleep(0.05)
            client.close()
            await asyncio.sleep(0.2)
            server.close()

        async def slow(*_):
            await asyncio.sleep(0.1)
            raise OSError

        with patch.object(public_proxy, "_connect", slow):
            for request in (b"", b"\5\1\0\1" + socket.inet_aton(PUBLIC) + bytes(2)):
                with self.subTest(request):
                    asyncio.run(leave(request), loop_factory=uvloop.new_event_loop)
                    gc.collect()
                    self.assertEqual(errors, [])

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
