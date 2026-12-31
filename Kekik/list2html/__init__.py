# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Sözlük listesinden tek dosyalık HTML tablo: panel kitinin görünümü, arama, sıralama, sayfalama, CSV ve baskı.

Stil, yazı tipi ve betik sayfanın içindedir: dosya sohbette ya da ekte açılır, dışarıdan hiçbir şey indirmez."""

from base64       import b64encode
from functools    import cache
from jinja2       import Environment, FileSystemLoader
from markupsafe   import Markup
from pathlib      import Path
from Kekik.konsol import thousands
from Kekik.panel  import STATIC, TEMPLATES, sunucu_ani
import re

ROOT   = Path(__file__).parent
# Kitin bu sayfada kullanılan parçaları, panel.css'teki sırayla
STYLES = ("tokens", "temel", "kabuk", "dugme", "kart", "tablo", "form", "duyarli")

# Boş hücre: telefonda etiketin altı boş kalmaz
EMPTY  = "—"


def _data_uri(path: Path, kind: str) -> str:
    return f"data:{kind};base64,{b64encode(path.read_bytes()).decode('ascii')}"


@cache
def _assets() -> dict[str, Markup | str]:
    css = "\n".join(path.read_text("utf-8") for path in (*(STATIC / "CSS" / f"{name}.css" for name in STYLES), ROOT / "sayfa.css"))
    css = re.sub(r"/\*.*?\*/\s*", "", css, flags=re.DOTALL)
    css = re.sub(r'url\("\.\./Fonts/([^"]+)"\)', lambda match: f'url("{_data_uri(STATIC / "Fonts" / match[1], "font/woff2")}")', css)

    return {"css" : Markup(css), "js" : Markup((ROOT / "sayfa.js").read_text("utf-8")), "logo" : _data_uri(STATIC / "Images" / "dal.svg", "image/svg+xml")}


@cache
def _template():
    return Environment(autoescape=True, loader=FileSystemLoader([ROOT, TEMPLATES])).get_template("sayfa.html.j2")


def _is_number(value) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def list2html(title: str, tablo_veri: list[dict], aciklama: str = "") -> str:
    """`title` sekmenin adı, `aciklama` sayfanın başlığıdır (verilmezse `title`). Sütunlar bütün kayıtların anahtarlarıdır; değerlerinin
    hepsi sayı olan sütun sağa yaslanır."""
    names   = list(dict.fromkeys(name for row in tablo_veri for name in row))
    numeric = {name for name in names if all(_is_number(row[name]) for row in tablo_veri if row.get(name) is not None)}
    cells   = [
        [EMPTY if (value := row.get(name)) in (None, "") else thousands(value) if name in numeric else str(value) for name in names]
        for row in tablo_veri
    ]

    return _template().render(
        title   = title,
        heading = aciklama or title,
        columns = [{"ad" : name, "sayi" : name in numeric} for name in names],
        rows    = cells,
        total   = thousands(len(cells)),
        now     = sunucu_ani(),
        **_assets()
    )
