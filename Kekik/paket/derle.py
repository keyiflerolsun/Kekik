# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from rich.table            import Table
from rich.panel            import Panel
from rich                  import box
from Kekik.konsol          import konsol
from Kekik.okunabilir_byte import okunabilir_byte
from Kekik.panel           import ALIAS, STATIC
from Kekik.konsol.gunluk   import BLUE, COMMENT, CYAN, GOLD, GREEN, ORANGE, PURPLE, RED, YELLOW
from pathlib               import Path
from tempfile              import TemporaryDirectory
from .strings              import obfuscate_strings
import json, re, subprocess, shutil

# ═══════════════════════════════════════════════════════════════════════════
# esbuild tabanlı minify & bundle
# JS  : gerçek ESM bundling, ortak parçalara bölme + identifier mangling
# CSS : @import inline + minify
# Node/npm gerekmez — esbuild statik Go binary'si (PATH'te olmalı).
# Kaynak kökün (Public/ ya da Web/) altında her aile <Aile>/Static/{JS,CSS} düzenindedir.
# ═══════════════════════════════════════════════════════════════════════════

ESBUILD  = shutil.which("esbuild") or "esbuild"
# Aile başına sayfa betiklerinin klasörü (<Aile>/Static/JS/paket).
PACKAGE  = "paket"
# Derlenmeyen ve silinmeyen hazır kütüphaneler.
VENDOR   = "vendor"
MINIFIED = (".min.js", ".min.css")
# JS'te göreli içe aktarma: `import … from "./x.js"`, `export … from`, yan etkili `import "./x.js"`, dinamik `import("./x.js")`.
JS_IMPORT  = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)["'](\.{1,2}/[^"']+)["']""")
# CSS'te göreli yol `./` olmadan da yazılır (`@import url('modules/x.css')`); adres ve kök yolu (http, //, /) dış kaynaktır.
CSS_IMPORT = re.compile(r"""@import\s+(?:url\(\s*["']?|["'])(?!https?:|//|/|data:)([^"')\s;]+)""")
# Panel kiti (Kekik.panel) her derlemede `kekik-panel/...` adıyla içe aktarılır: ürün kitin kurulu yolunu bilmez. package.json
# "imports" (#ad) CSS @import'ta çözülmüyor (esbuild 0.28.2), takma ad ikisinde de çözülür.
PANEL = f"--alias:{ALIAS}={STATIC}"
# esbuild'in içerik özetli yazı tipi adı (--asset-names=[name]-[hash]).
FONT  = re.compile(r".+-[A-Z0-9]{8}\.woff2$")


def default_root() -> Path:
    """Kaynak kök: Web/ varsa o, yoksa Public/."""
    return Path("Web" if Path("Web").is_dir() else "Public")


def _esbuild(args: list[str]) -> tuple[bool, str]:
    try:
        result = subprocess.run([ESBUILD, *args], capture_output=True, text=True, timeout=60)
        return result.returncode == 0, (result.stderr or result.stdout).strip()
    except FileNotFoundError:
        return False, "esbuild bulunamadı (PATH'e kurulu değil)"
    except Exception as e:
        return False, str(e)


def sources(folder: Path, suffix: str) -> list[Path]:
    """Klasörün derlenecek kaynakları: `.min` çıktılar, paket klasörü ve vendor dışında."""
    if not folder.is_dir():
        return []
    return sorted(
        path for path in folder.rglob(f"*{suffix}")
        if not path.name.endswith(MINIFIED) and not {PACKAGE, VENDOR} & set(path.relative_to(folder).parts[:-1])
    )


def local_imports(path: Path, pattern: re.Pattern) -> set[Path]:
    """Kaynağın göreli içe aktardığı dosyalar. `.min` dosyaya içe aktarma hatadır: esbuild önceki derlemenin çıktısını paketlerdi."""
    targets = set()
    for name in pattern.findall(path.read_text("utf-8")):
        if name.endswith(MINIFIED):
            raise RuntimeError(f"{path}: derlenmiş dosya içe aktarılıyor ({name}); kaynağı (.js/.css) içe aktarın")
        targets.add((path.parent / name).resolve())
    return targets


def entries(files: list[Path], pattern: re.Pattern) -> list[Path]:
    """Giriş: başka hiçbir kaynağın içe aktarmadığı kaynak. Sayfanın yüklediği dosya budur; içe aktarılan modül paketin içine girer."""
    imported = set().union(*(local_imports(path, pattern) for path in files))
    return [path for path in files if path.resolve() not in imported]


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


def bundle_css(css_file: Path, metafile: Path) -> tuple[Path, set[Path]]:
    """Giriş CSS'i yanına: yerel @import'u varsa `<ad>.bundle.min.css`, yoksa `<ad>.min.css`. Önce geçici adla yazılır, sonra yerine
    geçer: süren istek yarım dosya almaz. Paketsiz CSS sayfayı biçimsiz bırakır: başarısızlık istisnadır. Dönüş: paket ve yanına
    kopyalanan yazı tipleri."""
    suffix   = ".bundle.min.css" if CSS_IMPORT.search(css_file.read_text("utf-8")) else ".min.css"
    out_path = css_file.with_name(f"{css_file.stem}{suffix}")
    fresh    = out_path.with_name(f".{out_path.name}.yeni")
    ok, err  = _esbuild([
        str(css_file),
        "--bundle",
        "--minify",
        "--loader:.css=css",
        PANEL,
        # Yazı tipi (url) paketin yanına içerik özetli adla kopyalanır (Inter-ABCD1234.woff2).
        "--loader:.woff2=file",
        "--asset-names=[name]-[hash]",
        f"--outfile={fresh}",
        f"--metafile={metafile}"
    ])
    if not ok:
        fresh.unlink(missing_ok=True)
        konsol.log("CSS paketi derlenemedi", {"dosya" : str(css_file), "hata" : err}, "hata")
        raise RuntimeError(f"CSS paketi derlenemedi: {css_file}: {err}")
    fresh.replace(out_path)
    relocate(metafile, fresh, out_path)
    fonts = {
        out_path.parent / output["relative"]
        for output in json.loads(metafile.read_text("utf-8"))["outputs"].values()
        if output["relative"].endswith(".woff2")
    }
    konsol.log("CSS paketi", {"dosya" : str(out_path)})
    return out_path, fonts


def post_process(path: Path) -> list[str]:
    """Dizgi gizleme; rapor için metni gerçekten değiştiren adımın adı."""
    text   = path.read_text("utf-8")
    hidden = obfuscate_strings(text)
    path.write_text(hidden, "utf-8")
    return ["⛓"] if hidden != text else []


def module_preloads(meta: dict) -> dict:
    """Modül girişi başına ortak parçalar (statik import'un kapanışı; dinamik import tembel kalır): sayfa `<head>`'inde modulepreload
    olur. Parçalar girişin import'u çözülünce istenir; ana iş parçacığı meşgulken zincir uzar."""
    outputs = {Path(path).name : output for path, output in meta["outputs"].items() if path.endswith(".js")}
    def closure(name, seen):
        for item in outputs[name].get("imports", ()):
            chunk = Path(item["path"]).name
            if item["kind"] == "import-statement" and chunk not in seen:
                seen.append(chunk)
                closure(chunk, seen)
        return seen
    return {name : closure(name, []) for name, output in outputs.items() if output.get("entryPoint")}


def bundle_js(pages: list[Path], out_dir: Path, metafile: Path, outbase: Path | None = None, classic: Path | None = None, preloads: str | None = None) -> dict:
    """Sayfa betikleri `out_dir`'e: giriş `<ad>.min.js` (`outbase` verilirse ona göre yoluyla), ortak modüller `ortak-<özet>.min.js`;
    sayfada her modülün tek örneği olur. `classic`: ilk çizimden önce koşması gereken (modül olamayan) betik, aynı klasöre IIFE. Son
    işlem (dizgi gizleme) her çıktıda ayrı koşar; modül adları gizlenmez. Derleme yanındaki geçici klasöre yazılır (aynı dosya sistemi),
    yalnız tamamı başarılıysa eski klasörün yerine geçer: yarım derleme sayfayı betiksiz bırakmaz, önceki paket yerinde kalır.
    Başarısızlık istisnadır; yarıda kesilmiş derlemenin geçici klasörleri sonraki derlemenin başında silinir. `preloads` verilirse
    giriş → ortak parça listesi o adla klasöre yazılır. Dönüş: çıktı yolu → son işlem adımları."""
    fresh, stale = out_dir.with_name(f".{out_dir.name}.yeni"), out_dir.with_name(f".{out_dir.name}.eski")
    for leftover in (fresh, stale):
        shutil.rmtree(leftover, ignore_errors=True)
    ok, err = _esbuild([
        *map(str, pages),
        "--bundle",
        "--minify",
        "--splitting",
        "--format=esm",
        PANEL,
        f"--outdir={fresh}",
        *([f"--outbase={outbase}", "--entry-names=[dir]/[name].min"] if outbase else ["--entry-names=[name].min"]),
        "--chunk-names=ortak-[hash].min",
        f"--metafile={metafile}"
    ])
    modules = json.loads(metafile.read_text("utf-8")) if ok else {}
    if ok and classic:
        classic_meta = metafile.with_name(f"{metafile.stem}.klasik.json")
        ok, err      = _esbuild([
            str(classic),
            "--bundle",
            "--minify",
            "--format=iife",
            PANEL,
            f"--outfile={fresh / classic.stem}.min.js",
            f"--metafile={classic_meta}"
        ])
        if ok:
            extra = json.loads(classic_meta.read_text("utf-8"))
            metafile.write_text(json.dumps({key : modules[key] | extra[key] for key in ("inputs", "outputs")}), "utf-8")
    if not ok:
        shutil.rmtree(fresh, ignore_errors=True)
        konsol.log("JS paketi derlenemedi, önceki paket yerinde", {"klasör" : str(out_dir), "hata" : err}, "hata")
        raise RuntimeError(f"JS paketi derlenemedi: {out_dir}: {err}")
    relocate(metafile, fresh, out_dir)
    steps = {out_dir / path.relative_to(fresh) : post_process(path) for path in sorted(fresh.rglob("*.min.js"))}
    if preloads:
        (fresh / preloads).write_text(json.dumps(module_preloads(modules)), "utf-8")
    if out_dir.exists():
        out_dir.rename(stale)
    fresh.rename(out_dir)
    shutil.rmtree(stale, ignore_errors=True)
    konsol.log("JS paketi", {"klasör" : str(out_dir), "dosya sayısı" : len(steps)})
    return steps


def remove_stale(root: Path, keep: set[Path]) -> list[Path]:
    """Bu derlemenin üretmediği `.min.js`/`.min.css`'ler ve özetli yazı tipleri silinir: eski çıktılar statik sunucudan bayat kod
    olarak dönmeye devam ederdi. `vendor/` hazır kütüphanedir, derlenmez ve silinmez."""
    stale = [
        path for path in root.glob("*/Static/**/*")
        if (path.name.endswith(MINIFIED) or FONT.match(path.name)) and VENDOR not in path.parts and path not in keep and path.is_file()
    ]
    for path in stale:
        path.unlink()
    return stale


def write_version(version_file: Path, files: list[Path]) -> int:
    """Çıktıların en yeni değişim zamanı; dosyaya bütün olarak yazılır (geçici dosya + yer değiştirme): açılan işçi yarım dosya görmez."""
    version = int(max((file.stat().st_mtime for file in files), default=0))
    fresh   = version_file.with_name(f".{version_file.name}.yeni")
    fresh.write_text(str(version), "utf-8")
    fresh.replace(version_file)
    return version


def build_assets(
    root          : Path | None = None,
    js_entries    : list[str] | None = None,
    js_out        : str | None = None,
    classic_entry : str | None = None,
    preloads      : str | None = None,
    version_file  : str | None = None,
    shipped       : list[str] | None = None,
) -> list[dict]:
    """Kaynak kökü derler. Yollar (`js_entries`, `js_out`, `classic_entry`, `version_file`, `shipped`) köke göredir.

    - `js_entries` yoksa her ailenin girişleri import grafiğinden çıkar, çıktı `<Aile>/Static/JS/paket/<yol>/<ad>.min.js`. Liste
      verilirse bütün girişler tek derlemede `js_out`'a (`<ad>.min.js`) iner; `classic_entry` ve `preloads` bu kipte geçerlidir.
    - CSS girişi: hiçbir CSS'in @import etmediği kaynak.
    - Sürüm (`?v=`) `version_file`'a (varsayılan `paket.surum`) yazılır: `shipped` verilirse o dosya ve klasörlerin, verilmezse bütün
      çıktıların en yeni değişim zamanı. Bütün çıktılar yerine geçtikten sonra yazılır; işçi açılışta okur (asset_version).
    Dönüş: rapor satırları."""
    root = Path(root) if root else default_root()
    if (classic_entry or preloads) and not js_entries:
        raise ValueError("classic_entry ve preloads yalnız js_entries listesiyle kullanılır")
    if js_entries and not js_out:
        raise ValueError("js_entries verilince js_out gerekir")
    rows, keep = [], set()
    with TemporaryDirectory() as meta_dir:
        meta_dir = Path(meta_dir)
        for index, static in enumerate(sorted(root.glob("*/Static"))):
            for css_file in entries(sources(static / "CSS", ".css"), CSS_IMPORT):
                metafile          = meta_dir / f"{index}-{css_file.stem}.css.json"
                out_path, fonts   = bundle_css(css_file, metafile)
                rows             += shipped_rows(metafile, out_path.parent, {})
                keep             |= fonts
            if not js_entries and (pages := entries(sources(static / "JS", ".js"), JS_IMPORT)):
                metafile = meta_dir / f"{index}.js.json"
                out_dir  = static / "JS" / PACKAGE
                rows    += shipped_rows(metafile, out_dir, bundle_js(pages, out_dir, metafile, outbase=static / "JS"))
        if js_entries:
            pages = [root / entry for entry in js_entries]
            for page in pages:
                local_imports(page, JS_IMPORT)
            metafile = meta_dir / "paket.json"
            out_dir  = root / js_out
            rows    += shipped_rows(
                metafile,
                out_dir,
                bundle_js(pages, out_dir, metafile, classic=root / classic_entry if classic_entry else None, preloads=preloads)
            )
    for path in remove_stale(root, keep | {row["file"] for row in rows}):
        konsol.log("Bayat çıktı silindi", {"dosya" : str(path)}, "uyari")
    report(rows)
    if shipped:
        files = [file for path in (root / item for item in shipped) for file in (path.iterdir() if path.is_dir() else (path,)) if file.is_file()]
    else:
        files = [row["file"] for row in rows]
    konsol.log("Paket sürümü", {"sürüm" : str(write_version(root / (version_file or "paket.surum"), files))})
    return rows
