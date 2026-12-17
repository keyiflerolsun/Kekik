# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api testleri: sunucu argümanları, statik dosya süzgeci, hata gövdeleri ve zamanlanmış görev kilidi."""

from fastapi            import FastAPI, HTTPException
from fastapi.testclient import TestClient
from pydantic           import BaseModel
from pathlib            import Path
from tempfile           import TemporaryDirectory
from Kekik.api          import detect_bot, BuiltOnlyStaticFiles, add_error_handlers, scheduler_lock, RequestLimiter, GlobalClient, spawn_task, wait_spawned_tasks, cache_miss_protection, async_singleton_task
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


class Api(unittest.TestCase):
    def test_statik_ve_hatalar(self):
        with TemporaryDirectory() as folder:
            for name in ("a.js", "a.min.js", "a.js.map", "logo.png", "yazi-AB12CD34.woff2"):
                Path(folder, name).write_text("x")
            app = FastAPI()
            add_error_handlers(app)
            app.mount("/static", BuiltOnlyStaticFiles(directory=folder, immutable=r"-[A-Z0-9]{8}\.woff2$"))

            class Model(BaseModel):
                adet: int

            @app.get("/yok")
            async def yok():
                raise HTTPException(404, "Bulunamadı.")

            @app.get("/model")
            async def model():
                return Model(adet="çok")

            with TestClient(app, raise_server_exceptions=False) as client:
                codes = {name : client.get(f"/static/{name}").status_code for name in ("a.js", "a.min.js", "a.js.map", "logo.png")}
                self.assertEqual(codes, {"a.js" : 404, "a.min.js" : 200, "a.js.map" : 404, "logo.png" : 200})
                self.assertEqual(client.get("/yok").json(), {"detail" : "Bulunamadı."})
                self.assertIn("immutable", client.get("/static/yazi-AB12CD34.woff2").headers["cache-control"])
                self.assertNotIn("cache-control", client.get("/static/logo.png").headers)
                response = client.get("/model")
                self.assertEqual((response.status_code, response.json()["success"]), (422, False))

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


    def test_alan_siniri(self):
        # Bekleyen varken kayıt silinmez: aynı alana ikinci semafor açılmaz, eşzamanlılık domain_limit'i aşmaz; son çıkan siler.
        limiter, active, peak = RequestLimiter(domain_limit=2), [0], [0]

        async def job():
            async with limiter.slot("example.com"):
                active[0] += 1
                peak[0]    = max(peak[0], active[0])
                await asyncio.sleep(0.01)
                active[0] -= 1

        async def run():
            await asyncio.gather(*(job() for _ in range(10)))

        asyncio.run(run())
        self.assertEqual((peak[0], limiter.domains), (2, {}))

    def test_iptal_edilen_bekleyen(self):
        # Sırada beklerken iptal edilen istek sayacı düşürür; son çıkınca alan kaydı kalmaz.
        limiter = RequestLimiter(domain_limit=1)

        async def run():
            async with limiter.slot("example.com"):
                waiter = asyncio.create_task(self._enter(limiter))
                await asyncio.sleep(0)
                self.assertEqual(limiter.domains["example.com"][1], 2)
                waiter.cancel()
                with self.assertRaises(asyncio.CancelledError):
                    await waiter
                self.assertEqual(limiter.domains["example.com"][1], 1)
            return limiter.domains

        self.assertEqual(asyncio.run(run()), {})

    @staticmethod
    async def _enter(limiter):
        async with limiter.slot("example.com"):
            pass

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
        # Bekleme başlamadan biten görev bir kez beklenir: kümeden çıkaran geri çağrı henüz çalışmamışken döngüye girilmez.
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

    def test_istemci_secenekleri(self):
        class Client(GlobalClient):
            def client_options(self, limits):
                return {"follow_redirects" : False, "headers" : {"User-Agent" : "deneme"}}

        async def run():
            client = Client()
            await client.start()
            options = (client.client.follow_redirects, client.client.headers["user-agent"])
            client.limiter
            await client.stop()
            return options, client._limiter, Client() is client, GlobalClient() is client

        self.assertEqual(asyncio.run(run()), ((False, "deneme"), None, True, False))

    def test_bot_tespiti(self):
        # Gerçek User-Agent tablosu: (UA, bot mu, ad). Uygulama kütüphaneleri ve tarayıcılar okurdur.
        tablo = [
            ("WatchBuddy/412 CFNetwork/1568.200.51 Darwin/24.1.0", False, None),
            ("okhttp/4.12.0", False, None),
            ("Dalvik/2.1.0 (Linux; U; Android 14; SM-S918B Build/UP1A.231005.007)", False, None),
            ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36", False, None),
            ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Safari/605.1.15", False, None),
            (
                "Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.1 Mobile/15E148 Safari/604.1",
                False,
                None
            ),
            ("Mozilla/5.0 (Linux; Android 14; Pixel 8) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Mobile Safari/537.36", False, None),
            ("Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0", False, None),
            ("Mozilla/5.0 (compatible; Googlebot/2.1; +http://www.google.com/bot.html)", True, "Googlebot"),
            ("Mozilla/5.0 (compatible; bingbot/2.0; +http://www.bing.com/bingbot.htm)", True, "bingbot"),
            ("Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; GPTBot/1.2; +https://openai.com/gptbot)", True, "GPTBot"),
            ("Mozilla/5.0 AppleWebKit/537.36 (KHTML, like Gecko; compatible; ClaudeBot/1.0; +claudebot@anthropic.com)", True, "ClaudeBot"),
            ("curl/8.4.0", True, "curl"),
            ("python-requests/2.32.3", True, "python-requests"),
            ("Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HeadlessChrome/131.0.0.0 Safari/537.36", True, "HeadlessChrome"),
            ("Java/17.0.2", True, "Java"),
            ("Mozilla/5.0 JavaScriptEngine/1.0", False, None),
            ("", False, None),
        ]
        for ua, bot, ad in tablo:
            with self.subTest(ua=ua):
                self.assertEqual(detect_bot(None, ua), (bot, ad))

        class Ayristirilmis:
            is_bot  = True
            browser = type("Tarayici", (), {"family" : "Yeni Tarayıcı Botu"})()

        # user_agents'ın bot dediği UA listede yoksa ad onun ailesidir; listede varsa eşleşen sözcük.
        self.assertEqual(detect_bot(Ayristirilmis(), "Mozilla/5.0"), (True, "Yeni Tarayıcı Botu"))
        self.assertEqual(detect_bot(Ayristirilmis(), "curl/8.4.0"), (True, "curl"))

        # Aynı botun farklı yazımları tek ad döner: istatistikte tek seri.
        for ua in ("CURL/8.4.0", "curl/7.68.0", "Mozilla/5.0 (compatible; GOOGLEBOT/2.1)", "googlebot-image/1.0"):
            with self.subTest(ua=ua):
                self.assertIn(detect_bot(None, ua)[1], ("curl", "Googlebot"))
        self.assertEqual(detect_bot(None, "CURL/8")[1], detect_bot(None, "curl/8")[1])
        self.assertEqual(detect_bot(None, "Googlebot/2.1")[1], detect_bot(None, "GOOGLEBOT/2.1")[1])

if __name__ == "__main__":
    unittest.main()
