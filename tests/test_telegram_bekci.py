# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.telegram.bekci: gerçek Bot ayrı süreçte koşar (takılan süreç kapanır), sahte yalnız Telegram istemcisi. Süreler kısaltılır."""

from concurrent.futures  import ThreadPoolExecutor
from pathlib             import Path
from tempfile            import TemporaryDirectory
from tests.test_telegram import AYAR
from unittest            import TestCase, main
import os, subprocess, sys

KOK   = Path(__file__).parent.parent
BETIK = """
import asyncio, time
from unittest.mock  import AsyncMock, MagicMock
from types          import SimpleNamespace
from Kekik.telegram import Bot, bekci

bekci.TAKILMA, bekci.YENILE = 1, .2
bot = Bot("OrnekRobot", eklentiler="OrnekBot/Plugins", db=MagicMock())

def takilan_isleyici():
    time.sleep(8)

async def dinle():
    {dinle}

async def kapat():
    {kapat}

# Gerçek istemci açılışta ağı bekler, döngü bekçiye döner
bot.client.start                  = lambda **_: asyncio.sleep(0)
bot.client.disconnect             = AsyncMock()
bot.client.get_me                 = AsyncMock(return_value=SimpleNamespace(id=3, username="ornek_bot"))
bot.client.run_until_disconnected = dinle
bot.kapaninca(kapat)
bot.calistir()
time.sleep({sonra})
print("sağ çıktı")
"""


class BekciTesti(TestCase):
    def kos(self, dinle: str, kapat: str = "pass", sonra: float = 0, dosyaya: bool = True) -> tuple[int, str, str]:
        """Çıkış kodu, terminal çıktısı, takilma.log."""
        with TemporaryDirectory() as klasor:
            Path(klasor, "AYAR.yml").write_text(AYAR, "utf-8")
            eklenti = Path(klasor, "OrnekBot/Plugins/Command/selam.py")
            eklenti.parent.mkdir(parents=True)
            eklenti.write_text("async def selam(event):\n    pass\n", "utf-8")
            ortam = {ad : deger for ad, deger in os.environ.items() if ad != "KEKIK_LOG_DIR"} | {"PYTHONPATH" : str(KOK)}
            surec = subprocess.run(
                [sys.executable, "-c", BETIK.format(dinle=dinle, kapat=kapat, sonra=sonra)],
                cwd            = klasor,
                env            = ortam | ({"KEKIK_LOG_DIR" : "Logs"} if dosyaya else {}),
                capture_output = True,
                text           = True,
                timeout        = 30
            )
            iz    = Path(klasor, "Logs", "takilma.log")

            return surec.returncode, surec.stdout + surec.stderr, iz.read_text("utf-8") if iz.exists() else ""

    def test_bekci(self):
        durumlar = {
            "takılan işleyici"  : {"dinle" : "takilan_isleyici()"},
            "takılan kapanış"   : {"dinle" : "pass", "kapat" : "takilan_isleyici()"},
            "dosyasız"          : {"dinle" : "takilan_isleyici()", "dosyaya" : False},
            "işleyen döngü"     : {"dinle" : "await asyncio.sleep(2.5)"},
            "ayrı iş parçacığı" : {"dinle" : "await asyncio.to_thread(time.sleep, 2.5)"},
            "kapanıştan sonra"  : {"dinle" : "pass", "sonra" : 2},
        }
        with ThreadPoolExecutor() as havuz:
            sonuclar = dict(zip(durumlar, havuz.map(lambda durum: self.kos(**durum), durumlar.values())))

        for ad in ("takılan işleyici", "takılan kapanış"):
            with self.subTest(ad):
                kod, cikti, iz = sonuclar[ad]
                self.assertEqual(kod, 1, cikti)
                self.assertNotIn("sağ çıktı", cikti)
                self.assertIn("takilan_isleyici", iz)

        with self.subTest("dosyasız"):
            kod, cikti, iz = sonuclar["dosyasız"]
            self.assertEqual((kod, iz), (1, ""), cikti)
            self.assertIn("takilan_isleyici", cikti)

        for ad in ("işleyen döngü", "ayrı iş parçacığı", "kapanıştan sonra"):
            with self.subTest(ad):
                kod, cikti, iz = sonuclar[ad]
                self.assertEqual((kod, iz), (0, ""), cikti)
                self.assertIn("sağ çıktı", cikti)


if __name__ == "__main__":
    main()
