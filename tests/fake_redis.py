# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Önbellek testlerinin sahte Redis sunucusu (RESP)."""

import asyncio


class FakeRedis:
    """GET/SET'i yanıtlayan, `silent` iken bağlantıyı kabul edip hiç yanıt vermeyen yerel sunucu."""

    def __init__(self, silent=False):
        self.silent, self.data = silent, {}

    async def start(self, port=0):
        self.server = await asyncio.start_server(self.handle, "127.0.0.1", port)
        return self.server.sockets[0].getsockname()[1]

    async def stop(self):
        self.server.close()

    async def handle(self, reader, writer):
        try:
            while line := await reader.readline():
                args = []
                for _ in range(int(line[1:])):
                    size = int((await reader.readline())[1:])
                    args.append((await reader.readexactly(size + 2))[:-2])

                if self.silent:
                    continue

                command = args[0].upper()
                if command == b"HELLO":
                    writer.write(b"%1\r\n$5\r\nproto\r\n:3\r\n")
                elif command == b"GET":
                    value = self.data.get(args[1])
                    writer.write(b"_\r\n" if value is None else b"$%d\r\n%s\r\n" % (len(value), value))
                else:
                    if command == b"SET":
                        self.data[args[1]] = args[2]

                    writer.write(b"+OK\r\n")

                await writer.drain()
        except (ConnectionError, asyncio.IncompleteReadError):
            pass
