# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.gorev: zamanlanmış görev kilidi, arka plan görevleri, ortak sonuç."""

from Kekik.api import scheduler_lock, spawn_task, wait_spawned_tasks, cache_miss_protection, async_singleton_task
import asyncio, unittest


class FakeRedis:
    def __init__(self):
        self.keys = {}

    async def set(self, key, value, ex=None, nx=False):
        if nx and key in self.keys:
            return None

        self.keys[key] = value

        return True

    async def delete(self, key):
        self.keys.pop(key, None)


class Gorev(unittest.TestCase):
    def test_scheduler_lock(self):
        redis, calls = FakeRedis(), []

        @scheduler_lock(redis, 60, "a")
        async def job():
            calls.append(1)

        @scheduler_lock(redis, 60, "a")
        async def broken():
            raise ValueError("düştü")

        async def run():
            await job()
            # Dönem dolmadan öteki işçinin tetiği atlanır: kilit başarıda tutulur.
            self.assertIsNone(await job())
            with self.assertRaises(ValueError):
                await broken()

            # Hata kilidi bırakır: sonraki tetik yeniden dener.
            self.assertNotIn("lock:scheduler:a:broken", redis.keys)

        asyncio.run(run())
        self.assertEqual(calls, [1])

    def test_scheduler_lock_iptalde_birakilir(self):
        redis = FakeRedis()

        @scheduler_lock(redis, 60, "a")
        async def uzun():
            await asyncio.sleep(60)

        async def run():
            gorev = asyncio.create_task(uzun())
            await asyncio.sleep(0)
            self.assertIn("lock:scheduler:a:uzun", redis.keys)
            gorev.cancel()
            with self.assertRaises(asyncio.CancelledError):
                await gorev

        asyncio.run(run())
        self.assertEqual(redis.keys, {})

    def test_scheduler_lock_uygulamalari_ayirir(self):
        # Aynı Redis'i paylaşan iki uygulamanın aynı adlı görevi aynı dönemde ikisinde de koşar.
        redis, calls = FakeRedis(), []

        def job_of(scope):
            @scheduler_lock(redis, 60, scope)
            async def flush():
                calls.append(scope)

            return flush

        async def run():
            await job_of("a")()
            await job_of("b")()

        asyncio.run(run())
        self.assertEqual(calls, ["a", "b"])

    def test_arka_plan_gorevleri(self):
        # Beklerken başlatılan görev de beklenir; iptal edilen hata sayılmaz, öteki görevin hatası yükselir.
        done = []

        async def child():
            await asyncio.sleep(0.01)
            done.append("child")

        async def parent():
            await asyncio.sleep(0.01)
            spawn_task(child())
            done.append("parent")

        async def fail():
            raise ValueError("deneme")

        async def run():
            spawn_task(parent())
            spawn_task(asyncio.sleep(10)).cancel()
            await wait_spawned_tasks()
            spawn_task(fail())
            with self.assertRaises(ValueError):
                await wait_spawned_tasks()

        asyncio.run(run())
        self.assertEqual(done, ["parent", "child"])

    def test_biten_gorev_beklenir(self):
        # Bekleme başlamadan biten görev bir kez beklenir: kümeden çıkaran callback henüz çalışmamışken döngüye girilmez.
        async def run():
            task = spawn_task(asyncio.sleep(0))
            while not task.done():
                await asyncio.sleep(0)

            await asyncio.wait_for(wait_spawned_tasks(), 1)

        asyncio.run(run())

    def test_ortak_sonuc_iptali(self):
        # Bekleyenin iptali ortak çağrıyı düşürmez: lider ve öteki bekleyen sonucu alır; aynı adlı iki işlev ayrı anahtardadır.
        calls = []

        @cache_miss_protection
        async def fetch(key):
            calls.append(key)
            await asyncio.sleep(0.05)

            return key

        @async_singleton_task(timeout=1)
        async def single(key):
            calls.append(key)
            await asyncio.sleep(0.05)

            return key

        async def run():
            results = []
            for func in (fetch, single):
                leader, follower, other = (asyncio.create_task(func("k")) for _ in range(3))
                await asyncio.sleep(0.01)
                follower.cancel()
                results.append(await asyncio.gather(leader, other, follower, return_exceptions=True))

            return results

        for leader, other, follower in asyncio.run(run()):
            self.assertEqual((leader, other, type(follower)), ("k", "k", asyncio.CancelledError))

        self.assertEqual(calls, ["k", "k"])


if __name__ == "__main__":
    unittest.main()
