# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""`go_format [dosya|dizin ...]`: Go dosyalarına başlığı ekler, goimports (yoksa gofmt) koşar; uzun dosya ve işlevi, dosya ortasındaki
const/var tanımını gösterir."""

from .files  import SIGNATURE, source_files
from pathlib import Path
import argparse, os, re, shutil, subprocess

HEADER     = f"// {SIGNATURE}\n"
GOIMPORTS  = os.path.expanduser("~/go/bin/goimports")
FILE_LIMIT = 500
FUNC_LIMIT = 150
FUNC_NAME  = re.compile(r"func\s+(?:\([^)]*\)\s*)?(\w+)")


def module_name(path):
    """En yakın go.mod'un modül adı."""
    for folder in Path(path).parents:
        mod = folder / "go.mod"
        if mod.exists() and (match := re.search(r"module\s+(\S+)", mod.read_text(encoding="utf-8"))):
            return match[1]

    return None


def with_header(content):
    """Başlık yoksa ekler; ardından boş satır şart, yoksa başlık paket belgesinin yorumu olur."""
    first, _, rest = content.partition("\n")
    body           = rest if first.startswith("//") and "@keyiflerolsun" in first else content
    return f"{HEADER}\n{body.lstrip('\n')}"


def run_formatter(path):
    """goimports yerel modülün import'larını ayrı gruba alır; ikisi de gofmt biçimini üretir."""
    if os.path.exists(GOIMPORTS):
        module  = module_name(path)
        command = [GOIMPORTS, "-w", *(["-local", module] if module else []), path]
    elif shutil.which("gofmt"):
        command = ["gofmt", "-w", path]
    else:
        print("[-] goimports/gofmt bulunamadı: go install golang.org/x/tools/cmd/goimports@latest")
        return False

    proc = subprocess.run(command, capture_output=True, text=True)
    if proc.returncode:
        print(f"  ❌ {path}\n      {proc.stderr.strip()}")

    return proc.returncode == 0


def warnings(lines):
    """Biçimle düzelmeyen bulgular."""
    long_functions, late, name, start, seen = [], [], None, 0, False
    for number, line in enumerate(lines, 1):
        if re.match(r"func\b", line):
            seen = True
            if not line.rstrip().endswith("}"):  # tek satırlık işlev değil
                match       = FUNC_NAME.match(line)
                name, start = match[1] if match else "?", number
        elif line == "}" and name:
            if number - start > FUNC_LIMIT:
                long_functions.append(f"{name} ({number - start} satır, satır {start})")

            name = None
        elif seen and re.match(r"(const|var)\b", line):
            late.append(str(number))

    out = [f"{len(lines)} satır → çok büyük, parçalanması gerekebilir (sınır {FILE_LIMIT})"] if len(lines) > FILE_LIMIT else []
    if long_functions:
        out.append(f"uzun fonksiyon (>{FUNC_LIMIT}) → aşamalarına böl → {', '.join(long_functions)}")

    if late:
        out.append(f"dosya ortasında const/var → import bloğunun altına taşı → satır {', '.join(late)}")

    return out


def format_file(path):
    file = Path(path)
    old  = file.read_text(encoding="utf-8")
    new  = with_header(old)
    if new != old:
        file.write_text(new, encoding="utf-8")

    if not run_formatter(path):
        return

    final = file.read_text(encoding="utf-8")
    if final != old:
        print(f"Formatted: {path}")

    if found := warnings(final.splitlines()):
        print(f"  ⚠️  {path}", *found, sep="\n      ")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["."], help="Dosya ya da dizin (varsayılan: bulunulan dizin)")
    for path in map(os.path.abspath, parser.parse_args().paths):
        if os.path.isdir(path):
            for file in source_files(path, ".go"):
                format_file(file)
        elif not os.path.isfile(path):
            print(f"Hatalı yol: {path}")
        elif path.endswith(".go"):
            format_file(path)
        else:
            print(f"Go dosyası değil, atlanıyor: {path}")


if __name__ == "__main__":
    main()
