# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""`go_format [--check] [dosya|dizin ...]`: Go dosyalarına başlığı ekler, goimports (yoksa gofmt) koşar; uzun dosya ve işlevi, dosya
ortasındaki const/var tanımını gösterir. `--check` yazmaz, fark ya da bulgu varsa çıkış 1."""

from .exits  import MIN_BEFORE, long_functions, separate_exits
from .files  import SIGNATURE, source_files
from pathlib import Path
import argparse, io, os, re, shutil, subprocess, sys

HEADER     = f"// {SIGNATURE}\n"
GOIMPORTS  = os.path.expanduser("~/go/bin/goimports")
FILE_LIMIT = 500
FUNC_NAME  = re.compile(r"func\s+(?:\([^)]*\)\s*)?(\w+)")
EXIT       = re.compile(r"(?:return|break|continue|goto|fallthrough)\b")
LABEL      = re.compile(r"(?!default:)\w+:$")
CASE       = re.compile(r"(?:case\b.*|default):$")
# Satır sonunda deyimi bitiren simge (dilin noktalı virgül kuralı); ötekilerin ardından deyim sürer
STATEMENT  = re.compile(r"""(?:[\w"'`)\]}{:]|\+\+|--)$""")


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


def run_formatter(path, source):
    """Kaynağın biçimlenmiş hâli, düşerse None. goimports yerel modülün import'larını ayrı gruba alır; ikisi de gofmt biçimini üretir."""
    if os.path.exists(GOIMPORTS):
        module  = module_name(path)
        command = [GOIMPORTS, "-srcdir", path, *(["-local", module] if module else [])]
    elif shutil.which("gofmt"):
        command = ["gofmt"]
    else:
        print("[-] goimports/gofmt bulunamadı: go install golang.org/x/tools/cmd/goimports@latest")
        return None

    proc = subprocess.run(command, input=source, capture_output=True, text=True)
    if proc.returncode:
        print(f"  ❌ {path}\n      {proc.stderr.strip()}")
        return None

    return proc.stdout


def code_lines(text):
    """Satırların yorumsuz kodu; satır çok satırlı metnin ya da yorumun içinde başlıyorsa None."""
    out, code, inside, i, state = [], "", False, 0, ""
    while i < len(text):
        ch, pair = text[i], text[i:i + 2]
        if ch == "\n":
            out.append(None if inside else code.strip())
            state        = "" if state == "//" else state
            code, inside = "", bool(state)
        elif state in ("//", "/*"):
            if state == "/*" and pair == "*/":
                state, i = "", i + 1
        elif state:
            code += ch
            if ch == "\\" and state != "`":
                i += 1
            elif ch == state:
                state = ""
        elif pair in ("//", "/*"):
            state, i = pair, i + 1
        else:
            code += ch
            state = ch if ch in "\"'`" else ""

        i += 1

    return out


def exit_rows(lines):
    """`return`, `break`, `continue`, `goto` ve `fallthrough`dan önünde en az iki deyim olanların (önceki deyimin son satırı, kendi satırı)
    çiftleri. gofmt çıktısında deyim bloğun girintisinde başlar, sürdüğü satır daha içeridedir: ağaç kurmadan girintiden sayılır.
    `case` satırı `switch`in girintisindedir, deyim değildir."""
    counts, exits, last, ended = {}, [], 0, True
    for number, (line, code) in enumerate(zip(lines, code_lines("".join(lines))), 1):
        if not code:
            last = number if code is None else last
            continue

        level = len(line) - len(line.lstrip("\t"))
        if not LABEL.match(code):
            counts = {depth : count for depth, count in counts.items() if depth <= level}
            if ended and code[0] not in ")]}" and not CASE.match(code):
                if EXIT.match(code) and counts.get(level, 0) >= MIN_BEFORE:
                    exits.append((last, number))

                counts[level] = counts.get(level, 0) + 1

        last, ended = number, bool(STATEMENT.search(code))

    return exits


def warnings(lines):
    """Biçimle düzelmeyen bulgular."""
    functions, late, name, start, seen = [], [], None, 0, False
    for number, line in enumerate(lines, 1):
        if re.match(r"func\b", line):
            seen = True
            if not line.rstrip().endswith("}"):  # tek satırlık işlev değil
                match       = FUNC_NAME.match(line)
                name, start = match[1] if match else "?", number
        elif line == "}" and name:
            functions.append((name, start, number))
            name = None
        elif seen and re.match(r"(const|var)\b", line):
            late.append(str(number))

    out  = [f"{len(lines)} satır → çok büyük, parçalanması gerekebilir (sınır {FILE_LIMIT})"] if len(lines) > FILE_LIMIT else []
    out += long_functions(functions)
    if late:
        out.append(f"dosya ortasında const/var → import bloğunun altına taşı → satır {', '.join(late)}")

    return out


def format_file(path, check=False):
    """Dosyayı biçimler; `check` yazmaz. Biçim farkı, bulgu ya da hata yoksa True döner."""
    file   = Path(path)
    old    = file.read_text(encoding="utf-8")
    source = run_formatter(path, with_header(old))
    if source is None:
        return False

    lines = io.StringIO(source).readlines()
    final = "".join(separate_exits(lines, exit_rows(lines), "//"))
    if final != old:
        print(f"{path}: biçim farkı" if check else f"Formatted: {path}")
        if not check:
            file.write_text(final, encoding="utf-8")

    found = warnings(final.splitlines())
    if found and check:
        print(*(f"{path}: {row}" for row in found), sep="\n")
    elif found:
        print(f"  ⚠️  {path}", *found, sep="\n      ")

    return final == old and not found


def process(path, check):
    if os.path.isdir(path):
        return all([format_file(file, check) for file in source_files(path, ".go")])

    if os.path.isfile(path) and path.endswith(".go"):
        return format_file(path, check)

    exists = os.path.isfile(path)
    print(f"Go dosyası değil, atlanıyor: {path}" if exists else f"Hatalı yol: {path}")

    return exists


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["."], help="Dosya ya da dizin (varsayılan: bulunulan dizin)")
    parser.add_argument("--check", action="store_true", help="Yazmaz; bulgu varsa çıkış 1")
    args  = parser.parse_args()
    clean = all([process(os.path.abspath(path), args.check) for path in args.paths])
    sys.exit(1 if args.check and not clean else 0)


if __name__ == "__main__":
    main()
