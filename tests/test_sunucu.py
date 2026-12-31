# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.basla: tek işçide de HUP işçiyi kesintisiz yeniler (yeni işçi hazır olunca eskisi kapanır), kapanışta port hemen kapanır."""

from pathlib  import Path
from tempfile import TemporaryDirectory
from time     import monotonic, sleep
import httpx2, os, signal, socket, subprocess, sys, threading, unittest

# Açılışı süren uygulama: yeni işçi hazır olmadan eskisi kapansaydı bu sürede istekler karşılıksız kalırdı.
APP = """
from contextlib import asynccontextmanager
from fastapi    import FastAPI
import asyncio, os

@asynccontextmanager
async def lifespan(app):
    await asyncio.sleep(1)
    yield

app = FastAPI(lifespan=lifespan)

@app.get("/pid")
async def pid():
    return os.getpid()

@app.get("/uzun")
async def uzun():
    await asyncio.sleep(2)
    return "bitti"
"""


def free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class Sunucu(unittest.TestCase):
    def test_tek_isci_hup(self):
        with TemporaryDirectory() as folder:
            Path(folder, "uygulama.py").write_text(APP)
            port  = free_port()
            komut = f"from Kekik.api import basla; basla('uygulama:app', 'test', '127.0.0.1', {port}, 1)"
            env   = os.environ | {"KEKIK_LOG_DIR" : ""}
            proc  = subprocess.Popen([sys.executable, "-c", komut], cwd=folder, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            url   = f"http://127.0.0.1:{port}/pid"
            try:
                deadline = monotonic() + 30
                while True:
                    try:
                        first = httpx2.get(url, timeout=1).json()
                        break
                    except httpx2.TransportError:
                        self.assertLess(monotonic(), deadline, "sunucu açılmadı")
                        sleep(0.1)

                # Bir thread her isteği yeni bağlantıyla, öteki tek keep-alive bağlantıyla atar: yenileme boyunca dinleyen
                # soket hiç boş kalmamalı, kapanan işçi yeni kabul ettiği ya da boşta tuttuğu bağlantıdaki isteği düşürmemeli.
                failures, slowest, pids, stop = [], 0.0, set(), threading.Event()

                def load(client: httpx2.Client | None):
                    nonlocal slowest
                    while not stop.is_set():
                        began = monotonic()
                        try:
                            pids.add((client.get(url) if client else httpx2.get(url, timeout=5)).json())
                        except httpx2.HTTPError as hata:
                            failures.append(type(hata).__name__)

                        slowest = max(slowest, monotonic() - began)

                workers = [threading.Thread(target=load, args=(client,)) for client in (None, httpx2.Client(timeout=5))]
                for worker in workers:
                    worker.start()

                sleep(0.5)
                proc.send_signal(signal.SIGHUP)
                deadline = monotonic() + 30
                while httpx2.get(url, timeout=5).json() == first:
                    self.assertLess(monotonic(), deadline, "işçi yenilenmedi")
                    sleep(0.1)

                sleep(0.5)
                stop.set()
                for worker in workers:
                    worker.join()

                self.assertEqual(failures, [])
                self.assertGreater(len(pids), 1)
                print(f"\nHUP yük testi: başarısız 0, işçi {sorted(pids)}, en uzun yanıt {slowest * 1000:.0f} ms", file=sys.stderr)
            finally:
                proc.terminate()
                self.assertEqual(proc.wait(timeout=20), 0)

    def test_kapanirken_port_hemen_kapanir(self):
        # Süren istek tamamlanır, yeni gelen reddedilir: port açık kalsaydı istek, işçisi kalmamış sokette yanıtsız beklerdi.
        with TemporaryDirectory() as folder:
            Path(folder, "uygulama.py").write_text(APP)
            port  = free_port()
            komut = f"from Kekik.api import basla; basla('uygulama:app', 'test', '127.0.0.1', {port}, 2)"
            proc  = subprocess.Popen(
                [sys.executable, "-c", komut],
                cwd    = folder,
                env    = os.environ | {"KEKIK_LOG_DIR" : ""},
                stdout = subprocess.DEVNULL,
                stderr = subprocess.DEVNULL
            )
            url   = f"http://127.0.0.1:{port}"
            try:
                deadline = monotonic() + 30
                while True:
                    try:
                        httpx2.get(f"{url}/pid", timeout=1)
                        break
                    except httpx2.TransportError:
                        self.assertLess(monotonic(), deadline, "sunucu açılmadı")
                        sleep(0.1)

                yanit = []
                uzun  = threading.Thread(target=lambda: yanit.append(httpx2.get(f"{url}/uzun", timeout=10).json()))
                uzun.start()
                sleep(0.3)
                proc.terminate()
                sleep(1)
                with self.assertRaises(httpx2.ConnectError):
                    httpx2.get(f"{url}/pid", timeout=0.5)

                self.assertIsNone(proc.poll(), "süren istek beklenmeden kapandı")
                uzun.join()
                self.assertEqual(yanit, ["bitti"])
            finally:
                proc.terminate()
                self.assertEqual(proc.wait(timeout=20), 0)


if __name__ == "__main__":
    unittest.main()
