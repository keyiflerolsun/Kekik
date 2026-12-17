# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Derleme raporu: esbuild metafile'ından dosya başına kaynak ve çıktı boyu, azalma oranı ve son işlem; uçbirimde tablo, jsonl'de
tek olay."""

from rich.table            import Table
from rich.panel            import Panel
from rich                  import box
from Kekik.konsol          import konsol
from Kekik.okunabilir_byte import okunabilir_byte
from Kekik.konsol.gunluk   import BLUE, COMMENT, CYAN, GOLD, GREEN, ORANGE, PURPLE, RED, YELLOW
from pathlib               import Path
from .kaynak               import MINIFIED
import json


def shipped_rows(metafile: Path, folder: Path, steps: dict) -> list[dict]:
    """esbuild metafile'ından gönderilen her `.min` çıktısı için bir satır: kaynak boyu o çıktıya giren kaynakların toplamı, çıktı
    boyu son işlemden sonra diskteki dosya. Metafile'daki yol derlemenin geçici yerini gösterir; çıktının `folder`'a göre yolu
    `relative`'dedir."""
    meta = json.loads(metafile.read_text("utf-8"))
    rows = []
    for output in meta["outputs"].values():
        if not output["relative"].endswith(MINIFIED):
            continue
        path = folder / output["relative"]
        rows.append({
            "file"   : path,
            "source" : sum(meta["inputs"][source]["bytes"] for source in output["inputs"]),
            "size"   : path.stat().st_size,
            "steps"  : steps.get(path, []),
        })
    return sorted(rows, key=lambda row: str(row["file"]))


def relocate(metafile: Path, built: Path, final: Path):
    """Metafile çıktılarına gerçek yerlerine göre yol (`relative`) yazar: derleme geçici yerde (`built`) yapılır, sonra yerine (`final`)
    geçer. `built` klasörse çıktının ona göre yolu, dosyaysa (CSS) yalnız adı `final`'inkiyle değişir."""
    meta = json.loads(metafile.read_text("utf-8"))
    for key, output in meta["outputs"].items():
        path               = Path(key).resolve()
        output["relative"] = str(path.relative_to(built.resolve())) if built.is_dir() else (final.name if path == built.resolve() else path.name)
    metafile.write_text(json.dumps(meta), "utf-8")


def _pct_text(source: int, size: int, bold: bool = False) -> str:
    if source == 0:
        return f"[{COMMENT}]—[/]"

    pct    = (source - size) / source * 100
    prefix = "bold " if bold else ""

    if pct > 0:
        color = GREEN  # Azalma
    elif pct < 0:
        color = RED    # Boyut artışı
    else:
        color = YELLOW # Değişiklik yok

    return f"[{prefix}{color}]{pct:.1f}%[/]"


def report(rows: list[dict]):
    """Derleme raporu: uçbirimde ve konsol.log'da dosya başına satırlı tablo, jsonl'de tek "Paket raporu" olayı (dosyalar listesi)."""
    table = Table(
        title        = f"[bold {GOLD}]🔨 Asset Minification[/] :rocket:",
        box          = box.SIMPLE_HEAVY,
        show_header  = True,
        show_lines   = False,
        header_style = f"bold {PURPLE}",
        border_style = COMMENT,
        padding      = (0, 1),
        pad_edge     = False,
    )
    table.add_column("Tip",    no_wrap=True, width=3)
    table.add_column("Dosya",  style=BLUE, ratio=3, min_width=20, overflow="ellipsis")
    table.add_column("Kaynak", style=YELLOW,  justify="right", no_wrap=True)
    table.add_column("Çıktı",  style=ORANGE, justify="right", no_wrap=True)
    table.add_column("Azalma", justify="right", no_wrap=True)
    table.add_column("📝",     style=CYAN,    no_wrap=True)

    for row in rows:
        table.add_row(
            f"[{YELLOW}]JS[/]" if row["file"].suffix == ".js" else f"[{CYAN}]CSS[/]",
            str(row["file"]),
            okunabilir_byte(row["source"]),
            okunabilir_byte(row["size"]),
            _pct_text(row["source"], row["size"]),
            " + ".join(row["steps"]) or "📄",
        )

    source, size = sum(row["source"] for row in rows), sum(row["size"] for row in rows)
    table.add_row(
        "",
        "[bold]Toplam[/]",
        okunabilir_byte(source),
        okunabilir_byte(size),
        _pct_text(source, size, bold=True),
        "",
    )
    table.caption = f"[bold {GREEN}]✓ {len(rows)} dosya derlendi[/]"

    table.expand = False
    panel        = Panel(
        renderable   = table,
        box          = box.ROUNDED,
        title        = f"[bold {GOLD}]📦 Minification Raporu[/]",
        border_style = COMMENT,
        padding      = (0, 0),
        expand       = False,
    )
    files        = [
        {
            "tip"         : "JS" if row["file"].suffix == ".js" else "CSS",
            "dosya"       : str(row["file"]),
            "kaynak bayt" : row["source"],
            "çıktı bayt"  : row["size"],
            "son işlem"   : " + ".join(row["steps"]) or "—"
        }
        for row in rows
    ]
    konsol.log(
        "Paket raporu",
        {
            "dosya sayısı" : len(rows),
            "kaynak"       : okunabilir_byte(source),
            "çıktı"        : okunabilir_byte(size),
            "azalma"       : _pct_text(source, size),
            "dosyalar"     : files
        },
        prepared = panel
    )
