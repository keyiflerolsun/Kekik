# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""`sh_format [--check] [dosya|dizin ...]`: Bash betiklerini shfmt ile biçimler, shellcheck uyarılarını ve kök Makefile'ın düzenini gösterir;
`--check` yazmaz, fark ya da uyarı varsa çıkış 1."""

from .exits  import MIN_BEFORE, long_functions, separate_exits
from pathlib import Path
import argparse, io, json, os, re, shutil, subprocess, sys

SHFMT      = ["shfmt", "-ln", "bash", "-i", "4", "-ci", "-bn", "-sr"]
# source edilen dosya izlenmez (1090, 1091); kitaplıkta tanımlanan değişken çağıranda kullanılır (2034); `AD= komut` bilerek boştur (1007)
SHELLCHECK = ["shellcheck", "-S", "warning", "-s", "bash", "-e", "SC1090,SC1091,SC2034,SC1007", "-f", "gcc"]
SHEBANG    = re.compile(r"#!\s*/(?:usr/)?bin/(?:env +)?(?:ba)?sh\b")
SKIP_DIRS  = {".git", ".venv", "vendor", "node_modules", "plasmoids"}
FILE_LIMIT = 500
EXITS      = {"return", "exit", "continue", "break"}

STYLE_URL  = "https://raw.githubusercontent.com/keyiflerolsun/.dotfiles/master/.dots/.local/lib/KekikStil.sh"
TARGET     = re.compile(r"^([^\s:#=.]+(?: [^\s:#=.]+)*):(?!=)(.*)$")
MAKE_LINES = ("SHELL         := /bin/bash", ".SHELLFLAGS   := -euo pipefail -c", ".DEFAULT_GOAL := help", ".ONESHELL:")


def is_shell(path: Path) -> bool:
    if path.suffix:
        return path.suffix == ".sh"

    try:
        with path.open(encoding="utf-8") as file:
            return bool(SHEBANG.match(file.readline()))
    except (UnicodeDecodeError, OSError):
        return False


def collect(root: Path) -> list[Path]:
    """Depoda git'in izlediği ve yok saymadığı dosyalar; depo değilse bütün ağaç."""
    listed = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        capture_output = True,
        text           = True,
    )
    names  = [root / name for name in listed.stdout.split("\0") if name] if listed.returncode == 0 else list(root.rglob("*"))

    return [path for path in sorted(names) if path.is_file() and not path.is_symlink() and not SKIP_DIRS & set(path.relative_to(root).parts)]


def syntax_tree(text: str) -> dict:
    return json.loads(subprocess.run(["shfmt", "-ln", "bash", "-tojson"], input=text, capture_output=True, text=True, check=True).stdout)


def tree_nodes(value):
    """Sözdizimi ağacının bütün düğümleri."""
    if isinstance(value, dict):
        yield value

    for child in value.values() if isinstance(value, dict) else value if isinstance(value, list) else ():
        yield from tree_nodes(child)


def is_exit(statement: dict) -> bool:
    command = statement.get("Cmd") or {}
    words   = command.get("Args") if command.get("Type") == "CallExpr" else None

    return bool(words) and "".join(part.get("Value", "") for part in words[0]["Parts"]) in EXITS


def exit_rows(tree: dict) -> list[tuple[int, int]]:
    """`return`, `exit`, `continue` ve `break`ten önünde en az iki deyim olanlar; öncekiyle aynı satırdaki sayılmaz."""
    blocks = [node[key] for node in tree_nodes(tree) for key in ("Stmts", "Then", "Do", "Cond") if isinstance(node.get(key), list)]
    pairs  = [(before, node) for block in blocks for before, node in zip(block[MIN_BEFORE - 1:], block[MIN_BEFORE:]) if is_exit(node)]

    return [(before["End"]["Line"], node["Pos"]["Line"]) for before, node in pairs if node["Pos"]["Line"] > before["End"]["Line"]]


def format_shell(path: Path, check: bool) -> bool:
    """Biçimler, uyarıları basar; dosya temizse True."""
    old  = path.read_text(encoding="utf-8")
    text = re.sub(r"\A#!\s*/bin/bash[ \t]*\n", "#!/usr/bin/env bash\n", old)
    proc = subprocess.run(SHFMT, input=text, capture_output=True, text=True)
    if proc.returncode:
        print(f"  ❌ {path}\n      {proc.stderr.strip()}")
        return False

    tree  = syntax_tree(proc.stdout)
    text  = "".join(separate_exits(io.StringIO(proc.stdout).readlines(), exit_rows(tree), "#"))
    clean = text == old
    if not clean:
        print(f"{'Biçimsiz' if check else 'Formatted'}: {path}")
        if not check:
            # Koşan betik dosyadan satır satır okunur: üstüne yazılmaz, yeni dosya yerine geçer
            temp = path.with_name(f".{path.name}.yeni")
            temp.write_text(text, encoding="utf-8")
            shutil.copymode(path, temp)
            os.replace(temp, path)
            clean = True

    warnings = subprocess.run([*SHELLCHECK, str(path)], capture_output=True, text=True).stdout.splitlines()
    size     = text.count("\n")
    for warning in warnings:
        print(f"  ⚠️  {warning}")

    if size > FILE_LIMIT:
        print(f"  ⚠️  {path}: {size} satır → çok büyük, parçalanması gerekebilir (sınır {FILE_LIMIT})")

    functions = [node for node in tree_nodes(tree) if node.get("Type") == "FuncDecl"]
    for warning in long_functions([(node["Name"]["Value"], node["Pos"]["Line"], node["End"]["Line"]) for node in functions]):
        print(f"  ⚠️  {path}: {warning}")

    return clean and not warnings


def makefile_findings(text: str) -> list[str]:
    """Kök Makefile: bütün hedefler yardımda ve .PHONY'de, kendi rengi yok, stil yoksa iner."""
    findings = [f"satır eksik: {line}" for line in MAKE_LINES if not re.search(rf"(?m)^{re.escape(line)}", text)]
    phony    = set(" ".join(re.findall(r"(?m)^\.PHONY:(.*)$", text)).split())
    targets, described = set(), {"help"}
    for line in text.splitlines():
        if found := TARGET.match(line):
            names    = found[1].split()
            targets |= set(names)
            if re.search(r"(?:^| )## \S", found[2]):
                described |= set(names)

    if "help" not in targets or "hedefler " not in text:
        findings.append("help hedefi KekikStil.sh'taki `hedefler` ile listelemiyor")

    if missing := sorted(targets - described):
        findings.append(f"açıklaması yok (`hedef: ## ne yapar`): {', '.join(missing)}")

    if missing := sorted(targets ^ phony):
        findings.append(f".PHONY ile hedefler aynı değil: {', '.join(missing)}")

    if odd := sorted(name for name in targets if not re.fullmatch(r"[a-z][a-z0-9-]*", name)):
        findings.append(f"hedef adı küçük harf İngilizce değil: {', '.join(odd)}")

    if re.search(r"\\(?:033|e|x1b)\[", text):
        findings.append("kendi rengini tanımlıyor; renk KekikStil.sh'tan gelir")

    if "~/.local/lib/KekikStil.sh" in text and STYLE_URL not in text:
        findings.append(f"KekikStil.sh yoksa indirmiyor (STIL satırı dosyayı {STYLE_URL} adresinden almalı)")

    return findings


def process(path: Path, check: bool) -> bool:
    if path.is_file():
        files, makefile = [path] if path.name != "Makefile" else [], path if path.name == "Makefile" else None
    elif path.is_dir():
        files, makefile = [file for file in collect(path) if is_shell(file)], path / "Makefile" if (path / ".git").exists() else None
    else:
        print(f"Hatalı yol: {path}")
        return False

    clean = all([format_shell(file, check) for file in files])
    for finding in makefile_findings(makefile.read_text(encoding="utf-8")) if makefile and makefile.is_file() else []:
        print(f"  ⚠️  {makefile}: {finding}")
        clean = False

    return clean


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Yazmaz; bulgu varsa çıkış 1")
    parser.add_argument("paths", nargs="*", default=["."], help="Dosya ya da dizin (varsayılan: bulunulan dizin)")
    args = parser.parse_args()
    if missing := [tool for tool in ("shfmt", "shellcheck") if not shutil.which(tool)]:
        sys.exit(f"{', '.join(missing)} kurulu değil: pacman -S shfmt shellcheck ya da uv tool install shfmt-py shellcheck-py")

    clean = all([process(Path(path).absolute(), args.check) for path in args.paths])
    sys.exit(0 if clean or not args.check else 1)


if __name__ == "__main__":
    main()
