# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Proje ayarının denetime etkisi: paket yolu, kitin sınıfı, kardeş proje, arşiv, sayfa ömürlü dinleyici, türeyen renk,
ölçeksiz token ve metin sözlüğü."""

from contextlib             import contextmanager
from pathlib                import Path
from tempfile               import TemporaryDirectory
from unittest               import TestCase
from Kekik.standart         import all_files, denetle, open_project, projects, text
from Kekik.standart.depo    import consumer_files
from Kekik.standart.olu_kod import consumer_names, consumer_text
import subprocess

TOKENS = 'tokens = "Kekik.panel:Static/CSS/tokens.css"'


@contextmanager
def depo(dosyalar):
    with TemporaryDirectory() as dizin:
        for ad, metin in dosyalar.items():
            yaz(dizin, ad, metin)

        subprocess.run(["git", "init", "-q"], cwd=dizin, check=True)
        subprocess.run(["git", "add", "."], cwd=dizin, check=True)
        yield Path(dizin)


def yaz(dizin, ad, metin):
    (Path(dizin) / ad).parent.mkdir(parents=True, exist_ok=True)
    (Path(dizin) / ad).write_text(metin, "utf-8")


def bulgu(kok, *satirlar):
    """Ayar verilen satırlarla yazılınca deponun tek projesinin bulguları."""
    yaz(kok, "standart.toml", "\n".join(["[[project]]", *satirlar, ""]))
    [sonuc] = denetle(kok).values()

    return sonuc


class Ayar(TestCase):
    def test_paket_dosyasi_mutlak_yola_cozulur(self):
        with depo({"standart.toml" : f"[[project]]\n{TOKENS}\n"}) as kok:
            [(_, ayar)] = projects(kok)
            self.assertTrue(Path(ayar["tokens"]).is_absolute() and Path(ayar["tokens"]).is_file())
            self.assertEqual(ayar["kit"], Path(ayar["tokens"]).parents[2])

    def test_goreli_ice_aktarma_kokteki_pakete_cozulur(self):
        # Paketi projenin kökünde olan `from ..x` de barrel ve iç sahte denetimine görünür.
        dosyalar = {
            "Libs/__init__.py"    : "from .auth import kimlik\n",
            "Libs/auth.py"        : "def kimlik():\n    return 1\n",
            "Routers/__init__.py" : "",
            "Routers/giris.py"    : "from ..Libs.auth import kimlik\n\nkimlik()\n",
        }
        with depo(dosyalar) as kok:
            self.assertEqual({ad : sorted(yollar) for ad, yollar in bulgu(kok).items() if "barrel" in ad}, {"barrel-bypass" : ["Routers/giris.py"]})

    def test_kokteki_arayuz_ayni_bulguyu_verir(self):
        dosyalar = {
            "Static/CSS/Ana.css"        : ".olu { color: #f00; }\n",
            "Static/CSS/vendor/Kit.css" : ".kit { color: #f00; }\n",
            "Static/Fonts/Yazi.css"     : "@font-face { src: url(a); }\n",
            "Static/JS/ana.js"          : "document.addEventListener('click', ac);\n",
            "Templates/a.html.j2"       : '<p style="top: 0">Toplam karar</p>\n',
        }
        with depo({f"Public/{ad}" : metin for ad, metin in dosyalar.items()}) as kok:
            beklenen = {ad : {yol.removeprefix("Public/") for yol in yollar} for ad, yollar in bulgu(kok, 'frontend = "Public"').items()}
            for yazim in ("Public/", "./Public"):
                self.assertEqual(bulgu(kok, f'frontend = "{yazim}"'), bulgu(kok, 'frontend = "Public"'), yazim)

        self.assertLessEqual({"css-raw-color", "dead-css-class", "file-name", "js-listener-signal", "template-inline-style"}, set(beklenen))
        with depo(dosyalar) as kok:
            self.assertEqual({ad : set(yollar) for ad, yollar in bulgu(kok, 'frontend = "."').items()}, beklenen)

    def test_dosyasiz_frontend_hata_verir(self):
        with depo({"Public/Static/CSS/a.css" : "a { top: 0; }\n", "Kod/a.py" : "A = 1\n"}) as kok:
            for yazim in ("Pubic", "Kod", "Public/Static/JS"):
                with self.assertRaisesRegex(ValueError, f"frontend.*{yazim}"):
                    bulgu(kok, f'frontend = "{yazim}"')

    def test_kitin_yazdigi_sinif_olu_sayilmaz(self):
        css = "Public/Static/CSS/simge.css"
        with depo({css : ".kp-sorun-simge { color: red; }\n"}) as kok:
            self.assertEqual(bulgu(kok, 'frontend = "Public"'), {"dead-css-class" : {css : 1}})
            self.assertEqual(bulgu(kok, 'frontend = "Public"', TOKENS), {})
            # Kendi token'larıyla çizen proje kiti adıyla söyler
            self.assertEqual(bulgu(kok, 'frontend = "Public"', 'kit = "Kekik.panel"'), {})

    def test_bulunamayan_kit_hata_verir(self):
        with depo({"standart.toml" : '[[project]]\nkit = "Kekik.yok"\n'}) as kok, self.assertRaisesRegex(ValueError, "paket bulunamadı: Kekik.yok"):
            projects(kok)

    def test_kardes_projenin_kullanimi_yalniz_yazilinca_sayilir(self):
        # Kullanan proje işlevi takma adla alır: içe aktarma da kullanımdır
        kullanan = "from ortak.kur import ekle as kur\n\nkur(1)\n"
        with depo({"ortak/kur.py" : "def ekle(app):\n    return app\n", "web/ana.py" : kullanan}) as kok:
            self.assertEqual(bulgu(kok, 'root = "ortak"'), {"dead-py-function" : {"kur.py" : 1}})
            self.assertEqual(bulgu(kok, 'root = "ortak"', 'consumers = ["web"]'), {})

    def test_arsiv_denetlenmez_ve_kullanimi_sayilmaz(self):
        islev, kullanan = "def ekle(app):\n    return app\n", "from ortak.kur import ekle\n\nekle(1)\n"
        olu             = {"dead-py-function" : {"kur.py" : 1}}
        with depo({"kur.py" : islev, "Eski/ana.py" : kullanan.replace("ortak.", ""), "Eski/olu.py" : "def bos():\n    pass\n"}) as kok:
            self.assertEqual(bulgu(kok), {"dead-py-function" : {"Eski/olu.py" : 1}})
            self.assertEqual(bulgu(kok, 'archived = ["Eski"]'), olu)
            with self.assertRaisesRegex(ValueError, "arşiv dizini bulunamadı: Yok"):
                bulgu(kok, 'archived = ["Eski", "Yok"]')

        # Kardeş projenin ve tüketici deponun arşivindeki kullanım da sayılmaz
        kardes = '[[project]]\nroot = "ortak"\nconsumers = ["web"]\n\n[[project]]\nroot = "web"\n'
        with depo({"ortak/kur.py" : islev, "web/Eski/ana.py" : kullanan, "standart.toml" : kardes}) as kok:
            self.assertEqual(denetle(kok)[kok / "ortak"], {})
            yaz(kok, "standart.toml", kardes + 'archived = ["Eski"]\n')
            self.assertEqual(denetle(kok)[kok / "ortak"], olu)

        with depo({"kur.py" : islev}) as kok, depo({"Eski/ana.py" : kullanan}) as tuketici:
            self.assertEqual(denetle(kok, consumers=[tuketici]), {kok : {}})
            yaz(tuketici, "standart.toml", '[[project]]\narchived = ["Eski"]\n')
            self.assertEqual(denetle(kok, consumers=[tuketici]), {kok : olu})

    def test_listelendikten_sonra_silinen_dosya_bos_sayilir(self):
        "Başka bir süreç dosyayı listeleme ile okuma arasında silebilir: denetim düşmez."
        with depo({"kur.py" : "x = 1\n"}) as kok, depo({"ana.py" : "from kur import x\n", "ana.js" : "x()\n"}) as tuketici:
            open_project(kok, {"archived" : []}, [tuketici])
            self.assertEqual([len(all_files()), len(consumer_files(".py")), len(consumer_files(".js"))], [1, 1, 1])
            for yol in (kok / "kur.py", tuketici / "ana.py", tuketici / "ana.js"):
                yol.unlink()

            self.assertEqual([text("kur.py"), consumer_names(), consumer_text(".js")], ["", set(), ""])

    def test_sayfa_omurlu_dinleyicide_sinyal_aranmaz(self):
        js = "Public/Static/JS/ana.js"
        with depo({js : 'document.addEventListener("click", () => {});\n'}) as kok:
            self.assertEqual(bulgu(kok, 'frontend = "Public"'), {"js-listener-signal" : {js}})
            self.assertEqual(bulgu(kok, 'frontend = "Public"', "page_listeners = true"), {})

    def test_ucuncu_taraf_dosya_olculmez(self):
        "`vendor/` CSS altında da projenin değildir: ham renk, dosya adı ve kopya kuralı yalnız projenin kendi dosyasında aranır."
        css = ".aLinti { color: #123456; }\n"
        with depo({"Public/Static/CSS/vendor/kit/Alinti.css" : css, "Public/Static/JS/vendor/Alinti.js" : "export const a = 1;\n"}) as kok:
            self.assertEqual(bulgu(kok, 'frontend = "Public"'), {})
            yaz(kok, "Public/Static/CSS/Kendi.css", css)
            subprocess.run(["git", "add", "."], cwd=kok, check=True)
            self.assertIn("css-raw-color", bulgu(kok, 'frontend = "Public"'))

    def test_tokendan_tureyen_renk_ham_degil(self):
        css = "Public/Static/CSS/a.css"
        with depo({css : ""}) as kok:
            for renk in ("oklch(from var(--a) max(l, 0.68) c h)", "rgba(var(--rgb-a), 0.4)"):
                yaz(kok, css, f"a {{ color: {renk}; }}\n")
                self.assertEqual(bulgu(kok, 'frontend = "Public"'), {}, renk)

            for renk in ("oklch(0.6 0.1 40)", "rgba(20, 20, 28, 0.4)", "linear-gradient(rgba(var(--rgb-a), 0.4), rgba(20, 20, 28, 0.4))"):
                yaz(kok, css, f"a {{ color: {renk}; }}\n")
                self.assertEqual(bulgu(kok, 'frontend = "Public"'), {"css-raw-color" : {css}}, renk)

    def test_kokteki_ozel_degisken_renk_tanimidir(self):
        css = "Public/Static/CSS/a.css"
        with depo({css : ""}) as kok:
            for kural in (
                ":root { --x: #abc }", ':root[data-theme="dark"], :root:not([data-theme]) { --x: #abc; --y: rgb(1 2 3) }',
                '@import "b.css"; @media print { :root { --x: #abc; } }',
            ):
                yaz(kok, css, kural)
                self.assertEqual(bulgu(kok, 'frontend = "Public"'), {}, kural)

            for kural in (
                "a { --x: #abc }", ":root { color: #abc }", ":root { --x: #abc; color: #abc }", ":root, a { --x: #abc }", ":root a { --x: #abc }",
            ):
                yaz(kok, css, kural)
                self.assertEqual(bulgu(kok, 'frontend = "Public"'), {"css-raw-color" : {css}}, kural)

    def test_ham_olcu_uc_yerde_ya_da_token_varken_bulgudur(self):
        satirlar = ('frontend = "Public"', 'tokens = "Public/tokens.css"')
        css      = "Public/Static/CSS/a.css"
        with depo({css : "", "Public/tokens.css" : ":root { --space-3: 12px; --leading-1: 1.4; --boy: 15px; --kose: 9px; }\n"}) as kok:
            for kural, denetim, sayi in (
                ("a { font-size: 13px } b { font-size: 13px }", "", 0),
                ("a { font-size: 13px } b { font-size: 13px } p { font: 13px/var(--leading-1) a }", "css-raw-font-size", 3),
                ("a { font-size: var(--boy) } b { font-size: 15px }", "css-raw-font-size", 1),
                ("a { border-radius: var(--kose) } b { border-radius: 9px; font-size: 9px }", "css-raw-radius", 1),
                ("a { margin: 7px; padding: 7px }", "", 0),
                ("a { margin: 7px 7px; gap: 7px }", "css-raw-spacing", 3),
                ("a { margin: 12px; top: 12px }", "css-raw-spacing", 2),
                ("a { line-height: 1.7 } b { line-height: 0 }", "", 0),
                ("a { line-height: 1.7 } b { line-height: 1.7 } p { font: 1em/1.7 a }", "css-raw-line-height", 3),
            ):
                yaz(kok, css, kural)
                self.assertEqual(bulgu(kok, *satirlar), {denetim : {css : sayi}} if denetim else {}, kural)

    def test_olcegi_ve_sozlugu_olmayan_projede_ham_deger_aranmaz(self):
        satirlar = ('frontend = "Public"', 'tokens = "Public/tokens.css"')
        with depo({
            "Public/Static/CSS/a.css"    : ".x { margin: 12px; line-height: 1.4; }\n",
            "Public/Templates/a.html.j2" : '<p class="x">Toplam karar</p>\n',
            "Public/tokens.css"          : ":root { --space-3: 12px; --leading-1: 1.4; }\n",
        }) as kok:
            self.assertEqual(set(bulgu(kok, *satirlar)), {"css-raw-spacing", "css-raw-line-height", "template-visible-text"})
            yaz(kok, "Public/tokens.css", ":root { --boy: 1rem; }\n")
            self.assertEqual(bulgu(kok, *satirlar, "template_texts = true"), {})

    def test_disari_istek_tek_istemciyle(self):
        ihlal   = {
            "import httpx, re"                                        : 1,
            "from requests.exceptions import Timeout"                 : 1,
            "from parsel import Selector\nfrom bs4 import Comment"    : 2,
            "import json, urllib.request"                             : 1,
            "from urllib.request import Request, getproxies, urlopen" : 2,
            "from urllib import request"                              : 1,
            "from httpx2 import AsyncClient"                          : 1,
        }
        serbest = (
            "from Kekik.http import HttpClient",
            "from urllib.request import getproxies",
            "import urllib.parse",
            "from .requests import oku",
            "from httpx2 import ASGITransport, AsyncClient",
            "import httpx2\n\nKAPI = httpx2.ASGITransport",
        )
        with depo({"Kod/a.py" : "", "tests/test_a.py" : "import httpx\n"}) as kok:
            for kod, sayi in {**ihlal, **dict.fromkeys(serbest, 0)}.items():
                yaz(kok, "Kod/a.py", f"{kod}\n")
                self.assertEqual(bulgu(kok), {"other-http-client" : {"Kod/a.py" : sayi}} if sayi else {}, kod)

            # Yazılı istisna susturur; gereği kalmayan satır bulgudur
            izin = 'own_client = { "Kod/a.py" = "Kekik yok" }'
            yaz(kok, "Kod/a.py", "import httpx\n")
            self.assertEqual(bulgu(kok, izin), {})
            self.assertEqual(bulgu(kok, 'own_client = { "Kod/a.py" = "" }'), {"other-http-client" : {"Kod/a.py" : 1}})
            self.assertEqual(bulgu(kok, 'own_client = { "Kod" = "Kekik yok" }'), {"other-http-client" : {"Kod" : 1, "Kod/a.py" : 1}})
            yaz(kok, "Kod/a.py", "A = 1\n")
            self.assertEqual(bulgu(kok, izin), {"other-http-client" : {"Kod/a.py" : 1}})
