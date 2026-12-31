# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.cache testleri: Redis biçimi JSON'dur, anahtar nesneleri karıştırmaz, eşzamanlı bekleyenin iptali ortak hesabı düşürmez,
Redis yanıt vermese de kapalı olsa da çağrı bellekle sürer. Redis yerine yerel sahte sunucu (RESP) kullanılır."""

from Kekik.cache import MemoryCache, kekik_cache, serialize, deserialize, make_cache_key, RedisConfig, close_pools
import asyncio, socket, time, unittest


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


def free_port():
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Nesne:
    pass


class Cache(unittest.TestCase):
    def test_json_bicimi(self):
        self.assertEqual(deserialize(serialize({"a" : [1, "ş"]})), {"a" : [1, "ş"]})
        with self.assertRaises(TypeError):
            serialize(Nesne())

        with self.assertRaises(ValueError):
            deserialize(b"\x80\x04N.")

    def test_anahtar(self):
        # Varsayılan gösterimli nesne anahtara girmez, çağrı önbelleksiz koşar; kendi metni olan nesne türüyle girer.
        calls = []

        @kekik_cache(use_redis=False)
        def area(value):
            calls.append(value)
            return len(calls)

        first, second = Nesne(), Nesne()
        self.assertEqual((area(first), area(second), area(first)), (1, 2, 3))
        self.assertEqual((area(1), area(1)), (4, 4))
        with self.assertRaises(TypeError):
            make_cache_key(area, (first,), {})

        self.assertIn("decimal.Decimal:1.5", make_cache_key(area, (__import__("decimal").Decimal("1.5"),), {}))

    def test_yontemde_nesne_anahtara_girmez(self):
        class Kaynak:
            def __init__(self, taban):
                self.taban = taban

            @kekik_cache(use_redis=False)
            def oku(self, sayi):
                return self.taban + sayi

        self.assertEqual((Kaynak(1).oku(1), Kaynak(5).oku(1), Kaynak(5).oku(2)), (2, 2, 7))

    def test_dolunca_en_eski_kullanilan_silinir(self):
        # Yeni yazılan sıcak değer kalır; çok okunmuş ama uzun süredir okunmayan değer gider.
        cache = MemoryCache(max_size=2)
        cache.set("eski", 1)
        for _ in range(3):
            cache.get("eski")

        cache.set("b", 2)
        cache.set("c", 3)
        self.assertEqual((cache.get("b"), cache.get("c")), (2, 3))
        with self.assertRaises(KeyError):
            cache.get("eski")

        # Okuma ve yeniden yazım değeri tazeler, var olan anahtarın yazımı kimseyi düşürmez.
        cache.get("b")
        cache.set("d", 4)
        cache.set("b", 5)
        cache.set("e", 6)
        self.assertEqual((cache.get("b"), cache.get("e")), (5, 6))
        for gone in ("c", "d"):
            with self.assertRaises(KeyError):
                cache.get(gone)

    def test_bekleyen_iptali(self):
        calls = []

        @kekik_cache(use_redis=False)
        async def fetch(key):
            calls.append(key)
            await asyncio.sleep(0.05)

            return key

        async def run():
            leader, follower, other = (asyncio.create_task(fetch("k")) for _ in range(3))
            await asyncio.sleep(0.01)
            follower.cancel()

            return await asyncio.gather(leader, other, follower, return_exceptions=True)

        leader, other, follower = asyncio.run(run())
        self.assertEqual((leader, other, type(follower), calls), ("k", "k", asyncio.CancelledError, ["k"]))

    def setUp(self):
        close_pools()
        self.addCleanup(close_pools)
        self.addCleanup(setattr, RedisConfig, "PORT", RedisConfig.PORT)
        self.addCleanup(setattr, RedisConfig, "PAUSE", RedisConfig.PAUSE)

    @staticmethod
    def cached():
        calls = []

        @kekik_cache(ttl=60)
        async def fetch(key):
            calls.append(key)
            return key

        return fetch, calls

    def test_yanit_vermeyen_redis(self):
        # İlk çağrı en çok bir zaman aşımı bekler, ara süresince Redis denenmez; değer bellekte kalır.
        fetch, calls = self.cached()

        async def run():
            server           = FakeRedis(silent=True)
            RedisConfig.PORT = await server.start()
            began            = time.perf_counter()
            first            = await fetch("a")
            first_time       = time.perf_counter() - began
            began            = time.perf_counter()
            await fetch("a")
            second_time  = time.perf_counter() - began
            await server.stop()

            return first, first_time, second_time

        first, first_time, second_time = asyncio.run(run())
        self.assertEqual((first, calls), ("a", ["a"]))
        self.assertLess(first_time, 3 * RedisConfig.TIMEOUT)
        self.assertLess(second_time, 0.05)

    def test_kapali_redis(self):
        fetch, calls = self.cached()
        RedisConfig.PORT = free_port()

        async def run():
            began   = time.perf_counter()
            results = [await fetch("a"), await fetch("a")]

            return results, time.perf_counter() - began

        results, took = asyncio.run(run())
        self.assertEqual((results, calls), (["a", "a"], ["a"]))
        self.assertLess(took, 0.5)

    def test_sonradan_acilan_redis(self):
        # Açılışta kapalı Redis ara bitince yeniden denenir; açılınca değer Redis'e yazılır.
        fetch, calls = self.cached()
        RedisConfig.PORT, RedisConfig.PAUSE = free_port(), 0.1

        async def run():
            await fetch("a")
            server = FakeRedis()
            await server.start(RedisConfig.PORT)
            await asyncio.sleep(0.15)
            await fetch("b")
            await server.stop()

            return [json for key, json in server.data.items() if key.endswith(b"['b']")]

        self.assertEqual(asyncio.run(run()), [b'"b"'])
        self.assertEqual(calls, ["a", "b"])

if __name__ == "__main__":
    unittest.main()
