# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""SMTP ile e-posta gönderimi. Sunucu ve hesap bilgileri uygulamanın kendi ayarındadır; şablon (gövde) da uygulamanındır,
Kekik iletiyi kurar, gönderir, geçici hatada yeniden dener."""

from .postaci import Postaci, gecici
