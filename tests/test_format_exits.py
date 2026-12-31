# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""go_format ve sh_format ile üç dilin ortak kuralı: akışı bitiren deyimin üstündeki boş satır, uzun işlev ve iç içe `return` uyarısı.
shfmt sahtelenmez, kurulu değilse testi atlanır."""

from contextlib          import redirect_stdout
from Kekik.format        import go, lint, shell
from Kekik.format.exits  import separate_exits
from Kekik.format.python import formatted
from pathlib             import Path
from tempfile            import TemporaryDirectory
from textwrap            import dedent
from unittest            import TestCase, main, skipUnless
from unittest.mock       import patch
import io, shutil


def text_of(source):
    return "".join(formatted(source)[1])


class Python(TestCase):
    def test_akisi_bitiren_deyim(self):
        """Önünde iki deyim olan ayrılır; docstring sayılmaz, bitişik yorum deyimle kalır, elle konmuş boşluk silinmez, `;` ardı bölünmez."""
        source = """
        def bir(x):
            \"\"\"belge\"\"\"
            y = x
            return y


        def iki(x):
            y = x
            z = y
            # neden
            return z


        for a in b:
            c()
            d()
            continue

        while a:
            c()

            d()
            break

        try:
            c(); d(); raise E
        except E:
            metin = \"\"\"
            # yorum değil\"\"\"
            d()
            raise
        """
        once = text_of(dedent(source).lstrip())
        for expected in (
            "    y = x\n    return y\n",
            "    z = y\n\n    # neden\n    return z\n",
            "    d()\n\n    continue\n",
            "    c()\n\n    d()\n\n    break\n",
            "    c(); d(); raise E\n",
            "    d()\n\n    raise\n",
        ):
            self.assertIn(expected, once)

        self.assertEqual(text_of(once), once)

    def test_ic_ice_return_ve_uzun_islev(self):
        """Koşuldaki `and`/`or`, çağrının ya da sözlüğün içindeki ayrı ifade iç içe sayılmaz."""
        for value, tangled in (
            ("a if b else c if d else e", True), ("a if b else c or d", True), ("a or (b if c else d)", True), ("(a if b else c) if d else e", True),
            ("a if b and c else d", False), ("a or b and c", False), ("{'a': b if c else d, 'e': f or g}", False), ("f(a if b else c) or d", False),
        ):
            found = lint.warnings(["def f():\n", f"    return {value}\n"], [], [], 2)
            self.assertEqual(found, ["iç içe `return` → `if` satırlarına aç → satır 4"] if tangled else [], value)

        lines = ["def f():\n", *["    x()\n"] * 150]
        self.assertEqual(lint.warnings(lines, [], [], 0), [])
        self.assertIn("f (151 satır, satır 3)", lint.warnings([*lines, "    x()\n"], [], [], 2)[0])


class GoVeBash(TestCase):
    def test_go_basligi_ve_bulgular(self):
        self.assertEqual(go.with_header("package x\n"), f"{go.HEADER}\npackage x\n")
        self.assertEqual(go.with_header(go.with_header("package x\n")), f"{go.HEADER}\npackage x\n")
        long_function = ["func (a *A) Uzun() {", *["x()"] * 151, "}", "const B = 1"]
        self.assertEqual(len(go.warnings(long_function)), 2)
        self.assertIn("Uzun (152 satır, satır 1)", go.warnings(long_function)[0])

    def test_go_akisi_bitiren_deyim(self):
        """`case` deyim sayılmaz, etiket bloğu bitirmez; süren satır, ham metin ve yorum sayımı bozmaz."""
        source = dedent("""\
            func f() int {
            \ta := `
            return
            `
            \t// neden
            \treturn a
            }

            func g() error {
            \tx := call(
            \t\ta,
            \t\tb,
            \t)
            \treturn x
            }

            func h() bool {
            \tif a &&
            \t\tb {
            \t\tx()
            \t\treturn true
            \t}
            \tswitch v {
            \tcase 1: // bir
            \t\tx()
            \t\ty() // "tırnak
            \t\t// neden
            \t\treturn true
            \tdefault:
            \t\treturn false
            \t}
            outer:
            \tfor {
            \t\tx()
            \t\tbreak outer
            \t}
            \treturn false
            }

            func k() int {
            \tswitch v {
            \tcase 1:
            \t\tx()
            \t}
            \treturn 1
            }
            """)
        lines = source.splitlines(keepends=True)
        once  = separate_exits(lines, go.exit_rows(lines), "//")
        added = [once[k + 1:k + 3] for k in range(len(once)) if once[k] == "\n" and not once[k + 1].startswith("func")]
        self.assertEqual(added, [["\t\t// neden\n", "\t\treturn true\n"], ["\treturn false\n", "}\n"]])
        self.assertEqual(separate_exits(once, go.exit_rows(once), "//"), once)

    @skipUnless(shutil.which("shfmt") and shutil.which("shellcheck"), "shfmt ve shellcheck kurulu değil")
    def test_shell_akisi_bitiren_deyim(self):
        source = dedent("""\
            #!/usr/bin/env bash
            bir() {
                a
                return 1
            }
            iki() {
                cat << EOF
            exit

            EOF
                a
                # neden
                return 1
            }
            for x in 1 2; do
                a
                b
                continue
            done
            a || {
                b
                c; exit 1
            }
            a || exit 1
            exit 0
            """)
        with TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as out:
            path = Path(folder, "x.sh")
            path.write_text(source, encoding="utf-8")
            self.assertFalse(shell.format_shell(path, True))
            self.assertEqual(path.read_text(encoding="utf-8"), source)
            shell.format_shell(path, False)
            once = path.read_text(encoding="utf-8")
            self.assertTrue(shell.format_shell(path, True), out.getvalue())

        for expected in ("    a\n    return 1\n", "    a\n\n    # neden\n    return 1\n", "    b\n\n    continue\n", "a || exit 1\n\nexit 0\n"):
            self.assertIn(expected, once)

        self.assertEqual(once.count("\n"), source.count("\n") + 3)

    def test_makefile_bulgulari(self):
        text = dedent("""\
            SHELL         := /bin/bash
            .SHELLFLAGS   := -euo pipefail -c
            .DEFAULT_GOAL := help
            .ONESHELL:
            help:
                @hedefler Makefile
            run: ## Başlatır
            Kotu_Ad:
            .PHONY: help run
            """)
        found = shell.makefile_findings(text)
        self.assertEqual(len(found), 3)
        for part in ("açıklaması yok", ".PHONY", "küçük harf"):
            self.assertTrue(any(part in line for line in found), part)


@skipUnless(shutil.which("gofmt"), "gofmt kurulu değil")
class GoDosyasi(TestCase):
    def test_check_yazmaz_ve_bulguyu_doner(self):
        crooked = "package a\n\nfunc A() int {\n  x := 1\n  x++\n  return x\n}\n"
        late    = go.HEADER + "\npackage a\n\nfunc A() {\n}\n\nvar B = 1\n"
        with TemporaryDirectory() as folder, redirect_stdout(io.StringIO()) as output:
            file = Path(folder) / "a.go"
            file.write_text(crooked, "utf-8")
            self.assertFalse(go.format_file(str(file), check=True))
            self.assertEqual(file.read_text("utf-8"), crooked)
            self.assertFalse(go.format_file(str(file)))
            self.assertEqual(file.read_text("utf-8"), go.HEADER + "\npackage a\n\nfunc A() int {\n\tx := 1\n\tx++\n\n\treturn x\n}\n")
            self.assertTrue(go.format_file(str(file), check=True))
            file.write_text(late, "utf-8")
            self.assertFalse(go.format_file(str(file), check=True))
            file.write_text("package a\n\nfunc {\n", "utf-8")
            self.assertFalse(go.format_file(str(file), check=True))

        self.assertIn(f"{file}: biçim farkı", output.getvalue())
        self.assertIn(f"{file}: dosya ortasında const/var", output.getvalue())


class Pyflakes(TestCase):
    def test_parcalar_birlesir(self):
        """Her parçanın uyarısı kendi dosyasına yazılır."""
        files  = [f"/a/{number}.py" for number in range(lint.CHUNK + 5)]
        output = lambda chunk: "".join(f"{file}:1:1: undefined name 'x'\n" for file in chunk)
        with patch("os.cpu_count", return_value=4), patch.object(lint, "_flake_output", side_effect=output) as call:
            found = lint.pyflakes(files)

        self.assertEqual(found, {file : ["1:1: undefined name 'x'"] for file in files})
        self.assertEqual(call.call_count, 2)


if __name__ == "__main__":
    main()
