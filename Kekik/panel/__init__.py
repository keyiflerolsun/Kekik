# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Yönetim paneli kiti: token (koyu ve açık tema), kabuk ve temel bileşenler; CSS, JS ve Jinja makroları.

Kit veri çekmez ve adres seçmez: bağlantı, form ve uç ürünün verdiği parametredir. Ürün `STATIC`'i kendi seçtiği adrese bağlar,
`TEMPLATES`'i Jinja yükleyicisine ekler; betik ve CSS kiti `kekik-panel/...` ile içe aktarır, `Kekik.paket` derlemede bu adı
kitin klasörüne çözer. Bütün sınıflar ve CSS değişkenleri `kp-` öneklidir: kit ürünün kendi CSS'iyle aynı sayfada yaşar."""

from pathlib import Path

ROOT      = Path(__file__).parent
STATIC    = ROOT / "Static"
TEMPLATES = ROOT / "Templates"
ALIAS     = "kekik-panel"
