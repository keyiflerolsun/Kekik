# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import os, subprocess

# Kendi başlığı ve hizasıyla yazılan dosyanın ilk satırı
SIGNATURE = "Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır."
SKIP_DIRS = {".git", ".env", ".venv", "venv", "__pycache__", "vendor", "node_modules"}


def git_ignored(folder, names):
    """Klasördeki adlardan git'in yok saydıkları; git ya da depo yoksa boş. Git klasörün içinde koşar: başka depodan çağrılınca yolu
    "depo dışında" sayıp hiçbirini bildirmiyordu."""
    if not names:
        return set()

    command = ["git", "-c", "core.quotePath=false", "check-ignore", "--stdin"]
    try:
        proc = subprocess.run(command, input="\n".join(names), capture_output=True, text=True, cwd=folder)
    except OSError:
        return set()

    return set(proc.stdout.split("\n")) - {""}


def source_files(folder, suffix):
    """Klasörün altındaki kaynak dosyalar; git'in yok saydığı dosya ve dizine girilmez."""
    found = []
    for root, dirs, names in os.walk(folder):
        folders = [name for name in dirs if name not in SKIP_DIRS]
        files   = [name for name in sorted(names) if name.endswith(suffix)]
        ignored = git_ignored(root, folders + files)
        dirs[:] = [name for name in folders if name not in ignored]
        found  += [os.path.join(root, name) for name in files if name not in ignored]

    return found
