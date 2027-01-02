# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.cache süresi: 0 ve altı hiçbir değeri saklamaz, None süresizdir."""

from Kekik.cache      import kekik_cache, RedisConfig, close_pools
from tests.fake_redis import FakeRedis
import asyncio, unittest


class SureTest(unittest.TestCase):
    def setUp(self):
        close_pools()
        self.addCleanup(close_pools)
        self.addCleanup(setattr, RedisConfig, "PORT", RedisConfig.PORT)
        self.addCleanup(setattr, RedisConfig, "PAUSE", RedisConfig.PAUSE)

    def test_sure_sifir_ve_eksi_saklamaz(self):
        async def run(ttl, use_redis):
            calls, server    = [], FakeRedis()
            RedisConfig.PORT = await server.start()

            @kekik_cache(ttl=ttl, use_redis=use_redis)
            async def fetch():
                calls.append("async")
                return len(calls)

            @kekik_cache(ttl=ttl, use_redis=use_redis)
            def read():
                calls.append("sync")
                return len(calls)

            # Senkron istemci ayrı thread'de koşar, yoksa sahte sunucu yanıt veremez
            result = [await fetch(), await fetch(), await asyncio.to_thread(read), await asyncio.to_thread(read)]
            await server.stop()
            close_pools()

            return result, server.data

        for use_redis in (False, True):
            for ttl in (0, -1):
                self.assertEqual(asyncio.run(run(ttl, use_redis)), ([1, 2, 3, 4], {}), (ttl, use_redis))

            self.assertEqual(asyncio.run(run(None, use_redis))[0], [1, 1, 2, 2], use_redis)


if __name__ == "__main__":
    unittest.main()
