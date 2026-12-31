# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api sunucusu: WebSocket dışındaki `Upgrade` başlığı yok sayılır, isteğin gövdesi uygulamaya eksiksiz gider."""

from Kekik.api      import SERVER
from uvicorn        import Config
from uvicorn.server import ServerState
import asyncio, unittest

H2C = b"Connection: Upgrade, HTTP2-Settings\r\nUpgrade: h2c\r\nHTTP2-Settings: AAMAAABkAAQ\r\n"


async def app(scope, receive, send):
    if scope["type"] == "websocket":
        await receive()
        return await send({"type" : "websocket.accept"})

    body, more = b"", True
    while more:
        part  = await receive()
        body += part.get("body", b"")
        more  = part.get("more_body", False)

    names = [name for name, _ in scope["headers"]]
    text  = b"%s %s %s %d" % (scope["method"].encode(), scope["raw_path"], body, names.count(b"upgrade"))
    await send({"type" : "http.response.start", "status" : 200, "headers" : [(b"content-length", b"%d" % len(text))]})
    await send({"type" : "http.response.body", "body" : text})


class Transport(asyncio.Transport):
    def __init__(self):
        super().__init__()
        self.sent, self.closed, self.protocol = b"", False, None

    def write(self, data):
        self.sent += data

    def close(self):
        self.closed = True

    def is_closing(self):
        return self.closed

    def set_protocol(self, protocol):
        self.protocol = protocol

    def pause_reading(self):
        pass

    resume_reading = pause_reading


class Upgrade(unittest.IsolatedAsyncioTestCase):
    async def send(self, *parts: bytes) -> bytes:
        "Parçaları tek bağlantıya sırayla verir, yazılan yanıtı döndürür."
        config    = Config(app, **SERVER)
        config.load()
        transport = Transport()
        protocol  = SERVER["http"](config=config, server_state=ServerState(), app_state={}, _loop=asyncio.get_running_loop())
        transport.set_protocol(protocol)
        protocol.connection_made(transport)
        for part in parts:
            transport.protocol.data_received(part)
            await asyncio.sleep(0)

        for _ in range(20):
            await asyncio.sleep(0)

        transport.protocol.connection_lost(None)

        return transport.sent

    async def test_govde_her_bolunmede_tam(self):
        request = b"POST /a?b=1 HTTP/1.1\r\nHost: x\r\n" + H2C + b"Content-Length: 7\r\n\r\nUpgrade"
        for cut in range(len(request)):
            with self.subTest(cut):
                self.assertTrue((await self.send(*filter(None, (request[:cut], request[cut:])))).endswith(b"\r\n\r\nPOST /a Upgrade 0"))

        self.assertTrue((await self.send(*(request[i:i + 1] for i in range(len(request))))).endswith(b"\r\n\r\nPOST /a Upgrade 0"))

    async def test_parcali_govde(self):
        request = b"POST / HTTP/1.1\r\nHost: x\r\n" + H2C + b"Transfer-Encoding: chunked\r\n\r\n3\r\nabc\r\n2\r\nde\r\n0\r\n\r\n"
        self.assertTrue((await self.send(request)).endswith(b"POST / abcde 0"))

    async def test_ayni_baglantida_art_arda(self):
        first  = b"POST /1 HTTP/1.1\r\nHost: x\r\n" + H2C + b"Content-Length: 1\r\n\r\na"
        second = b"POST /2 HTTP/1.1\r\nHost: x\r\nContent-Length: 1\r\n\r\nb"
        for parts in ((first, second), (first + second,), (second + first,), (first + first + second,)):
            answer = await self.send(*parts)
            self.assertEqual(answer.count(b"HTTP/1.1 200"), b"".join(parts).count(b"POST"))
            self.assertIn(b"POST /1 a 0", answer)
            self.assertIn(b"POST /2 b 0", answer)

    async def test_websocket_yukselir(self):
        fields = b"Connection: Upgrade\r\nUpgrade: websocket\r\nSec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\nSec-WebSocket-Version: 13\r\n"
        self.assertIn(b"101 Switching", await self.send(b"GET / HTTP/1.1\r\nHost: x\r\n" + fields + b"\r\n"))

    async def test_connect_dongude_kalmaz(self):
        self.assertIn(b"HTTP/1.1 ", await self.send(b"CONNECT /x HTTP/1.1\r\nHost: x\r\n" + H2C + b"\r\n"))


if __name__ == "__main__":
    unittest.main()
