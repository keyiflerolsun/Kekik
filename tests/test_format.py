# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""py_format: gerçek komut geçici dosyada koşar; dış araç (uvx) sahtelenmez."""

from contextlib            import chdir, redirect_stderr, redirect_stdout
from Kekik.format          import lint
from Kekik.format.brackets import explode_visual_brackets
from Kekik.format.files    import source_files
from Kekik.format.python   import formatted, process_file, report
from pathlib               import Path
from tempfile              import TemporaryDirectory
from textwrap              import dedent
from unittest              import TestCase, main
import io, subprocess

LONG = "x" * 150  # satır sınırını her durumda aşar

BEFORE = '''
#!/usr/bin/env python3
from os import path
from collections.abc import (
    Callable,
    Iterable,
)
a = 1
uzun_ad : int = 2  # not
"""ad : değer
b=c"""
if   a: b   =  2
ayar = {
    "bir": {"x":1},
    # yorum
    "onbir": 11,
}
f(
    ad=1,
    soyad="a "
          "b",
)
g(a, b=1,
  c=2)
'''

AFTER = '''
#!/usr/bin/env python3
# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from os              import path
from collections.abc import Callable, Iterable
a             = 1
uzun_ad : int = 2  # not
"""ad : değer
b=c"""
if a:
    b = 2

ayar = {
    "bir"   : {"x":1},
    # yorum
    "onbir" : 11,
}
f(
    ad    = 1,
    soyad = "a "
            "b",
)
g(a, b=1, c=2)
'''


def text_of(source):
    header, body = formatted(source)
    return f"{header}\n{''.join(body)}"


def opened(source):
    return "".join(explode_visual_brackets(source.splitlines(keepends=True)))


class PythonBicimi(TestCase):
    def test_adimlar_ve_sabit_nokta(self):
        once = text_of(BEFORE.lstrip())
        self.assertEqual(once, AFTER.lstrip())
        self.assertEqual(text_of(once), once)

    def test_sinir_hizayi_boler(self):
        source = f"a = {'1' * 150}\nuzun_bir_ad = 2\n"
        self.assertTrue(text_of(source).endswith(source))

    def test_artirmali_atama_hizasi(self):
        """`=` aynı sütundadır, işleç ona bitişiktir; karşılaştırma atama sayılmaz."""
        for source, expected in (
            ("norm_kwargs = 1\nbase_key += 2\n", "norm_kwargs = 1\nbase_key   += 2\n"),
            ("norm_args = 1\nbase_key += 2\n", "norm_args = 1\nbase_key += 2\n"),
            ("a //= 2\nuzun: int = 1\n", "a        //= 2\nuzun : int = 1\n"),
            ("toplam += f(1,\n            '2')  # not\ni -= 1\n", "toplam += f(1,\n            '2')  # not\ni      -= 1\n"),
            ("a >= b\nuzun = 1\n", "a >= b\nuzun = 1\n"),
        ):
            once = text_of(source)
            self.assertTrue(once.endswith(f"\n\n{expected}"), once)
            self.assertEqual(text_of(once), once)

    def test_blok_ardi_bos_satir(self):
        """else ve except bloğun parçasıdır; bloğun son yorumu blokta, sonrakinin yorumu sonrakinde kalır; tek satırlık tanım ayrılmaz."""
        source = """
        def f():
            if a:
                for b in c:
                    d()
                e()
                # bloğun yorumu
            else:
                g()
            # sonrakinin yorumu
            try:
                h()
            except E:
                pass
            return i
        class A(E): pass
        class B(E): pass
        """
        expected = """
        def f():
            if a:
                for b in c:
                    d()

                e()
                # bloğun yorumu
            else:
                g()

            # sonrakinin yorumu
            try:
                h()
            except E:
                pass

            return i

        class A(E): pass
        class B(E): pass
        """
        once = text_of(dedent(source).lstrip())
        self.assertTrue(once.endswith(f"\n\n{dedent(expected).lstrip()}"), once)
        self.assertEqual(text_of(once), once)
        self.assertIn("    a\n    # son\n\nb\n", text_of("if x:\n    a\n    # son\nb\n"))

    def test_imza_hizasi(self):
        """Tip sütununu değeri olan parametre belirler; bir satırda birden çok parametre ve sınırı aşan hiza olduğu gibi kalır."""
        for source, expected in (
            (
                """
                def f(
                    self,
                    anahtar:str="a=b",
                    # yorum
                    istek: Request,
                    n = 3,  # not
                    *,
                    uzun_anahtar :  list[int]=[1, 2],
                    metin: str = "a "
                                 "b",
                    **kalan: dict[str, int]
                ) -> None:
                    pass
                """,
                """
                def f(
                    self,
                    anahtar      : str       = "a=b",
                    # yorum
                    istek        : Request,
                    n                        = 3,  # not
                    *,
                    uzun_anahtar : list[int] = [1, 2],
                    metin        : str       = "a "
                                               "b",
                    **kalan      : dict[str, int]
                ) -> None:
                    pass
                """,
            ),
            *((same, same) for same in (
                "def f(\n    a: int, b: str,\n    uzun: int = 1,\n):\n    pass\n",
                f"def f(\n    a: int = {'1' * 140},\n    cok_uzun_bir_ad: str = 2,\n):\n    pass\n",
            )),
        ):
            once = text_of(dedent(source))
            self.assertTrue(once.endswith(dedent(expected).lstrip()), once)
            self.assertEqual(text_of(once), once)

    def test_parantez_ogelerine_acilir(self):
        """Kavrayışta öğe for/if yan tümcesidir: hedefteki virgül bölmez, koşullu ifadenin if'i yan tümce değildir."""
        for source, expected in (
            (f"y = set(*(f({LONG}) for a, b in pairs))\n", f"y = set(*(\n    f({LONG})\n    for a, b in pairs\n))\n"),
            (f"y = [g({LONG}) for a, b in items if a and b]\n", f"y = [\n    g({LONG})\n    for a, b in items\n    if a and b\n]\n"),
            (f"y = [g({LONG}) if a else h(a) for a in items]\n", f"y = [\n    g({LONG}) if a else h(a)\n    for a in items\n]\n"),
            (f"y = {{k: g({LONG}) async for k, v in flow()}}\n", f"y = {{\n    k: g({LONG})\n    async for k, v in flow()\n}}\n"),
            (f"y = f({LONG}, b, c)\n", f"y = f(\n    {LONG},\n    b,\n    c\n)\n"),
        ):
            self.assertEqual(opened(source), expected)
            self.assertEqual(opened(expected), expected)

    def run_file(self, source, check):
        with TemporaryDirectory() as folder:
            file = Path(folder, "a.py")
            file.write_bytes(source)
            result = process_file(str(file), check)
            with redirect_stdout(io.StringIO()) as out, redirect_stderr(out):
                failures = report("a.py", result, [], check)

            return failures, out.getvalue(), file.read_bytes()

    def test_metnin_ici_ayni_kalir(self):
        """Üçlü tırnakta tek tırnak, iç içe f-string ve aynı satırda kapanıp açılan metin: içindeki `:` ve `#` kod değildir."""
        text  = '{{"a":{{"b":1}}}}'
        lines = (
            f'run("""a\n""", f"""\n{text}\n""")\n',
            f'x = {{"k" : {{"m" : f"""5" {text} # z"""}}}}\n',
            'x = {"k" : {"m" : f"{d["a"]:{"b"}>{5}}:{d["c"]}"}}\n',
            f'x = rf"""{{d["a"]}} " {text}"""\n',
        )
        for source in lines:
            with self.subTest(source):
                self.assertTrue(text_of(source).endswith(f"\n\n{source}"), text_of(source))

        self.assertTrue(text_of('x = {"k":{"m":f"""5" {1}"""}}  # not\n').endswith('\nx = {"k" : {"m" : f"""5" {1}"""}}  # not\n'))

    def test_check_yazmaz(self):
        source                = b"import os, sys\nprint(sys.path)\n"
        failures, out, after  = self.run_file(source, True)
        self.assertEqual((failures, after), (2, source))
        self.assertIn("a.py:3: 'os' imported but unused", out)
        failures, out, after  = self.run_file(source, False)
        self.assertEqual(failures, 0)
        self.assertIn("satır 3: os", out)
        self.assertTrue(after.startswith("# Bu araç".encode()))

    def test_bozuk_dosyaya_dokunulmaz(self):
        for source in (b"x = (\n", b"x = '\xff'\n"):
            failures, out, after = self.run_file(source, False)
            self.assertEqual((failures, after), (1, source))
            self.assertIn("sözdizimi hatası", out)

    def test_gerekceli_isaret(self):
        lines = [
            "import a  # py_format: yan-etki — kayıt\n",
            "import b  # py_format: yan-etki\n",
            "def f():\n",
            "    import c  # noqa: lazy — ağır\n",
            "    import d\n"
        ]
        self.assertEqual(lint.unused_imports("x.py", lines, 0), [(2, "b"), (5, "d")])
        self.assertIn("satır 5", " ".join(lint.warnings(lines, [], [], 0)))


class DosyaSecimi(TestCase):
    def test_yok_sayilan_klasore_baska_yerden_de_girilmez(self):
        """Araç başka deponun içinden çağrılınca da git'in yok saydığı dosya ve klasör atlanır."""
        with TemporaryDirectory() as gecici:
            depo, baska = Path(gecici, "depo"), Path(gecici, "baska")
            for klasor in (depo / "kopya", depo / "şık", baska):
                klasor.mkdir(parents=True)

            for klasor in (depo, baska):
                subprocess.run(["git", "init", "-q", str(klasor)], check=True)

            (depo / ".gitignore").write_text("kopya/\nçıktı.py\n", encoding="utf-8")
            for ad in ("a.py", "çıktı.py", "kopya/b.py", "şık/c.py"):
                (depo / ad).write_text("", encoding="utf-8")

            with chdir(baska):
                self.assertEqual(source_files(str(depo), ".py"), [str(depo / "a.py"), str(depo / "şık/c.py")])


if __name__ == "__main__":
    main()
