# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.paket: çıktı ağacı, bayat çıktı silme, atomik başarısızlık ve sürüm dosyası. esbuild yoksa atlanır."""

from Kekik    import okunabilir_byte
from pathlib  import Path
from tempfile import TemporaryDirectory
import json, os, shutil, subprocess, sys, unittest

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


class Rapor(unittest.TestCase):
    def test_azalma_gunluge_duz_yazilir(self):
        # Renk etiketi yalnız tablodadır; günlüğün alanı düz metindir.
        code  = "from Kekik.paket.rapor import report\nfrom pathlib import Path\nreport([{'file': Path('a.js'), 'source': 200, 'size': %d}])"
        kayit = [json.loads(build(None, code % size).stdout.splitlines()[-1]) for size in (110, 250)]
        self.assertEqual([satir["alanlar"]["azalma"] for satir in kayit], ["45.0%", "-25.0%"])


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
                "classic_entry='Admin/Static/JS/panel.js', preloads='onyukle.json', version_file='Home/Static/JS/paket.surum', "
                "shipped=['Home/Static/JS/paket'])")
        done = build(self.folder.name, code)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        names = {Path(name).name for name in tree(self.folder.name) if "/JS/paket/" in name}
        self.assertEqual(names, {"main.min.js", "panel.min.js", "onyukle.json"})
        self.assertTrue(Path(self.folder.name, "Public/Home/Static/JS/paket.surum").is_file())


class KlasorDegisimi(unittest.TestCase):
    """Eski paket Docker imajının alt katmanındayken (overlayfs) yeni paket yerine geçer: klasör rename'i orada EXDEV verir."""

    def test_overlay_alt_katman(self):
        # Ayrıcalıksız kullanıcı ad alanı kapalı ortamda (ör. GitHub Actions'ın AppArmor kısıtı) overlayfs bağlanamaz
        if not shutil.which("unshare") or subprocess.run(["unshare", "-rm", "true"], capture_output=True).returncode:
            self.skipTest("kullanıcı ad alanı yok")

        with TemporaryDirectory() as tmp:
            kok = Path(tmp)
            for ad in ("alt/paket", "ust", "is", "bir"):
                (kok / ad).mkdir(parents=True)

            (kok / "alt/paket/eski.min.js").write_text("eski")
            kod   = (
                "from Kekik.paket.derle import swap_dir; from pathlib import Path; b = Path('bir'); (b / '.paket.yeni').mkdir();"
                "(b / '.paket.yeni/yeni.min.js').write_text('yeni'); swap_dir(b / '.paket.yeni', b / 'paket', b / '.paket.eski');"
                "print(sorted(p.name for p in b.rglob('*')))"
            )
            # userxattr: ayrıcalıksız ad alanında trusted.* yazılamaz, onsuz alt katmandaki klasörün rmdir'i EIO verir
            komut = f"mount -t overlay overlay -o lowerdir=alt,upperdir=ust,workdir=is,userxattr bir || exit 77; {sys.executable} -c \"{kod}\""
            sonuc = subprocess.run(["unshare", "-rm", "sh", "-c", komut], cwd=kok, capture_output=True, text=True, env=os.environ | {"PYTHONPATH" : str(ROOT)})
            if sonuc.returncode == 77:
                self.skipTest("overlayfs bağlanamadı")

            self.assertEqual(sonuc.returncode, 0, sonuc.stderr)
            self.assertEqual(sonuc.stdout.strip(), "['paket', 'yeni.min.js']")


class OkunabilirByte(unittest.TestCase):
    def test_birimler(self):
        self.assertEqual(
            [okunabilir_byte(x) for x in (None, 0, 512, 1023, 1024, 52000, 141557760)],
            ["", "0 B", "512 B", "1023 B", "1.00 KB", "50.78 KB", "135.00 MB"],
        )


if __name__ == "__main__":
    unittest.main()
