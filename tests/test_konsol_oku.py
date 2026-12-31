# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""`python -m Kekik.konsol` (konsol.jsonl okuyucu) testleri: süzgeç birleşimi, sondan okuma, bozuk satır, renksiz çıktı ve izleme.
Okuyucu ayrı süreçte koşar: çıktısı boruya gider, renk kapalıdır."""

from datetime import datetime, timedelta, timezone
from pathlib  import Path
from tempfile import TemporaryDirectory
import json, os, subprocess, sys, time, unittest

ROOT = Path(__file__).resolve().parents[1]
NOW  = datetime.now(timezone.utc)


def request(url, kod, sure, ip="192.0.2.7", age=0, **extra):
    kind = "mcp_istek" if url.startswith("MCP » ") else "web_istek"
    return {
        "ts"      : (NOW - timedelta(minutes=age)).isoformat(),
        "text"    : "",
        "format"  : kind,
        "url"     : url.removeprefix("MCP » "),
        "metod"   : "MCP" if kind == "mcp_istek" else "GET",
        "kod"     : kod,
        "sure_sn" : sure,
        "ip"      : ip,
        "cihaz"   : "curl/8",
    } | extra


def event(title, age=0):
    return {"ts" : (NOW - timedelta(minutes=age)).isoformat(), "text" : "", "format" : "olay", "seviye" : "uyari", "baslik" : title, "alanlar" : {"a" : 1}}


def write(folder, rows, tail=""):
    path = Path(folder) / "konsol.jsonl"
    path.write_text("".join(row if isinstance(row, str) else json.dumps(row, ensure_ascii=False) + "\n" for row in rows) + tail, "utf-8")

    return path


def read(*args, env=None):
    environ = {k : v for k, v in os.environ.items() if k not in ("FORCE_COLOR", "NO_COLOR", "KEKIK_LOG_DIR")} | {"PYTHONPATH" : str(ROOT)}
    return subprocess.run(
        [sys.executable, "-m", "Kekik.konsol", *map(str, args)], capture_output=True, text=True, timeout=60, env=environ | (env or {})
    )


def heads(output):
    # Kayıt başına başlık satırı: damgadan sonrası.
    return [line.split("] ", 1)[1] for line in output.splitlines() if line.startswith("[")]


class Oku(unittest.TestCase):
    def test_suzgec_birlesimi(self):
        rows = [
            request("https://w.example/ara?q=1", 200, 0.05),
            request("https://w.example/ara", 404, 0.01),
            request("https://w.example/belge", 502, 3.5, ip="203.0.113.9"),
            request("https://w.example/ara", 503, 4.0, ip="203.0.113.9", age=120),
            request("MCP » ara", 500, 1.2, ip="", hesap="ayse@example.com", veri="{'source': 'yargitay'}", sonuc=3),
            event("Kaynak yavaş"),
        ]
        with TemporaryDirectory() as folder:
            path  = write(folder, rows)
            cases = {
                ("--kod", "5xx")                                   : [
                    "GET  502  3.50s  /belge",
                    "GET  503  4.00s  /ara",
                    "MCP  500  1.20s  ara  · 3 sonuç"
                ],
                ("--kod", ">=400", "--yol", "ara")                 : [
                    "GET  404  10ms  /ara",
                    "GET  503  4.00s  /ara",
                    "MCP  500  1.20s  ara  · 3 sonuç"
                ],
                ("--kod", "5xx", "--ip", "203.0", "--since", "1h") : ["GET  502  3.50s  /belge"],
                ("--yavas", "1", "--tur", "istek")                 : ["GET  502  3.50s  /belge", "GET  503  4.00s  /ara"],
                ("--hesap", "ayse", "--tur", "mcp")                : ["MCP  500  1.20s  ara  · 3 sonuç"],
                ("--tur", "olay",)                                 : ["▲ Kaynak yavaş · a: 1"],
            }
            for args, expected in cases.items():
                with self.subTest(args=args):
                    done = read(path, *args)
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertEqual(heads(done.stdout), expected)
                    self.assertEqual(done.stderr, "")

            # MCP kaydının veri alanı sözlüğe çözülür, terminaldeki Parametre görünümüyle basılır.
            self.assertIn("  │ Parametre : source=yargitay", read(path, "--tur", "mcp").stdout)

    def test_sondan_okuma(self):
        # Dosya okuma bloğundan (64 KiB) büyük: -n son kayıtları bloklar arasından doğru sırayla verir, süzgeçle birlikte de.
        rows = [request(f"https://w.example/s/{n}", 404 if n % 3 == 0 else 200, 0.001 * (n % 900 + 1)) for n in range(3000)]
        with TemporaryDirectory() as folder:
            path = write(folder, rows)
            self.assertGreater(path.stat().st_size, 1 << 17)
            done = read(path, "-n", 3)
            self.assertEqual([head.rsplit("/", 1)[1] for head in heads(done.stdout)], ["2997", "2998", "2999"])
            done = read(path, "-n", 2, "--kod", "4xx")
            self.assertEqual([head.rsplit("/", 1)[1] for head in heads(done.stdout)], ["2994", "2997"])

    def test_bozuk_satir(self):
        # Bozuk JSON, alanı eksik istek ve sondaki yarım satır atlanır; sayıları sonda tek satır. Boş satır sayılmaz.
        rows = [request("https://w.example/a", 200, 0.1), "{bozuk\n", "\n", json.dumps({"ts" : NOW.isoformat(), "format" : "web_istek"}) + "\n"]
        with TemporaryDirectory() as folder:
            path = write(folder, rows, tail='{"ts": "yar')
            for args in ((), ("-n", 5)):
                with self.subTest(args=args):
                    done = read(path, *args)
                    self.assertEqual(done.returncode, 0, done.stderr)
                    self.assertEqual(heads(done.stdout), ["GET  200  100ms  /a"])
                    self.assertEqual(done.stderr, "atlanan bozuk satır: 3\n")

    def test_renksiz_cikti(self):
        # Boruya yazınca ANSI yok; FORCE_COLOR açar, NO_COLOR renk kodunu yine kapatır.
        with TemporaryDirectory() as folder:
            path = write(folder, [request("https://w.example/a", 502, 4, hata="x")])
            self.assertNotIn("\x1b", read(path).stdout)
            self.assertIn("\x1b[", read(path, env={"FORCE_COLOR" : "1"}).stdout)
            self.assertNotRegex(read(path, env={"FORCE_COLOR" : "1", "NO_COLOR" : "1"}).stdout, r"\x1b\[(?:[0-9]+;)*(?:3[0-8]|9[0-7])[;m]")

    def test_izleme(self):
        # -f: son kayıtları basar, dosya büyüyünce yeni satırı basar; yarım yazılmış satırı tamamlanınca okur.
        with TemporaryDirectory() as folder:
            path    = write(folder, [request("https://w.example/eski", 200, 0.1)])
            environ = {k : v for k, v in os.environ.items() if k not in ("FORCE_COLOR", "NO_COLOR", "KEKIK_LOG_DIR")} | {"PYTHONPATH" : str(ROOT)}
            process = subprocess.Popen(
                [sys.executable, "-m", "Kekik.konsol", str(path), "-f"], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=environ
            )
            try:
                lines = iter(process.stdout.readline, "")
                self.assertIn("/eski", next(line for line in lines if line.startswith("[")))
                line = json.dumps(request("https://w.example/yeni", 404, 0.2)) + "\n"
                with path.open("a", encoding="utf-8") as handle:
                    handle.write(line[:20])
                    handle.flush()
                    time.sleep(0.6)
                    handle.write(line[20:])

                self.assertIn("GET  404  200ms  /yeni", next(line for line in lines if line.startswith("[")))
            finally:
                process.kill()
                process.wait(timeout=10)
                process.stdout.close()
                process.stderr.close()


if __name__ == "__main__":
    unittest.main()
