# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Font Awesome alt kümesinin üretimi: kaynaklarda geçen simgelerin glifleri yerel yazı tipine (woff2), ad → glif eşlemesi CSS'e
yazılır. fontTools yalnız üretimde gerekir; denetim (`simge.eksik`) bu modülü yüklemez. Yeni simge eklenince:

    uv run --with "Kekik[http]" --with fonttools --with brotli python3 -c "from Kekik.panel.simge_uret import uret; uret(kaynaklar, css, font)"
"""

from fontTools.subset import Options, Subsetter
from fontTools.ttLib  import TTFont
from pathlib          import Path
from collections.abc  import Iterable
from ..http           import SyncHttpClient
from .simge           import SURUM, KAYNAK, kullanilan
import io, os, re


def _indir(yol: str) -> bytes:
    with SyncHttpClient("Kekik") as http:
        yanit = http.get(f"{KAYNAK}/{yol}")

    yanit.raise_for_status()

    return yanit.content


def uret(kaynaklar: Iterable[Path], css: Path, font: Path) -> list[str]:
    "Alt kümeyi üretir; yazılan simge adlarını döner. Font Awesome Free'de olmayan ad ValueError."
    css, font = Path(css), Path(font)
    adlar     = kullanilan(kaynaklar)
    tablo     = _indir("css/fontawesome.min.css").decode()
    kod       = {}
    for ad in adlar:
        # Kod çoğunlukla onaltılık kaçıştır (f067); ASCII'deki glif karakterin kendisiyle yazılır (fa-plus +, fa-0 0)
        m = re.search(rf"(?:^|[,}}])\.{re.escape(ad)}(?:,[^{{]*)?\{{--fa:\"(?:\\([0-9a-f]+)|\\?(.))\"", tablo)
        if not m:
            raise ValueError(f"{ad}: Font Awesome {SURUM} solid'de yok")

        kod[ad] = m[1] or f"{ord(m[2]):x}"

    # Kayıt anı yazı tipine yazılmaz: aynı girdi aynı baytı verir
    yazi = TTFont(io.BytesIO(_indir("webfonts/fa-solid-900.woff2")), recalcTimestamp=False)
    sec  = Options()
    sec.flavor, sec.layout_features, sec.name_IDs = "woff2", [], ["*"]
    alt = Subsetter(options=sec)
    alt.populate(unicodes=[int(k, 16) for k in kod.values()])
    alt.subset(yazi)
    yazi.flavor = "woff2"
    yazi.save(font)

    url      = Path(os.path.relpath(font, css.parent)).as_posix()
    satirlar = "\n".join(f".{ad} {{ --fa: \"\\{k}\"; }}" for ad, k in kod.items())
    css.write_text(f"""/* Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır. */

/* Font Awesome Free {SURUM} solid (simgeler CC BY 4.0, yazı tipi SIL OFL 1.1), yalnız panelin kullandığı glifler.
   Bu dosya Kekik.panel.simge_uret'in çıktısıdır: elle değiştirilmez, yeni simgede üretim yeniden koşar. */
@font-face {{
    font-family: "Font Awesome 7 Free"; font-style: normal; font-weight: 900; font-display: block;
    src: url("{url}") format("woff2");
}}
.fa-solid {{
    display: inline-block; width: 1.25em; font: normal 900 1em/1 "Font Awesome 7 Free"; text-align: center;
    -webkit-font-smoothing: antialiased; -moz-osx-font-smoothing: grayscale; font-synthesis: none; text-rendering: auto;
}}
.fa-solid::before {{ content: var(--fa); content: var(--fa) / ""; }}
{satirlar}
""")

    return adlar
