# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.standart: denetimlerin yakaladığı ve serbest bıraktığı yazımlar, `standart.toml` okuma ve depo başına uçtan uca koşu.
Örnek depo geçici dizinde kurulur (git), denetimler onun bağlamında koşar."""

from unittest       import TestCase, main
from tempfile       import TemporaryDirectory
from pathlib        import Path
from collections    import Counter
from Kekik.standart import projects, open_project, denetle, repeated_keys, aliased, traces, NAMED, method_keys, visible_text
from Kekik.standart import clock_threshold, internal_fake, loop_envs, dead, vocabulary, unused_classes, unused_exports, unread_functions
from Kekik.standart import repeated_sets, copied_blocks, blocking_calls, raw_errors, all_files, unescaped, client_names, HTTP_NAMES
from Kekik          import http
import ast, subprocess, sys

AYAR = """team_traces = ["\\\\bOTURUM-\\\\d+"]

[[project]]
frontend        = "Web"
breakpoints     = "Web/Static/JS/kirilim.js"
internal_layers = ["Veri", "Hizmet"]
boundary        = ["redis"]
transport       = ["istek"]
heavy           = ["belge_ayir"]
calendar        = ["Hizmet/takvim.py"]
"""
DOSYALAR = {
    "standart.toml"            : AYAR,
    "Veri/__init__.py"         : "",
    "Veri/kayit.py"            : "def bul(anahtar):\n    return anahtar\n",
    "Hizmet/__init__.py"       : "",
    "Hizmet/servis.py"         : "from Veri.kayit import bul\n\nSONUC = bul(1)\n",
    "Veri/redis.py"            : "def get(anahtar):\n    return anahtar\n",
    "Hizmet/onbellek.py"       : "from Veri.redis import get\n\nDEGER = get(1)\n",
    "Hizmet/takvim.py"         : "# Yasal günler: 30 Haziran ve 31 Aralık\nGUNLER = (6, 12)\n",
    "Web/Static/JS/kirilim.js" : "export const BREAKPOINTS = [45, 64];\n",
    "README.md"                : "Kayıt `Veri/kayit.py` içinde.\n",
}


def satirlar(kod):
    return ast.parse(kod).body[0]


class Standart(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dizin = TemporaryDirectory()
        cls.depo  = Path(cls.dizin.name)
        for yol, metin in DOSYALAR.items():
            (cls.depo / yol).parent.mkdir(parents=True, exist_ok=True)
            (cls.depo / yol).write_text(metin, "utf-8")

        subprocess.run(["git", "init", "-q"], cwd=cls.depo, check=True)
        subprocess.run(["git", "add", "."], cwd=cls.depo, check=True)

    @classmethod
    def tearDownClass(cls):
        cls.dizin.cleanup()

    def setUp(self):
        [(kok, ayar)] = projects(self.depo)
        open_project(kok, ayar)

    def test_ayar_varsayilan_ve_bilinmeyen_anahtar(self):
        [(kok, ayar)] = projects(self.depo)
        self.assertEqual((kok, ayar["heavy"], ayar["print_styles"], ayar["team_traces"]), (self.depo, ["belge_ayir"], [], ["\\bOTURUM-\\d+"]))
        with TemporaryDirectory() as bos:
            [(kok, ayar)] = projects(bos)
            self.assertEqual((kok, ayar["frontend"], ayar["tokens"]), (Path(bos), None, None))
            (Path(bos) / "standart.toml").write_text('[[project]]\nkoke = "."\n', "utf-8")
            with self.assertRaises(ValueError):
                projects(bos)

    def test_yinelenen_sozluk_anahtari(self):
        tekrar = ['{"a" : 1, "b" : 2, "a" : 3}', "{Renk.MAVI : 1, Renk.MAVI : 2}", "{ad : 1, ad : 2, ad : 3}"]
        temiz  = ['{"a" : 1, **kalan, "b" : 2}', "{Renk.MAVI : 1, Renk.KIRMIZI : 2}", '{1 : "a", "1" : "b"}']
        self.assertEqual([repeated_keys(satirlar(kod).value) for kod in tekrar + temiz], [1, 1, 2, 0, 0, 0])

    def test_ice_aktarma_takma_adi(self):
        var = ["from paket.alt import Uzun as Kisa", "import redis.asyncio as redisAsync", "from x import a, b as c"]
        yok = ["from paket.alt import Uzun", "from redis.asyncio import Redis", "import os, re"]
        self.assertEqual([aliased(satirlar(kod)) for kod in var + yok], [["Kisa"], ["redisAsync"], ["c"], [], [], []])

    def test_kutuphanenin_kendi_adi_takma_ad_degil(self):
        serbest = ["import numpy as np", "import pandas as pd", "import matplotlib.pyplot as plt"]
        ihlal   = ["import cupy as np", "import numpy as sayi", "from kutuphane import numpy as np"]
        self.assertEqual([aliased(satirlar(kod)) for kod in serbest + ihlal], [[], [], [], ["np"], ["sayi"], ["np"]])

    def test_ortak_istemcinin_adi_curl_cffiden_alinmaz(self):
        ihlal   = [
            "from curl_cffi.requests import Response",
            "from curl_cffi import Headers\nfrom curl_cffi.requests.exceptions import Timeout, HTTPError",
            "from curl_cffi import CurlMime, CurlOpt",
        ]
        serbest = [
            "from Kekik.http import Response, Timeout",
            "from curl_cffi.requests import AsyncSession, Response\nfrom curl_cffi.requests.exceptions import Timeout",
            "from curl_cffi.requests.exceptions import Timeout\nfrom curl_cffi import Curl",
            "import curl_cffi",
            "from requests import Response",
            "from . import Response",
        ]
        self.assertEqual(
            [client_names(ast.parse(kod).body) for kod in ihlal + serbest],
            [["Response"], ["Headers", "Timeout", "HTTPError"], ["CurlMime", "CurlOpt"], [], [], [], [], [], []]
        )
        self.assertEqual({*http.__all__}, HTTP_NAMES | {"HttpClient", "SyncHttpClient", "USER_AGENT"})

    def test_uretilmis_protobuf_denetlenmez(self):
        adlar = ["Veri/akis_pb2.py", "Veri/akis_pb2_grpc.py", "Veri/pb2.py"]
        for ad in adlar:
            (self.depo / ad).write_text("import json as j\n", "utf-8")

        subprocess.run(["git", "add", *adlar], cwd=self.depo, check=True)
        try:
            self.assertEqual(denetle(self.depo)[self.depo], {"import-alias" : {"Veri/pb2.py" : 1}})
        finally:
            subprocess.run(["git", "rm", "-qf", *adlar], cwd=self.depo, check=True)

    def test_yorum_izi_genel_ve_proje_kalibi(self):
        var = [
            "# 16 Kasım ölçümü", "# (13 Ara)", "# kullanıcı bulgusu", "# (kullanıcı kararı)", "# Kullanıcı isteği",
            '# (kullanıcı: "sade")', "# üç gün önce düştü", "# basışı eziyordu (K13)", "# madde T19", "# OTURUM-4 notu",
        ]
        yok = [
            "# 13 Ocak 1999 kararı", "# 7 Kasım 2026'da başlayan kayıt", "# Mart ayı", "# KDV oranı", "# D-sınıfı ehliyet",
            "# 2D çizim", "# kullanıcının oturumu", "# kullanıcı adı", "# D45 tetiği", '# "13 Ara" yazısı', "# 30 gün sonra",
        ]
        self.assertEqual([len(traces("x.py", kod)) for kod in var + yok], [1] * len(var) + [0] * len(yok))
        takvim = ("# 30 Haziran ve 31 Aralık", "# (13 Kasım)", "# OTURUM-12")
        self.assertEqual([len(traces("x.py", kod, True)) for kod in takvim], [0, 0, 1])
        self.assertEqual([len(traces(yol, kaynak)) for yol, kaynak in (("x.js", "// 8 Ara karesi"), ("x.css", "/* (kullanıcı) */"))], [1, 1])

    def test_yalniz_tasima_sahtelenir(self):
        adlar = {"kayit" : "Veri.kayit", "redis" : "Veri.redis"}
        ic    = ['monkeypatch.setattr(kayit, "bul", sahte)', 'monkeypatch.setattr("Veri.kayit.bul", sahte)', 'mock.patch.object(kayit, "bul")']
        sinir = [
            'monkeypatch.setattr(redis, "get", sahte)', 'monkeypatch.setattr(kayit, "istek", sahte)', 'monkeypatch.setattr(kayit, "SURE", 1)',
            'mock.patch("Hizmet.onbellek.get")',
        ]
        self.assertEqual([internal_fake(satirlar(kod).value, adlar) for kod in ic + sinir], [True] * len(ic) + [False] * len(sinir))
        dongu = satirlar('for hedef, ad in ((kayit, "bul"), (redis, "get")):\n    monkeypatch.setattr(hedef, ad, sahte)')
        self.assertEqual([internal_fake(dongu.body[0].value, adlar, env) for env in loop_envs(dongu)], [True, False])

    def test_reklam_filtresi_butun_ad_ister(self):
        var = ('<div class="x footer-links">', ".footer-links + a {", 'classList.add("social-share")', 'id="top-banner"')
        yok = ('<div class="my-footer-links">', ".footer-linksx {", 'id="share-bar-note"', "footer_links")
        self.assertTrue(all(NAMED.search(kod) for kod in var))
        self.assertFalse(any(NAMED.search(kod) for kod in yok))

    def test_sablon_sozluk_yontemi_ve_gorunur_metin(self):
        self.assertTrue(all(method_keys(kod) for kod in ("{{ text.copy }}", "{{ text.clear|e }}", "{% if labels.items %}")))
        self.assertFalse(any(
            method_keys(kod)
            for kod in ("{% for k, v in d.items() %}", '{{ d.get("a") }}', "{{ text.copy_label }}", "{{ tr('common.copy') }}")
        ))
        self.assertTrue(method_keys("{{ tr('common.copy') ~ text.copy }}"))
        var = ("{% set x = 'Hesap bilgileri' %}", "{{ 'Hata' if a else b }}", "{{ 'kp-uc satır kaldı' }}", '{%- macro m(label="Bu sayfada") %}')
        yok = ("{{ ' is-closed' if a }}", "{{ url_for('hesap') }}", "{{ 'CSS/' ~ name }}", "<p>{{ text.title }}</p>", "{{ liste(sinif='kp-sutunlu kp-cift') }}")
        self.assertTrue(all(visible_text(kod) for kod in var))
        self.assertFalse(any(visible_text(kod) for kod in yok))

    def test_kacissiz_sablon_ortami(self):
        acik  = ["t = Jinja2Templates(directory='a')", "t = templating.Jinja2Templates(directory='a')\nprint(t.env.autoescape)"]
        hazir = [
            "t = html_templates('a')",
            "t = Jinja2Templates(directory='a')\nt.env.autoescape = True",
            "t = Jinja2Templates(env=Environment(autoescape=True))"
        ]
        yarim = "a = Jinja2Templates(directory='a')\na.env.autoescape = KACIS\nb = Jinja2Templates(directory='b')"
        self.assertEqual([unescaped(list(ast.walk(ast.parse(kod)))) for kod in [*acik, *hazir, yarim]], [1, 1, 0, 0, 0, 1])

    def test_kacissiz_ortam_yalniz_j2_sablonu_olan_projede(self):
        ortam, sablon = self.depo / "Web/ortam.py", self.depo / "Web/sayfa.html.j2"
        ortam.write_text("def kur():\n    return Jinja2Templates(directory='Web')\n\nORTAM = kur()\n", "utf-8")
        # Son temizlik: dosyalar silinince dizin diske eşitlenir (commit'siz depoda `git reset` bütün dosyaları izlenmez yapar).
        self.addCleanup(subprocess.run, ["git", "add", "-A"], cwd=self.depo, check=True)
        self.addCleanup(ortam.unlink)
        subprocess.run(["git", "add", "-N", "."], cwd=self.depo, check=True)
        self.assertNotIn("template-autoescape", denetle(self.depo).get(self.depo, {}))
        sablon.write_text("{{ ad }}\n", "utf-8")
        self.addCleanup(sablon.unlink)
        subprocess.run(["git", "add", "-N", "."], cwd=self.depo, check=True)
        self.assertEqual(denetle(self.depo)[self.depo]["template-autoescape"], {"Web/ortam.py" : 1})

    def test_mutlak_sure_esigi_yakalanir_oran_serbest(self):
        # Mutlak eşik yük altında şişer; aynı süreçte alınan iki ölçümün oranı karmaşıklık ölçüsüdür.
        yardim = "from time import perf_counter\nLIMITS = {'x' : 1}\ndef timed(step):\n    start = perf_counter()\n"
        yardim = yardim + "    return step(), perf_counter() - start\nfound, spent = timed(f)\n"
        var    = ("assert spent < 0.5", "assert spent < LIMITS['x']", "assert spent / 2 < 3")
        yok    = ("_, earlier = timed(f)\n_, later = timed(g)\nassert later / earlier < 3", "assert len(found) > 10_000")
        with TemporaryDirectory() as bos:
            yoklar = [Path(bos) / f"yokla_{sira}.py" for sira in range(len(var + yok))]
            for yokla, govde in zip(yoklar, var + yok):
                yokla.write_text(yardim + govde + "\n", "utf-8")

            self.assertEqual([clock_threshold(str(yokla)) for yokla in yoklar], [True] * len(var) + [False] * len(yok))

    def test_izlenmeyen_dosya_denetlenmez(self):
        (self.depo / "Web" / "derleme.woff2").write_bytes(b"")
        self.assertNotIn("Web/derleme.woff2", all_files())
        self.assertIn("Veri/kayit.py", all_files())

    def test_belgedeki_olu_yol_ve_ad(self):
        olu   = ["Veri/yok.py", "Veri.yok", "yok_islev()", "Veri/kayit.py:999x"]
        canli = ["Veri/kayit.py", "Veri/kayit.py:2", "Veri", "Veri.kayit", "bul()", "50/A", "RATE_LIMIT/429", "--ids", "../disari.md"]
        self.assertEqual([dead(yazim) for yazim in olu + canli], [True] * len(olu) + [False] * len(canli))

    def test_boy_dolu_mantiksal_satirla_olculur(self):
        """Blok ardındaki boş satır da parantez içindeki devam satırı da dosyayı ve işlevi uzatmaz."""
        blok = "    if a:\n        a = g(\n            1,\n        )\n\n"
        for tekrar, bulgu in ((29, {}), (30, {"long-function" : {"Veri/boy.py"}})):
            (self.depo / "Veri/boy.py").write_text(f"def f(a):\n{blok * tekrar}    return a\n", "utf-8")
            subprocess.run(["git", "add", "Veri/boy.py"], cwd=self.depo, check=True)
            try:
                self.assertEqual({k : v for k, v in denetle(self.depo)[self.depo].items() if k == "long-function"}, bulgu)
            finally:
                subprocess.run(["git", "rm", "-qf", "Veri/boy.py"], cwd=self.depo, check=True)

    def test_olu_kod_yalniz_hicbir_yerde_gecmeyen_ad(self):
        sozcukler, onekler = vocabulary('<p class="lede is-{{ x }}"></p> el.classList.add(`tone-${level}`)')
        sayfa              = ".lede, .gone {} .tone-high:hover {} .is-open > .gone-too {} @media (width < 40em) { .lede {} }"
        self.assertEqual(unused_classes(sayfa, sozcukler, onekler), {"gone", "gone-too"})
        self.assertEqual(unused_classes(sayfa, sozcukler, onekler, {"gone"}), {"gone-too"})
        sozcukler, onekler = vocabulary("`<i class=\"row-item${extra}\">`; $el(x$y)")
        self.assertEqual(unused_classes(".row-item, .row {}", sozcukler, onekler), {"row"})
        self.assertLessEqual({"$el", "x$y"}, sozcukler)
        modul = "export function used() {}\nexport const lonely = 1;\nexport async function loaded() {}"
        self.assertEqual(unused_exports(modul, Counter(["used", "loaded"])), {"lonely"})
        self.assertEqual(unread_functions({"read", "unread", "in_template"}, {"read", "in_template"}), {"unread"})

    def test_bildirim_kumesi_ve_kopya_blok_esikleri(self):
        kural = "{ a: 1; b: 2; c: 3; d: 4; }"
        uc    = {"x.css" : f".one {kural} .two {kural}", "y.css" : f".three {kural} .small {{ a: 1; b: 2; c: 3; }}"}
        self.assertEqual(repeated_sets(uc), {"x.css" : 2, "y.css" : 1})
        self.assertEqual(repeated_sets({"x.css" : f".one {kural} .two {kural}"}), {})
        blok = "\n".join(f"line_{n} = value_{n}" for n in range(8))
        self.assertEqual(copied_blocks({"a.py" : blok, "b.py" : "# sayılmaz\n" + blok}), {"a.py" : 1, "b.py" : 1})
        self.assertEqual(copied_blocks({"a.py" : blok, "b.py" : blok.replace("line_7", "other")}), {})

    def test_agir_cagri_yalniz_async_govdede(self):
        kod = "async def sayfa(metin):\n    a = belge_ayir(metin)\n    b = await asyncio.to_thread(belge_ayir, metin)\n"
        kod = kod + "    c = lambda: belge_ayir(metin)\n    return self.ayirici.belge_ayir(metin)"
        self.assertEqual(blocking_calls(satirlar(kod)), ["belge_ayir", "belge_ayir"])

    def test_depo_uctan_uca_ve_komut(self):
        self.assertEqual(denetle(self.depo), {self.depo : {}})
        cikti = subprocess.run([sys.executable, "-m", "Kekik.standart", str(self.depo)], capture_output=True, text=True)
        self.assertEqual((cikti.returncode, cikti.stdout), (0, ""))
        (self.depo / "Veri" / "uzun.py").write_text("# 9 Ara ölçümü\nx = 1\n", "utf-8")
        subprocess.run(["git", "add", "Veri/uzun.py"], cwd=self.depo, check=True)
        try:
            self.assertEqual(denetle(self.depo)[self.depo], {"comment-trace" : {"Veri/uzun.py" : 1}})
            cikti = subprocess.run([sys.executable, "-m", "Kekik.standart", str(self.depo)], capture_output=True, text=True)
            self.assertEqual((cikti.returncode, cikti.stdout.split()[:3]), (1, [".", "comment-trace", "1"]))
            (self.depo / "Veri" / "uzun.py").write_text("# EKIP-7 notu\nx = 1\n", "utf-8")
            self.assertEqual(denetle(self.depo)[self.depo], {})
            self.assertEqual(denetle(self.depo, patterns=[r"\bEKIP-\d+"])[self.depo], {"comment-trace" : {"Veri/uzun.py" : 1}})
        finally:
            subprocess.run(["git", "rm", "-qf", "Veri/uzun.py"], cwd=self.depo, check=True)


    def test_yorum_izi_belge_dizgisinde_ve_parantez_icinde(self):
        belge = '"""9 Ara."""\n'
        kod   = f"{belge}class Kayit:\n    {belge}    async def oku(self):\n        {belge}        return (\n            1, # 9 Ara\n        )\n"
        (self.depo / "Veri" / "izli.py").write_text(kod, "utf-8")
        subprocess.run(["git", "add", "Veri/izli.py"], cwd=self.depo, check=True)
        try:
            self.assertEqual(denetle(self.depo)[self.depo]["comment-trace"], {"Veri/izli.py" : 4})
            self.assertEqual(len(traces("izli.py", kod)), 4)
        finally:
            subprocess.run(["git", "rm", "-qf", "Veri/izli.py"], cwd=self.depo, check=True)

    def test_alt_dizindeki_test_islevi_olu_sayilmaz(self):
        "Alt dizinin `tests/`'i de testtir; adı yalnız `tests` ile biten dizin değildir."
        kod    = "def test_bul():\n    assert True\n"
        yollar = ["Arac/tests/test_bul.py", "Arac/mytests/bul.py"]
        for yol in yollar:
            (self.depo / yol).parent.mkdir(parents=True, exist_ok=True)
            (self.depo / yol).write_text(kod, "utf-8")

        subprocess.run(["git", "add", *yollar], cwd=self.depo, check=True)
        try:
            self.assertEqual(denetle(self.depo)[self.depo], {"dead-py-function" : {"Arac/mytests/bul.py" : 1}})
        finally:
            subprocess.run(["git", "rm", "-qf", *yollar], cwd=self.depo, check=True)

    def test_tuketici_kullanimi_olu_kodu_dusurur(self):
        (self.depo / "Veri" / "acik.py").write_text("def disari(x):\n    return x\n", "utf-8")
        subprocess.run(["git", "add", "Veri/acik.py"], cwd=self.depo, check=True)
        try:
            self.assertEqual(denetle(self.depo)[self.depo], {"dead-py-function" : {"Veri/acik.py" : 1}})
            with TemporaryDirectory() as tuketici:
                (Path(tuketici) / "uygulama.py").write_text("from Veri import acik\n\nacik.disari(1)\n", "utf-8")
                subprocess.run(["git", "init", "-q"], cwd=tuketici, check=True)
                subprocess.run(["git", "add", "."], cwd=tuketici, check=True)
                self.assertEqual(denetle(self.depo, consumers=[tuketici]), {self.depo : {}})

            ayar = (self.depo / "standart.toml").read_text("utf-8")
            (self.depo / "standart.toml").write_text(ayar + 'api_doc = "README.md"\n', "utf-8")
            try:
                self.assertEqual(denetle(self.depo)[self.depo], {"dead-py-function" : {"Veri/acik.py" : 1}})
                (self.depo / "README.md").write_text("Kayıt `Veri/kayit.py` içinde; dışa açık `disari(x)`.\n", "utf-8")
                self.assertEqual(denetle(self.depo), {self.depo : {}})
            finally:
                (self.depo / "standart.toml").write_text(ayar, "utf-8")
                (self.depo / "README.md").write_text(DOSYALAR["README.md"], "utf-8")
        finally:
            subprocess.run(["git", "rm", "-qf", "Veri/acik.py"], cwd=self.depo, check=True)


class KendiDeposu(TestCase):
    def test_kekik_standarda_uyar(self):
        kok = Path(__file__).parents[1]
        self.assertEqual(denetle(kok), {kok : {}})


    def test_ham_hata_metni(self):
        def sayi(govde, tur="Exception", izinli=frozenset()):
            return len(raw_errors(satirlar(f"try:\n    pass\nexcept {tur} as hata:\n    {govde}\n").handlers[0], izinli))

        for govde in (
            "raise HTTPException(500, str(hata))",
            "raise fastapi.HTTPException(status_code=500, detail=f'Olmadı: {hata}')",
            "return JSONResponse({'hata' : str(hata)[:200]}, status_code=502)",
            "metin = f'Olmadı: {hata}'\n    return JSONResponse({'hata' : metin})",
            "await client.send_message(uye, f'Hata: {hata}')",
            "await mesaj.edit(hata.args[0])",
        ):
            self.assertEqual(sayi(govde), 1, govde)

        for govde in (
            "konsol.print(hata)\n    raise HTTPException(500, 'Şu an açılamıyor')",
            "raise HTTPException(hata.status, 'Bulunamadı')",
            "return JSONResponse({'hata' : okur_metni(hata)})",
            "raise ValueError(str(hata))",
        ):
            self.assertEqual(sayi(govde), 0, govde)

        izinli = {"KaynakHatasi", "SureHatasi"}
        self.assertEqual(sayi("raise HTTPException(502, str(hata))", "KaynakHatasi", izinli), 0)
        self.assertEqual(sayi("raise HTTPException(502, str(hata))", "(KaynakHatasi, moduller.SureHatasi)", izinli), 0)
        self.assertEqual(sayi("raise HTTPException(502, str(hata))", "(KaynakHatasi, ValueError)", izinli), 1)


if __name__ == "__main__":
    main()
