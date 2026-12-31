# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from collections.abc      import Sequence
from email.headerregistry import Address
from email.message        import EmailMessage
from email.utils          import formatdate, make_msgid
from Kekik.konsol         import konsol
import aiosmtplib, asyncio


def gecici(hata: BaseException) -> bool:
    """Yeniden denemeye değer hata: 4xx yanıt, bağlantı kopması, ağ ya da zaman aşımı. 5xx (kimlik, alıcı reddi) kalıcıdır."""
    if isinstance(hata, aiosmtplib.SMTPResponseException):
        return 400 <= hata.code < 500

    if isinstance(hata, aiosmtplib.SMTPRecipientsRefused):
        return all(400 <= ret.code < 500 for ret in hata.recipients)

    return isinstance(hata, OSError)


def _adres(eposta: str, ad: str = "") -> Address:
    """Başlık adresi; birden çok adres ya da başlık ekleyebilecek karakter taşıyan değer reddedilir."""
    eposta = (eposta or "").strip()
    if any(karakter in eposta for karakter in "\r\n<>,;"):
        raise ValueError("Geçersiz e-posta adresi")

    adres = Address(display_name=" ".join((ad or "").split())[:80], addr_spec=eposta)
    if not adres.username or not adres.domain:
        raise ValueError("Geçersiz e-posta adresi")

    return adres


class Postaci:
    """Bir SMTP hesabından ileti gönderir. 465 doğrudan TLS, öteki portlar STARTTLS ile bağlanır. `gonderen` boşsa `kullanici`
    gönderen adrestir; `ad` gönderenin görünen adı, `yanitla` varsayılan yanıt adresidir. Kullanıcı ya da parola boşsa gönderim
    uyarıyla atlanır (yerel geliştirme)."""

    # Geçici hatada sırayla beklenen süreler (sn). Bekleyen deneme süreç içindedir: yeniden başlatmada kaybolur.
    YENIDEN = (2, 8)

    def __init__(
        self,
        host        : str,
        port        : int,
        kullanici   : str,
        parola      : str,
        gonderen    : str        = "",
        ad          : str        = "",
        yanitla     : str | None = None,
        zaman_asimi : float      = 15,
    ):
        self.host        = host
        self.port        = port
        self.kullanici   = kullanici
        self._parola     = parola
        self.gonderen    = gonderen or kullanici
        self.ad          = ad
        self.yanitla     = yanitla
        self.zaman_asimi = zaman_asimi

    def __repr__(self) -> str:
        return f"Postaci({self.kullanici}@{self.host}:{self.port})"

    def ileti(
        self,
        alici     : str,
        konu      : str,
        html      : str,
        metin     : str                              = "",
        alici_adi : str                              = "",
        yanitla   : str | None                       = None,
        gizli     : Sequence[str]                    = (),
        ekler     : Sequence[tuple[str, bytes, str]] = (),
    ) -> EmailMessage:
        """İletiyi kurar; geçersiz adres ya da satır sonu taşıyan başlık ValueError verir. Düz metin yoksa konu kullanılır:
        düz metin parçası olmayan ileti spam puanı alır."""
        gonderen               = _adres(self.gonderen, self.ad)
        ileti                  = EmailMessage()
        ileti["From"]          = gonderen
        ileti["To"]            = _adres(alici, alici_adi)
        ileti["Subject"]       = konu
        ileti["Date"]          = formatdate(localtime=True)
        ileti["Message-ID"]    = make_msgid(domain=gonderen.domain)
        if yanit := yanitla or self.yanitla:
            ileti["Reply-To"] = _adres(yanit)

        if gizli:
            # aiosmtplib Bcc'yi alıcı listesine alır, gönderirken başlıktan siler.
            ileti["Bcc"] = [_adres(adres) for adres in gizli]

        ileti.set_content(metin or konu)
        ileti.add_alternative(html, subtype="html")
        for dosya_adi, icerik, mime in ekler:
            ana, alt = mime.split("/", 1)
            ileti.add_attachment(icerik, maintype=ana, subtype=alt, filename=dosya_adi)

        return ileti

    async def gonder(
        self,
        alici     : str,
        konu      : str,
        html      : str,
        metin     : str                              = "",
        alici_adi : str                              = "",
        yanitla   : str | None                       = None,
        gizli     : Sequence[str]                    = (),
        ekler     : Sequence[tuple[str, bytes, str]] = (),
    ) -> bool:
        """İletiyi gönderir; gönderilemezse olayı yazar ve False döner (çağıranın akışı kesilmez). Geçici hatada YENIDEN
        süreleri beklenip yeniden denenir. `gizli` alıcılar başlıkta görünmez. `ekler` (dosya adı, içerik, MIME türü)
        üçlüleridir, ör. ("cv.pdf", veri, "application/pdf"). Günlüğe alıcı adresi yazılmaz: konu ve hata türü yeter."""
        if not self.kullanici or not self._parola:
            konsol.log("E-posta atlandı: SMTP yapılandırılmamış", {"konu" : konu}, "uyari")
            return False

        try:
            ileti = self.ileti(alici, konu, html, metin, alici_adi, yanitla, gizli, ekler)
            for bekle in (*self.YENIDEN, None):
                try:
                    await aiosmtplib.send(
                        ileti,
                        hostname  = self.host,
                        port      = self.port,
                        username  = self.kullanici,
                        password  = self._parola,
                        use_tls   = self.port == 465,
                        start_tls = self.port != 465,
                        timeout   = self.zaman_asimi,
                    )
                    break
                except Exception as hata:
                    if bekle is None or not gecici(hata):
                        raise

                    await asyncio.sleep(bekle)
        except Exception as hata:
            konsol.log("E-posta gönderilemedi", {"konu" : konu, "hata" : type(hata).__name__}, "hata")
            return False

        konsol.log("E-posta gönderildi", {"konu" : konu})

        return True
