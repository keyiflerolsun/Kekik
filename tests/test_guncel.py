# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.guncel: yerel sahte paket indeksiyle (ağsız). İndeks yeni sürümü göstermeden "güncel", gösterince yeni sürüm; sürüm verilmiş
bağımlılık denetlenmez. uv yoksa atlanır."""

from Kekik.guncel  import stale, unversioned
from http.server   import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools     import partial
from pathlib       import Path
from tempfile      import TemporaryDirectory
from unittest.mock import patch
import base64, hashlib, os, shutil, subprocess, threading, unittest, zipfile


def wheel(folder: Path, name: str, version: str):
    info   = f"{name}-{version}.dist-info"
    files  = {
        f"{name}/__init__.py" : "",
        f"{info}/METADATA"    : f"Metadata-Version: 2.1\nName: {name}\nVersion: {version}\n",
        f"{info}/WHEEL"       : "Wheel-Version: 1.0\nGenerator: test\nRoot-Is-Purelib: true\nTag: py3-none-any\n",
    }
    record = []
    with zipfile.ZipFile(folder / f"{name}-{version}-py3-none-any.whl", "w") as archive:
        for path, text in files.items():
            archive.writestr(path, text)
            digest = base64.urlsafe_b64encode(hashlib.sha256(text.encode()).digest()).rstrip(b"=").decode()
            record.append(f"{path},sha256={digest},{len(text)}")

        archive.writestr(f"{info}/RECORD", "\n".join([*record, f"{info}/RECORD,,"]) + "\n")


def publish(folder: Path, name: str, versions: list[str]):
    """İndeksin gösterdiği sürümler: dosya yerinde olsa da listede olmayan sürüm uv için yoktur."""
    links = "".join(f'<a href="{name}-{version}-py3-none-any.whl">{version}</a>\n' for version in versions)
    (folder / name / "index.html").write_text(links, "utf-8")


@unittest.skipUnless(shutil.which("uv"), "uv yok")
class Guncel(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(TemporaryDirectory()))
        index     = self.root / "simple"
        for name, versions in {"ornekpaket" : ["5.0.0", "5.0.1"], "sabitpaket" : ["1.0.0", "2.0.0"]}.items():
            (index / name).mkdir(parents=True)
            for version in versions:
                wheel(index / name, name, version)

        publish(index, "ornekpaket", ["5.0.0"])
        publish(index, "sabitpaket", ["1.0.0", "2.0.0"])

        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(SimpleHTTPRequestHandler, directory=self.root))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        url = f"http://127.0.0.1:{server.server_port}/simple"
        self.enterContext(patch.dict(os.environ, {"UV_INDEX_URL" : url, "UV_DEFAULT_INDEX" : url, "UV_CACHE_DIR" : str(self.root / "cache")}))

        self.python = str(self.root / "venv" / "bin" / "python")
        subprocess.run(["uv", "venv", "-q", str(self.root / "venv")], check=True)
        subprocess.run(["uv", "pip", "install", "-q", "--python", self.python, "ornekpaket", "sabitpaket==1.0.0"], check=True)

        self.pyproject = self.root / "pyproject.toml"
        self.pyproject.write_text('[project]\nname = "p"\nversion = "0"\ndependencies = ["ornekpaket[ek]", "sabitpaket==1.0.0"]\n', "utf-8")

    def test_surumsuz_adlar(self):
        self.assertEqual(unversioned(self.pyproject), ["ornekpaket"])

    def test_indeks_gostermeden_guncel(self):
        self.assertEqual(stale(self.pyproject, self.python), [])

    def test_indeks_gosterince_yeni_surum(self):
        self.assertEqual(stale(self.pyproject, self.python), [])
        publish(self.root / "simple", "ornekpaket", ["5.0.0", "5.0.1"])
        # İlk sorgu eski indeksi gördü; ikincisi önbellekten değil indeksten okur.
        self.assertEqual(stale(self.pyproject, self.python), ["ornekpaket==5.0.1"])

    def test_indeks_yoksa_hata(self):
        with patch.dict(os.environ, {"UV_INDEX_URL" : "http://127.0.0.1:9/simple", "UV_DEFAULT_INDEX" : "http://127.0.0.1:9/simple"}):
            with self.assertRaises(RuntimeError):
                stale(self.pyproject, self.python)


if __name__ == "__main__":
    unittest.main()
