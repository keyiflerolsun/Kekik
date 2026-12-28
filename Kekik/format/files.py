# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import os, subprocess

# Kendi başlığı ve hizasıyla yazılan dosyanın ilk satırı
SIGNATURE = "Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır."
SKIP_DIRS = {".git", ".env", ".venv", "venv", "__pycache__", "vendor", "node_modules"}


def git_ignored(paths):
    """git'in yok saydığı yollar; git ya da depo yoksa boş."""
    if not paths:
        return set()

    try:
        proc = subprocess.run(["git", "-c", "core.quotePath=false", "check-ignore", "--stdin"], input="\n".join(paths), capture_output=True, text=True)
    except OSError:
        return set()

    return set(proc.stdout.split("\n")) - {""}


def source_files(folder, suffix):
    """Klasörün altındaki kaynak dosyalar; git'in yok saydığı dosya ve dizine girilmez."""
    found = []
    for root, dirs, names in os.walk(folder):
        folders = [os.path.join(root, name) for name in dirs if name not in SKIP_DIRS]
        files   = [os.path.join(root, name) for name in sorted(names) if name.endswith(suffix)]
        ignored = git_ignored(folders + files)
        dirs[:] = [os.path.basename(path) for path in folders if path not in ignored]
        found  += [path for path in files if path not in ignored]

    return found
