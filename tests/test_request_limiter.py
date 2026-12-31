# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Eşzamanlı istek sınırı (`Kekik.request_limiter`)."""

from Kekik.request_limiter import RequestLimiter
import asyncio, unittest


class Sinir(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()
