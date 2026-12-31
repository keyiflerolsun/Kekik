# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""`python -m Kekik.standart [depo]`: deponun çiğnenen denetimleri; ihlal varsa çıkış 1."""

from .       import denetle
from pathlib import Path
import sys


def ozet(result):
    """Denetim sonucunun satırı: dosya başına sayı ya da dosya adı, en çok beşi."""
    items = sorted(result.items(), key=lambda item: -item[1]) if isinstance(result, dict) else [(path, 1) for path in sorted(result)]
    total = sum(count for _, count in items)
    shown = ", ".join(f"{path} {count}" if isinstance(result, dict) else path for path, count in items[:5])

    return f"{total} · {shown}{f' (+{len(items) - 5})' if len(items) > 5 else ''}"


def main():
    repo  = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    if not repo.is_dir():
        sys.exit(__doc__)

    found = denetle(repo)
    for project, checks in found.items():
        for name, result in checks.items():
            print(f"{project.relative_to(repo).as_posix() or '.'}  {name:<26} {ozet(result)}")

    return 1 if any(found.values()) else 0


sys.exit(main())
