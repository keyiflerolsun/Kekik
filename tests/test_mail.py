# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.mail: ileti başlıkları, gövde ve ekler, bağlantı türü, geçici hatada yeniden deneme, kalıcı hatada False."""

from unittest      import IsolatedAsyncioTestCase, main
from unittest.mock import AsyncMock, patch
from Kekik.mail    import Postaci, gecici
import aiosmtplib

P587 = Postaci("smtp.ornek.com", 587, "bilgi@ornek.com", "gizli", ad="Örnek", yanitla="iletisim@ornek.com")
P465 = Postaci("smtp.ornek.com", 465, "kullanici@ornek.com", "gizli", gonderen="bilgi@ornek.com")


class Mail(IsolatedAsyncioTestCase):
    async def gonder(self, postaci, *args, yan_etki=None, **kwargs):
        with patch("Kekik.mail.postaci.aiosmtplib.send", new=AsyncMock(side_effect=yan_etki)) as send, \
             patch("Kekik.mail.postaci.asyncio.sleep", new=AsyncMock()) as uyku:
            sonuc = await postaci.gonder(*args, **kwargs)

        return sonuc, send, uyku

    async def test_ileti_465(self):
        sonuc, send, _ = await self.gonder(P465, "a@b.com", "Konu", "<p>Merhaba</p>", alici_adi="  Ali \n Veli ")
        self.assertTrue(sonuc)
        ileti, ayar = send.call_args.args[0], send.call_args.kwargs
        self.assertEqual(ileti["From"], "bilgi@ornek.com")
        self.assertEqual(ileti["To"], "Ali Veli <a@b.com>")
        self.assertIsNone(ileti["Reply-To"])
        self.assertTrue(ileti["Date"] and ileti["Message-ID"].endswith("@ornek.com>"))
        self.assertEqual(ileti.get_body(("plain",)).get_content().strip(), "Konu")
        self.assertIn("<p>Merhaba</p>", ileti.get_body(("html",)).get_content())
        self.assertEqual((ayar["use_tls"], ayar["start_tls"], ayar["timeout"]), (True, False, 15))
        self.assertEqual((ayar["username"], ayar["password"]), ("kullanici@ornek.com", "gizli"))

    async def test_ileti_587_gizli_ek(self):
        sonuc, send, _ = await self.gonder(
            P587, "a@b.com", "Başvuru", "<p>x</p>", metin="x", gizli=["izleme@crm.com"],
            ekler = [("cv.pdf", b"%PDF", "application/pdf"), ("cv.docx", b"PK", "application/vnd.openxmlformats-officedocument.wordprocessingml.document")],
        )
        self.assertTrue(sonuc)
        ileti, ayar = send.call_args.args[0], send.call_args.kwargs
        self.assertEqual(ileti["From"], "Örnek <bilgi@ornek.com>")
        self.assertEqual(ileti["Reply-To"], "iletisim@ornek.com")
        self.assertEqual(ileti["Bcc"], "izleme@crm.com")
        self.assertEqual((ayar["use_tls"], ayar["start_tls"]), (False, True))
        self.assertEqual(ileti.get_body(("plain",)).get_content().strip(), "x")
        ekler = {ek.get_filename() : (ek.get_content_type(), ek.get_content()) for ek in ileti.iter_attachments()}
        self.assertEqual(ekler["cv.pdf"], ("application/pdf", b"%PDF"))
        self.assertEqual(len(ekler), 2)

    async def test_gecersiz_adres_false(self):
        for kotu in ("a@b.com\r\nBcc: x@y.com", "a@b.com, c@d.com", "adres-degil", ""):
            sonuc, send, _ = await self.gonder(P587, kotu, "Konu", "<p>x</p>")
            self.assertFalse(sonuc, kotu)
            send.assert_not_called()

        sonuc, send, _ = await self.gonder(P587, "a@b.com", "Konu", "<p>x</p>", yanitla="c@d.com\nBcc: x@y.com")
        self.assertFalse(sonuc)
        send.assert_not_called()

    async def test_gecici_hata_yeniden(self):
        kopma   = aiosmtplib.SMTPServerDisconnected("koptu")
        sonuc, send, uyku = await self.gonder(P587, "a@b.com", "Konu", "<p>x</p>", yan_etki=[kopma, aiosmtplib.SMTPResponseException(421, "meşgul"), None])
        self.assertTrue(sonuc)
        self.assertEqual(send.await_count, 3)
        self.assertEqual([c.args[0] for c in uyku.await_args_list], [2, 8])

    async def test_gecici_hata_tukenir(self):
        sonuc, send, _ = await self.gonder(P587, "a@b.com", "Konu", "<p>x</p>", yan_etki=OSError("ağ"))
        self.assertFalse(sonuc)
        self.assertEqual(send.await_count, 3)

    async def test_kalici_hata_denemez(self):
        sonuc, send, uyku = await self.gonder(P587, "a@b.com", "Konu", "<p>x</p>", yan_etki=aiosmtplib.SMTPAuthenticationError(535, "kimlik"))
        self.assertFalse(sonuc)
        self.assertEqual(send.await_count, 1)
        uyku.assert_not_called()

    async def test_yapilandirilmamis_atlar(self):
        sonuc, send, _ = await self.gonder(Postaci("smtp.ornek.com", 587, "", ""), "a@b.com", "Konu", "<p>x</p>")
        self.assertFalse(sonuc)
        send.assert_not_called()

    def test_gecici(self):
        self.assertTrue(gecici(aiosmtplib.SMTPReadTimeoutError("zaman")))
        self.assertTrue(gecici(aiosmtplib.SMTPRecipientsRefused([aiosmtplib.SMTPRecipientRefused(450, "dolu", "a@b.com")])))
        self.assertFalse(gecici(aiosmtplib.SMTPRecipientsRefused([aiosmtplib.SMTPRecipientRefused(550, "yok", "a@b.com")])))
        self.assertFalse(gecici(aiosmtplib.SMTPDataError(554, "spam")))
        self.assertFalse(gecici(ValueError("adres")))

    def test_repr_parola_yok(self):
        self.assertNotIn("gizli", repr(P587))


if __name__ == "__main__":
    main()
