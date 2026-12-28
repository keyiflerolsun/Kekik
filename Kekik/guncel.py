# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Sürümsüz doğrudan bağımlılıkların yeni sürümü: kurulu ortamda `python -m Kekik.guncel`.

Sonuç, kurulumun kullanacağı yerden alınır: uv'nin paket indeksi (simple), önbelleksiz (`--no-cache`). Çıktı, değişecek paketlerin
`ad==sürüm` satırlarıdır (sıralı); boşsa ortam günceldir. Sürüm verilmiş bağımlılık (`Kekik==2.1.0`, `httpx>=0.27`) denetlenmez. uv
PATH'te olmalı. Paket kökü (Kekik) bu modülü içe aktarmaz."""

from pathlib import Path
import re, subprocess, sys, tomllib

# Sürüm ya da URL verilmemiş bağımlılık: ad, isteğe bağlı ekler ve ortam işareti.
UNVERSIONED = re.compile(r"^\s*([A-Za-z0-9][A-Za-z0-9._-]*)\s*(\[[^\]]*\])?\s*(;.*)?$")
CHANGE      = re.compile(r"^ \+ (\S+==\S+)$", re.M)


def unversioned(pyproject: str | Path = "pyproject.toml") -> list[str]:
    """pyproject'in sürümsüz doğrudan bağımlılıklarının adları."""
    dependencies = tomllib.loads(Path(pyproject).read_text("utf-8"))["project"].get("dependencies", [])
    return [match[1] for dependency in dependencies if (match := UNVERSIONED.match(dependency))]


def stale(pyproject: str | Path = "pyproject.toml", python: str = sys.executable) -> list[str]:
    """Sürümsüz bağımlılıklar yükseltilse ortamda değişecek paketler (`ad==yeni sürüm`). Yalnız bu paketler yükseltilir; geçişli
    bağımlılık ancak yeni sürüm gerektirirse listeye girer. uv düşerse (ağ, indeks) `RuntimeError`."""
    if not (names := unversioned(pyproject)):
        return []

    command  = ["uv", "pip", "install", "--dry-run", "--no-cache", "--python", python, "-r", str(pyproject)]
    command += [option for name in names for option in ("--upgrade-package", name)]
    done     = subprocess.run(command, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(done.stderr.strip() or f"uv çıkış kodu {done.returncode}")

    return sorted(CHANGE.findall(done.stderr))


if __name__ == "__main__":
    print("\n".join(stale()))
