# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.Bot'un kapanışı: süren iş Telegram bağlantısı açıkken biter. Gerçek Bot ve gerçek zamanlayıcı ayrı süreçte koşar,
sinyal dışarıdan gelir; sahte yalnız Telegram istemcisi."""

from pathlib             import Path
from tempfile            import TemporaryDirectory
from tests.test_telegram import AYAR
from unittest            import TestCase, main
import os, signal, subprocess, sys

KOK   = Path(__file__).parent.parent
BETIK = """
import asyncio
from datetime                       import datetime, timezone
from types                          import SimpleNamespace
from unittest.mock                  import MagicMock
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from Kekik.telegram                 import Bot
from Kekik.telegram.zamanlama       import zamanlayici_bagla


def yaz(satir):
    print(satir, flush=True)


class Istemci:
    def __init__(self):
        self.koptu = asyncio.Event()

    async def start(self, **_):
        pass

    async def get_me(self):
        return SimpleNamespace(id=3, username="ornek_bot")

    async def run_until_disconnected(self):
        await self.koptu.wait()

    async def disconnect(self):
        if not self.koptu.is_set():
            yaz("bağlantı koptu")
        self.koptu.set()

    async def gonder(self):
        yaz("BAĞLANTISIZ" if self.koptu.is_set() else "ileti gitti")


async def tur():
    yaz("tur başladı")
    await asyncio.sleep({tur})
    await bot.client.gonder()
    yaz("kaydedildi")


bot         = Bot("OrnekRobot", eklentiler="OrnekBot/Plugins", db=MagicMock())
bot.client  = Istemci()
zamanlayici = AsyncIOScheduler(timezone="UTC")


@bot.baslayinca
async def kur():
    zamanlayici.add_job(tur, "interval", seconds=.2, id="deneme_turu", next_run_time=datetime.now(timezone.utc))
    zamanlayici.start()


{kapanis}
bot.calistir()
"""
BAGLA = "zamanlayici_bagla(bot, zamanlayici, bekleme={bekleme})"
KANCA = """
@bot.kapaninca
async def kanca():
    yaz("kanca")
    await bot.client.gonder()
"""


class KapanisTesti(TestCase):
    def kos(self, kapanis: str, *sinyaller: int, tur: float = .6) -> list[str]:
        """Tur başlayınca sinyalleri gönderir, botun yazdığı satırları döner."""
        with TemporaryDirectory() as klasor:
            Path(klasor, "AYAR.yml").write_text(AYAR, "utf-8")
            Path(klasor, "OrnekBot/Plugins").mkdir(parents=True)
            Path(klasor, "OrnekBot/Plugins/selam.py").write_text("async def selam(event):\n    pass\n", "utf-8")
            betik = BETIK.replace("{tur}", str(tur)).replace("{kapanis}", kapanis)
            surec = subprocess.Popen(
                [sys.executable, "-c", betik],
                cwd    = klasor,
                env    = os.environ | {"PYTHONPATH" : str(KOK)},
                stdout = subprocess.PIPE,
                stderr = subprocess.STDOUT,
                text   = True
            )
            self.addCleanup(surec.stdout.close)
            self.addCleanup(surec.kill)
            satirlar = []
            for satir in surec.stdout:
                satirlar.append(satir.strip())
                if satir.strip() == "tur başladı":
                    break

            for sinyal in sinyaller:
                surec.send_signal(sinyal)

            kalan, _ = surec.communicate(timeout=20)
            self.assertEqual(surec.returncode, 0, "\n".join(satirlar) + kalan)

            return satirlar[-1:] + kalan.splitlines()

    def test_suren_is_baglanti_acikken_biter(self):
        for sinyaller in ((signal.SIGTERM,), (signal.SIGINT,), (signal.SIGTERM, signal.SIGTERM, signal.SIGINT)):
            with self.subTest(sinyaller):
                satirlar = self.kos(BAGLA.format(bekleme=5), *sinyaller)
                self.assertEqual(satirlar[:4], ["tur başladı", "ileti gitti", "kaydedildi", "bağlantı koptu"])
                self.assertEqual(satirlar.count("tur başladı"), 1)
                self.assertNotIn("Traceback", "\n".join(satirlar))

    def test_kanca_baglanti_acikken_bir_kez_kosar(self):
        for sinyaller in ((signal.SIGTERM,), (signal.SIGINT,), (signal.SIGTERM, signal.SIGTERM)):
            with self.subTest(sinyaller):
                satirlar = self.kos(KANCA, *sinyaller, tur=30)
                self.assertEqual(satirlar[:4], ["tur başladı", "kanca", "ileti gitti", "bağlantı koptu"])
                self.assertEqual(satirlar.count("kanca"), 1)

    def test_bitmeyen_is_suresi_dolunca_adiyla_kesilir(self):
        satirlar = self.kos(BAGLA.format(bekleme=.3), signal.SIGTERM, tur=30)
        self.assertIn("Süren iş yarıda kesildi · iş: deneme_turu", "\n".join(satirlar))
        self.assertNotIn("kaydedildi", satirlar)

    def test_takilan_kanca_kapanisi_durdurmaz(self):
        satirlar = self.kos("bot.kapaninca(lambda: asyncio.sleep(30), .3)", signal.SIGTERM, tur=30)
        self.assertIn("Kapanış kancası düştü", "\n".join(satirlar))
        self.assertIn("bağlantı koptu", satirlar)


if __name__ == "__main__":
    main()
