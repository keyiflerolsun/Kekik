# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Domain2IP ve dosya_indir: yanıtlar sahte taşımadan gelir, ağa çıkılmaz."""

from Kekik             import dosya_indir as modul
from Kekik.Domain2IP   import Domain2IP
from Kekik.dosya_indir import dosya_indir
from pathlib           import Path
from tempfile          import TemporaryDirectory
from unittest          import TestCase, main
from unittest.mock     import patch
import httpx

KAYITLAR = {"Answer" : [
    {"type" : 5, "data" : "a.ornek.com."},
    {"type" : 1, "data" : "10.0.0.9"},
    {"type" : 1, "data" : "10.0.0.1"},
    {"type" : 1, "data" : "10.9.0.1"}
]}


class DomainTesti(TestCase):
    def _bilgi(self, yanit: httpx.Response) -> dict:
        sorgu        = Domain2IP("ornek.com")
        sorgu.oturum = httpx.Client(transport=httpx.MockTransport(lambda istek: yanit))
        return sorgu.bilgi

    def test_bilgi(self):
        self.assertEqual(
            self._bilgi(httpx.Response(200, json=KAYITLAR)),
            {"domain" : "ornek.com", "ipler" : ["10.0.0.1", "10.0.0.9", "10.9.0.1"], "subnetler" : ["10.0.0.0/28"]}
        )

    def test_cozulemeyen_ad(self):
        for yanit in (httpx.Response(200, json={"Status" : 3}), httpx.Response(503), httpx.Response(200, text="bozuk")):
            self.assertEqual(self._bilgi(yanit), {"domain" : "ornek.com", "ipler" : None, "subnetler" : None})


class IndirmeTesti(TestCase):
    def setUp(self):
        klasor = TemporaryDirectory()
        self.addCleanup(klasor.cleanup)
        self.klasor = Path(klasor.name)

    def _indir(self, yanit: httpx.Response, ad: str) -> str | None:
        istemci = httpx.Client(transport=httpx.MockTransport(lambda istek: yanit))
        with patch.object(modul, "stream", istemci.stream):
            return dosya_indir("https://ornek.com/veri%20a.zip?x=1", str(self.klasor / ad))

    def test_uzanti_adresten_gelir(self):
        yol = self._indir(httpx.Response(200, content=b"veri", headers={"Content-Type" : "application/zip"}), "ad")
        self.assertEqual((yol, Path(yol).read_bytes()), (str(self.klasor / "ad.zip"), b"veri"))

    def test_dusen_indirme_eski_dosyayi_bozmaz(self):
        (self.klasor / "ad.zip").write_bytes(b"eski")
        for yanit in (httpx.Response(404), httpx.Response(200, html="<p>sayfa</p>")):
            self.assertIsNone(self._indir(yanit, "ad.zip"))
        self.assertEqual([(yol.name, yol.read_bytes()) for yol in self.klasor.iterdir()], [("ad.zip", b"eski")])


if __name__ == "__main__":
    main()
