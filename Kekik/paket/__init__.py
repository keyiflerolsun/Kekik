# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Statik dosya derlemesi (esbuild) ve sürüm (`?v=`). esbuild PATH'te olmalı; paket kökü (Kekik) bu modülü içe aktarmaz."""

from functools import lru_cache
from pathlib   import Path
from .derle    import build_assets, module_preloads, default_root
from .strings  import obfuscate_strings


@lru_cache
def asset_version(version_file: str | Path) -> str:
    """Derlemenin yazdığı sürüm; süreç başına bir kez okunur (yeni sürüm yeni işçiyle gelir). Dosya yoksa "0"."""
    path = Path(version_file)
    return path.read_text("utf-8").strip() if path.is_file() else "0"
