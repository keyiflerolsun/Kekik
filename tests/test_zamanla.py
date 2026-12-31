# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.zamanla: satır okuma ve gerçek süreçle koşu, atlama, kapanış. Saat beklenmez, tetik öne alınır."""

from datetime      import datetime
from Kekik.zamanla import parse
from pathlib       import Path
from tempfile      import TemporaryDirectory
from time          import monotonic, sleep
from zoneinfo      import ZoneInfo
import os, signal, subprocess, sys, unittest

# Tetikleri şimdiye alır; ikinci argüman saniye aralığıysa satır o aralıkla yeniden tetiklenir
SERVICE = """
from apscheduler.triggers.interval import IntervalTrigger
from datetime                      import datetime, timezone
from Kekik.zamanla                 import Runner, parse
import asyncio, sys

runner = Runner([parse(line) for line in sys.argv[2:]])
for job in runner.scheduler.get_jobs():
    job.modify(next_run_time=datetime.now(timezone.utc), **({"trigger" : IntervalTrigger(seconds=float(sys.argv[1]))} if sys.argv[1] != "0" else {}))

asyncio.run(runner.serve())
"""


class Zamanla(unittest.TestCase):
    def setUp(self):
        self.folder = Path(self.enterContext(TemporaryDirectory()))

    def _start(self, every, *lines, code=("-c", SERVICE)):
        arguments = [*code, *([str(every)] if every is not None else []), *lines]
        process   = subprocess.Popen(
            [sys.executable, *arguments],
            cwd = self.folder,
            env = os.environ | {
                "PYTHONPATH"    : str(Path(__file__).parent.parent),
                "TZ"            : "Europe/Istanbul",
                "KEKIK_LOG_DIR" : "",
                "COLUMNS"       : "200"
            },
            stdout            = subprocess.PIPE,
            stderr            = subprocess.STDOUT,
            text              = True,
            start_new_session = True,
        )
        self.addCleanup(process.stdout.close)
        self.addCleanup(process.wait)
        self.addCleanup(process.kill)

        return process

    def _wait_for(self, name):
        limit = monotonic() + 15
        while not (self.folder / name).exists():
            self.assertLess(monotonic(), limit, f"{name} oluşmadı")
            sleep(0.05)

    def test_satir_crontab_gibi_okunur(self):
        zone  = ZoneInfo("Europe/Istanbul")
        start = datetime(2026, 12, 31, 12, tzinfo=zone)  # perşembe
        for line, expected in {
            "30 0 * * * python3 is.py"           : datetime(2027, 1, 1, 0, 30, tzinfo=zone),
            "20 4 * * sun python3 is.py hafta"   : datetime(2027, 1, 3, 4, 20, tzinfo=zone),
            "*/15 9-18 * * mon-fri python3 a.py" : datetime(2026, 12, 31, 12, 0, tzinfo=zone),
        }.items():
            trigger, _       = parse(line)
            trigger.timezone = zone
            self.assertEqual(trigger.get_next_fire_time(None, start), expected, line)

        self.assertEqual(parse("0 1 * * *  sh -c 'echo \"iki söz\"'")[1], ["sh", "-c", 'echo "iki söz"'])

    def test_bozuk_satirda_hicbiri_kurulmaz(self):
        good = "0 1 * * * true"
        for bad in ("0 1 * * 0 true", "0 1 * * 1-5 true", "0 1 * * *", "61 1 * * * true", "0 1 * * * echo 'açık", "0 1 * * yok true", ""):
            with self.assertRaises(ValueError, msg=bad):
                parse(bad)

        process = self._start(None, good, "0 1 * * 0 true", code=("-m", "Kekik.zamanla"))
        output  = process.communicate(timeout=15)[0]
        self.assertEqual(process.returncode, 1)
        self.assertIn("haftanın günü adla yazılır", output)
        self.assertNotIn("Zamanlandı", output)
        self.assertEqual(self._start(None, code=("-m", "Kekik.zamanla")).wait(15), 1)

    def test_kosar_dusen_is_zamanlayiciyi_dusurmez(self):
        process = self._start(0, "0 1 * * * sh -c 'echo çıktı; touch bitti'", "0 1 * * * sh -c 'touch dustu; exit 3'", "0 1 * * * olmayan-komut")
        self._wait_for("bitti")
        self._wait_for("dustu")
        sleep(0.5)
        self.assertIsNone(process.poll())
        process.send_signal(signal.SIGTERM)
        output = process.communicate(timeout=15)[0]
        self.assertEqual(process.returncode, 0)
        for text in (
            "çıktı\n",
            "Zamanlanmış iş başladı",
            "Zamanlanmış iş bitti",
            "çıkış: 0",
            "Zamanlanmış iş düştü",
            "çıkış: 3",
            "Zamanlanmış iş başlatılamadı"
        ):
            self.assertIn(text, output)

    def test_ayni_satir_ust_uste_binmez(self):
        process = self._start(0.3, "0 1 * * * sh -c 'echo x >> sayi; sleep 1.5; touch bitti'", "0 1 * * * touch oteki")
        self._wait_for("oteki")
        self._wait_for("bitti")
        process.send_signal(signal.SIGTERM)
        output = process.communicate(timeout=15)[0]
        self.assertIn("önceki koşu sürüyor", output)
        self.assertLessEqual(len((self.folder / "sayi").read_text().splitlines()), 2)

    def test_kapanis_suren_isi_bekler(self):
        process = self._start(0, "0 1 * * * sh -c 'touch basladi; sleep 2; touch bitti'")
        self._wait_for("basladi")
        # Docker sinyali yalnız ana sürece yollar; grup sinyali en kötü hâldir
        os.killpg(process.pid, signal.SIGTERM)
        output = process.communicate(timeout=15)[0]
        self.assertEqual(process.returncode, 0, output)
        self.assertTrue((self.folder / "bitti").exists())
        self.assertIn("süren iş bekleniyor", output)


if __name__ == "__main__":
    unittest.main()
