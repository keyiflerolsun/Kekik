# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Derlenecek kaynakların keşfi: aile klasöründeki kaynaklar, göreli içe aktarmalar ve giriş dosyaları (başka kaynağın içe
aktarmadığı)."""

from pathlib import Path
import re

# Aile başına sayfa betiklerinin klasörü (<Aile>/Static/JS/paket).
PACKAGE  = "paket"
# Derlenmeyen ve silinmeyen hazır kütüphaneler.
VENDOR   = "vendor"
MINIFIED = (".min.js", ".min.css")
# JS'te göreli içe aktarma: `import … from "./x.js"`, `export … from`, yan etkili `import "./x.js"`, dinamik `import("./x.js")`.
JS_IMPORT  = re.compile(r"""(?:\bfrom\s*|\bimport\s*\(?\s*)["'](\.{1,2}/[^"']+)["']""")
# CSS'te göreli yol `./` olmadan da yazılır (`@import url('modules/x.css')`); adres ve kök yolu (http, //, /) dış kaynaktır.
CSS_IMPORT = re.compile(r"""@import\s+(?:url\(\s*["']?|["'])(?!https?:|//|/|data:)([^"')\s;]+)""")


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
