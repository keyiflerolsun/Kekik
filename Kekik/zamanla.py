# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Docker'da crontab yerine: `python -m Kekik.zamanla "30 0 * * * python3 is.py" "20 4 * * sun python3 is.py hafta"`.

Her argüman bir crontab satırıdır, saat dilimi `TZ`dir. Komut saati gelince kabuksuz, ayrı süreç olarak koşar: kod her koşuda yeniden okunur,
çıktı bu sürecin çıktısına akar. Aynı satır koşarken yeniden başlamaz. SIGTERM'de yeni iş başlatılmaz, süren iş bitince çıkılır; sınırı
Docker'ın kapanış süresi (`stop_grace_period`) koyar. Satırın biri bozuksa hiçbiri kurulmaz, çıkış 1. Paket kökü (Kekik) bu modülü
içe aktarmaz: APScheduler'ı kullanan proje kurar (ek `zamanlama`)."""

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron      import CronTrigger
from Kekik.konsol                   import konsol
from Kekik.konsol.gunluk            import duration_text
from time                           import monotonic
import asyncio, shlex, signal, sys

# Yük altında geç uyanan zamanlayıcı işi atlamasın: APScheduler'ın kendi sınırı 1 sn
LATE_LIMIT = 60


def parse(line: str) -> tuple[CronTrigger, list[str]]:
    """Tetikleyici ve komut. Haftanın günü yalnız adla (`sun`, `mon-fri`): rakam crontab'da 0 pazar, APScheduler'da pazartesidir."""
    *fields, command = line.split(maxsplit=5)
    if len(fields) != 5:
        raise ValueError("beş zaman alanı ve komut olmalı")

    if any(character.isdigit() for character in fields[4]):
        raise ValueError("haftanın günü adla yazılır (sun, mon-fri)")

    return CronTrigger.from_crontab(" ".join(fields)), shlex.split(command)


class Runner:
    """Satırların zamanlayıcısı ve o an koşan işler."""

    def __init__(self, jobs: list[tuple[CronTrigger, list[str]]]):
        self.running   = {}
        self.scheduler = AsyncIOScheduler()
        for number, (trigger, command) in enumerate(jobs):
            self.scheduler.add_job(self.start, trigger, (number, command), misfire_grace_time=LATE_LIMIT, coalesce=True)

    async def start(self, number: int, command: list[str]):
        """İşi başlatır, beklemez: zamanlayıcı kapanırken kendi bekleyen görevlerini iptal eder."""
        if number in self.running:
            konsol.log("Zamanlanmış iş atlandı", {"komut" : shlex.join(command), "neden" : "önceki koşu sürüyor"}, "uyari")
            return

        self.running[number] = asyncio.create_task(self.run(number, command))

    async def run(self, number: int, command: list[str]):
        name  = shlex.join(command)
        began = monotonic()
        konsol.log("Zamanlanmış iş başladı", {"komut" : name})
        try:
            # Ayrı oturum: gruba gönderilen sinyal işi kesmez
            process = await asyncio.create_subprocess_exec(*command, start_new_session=True)
            code    = await process.wait()
            fields  = {"komut" : name, "çıkış" : code, "süre" : duration_text(monotonic() - began)}
            konsol.log("Zamanlanmış iş düştü" if code else "Zamanlanmış iş bitti", fields, "hata" if code else "bilgi")
        except OSError as error:
            konsol.log("Zamanlanmış iş başlatılamadı", {"komut" : name, "hata" : str(error)}, "hata")
        finally:
            del self.running[number]

    async def serve(self):
        """SIGTERM ya da SIGINT gelene dek bekler, sonra süren işleri bitirir."""
        stop = asyncio.Event()
        for number in (signal.SIGTERM, signal.SIGINT):
            asyncio.get_running_loop().add_signal_handler(number, stop.set)

        self.scheduler.start()
        for job in self.scheduler.get_jobs():
            konsol.log("Zamanlandı", {"komut" : shlex.join(job.args[1]), "sıradaki" : f"{job.next_run_time:%d.%m.%Y %H:%M %Z}"})

        await stop.wait()
        self.scheduler.shutdown()
        if self.running:
            konsol.log("Kapanıyor, süren iş bekleniyor", {"iş" : len(self.running)})
            await asyncio.gather(*self.running.values())


def main(lines: list[str]) -> int:
    jobs = []
    for line in lines:
        try:
            jobs.append(parse(line))
        except ValueError as error:
            konsol.log("Bozuk zamanlama satırı", {"satır" : line, "hata" : str(error)}, "hata")

    if not lines or len(jobs) < len(lines):
        return 1

    asyncio.run(Runner(jobs).serve())

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
