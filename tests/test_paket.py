# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.paket: çıktı ağacı, bayat çıktı silme, atomik başarısızlık ve sürüm dosyası. esbuild yoksa atlanır."""

from Kekik.okunabilir_byte import okunabilir_byte
from pathlib               import Path
from tempfile              import TemporaryDirectory
import os, shutil, subprocess, sys, unittest

ROOT  = Path(__file__).resolve().parents[1]
FILES = {
    "Home/Static/JS/modules/ortak.js"  : 'export const ortak = (x) => "merhaba " + x;',
    "Home/Static/JS/main.js"           : 'import { ortak } from "./modules/ortak.js"; console.log(ortak("a"));',
    "Home/Static/JS/stats.js"          : 'import { ortak } from "./modules/ortak.js"; console.log(ortak("b"));',
    "Home/Static/JS/vendor/lib.min.js" : "var hazir=1;",
    "Home/Static/CSS/modules/a.css"    : ".a { color: red }",
    "Home/Static/CSS/style.css"        : '@import url("modules/a.css"); body { margin: 0 }',
    "Admin/Static/JS/panel.js"         : 'console.log("yönetim");',
    "Admin/Static/CSS/admin.css"       : "body { padding: 0 }",
    "Home/Static/JS/eski.min.js"       : "bayat",
}


def build(folder, code="from Kekik.paket import build_assets\nbuild_assets()"):
    env = os.environ | {"PYTHONPATH" : str(ROOT), "KEKIK_LOG_DIR" : "", "KEKIK_KONSOL" : "jsonl"}
    return subprocess.run([sys.executable, "-c", code], cwd=folder, capture_output=True, text=True, env=env, timeout=120)


def tree(folder):
    return sorted(str(path.relative_to(folder)) for path in Path(folder, "Public").rglob("*") if path.is_file())


@unittest.skipUnless(shutil.which("esbuild"), "esbuild yok")
class Paket(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        for name, text in FILES.items():
            path = Path(self.folder.name, "Public", name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, "utf-8")

    def tearDown(self):
        self.folder.cleanup()

    def test_cikti_agaci(self):
        done = build(self.folder.name)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        built = [name for name in tree(self.folder.name) if "ortak-" not in name]
        self.assertEqual(built, sorted([
            *(f"Public/{name}" for name in FILES if name != "Home/Static/JS/eski.min.js"),
            "Public/Admin/Static/CSS/admin.min.css", "Public/Admin/Static/JS/paket/panel.min.js",
            "Public/Home/Static/CSS/style.bundle.min.css", "Public/Home/Static/JS/paket/main.min.js",
            "Public/Home/Static/JS/paket/stats.min.js", "Public/paket.surum",
        ]))
        self.assertEqual(sum("paket/ortak-" in name for name in tree(self.folder.name)), 1)
        self.assertTrue(Path(self.folder.name, "Public/paket.surum").read_text().isdigit())

    def test_atomik_basarisizlik(self):
        self.assertEqual(build(self.folder.name).returncode, 0)
        before = tree(self.folder.name)
        Path(self.folder.name, "Public/Home/Static/JS/stats.js").write_text("import {", "utf-8")
        self.assertNotEqual(build(self.folder.name).returncode, 0)
        self.assertEqual(tree(self.folder.name), sorted(before))

    def test_min_ice_aktarma_hatasi(self):
        Path(self.folder.name, "Public/Home/Static/JS/main.js").write_text('import "./modules/ortak.min.js";', "utf-8")
        done = build(self.folder.name)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn("derlenmiş dosya içe aktarılıyor", done.stdout)

    def test_liste_kipi(self):
        code = ("from Kekik.paket import build_assets\nbuild_assets(js_entries=['Home/Static/JS/main.js'], js_out='Home/Static/JS/paket', "
                "classic_entry='Admin/Static/JS/panel.js', preloads='onyukle.json', version_file='Home/Static/JS/paket.surum', shipped=['Home/Static/JS/paket'])")
        done = build(self.folder.name, code)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        names = {Path(name).name for name in tree(self.folder.name) if "/JS/paket/" in name}
        self.assertEqual(names, {"main.min.js", "panel.min.js", "onyukle.json"})
        self.assertTrue(Path(self.folder.name, "Public/Home/Static/JS/paket.surum").is_file())


class OkunabilirByte(unittest.TestCase):
    def test_birimler(self):
        self.assertEqual(
            [okunabilir_byte(x) for x in (None, 0, 512, 1023, 1024, 52000, 141557760)],
            ["", "0 B", "512 B", "1023 B", "1.00 KB", "50.78 KB", "135.00 MB"],
        )


if __name__ == "__main__":
    unittest.main()
