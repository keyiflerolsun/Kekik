# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from pathlib import Path

def dosya2set(dosya_yolu: str) -> set[str] | None:
    """Dosyanın boş olmayan satırları; dosya yoksa ya da okunamıyorsa `None`."""
    try:
        return {satir.strip() for satir in Path(dosya_yolu).read_text(encoding="utf-8").split("\n") if satir.strip()}
    except (OSError, TypeError, ValueError):
        return None
