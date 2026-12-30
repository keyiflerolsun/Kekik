# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.konsol testleri: jsonl alan adlarını ve türlerini sabitler. Dosya yazıcıları içe aktarmada
kurulduğu için her senaryo ayrı süreçte koşar."""

from pathlib             import Path
from tempfile            import TemporaryDirectory
from rich.text           import Text
from Kekik.konsol        import konsol, request_text
from Kekik.konsol.gunluk import duration_text, VALUE
import io, json, os, re, subprocess, sys, unittest

ROOT    = Path(__file__).resolve().parents[1]
REQUEST = (
    "from Kekik.konsol import request_text\n"
    "line = request_text('https://example.com/ara?q=kira', 'GET', 200, 0.123, '192.0.2.7', 'iPhone', {'q' : 'kira'}, 'abc',"
    " ('Türkiye', 'İstanbul', 'Turk Telekom'), 'u1', '✗ geçersiz anahtar', 7)\n"
)
# Eski düz metin ayrıştırmasının (request_fields, 2026.12.8.5) aynı çağrılardan çıkardığı jsonl alanları: görünüm değişti,
# kayıt değişmez; yalnız sure_sn iki haneden mikro saniye kesinliğine çıktı (kayıttan yeniden çizilen satır µs/ms gösterir).
CASES   = [
    (
        "dict(url='https://w.example/api/v1/saglik', method='GET', status=200, duration=0.004, ip='198.51.100.7', device='PC / Linux / Chrome 148')",
        {
            "cihaz"   : "PC / Linux / Chrome 148",
            "format"  : "web_istek",
            "ip"      : "198.51.100.7",
            "kod"     : 200,
            "metod"   : "GET",
            "sure_sn" : 0.004,
            "url"     : "https://w.example/api/v1/saglik"
        },
    ),
    (
        "dict(url='https://w.example/api/v1/fiyatlar', method='GET', status=200, duration=0.26, ip='2a02:3035::b19', device='iPhone / iOS 18.7',"
        " data={'semboller' : 'KATMR', 'user_id' : '8250218771'}, location=('Germany', 'Köln', 'Telefonica Germany GmbH'))",
        {
            "cihaz"   : "iPhone / iOS 18.7",
            "format"  : "web_istek",
            "ip"      : "2a02:3035::b19",
            "kod"     : 200,
            "konum"   : "Germany | Köln | Telefonica Germany GmbH",
            "metod"   : "GET",
            "sure_sn" : 0.26,
            "url"     : "https://w.example/api/v1/fiyatlar",
            "veri"    : "{'semboller': 'KATMR', 'user_id': '8250218771'}"
        },
    ),
    (
        "dict(url='https://w.example/yok', method='POST', status=404, duration=0.012, ip='203.0.113.9', device='curl/8', data={'q' : 'a [b]\\nc'})",
        {
            "cihaz"   : "curl/8",
            "format"  : "web_istek",
            "ip"      : "203.0.113.9",
            "kod"     : 404,
            "metod"   : "POST",
            "sure_sn" : 0.012,
            "url"     : "https://w.example/yok",
            "veri"    : "{'q': 'a [b]\\nc'}"
        },
    ),
    (
        "dict(url='MCP » ara', method='MCP', status=502, duration=3.456, ip='203.0.113.9', device='claude', data={'source' : 'yargitay'},"
        " account='u1', total=0, error='Zaman aşımı [x]\\x1b')",
        {
            "cihaz"   : "claude",
            "format"  : "mcp_istek",
            "hata"    : "Zaman aşımı [x]\\x1b",
            "hesap"   : "u1",
            "ip"      : "203.0.113.9",
            "kod"     : 502,
            "metod"   : "MCP",
            "sonuc"   : 0,
            "sure_sn" : 3.456,
            "url"     : "ara",
            "veri"    : "{'source': 'yargitay'}"
        },
    ),
    (
        "dict(url='https://w.example/ara?q=kira', method='GET', status=200, duration=1.5, ip='192.0.2.7', device='x\\r', request_id='abc',"
        " account='ayse@x.com', cred='✗ geçersiz', total=7, location=('Türkiye', 'İstanbul', 'Kadıköy', 'Turk Telekom'))",
        {
            "cihaz"    : "x\\x0d",
            "cred"     : "✗ geçersiz",
            "format"   : "web_istek",
            "hesap"    : "ayse@x.com",
            "ip"       : "192.0.2.7",
            "istek_id" : "abc",
            "kod"      : 200,
            "konum"    : "Türkiye | İstanbul | Kadıköy | Turk Telekom",
            "metod"    : "GET",
            "sonuc"    : 7,
            "sure_sn"  : 1.5,
            "url"      : "https://w.example/ara?q=kira"
        },
    ),
    (
        "dict(url='https://w.example/', method='HEAD', status=307, duration=0, ip='192.0.2.7', device='', location_note='zaman aşımı')",
        {
            "cihaz"   : "",
            "format"  : "web_istek",
            "ip"      : "192.0.2.7",
            "kod"     : 307,
            "konum"   : "zaman aşımı",
            "metod"   : "HEAD",
            "sure_sn" : 0.0,
            "url"     : "https://w.example/"
        },
    ),
]


def run(code, folder, *args, mode="", kaynak=""):
    env = os.environ | {"PYTHONPATH" : str(ROOT), "KEKIK_LOG_DIR" : str(folder), "KEKIK_KONSOL" : mode, "KEKIK_KAYNAK" : kaynak}
    return subprocess.run([sys.executable, "-c", code, *args], capture_output=True, text=True, env=env, timeout=60)


def rows(folder):
    return [json.loads(line) for line in (Path(folder) / "konsol.jsonl").read_text("utf-8").splitlines()]


class Konsol(unittest.TestCase):
    def test_olay_semasi(self):
        with TemporaryDirectory() as folder:
            done = run(
                "from Kekik.konsol import konsol\nkonsol.log('Sunucu başladı', {'adres' : '127.0.0.1:3310', 'işçi' : 2}, color='cyan', mark='🚀')",
                folder
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            [row] = rows(folder)
            self.assertEqual(set(row), {"ts", "text", "format", "seviye", "baslik", "alanlar"})
            self.assertEqual((row["format"], row["seviye"], row["baslik"]), ("olay", "bilgi", "Sunucu başladı"))
            self.assertEqual(row["alanlar"], {"adres" : "127.0.0.1:3310", "işçi" : 2})
            self.assertIn("🚀 Sunucu başladı · adres: 127.0.0.1:3310", row["text"])
            self.assertIn("| 🚀 Sunucu başladı", (Path(folder) / "konsol.log").read_text("utf-8"))

    def test_yakalanan_hata(self):
        "`error`: düzey verilmezse hata olur ve iz yazılır; uyarıda yalnız türü ve iletisi."
        code = (
            "from Kekik.konsol import konsol\ntry:\n    int('x')\nexcept ValueError as e:\n"
            "    konsol.log('Okunamadı', {'id' : 5}, error=e)\n    konsol.log('Okunamadı', level='uyari', error=e)"
        )
        with TemporaryDirectory() as folder:
            done = run(code, folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            hata, uyari = rows(folder)
            metin       = "ValueError: invalid literal for int() with base 10: 'x'"
            self.assertEqual((hata["seviye"], hata["alanlar"]["id"], hata["alanlar"]["hata"]), ("hata", 5, metin))
            self.assertIn("Traceback", hata["alanlar"]["iz"])
            self.assertEqual((uyari["seviye"], uyari["alanlar"]), ("uyari", {"hata" : metin}))

    def test_kaynak(self):
        "KEKIK_KAYNAK her satıra kaynak olarak girer; değişken boşken alan yoktur (test_olay_semasi)."
        with TemporaryDirectory() as folder:
            done = run(
                "from Kekik.konsol import konsol\nkonsol.log('Denetim eşiği aşıldı', {'ölçüm' : ['x: 1']}, level='hata')",
                folder,
                kaynak = "ornek-servis"
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            [row] = rows(folder)
            self.assertEqual((row["kaynak"], row["baslik"], row["seviye"]), ("ornek-servis", "Denetim eşiği aşıldı", "hata"))

    def test_girdiden_betik_dosyaya_yazmaz(self):
        "Standart girdiden koşan betiğin olayı ve düşüşü terminalde görünür, uygulamanın günlük dosyalarına girmez."
        code = "from Kekik.konsol import konsol\nkonsol.log('Betik koştu')\nraise RuntimeError('düştü')"
        for args in (["-"], ["-", "ek"], []):
            with self.subTest(args=args), TemporaryDirectory() as folder:
                env  = os.environ | {"PYTHONPATH" : str(ROOT), "KEKIK_LOG_DIR" : folder, "KEKIK_KONSOL" : ""}
                done = subprocess.run([sys.executable, *args], input=code, capture_output=True, text=True, env=env, timeout=60)
                self.assertEqual(done.returncode, 1, done.stderr)
                self.assertIn("● Betik koştu", done.stdout)
                self.assertIn("✖ Süreç düştü", done.stdout)
                self.assertEqual(os.listdir(folder), [])

    def test_istek_ayrimi(self):
        # Terminalde istek bloğu öncesinde ve istekten sonraki ilk olaydan önce boş satır; olaylar arası ve dosyada boş satır yok. Saat
        # sütunu istek ve olayda aynı hizada.
        with TemporaryDirectory() as folder:
            code = (
                REQUEST + "from Kekik.konsol import konsol\nrequest = line\n"
                "konsol.log('a')\nkonsol.log(request, prepared=True)\nkonsol.log('b')\nkonsol.log('c')\n"
                "konsol.log(request, prepared=True)\nkonsol.log(request, prepared=True)"
            )
            done = run(code, folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            heads = [line[:14] for line in done.stdout.splitlines() if not line.startswith(" ")]
            self.assertTrue(all(re.fullmatch(r"\[\d\d:\d\d:\d\d\] .{3}", head) for head in heads if head), heads)
            self.assertEqual([head[11:] for head in heads], ["● a", "", "GET", "", "● b", "● c", "", "GET", "", "GET"])
            self.assertNotIn("\n\n", (Path(folder) / "konsol.log").read_text("utf-8"))

    def test_istek_tek_yazim(self):
        # Boş satır ve blok tek yazımda çıkar: birden çok süreç aynı terminale yazarken satırlar birbirinin arasına girmez.
        with TemporaryDirectory() as folder:
            code = (
                REQUEST + "import sys\nfrom Kekik.konsol import konsol\nfrom rich.table import Table\n"
                "class Sayan:\n    writes = []\n    def write(self, text): self.writes.append(text)\n    def flush(self): pass\n"
                "konsol.file = Sayan()\n"
                "konsol.log(line, prepared=True)\nkonsol.log(line, prepared=True)\nkonsol.log('a')\n"
                "konsol.log(line, prepared=True)\nkonsol.log('b', prepared=Table('x'))\nkonsol.log('c')\n"
                "print([text.startswith('\\n') for text in Sayan.writes])"
            )
            done = run(code, folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(done.stdout.strip(), "[True, True, True, True, True, False]")

    def test_istek_gorunumu(self):
        # Başlıkta yöntem, durum, süre, yalnız yol ve sonuç sayısı; ayrıntılar `  │ Etiket : değer`, isteğe bağlı satır yalnız değer varsa.
        # Dosyada renk yok.
        with TemporaryDirectory() as folder:
            done = run(REQUEST + "from Kekik.konsol import konsol\nkonsol.log(line, prepared=True)", folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            plain = (Path(folder) / "konsol.log").read_text("utf-8")
            [row] = rows(folder)

        body = plain.split(" | ", 1)[1]
        self.assertEqual(body.splitlines(), [
            "GET  200  123ms  /ara  · 7 sonuç",
            "  │ Parametre : q=kira",
            "  │ Hesap     : u1",
            "  │ Cred      : ✗ geçersiz anahtar",
            "  │ İstemci   : 192.0.2.7 · Türkiye · İstanbul · Turk Telekom",
            "  │ Cihaz     : iPhone",
            "  │ Takip ID  : abc",
        ])
        self.assertNotIn("\x1b", plain)
        self.assertEqual(row["text"], body.rstrip("\n"))
        self.assertEqual((row["url"], row["sure_sn"], row["veri"]), ("https://example.com/ara?q=kira", 0.123, "{'q': 'kira'}"))

    def test_istek_alanlari_esdeger(self):
        # Aynı çağrının jsonl alanları eski ayrıştırmayla birebir: GET parametresiz, parametreli, 4xx, 5xx + hata, istek kimlikli, konumsuz.
        code  = "from Kekik.konsol import request_text\nimport json\nfor case in [" + ", ".join(case for case, _ in CASES) + "]:\n"
        code += "    print(json.dumps(request_text(**case).fields, ensure_ascii=False))"
        with TemporaryDirectory() as folder:
            done = run(code, folder)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual([json.loads(line) for line in done.stdout.splitlines()], [fields for _, fields in CASES])

    def test_metin_govdesi(self):
        # Gövde sözlük değilse (ham metin) tek değer yazılır; eski ayrıştırma boş cihazlı bu satırda bütün alanları kaybediyordu.
        with TemporaryDirectory() as folder:
            done = run("from Kekik.konsol import request_text\nprint(request_text('/a', 'GET', 500, 1, '192.0.2.7', '', 'ham gövde').fields)", folder)

        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(eval(done.stdout), {
            "format" : "web_istek", "url" : "/a", "metod" : "GET", "kod" : 500, "sure_sn" : 1.0, "ip" : "192.0.2.7", "cihaz" : "", "veri" : "ham gövde",
        })

    def test_sure_sinirlari(self):
        for seconds, text in (
            (0, "0µs"),
            (0.000999, "999µs"),
            (0.0009996, "1ms"),
            (0.001, "1ms"),
            (0.999, "999ms"),
            (0.9996, "1.00s"),
            (1, "1.00s"),
            (3, "3.00s"),
            ("0.12", "120ms")
        ):
            with self.subTest(seconds=seconds):
                self.assertEqual(duration_text(seconds), text)

    def test_sure_ve_durum_rengi(self):
        def head(status, seconds):
            return request_text("/a", "GET", status, seconds, "", "").split("\n")[0]

        for status, color in ((200, "bold #50fa7b"), (307, "bold #8acefb"), (404, "bold #f1fa8c"), (502, "bold #ff5555")):
            self.assertIn(f"[{color}]{status}[/]", head(status, 0.1))

        for seconds, color in ((0.999, "bold #60a5fa"), (1, "bold #f1fa8c"), (2.9, "bold #f1fa8c"), (3, "bold #ff5555")):
            self.assertIn(f"[{color}]", head(200, seconds).split("[/]")[2])

    def test_sure_sutunu_hizali(self):
        # Yöntem, durum, süre ve yol her süre biriminde ve MCP satırında eşit ikişer boşlukla ayrılır.
        heads = [
            Text.from_markup(request_text(url, method, status, seconds, "", "")).plain
            for url, method, status, seconds in (
                ("/a", "GET", 200, 0.048), ("/b", "OPTIONS", 204, 0.0004), ("/c", "POST", 502, 12.5), ("MCP » ara", "MCP", 200, 1),
                ("/d", "HEAD", 307, 0.999)
            )
        ]
        self.assertEqual(heads, [
            "GET  200  48ms  /a",
            "OPTIONS  204  400µs  /b",
            "POST  502  12.50s  /c",
            "MCP  200  1.00s  ara",
            "HEAD  307  999ms  /d",
        ])

    def test_parametre_tek_satir(self):
        # Uzun ya da çok satırlı değer terminalde tek satır kalır ve 120 karakterde `…` ile kesilir; jsonl'de tam değer.
        long = "x" * 300
        line = request_text("/a", "POST", 200, 0.1, "", "", {"q" : "a\nb\x1b[2J", "uzun" : long, "liste" : [1, "iki"]})
        [param] = [row for row in Text.from_markup(line).plain.splitlines() if "Parametre" in row]
        self.assertIn("q=a\\x0ab\\x1b[2J", param)
        self.assertIn("uzun=" + "x" * (VALUE - 1) + "…", param)
        self.assertNotIn("x" * VALUE, param)
        self.assertIn('liste=[1, "iki"]', param)
        self.assertIn(long, line.fields["veri"])

    def test_renk_yalniz_ucbirimde(self):
        # Terminal değilse (boru) ANSI yazılmaz; NO_COLOR renk kodunu kapatır (no-color.org: soluk/kalın gibi biçim serbest); dosyaya
        # hiçbir koşulda ANSI yazılmaz.
        color = re.compile(r"\x1b\[(?:[0-9]+;)*(?:3[0-8]|9[0-7])[;m]")
        code  = REQUEST + "from Kekik.konsol import konsol\nkonsol.log(line, prepared=True)"
        for env in ({}, {"NO_COLOR" : "1", "FORCE_COLOR" : "1"}, {"FORCE_COLOR" : "1"}):
            with self.subTest(env=env), TemporaryDirectory() as folder:
                done  = subprocess.run(
                    [sys.executable, "-c", code], capture_output=True, text=True, timeout=60,
                    env = {k : v for k, v in os.environ.items() if k not in ("NO_COLOR", "FORCE_COLOR", "TERM")}
                      | {"PYTHONPATH" : str(ROOT), "KEKIK_LOG_DIR" : folder, "TERM" : "xterm-256color"} | env,
                )
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertNotIn("\x1b", (Path(folder) / "konsol.log").read_text("utf-8"))
                self.assertEqual(bool(color.search(done.stdout)), env == {"FORCE_COLOR" : "1"})
                self.assertEqual("\x1b[" in done.stdout, "FORCE_COLOR" in env)

    def test_damga_rengi_metne_gecmez(self):
        cikti = io.StringIO()
        type(konsol)(file=cikti, force_terminal=True, color_system="truecolor", highlight=False).show(Text("düz"))
        self.assertRegex(cikti.getvalue(), r"^\x1b\[[0-9;]+m\[[0-9:]+\] \x1b\[0mdüz\n$")

    def test_denetim_karakteri(self):
        # Dış değerdeki satır sonu ve ESC görünür kaçışa çevrilir: istek satırı tek kayıt kalır, alanlar yerinde okunur; boşluklu yol da
        # ayrışır. Olay değerinde satır sonu kalır, öteki denetim karakteri kaçar.
        code = (
            "from Kekik.konsol import konsol, request_text\n"
            "konsol.log(request_text('/a b\\n  ip   : 1.1.1.1', 'GET', 200, '0.1', '192.0.2.7\\x1b[2J', 'x\\r'), prepared=True)\n"
            "konsol.log('Olay', {'iz' : 'a\\nb\\x1b'})"
        )
        with TemporaryDirectory() as folder:
            done = run(code, folder)
            self.assertEqual(done.returncode, 0, done.stderr)
            request, event = rows(folder)
            plain = (Path(folder) / "konsol.log").read_text("utf-8")

        self.assertEqual(
            (request["url"], request["ip"], request["cihaz"]),
            ("/a b\\x0a  ip   : 1.1.1.1", "192.0.2.7\\x1b[2J", "x\\x0d")
        )
        self.assertEqual(len(request["text"].splitlines()), 3)
        self.assertIn("iz: a\n    b\\x1b", event["text"])
        self.assertNotIn("\x1b", plain)

    def test_konum_notu(self):
        self.assertIn("[italic #6272a4]zaman aşımı[/]", request_text("/a", "GET", 200, "0.1", "192.0.2.7", "x", location_note="zaman aşımı"))
        line = request_text("/a", "GET", 200, "0.1", "192.0.2.7", "x", location=("TR", "Superonline"), location_note="zaman aşımı")
        self.assertNotIn("[italic #f8f8f2]", line)
        self.assertEqual(line.fields["konum"], "TR | Superonline")

    def test_kacis(self):
        with TemporaryDirectory() as folder:
            done = run(
                "from Kekik.konsol import konsol\nkonsol.log('Kaçış', {'a' : '[x]', 'b' : '[red]y[/]', 'c' : 'C:\\\\', 'sayı' : 107673}, 'uyari')",
                folder
            )
            self.assertEqual(done.returncode, 0, done.stderr)
            [row] = rows(folder)
            self.assertIn("a: [x] · b: [red]y[/] · c: C:\\ · sayı: 107.673", row["text"])
            self.assertEqual(row["alanlar"]["sayı"], 107673)

    def test_jsonl_kipi(self):
        with TemporaryDirectory() as folder:
            done = run("from Kekik.konsol import konsol\nkonsol.log('Olay', {'a' : 1}, color='red', mark='x')", folder, mode="jsonl")
            self.assertEqual(done.returncode, 0, done.stderr)
            printed = json.loads(done.stdout)
            self.assertEqual(printed | {"ts" : None}, rows(folder)[0] | {"ts" : None})
            self.assertNotIn("color", printed)

    def test_bilinmeyen_kip(self):
        with TemporaryDirectory() as folder:
            self.assertNotEqual(run("import Kekik.konsol", folder, mode="json").returncode, 0)

    def test_eszamanli_yazim(self):
        writer = (
            "from Kekik.konsol import konsol\nimport os, sys\nkonsol.file = open(os.devnull, 'w')\n"
            "for n in range(1500): konsol.log('Satır', {'ad' : f'{sys.argv[1]} {n}'})"
        )
        with TemporaryDirectory() as folder:
            env  = os.environ | {"PYTHONPATH" : str(ROOT), "KEKIK_LOG_DIR" : folder, "KEKIK_KONSOL" : ""}
            jobs = [subprocess.Popen([sys.executable, "-c", writer, name], env=env) for name in ("a", "b")]
            self.assertEqual([job.wait(timeout=120) for job in jobs], [0, 0])
            self.assertEqual(sorted(row["alanlar"]["ad"] for row in rows(folder)), sorted(f"{name} {n}" for name in "ab" for n in range(1500)))

    def test_istisna_kancasi(self):
        with TemporaryDirectory() as folder:
            done = run("import Kekik.konsol\n[1][2]", folder)
            self.assertEqual(done.returncode, 1)
            [row] = rows(folder)
            self.assertEqual((row["baslik"], row["seviye"]), ("Süreç düştü", "hata"))
            self.assertEqual(row["alanlar"]["hata"], "IndexError: list index out of range")
            self.assertIn("Traceback", row["alanlar"]["iz"])

    def test_kutuphane_kaydi(self):
        code = (
            "import logging, Kekik.konsol\nkayit = logging.getLogger('telethon.client')\nkayit.info('görünmez')\nkayit.warning('Yeniden %s', 'bağlanılıyor')\n"
            "try: [1][2]\nexcept IndexError: kayit.exception('İşleyici düştü')"
        )
        with TemporaryDirectory() as folder:
            done = run(code, folder)
            self.assertEqual((done.returncode, done.stderr), (0, ""))
            uyari, hata = rows(folder)
            self.assertEqual((uyari["baslik"], uyari["seviye"], uyari["alanlar"]), ("Yeniden bağlanılıyor", "uyari", {"kaynak" : "telethon.client"}))
            self.assertEqual((hata["baslik"], hata["seviye"]), ("İşleyici düştü", "hata"))
            self.assertIn("IndexError", hata["alanlar"]["iz"])
            # Uygulama kendi ayarını yaptıysa kayıt onun yolundan gider
            self.assertEqual(run("import logging, Kekik.konsol\nlogging.basicConfig()\nlogging.warning('x')", folder).stderr, "WARNING:root:x\n")
            self.assertEqual(len(rows(folder)), 2)

    def test_kok_yan_etkisiz(self):
        # Testler yalnız çekirdek bağımlılıkla (rich) koşar: kök ek paket aramaz, istisna kancasına ve sinyallere dokunmaz. Kekik.paket
        # raporunu Kekik.konsol'la yazar; kancayı o kurar.
        code = "import signal, sys\nhook = sys.excepthook\nimport Kekik\nprint(sys.excepthook is hook, signal.getsignal(signal.SIGTERM) == signal.SIG_DFL)"
        with TemporaryDirectory() as folder:
            done = run(code, folder)
            self.assertEqual(done.stdout.split(), ["True", "True"], done.stderr)

if __name__ == "__main__":
    unittest.main()
