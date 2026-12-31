# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Yönetim paneli kiti: token (koyu ve açık tema), kabuk ve temel bileşenler; CSS, JS ve Jinja makroları.

Kit veri çekmez ve adres seçmez: bağlantı, form ve uç ürünün verdiği parametredir. Ürün `STATIC`'i kendi seçtiği adrese bağlar,
`TEMPLATES`'i Jinja yükleyicisine ekler; betik ve CSS kiti `kekik-panel/...` ile içe aktarır, `Kekik.paket` derlemede bu adı
kitin klasörüne çözer. Bütün sınıflar ve CSS değişkenleri `kp-` öneklidir: kit ürünün kendi CSS'iyle aynı sayfada yaşar."""

from datetime import datetime, timedelta, timezone
from pathlib  import Path

ROOT      = Path(__file__).parent
STATIC    = ROOT / "Static"
TEMPLATES = ROOT / "Templates"
ALIAS     = "kekik-panel"

# Türkiye 2016'dan beri yaz saatine geçmez: sabit fark, sistemde saat dilimi verisi aranmaz
_ISTANBUL = timezone(timedelta(hours=3))
_GUNLER   = ("Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar")
_AYLAR    = ("Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık")


def sunucu_ani(an: datetime | None = None) -> dict:
    """Alt çubuğun sunucuda yazılan saati (`alt_bolmeler(an=sunucu_ani())`): ilk çizimde tarih ve saat doludur, betik `unix`in üstüne
    sayar. Yazım alt.js'inkiyle aynıdır. `an` verilmezse şimdi."""
    an    = an or datetime.now(timezone.utc)
    yerel = an.astimezone(_ISTANBUL)

    return {
        "unix"  : an.timestamp(),
        "tarih" : f"{_GUNLER[yerel.weekday()]}, {yerel.day} {_AYLAR[yerel.month - 1]} {yerel.year}",
        "saat"  : f"{yerel:%H:%M:%S}"
    }
