# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.mcp günlüğü: araç hatası konsola bir kez yazılır, FastMCP'nin kendi yazıcısı yoktur. Uygulama `test_mcp`dekidir."""

from Kekik.api      import add_request_logging
from Kekik.konsol   import konsol
from tests.test_mcp import build, call
from contextlib     import redirect_stderr
from unittest.mock  import patch
import io, logging, unittest


class McpGunlugu(unittest.TestCase):
    def logged(self, server, name, arguments):
        """Araç çağrısının sonucu ve konsola yazılan olaylar; başka yazıcı (FastMCP'nin kendisi) standart hataya bir şey basmaz."""
        with patch.object(konsol, "log") as log, redirect_stderr(io.StringIO()) as stderr:
            result = call(server, name, arguments)
        self.assertEqual(stderr.getvalue(), "")
        return result.structured_content["http_status"], [row.args for row in log.call_args_list if len(row.args) > 1]

    def test_hata_gunlugu(self):
        # Beklenen ret yazılmaz; zaman aşımı ve beklenmeyen hata, düştüğü dosya ve satırla tek olaydır.
        _, server = build()
        for kod, status in {"yasak" : 403, "yogun" : 429, "yok" : 404}.items():
            self.assertEqual(self.logged(server, "urun_kod_get", {"kod" : kod}), (status, []))
        self.assertEqual(self.logged(server, "olmayan", {}), (404, []))
        self.assertEqual(self.logged(server, "urun_kod_get", {}), (422, []))
        for kod, status, title, error in (
            ("gec", 504, "MCP aracı zaman aşımına uğradı", "TimeoutError: kaynak 192.0.2.1"),
            ("patla", 500, "MCP aracı düştü", "RuntimeError: iç ayrıntı 192.0.2.1")
        ):
            durum, [(baslik, alanlar, duzey)] = self.logged(server, "urun_kod_get", {"kod" : kod})
            self.assertEqual((durum, baslik, alanlar["araç"], alanlar["hata"], duzey), (status, title, "urun_kod_get", error, "hata"))
            self.assertRegex(alanlar["iz"], r'test_mcp\.py", line \d+, in urun')

    def test_beklenmeyen_hata_metni_sizmaz(self):
        _, server = build()
        result = call(server, "urun_kod_get", {"kod" : "patla"})
        self.assertEqual(result.structured_content["code"], "INTERNAL")
        self.assertNotIn("192.0.2.1", str(result.content))

    def test_istek_gunluguyle_hata_yinelenmez(self):
        # İstek günlüğü olan uygulamada ucun hatasını o yazar, MCP katmanı eklemez. Yukarı bıraktığı RuntimeError'ı MCP katmanı yazar.
        app, server = build()
        add_request_logging(app, location=False)
        with patch("Kekik.api.istek.request_text", side_effect=lambda url, method, status, *_, **__: (url, status)):
            for kod, status, expected in (
                ("bakim", 503, [("MCP » /api/v1/urun/bakim", 503)]),
                ("gec", 504, ["İstek zaman aşımı", ("MCP » /api/v1/urun/gec", 504)]),
                ("kirik", 500, ["Beklenmeyen hata", ("MCP » /api/v1/urun/kirik", 500)]),
                ("patla", 500, ["MCP aracı düştü"])
            ):
                with patch.object(konsol, "log") as log, redirect_stderr(io.StringIO()) as stderr:
                    result = call(server, "urun_kod_get", {"kod" : kod})
                rows = [row.args[0] for row in log.call_args_list]
                self.assertEqual((result.structured_content["http_status"], rows, stderr.getvalue()), (status, expected, ""), kod)

    def test_catinin_uyarisi_konsola_gider(self):
        # Araç dışındaki uyarı ve hata kaybolmaz; bilgi satırı ve kök günlükçüye yayılma yoktur.
        with patch.object(konsol, "log") as log, redirect_stderr(io.StringIO()) as stderr, self.assertNoLogs():
            logger = logging.getLogger("fastmcp.server.auth")
            logger.info("bilgi")
            logger.warning("uyarı")
            logger.error("hata")
        self.assertEqual([(row.args[0], row.args[2]) for row in log.call_args_list], [("uyarı", "uyari"), ("hata", "hata")])
        self.assertEqual(stderr.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
