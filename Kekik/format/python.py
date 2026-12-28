# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""`py_format [--check] [dosya|dizin ...]`: Python dosyalarını biçimler; `--check` yazmaz, biçim farkı, kullanılmayan import ya da
pyflakes uyarısı varsa çıkış 1."""

from .assignments       import align_assignments_and_types
from .blocks            import expand_single_line_blocks
from .brackets          import explode_visual_brackets
from .files             import SIGNATURE, source_files
from .imports           import align_imports, collapse_paren_imports
from .lint              import pyflakes, unused_imports, warnings
from .mappings          import align_dictionaries, align_kwargs, align_wrapper_dicts, space_inline_dict_colons
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from typing             import NamedTuple
import argparse, ast, io, os, sys

HEADER = f"# {SIGNATURE}\n"
ROUNDS = 8


def clean_whitespace(lines):
    """Satır ve dosya sonundaki boşluğu alır."""
    lines = [line.rstrip() + "\n" for line in lines]
    while lines and lines[-1] == "\n":
        lines.pop()
    return lines


def collapse_blank_lines(lines):
    """Üst üste ikiden çok boş satırı ikiye indirir."""
    return [line for k, line in enumerate(lines) if k < 2 or any(row.strip() for row in lines[k - 2:k + 1])]


STEPS = (
    clean_whitespace, expand_single_line_blocks, collapse_paren_imports, align_imports, explode_visual_brackets, align_dictionaries,
    space_inline_dict_colons, align_wrapper_dicts, align_assignments_and_types, align_kwargs, clean_whitespace, collapse_blank_lines,
)


def split_header(lines):
    """(shebang ve başlık, gövde). Shebang yalnız ilk satırda çalışır: başlığın altına inmişse yukarı alınır."""
    shebang = lines.pop(0).rstrip() + "\n" if lines and lines[0].startswith("#!") else ""
    if lines and "@keyiflerolsun" in lines[0]:
        lines = lines[2 if len(lines) > 1 and not lines[1].strip() else 1:]
    if not shebang and lines and lines[0].startswith("#!"):
        shebang = lines.pop(0).rstrip() + "\n"
    return shebang + HEADER, lines


def formatted(source):
    """Kaynağın biçimlenmiş (başlığı, gövde satırları). Adımlar sabit noktaya dek yinelenir: açılan parantez satırı kısaltır, komşu
    atama öbekleri ancak sonraki turda tek hizaya sığar."""
    header, body = split_header(io.StringIO(source).readlines())
    body         = [line.replace("\t", "    ") for line in body]
    for _ in range(ROUNDS):
        before = list(body)
        for step in STEPS:
            body = step(body)
        if body == before:
            break
    return header, body


def syntax_error(file_path, raw):
    """Python olarak ayrışmayan dosyanın hatası; bozuk dosyaya dokunulmaz, satır satır kurallar yarım kaynakta kodu metin sanır."""
    try:
        ast.parse(raw.decode("utf-8"), file_path)
    except SyntaxError as error:
        return f"{file_path}:{error.lineno or 1}: sözdizimi hatası: {error.msg}"
    except UnicodeDecodeError as error:
        return f"{file_path}:{raw[:error.start].count(b'\n') + 1}: sözdizimi hatası: {error.reason}"
    return None


class Result(NamedTuple):
    lines   : list
    offset  : int  # gövdenin üstündeki başlık satırları
    changed : bool
    unused  : list
    error   : str | None


def process_file(file_path, check):
    """Bir dosyanın bütün işi, süreç havuzunda koşar."""
    with open(file_path, "rb") as file:
        raw = file.read()
    if error := syntax_error(file_path, raw):
        return Result([], 0, False, [], error)
    source       = raw.decode("utf-8").replace("\r\n", "\n").replace("\r", "\n")
    header, body = formatted(source)
    text         = f"{header}\n{''.join(body)}"
    if text != source and not check:
        with open(file_path, "w", encoding="utf-8") as file:
            file.write(text)
    offset = header.count("\n") + 1
    return Result(body, offset, text != source, unused_imports(file_path, body, offset), None)


def report(file_path, result, flakes, check):
    """Dosyanın sonucunu yazar, hata sayısını döner."""
    if result.error:
        print(result.error, file=sys.stderr)
        return 1
    if result.changed:
        print(f"{file_path}: biçim farkı" if check else f"Formatted: {file_path}")
    if not check:
        if found := warnings(result.lines, result.unused, flakes, result.offset):
            print(f"  ⚠️  {file_path}", *found, sep="\n      ")
        return 0
    found = [f"{number}: '{name}' imported but unused" for number, name in result.unused] + (flakes or [])
    for line in found:
        print(f"{file_path}:{line}")
    return result.changed + len(found)


def process_path(path, check=False):
    """Dosya ya da dizini biçimler, hata sayısını döner. Dosyalar süreç havuzunda işlenir; `--check`te pyflakes aynı anda koşar, biçimlemede
    satır numarası kayabildiği için sonra."""
    path = os.path.abspath(path)
    if not os.path.exists(path):
        print(f"Hatalı yol: {path}")
        return 1
    files = source_files(path, ".py") if os.path.isdir(path) else [path] if path.endswith(".py") else []
    if not files:
        if os.path.isfile(path):
            print(f"Python dosyası değil, atlanıyor: {path}")
        return 0
    with ThreadPoolExecutor(1) as thread, ProcessPoolExecutor() as pool:
        pending = thread.submit(pyflakes, files) if check else None
        results = dict(zip(files, pool.map(process_file, files, [check] * len(files), chunksize=16)))
        flakes  = pending.result() if check else pyflakes(files)
    if check and flakes is None:
        print("pyflakes koşmadı (uvx yok): denetim eksik")
        return 1
    return sum(report(file, result, (flakes or {}).get(file), check) for file, result in results.items())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="*", default=["."], help="Dosya ya da dizin (varsayılan: bulunulan dizin)")
    parser.add_argument("--check", action="store_true", help="Yazmaz; bulgu varsa çıkış 1")
    args = parser.parse_args()
    sys.exit(1 if sum([process_path(path, args.check) for path in args.paths]) else 0)


if __name__ == "__main__":
    main()
