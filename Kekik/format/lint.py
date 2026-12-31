# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Biçimle düzelmeyen bulgular: kullanılmayan ve işlev içi import, pyflakes uyarısı, eski typing adı, çok büyük dosya, uzun işlev,
iç içe `return`."""

from .exits             import long_functions
from .text              import line_context
from collections        import defaultdict
from concurrent.futures import ThreadPoolExecutor
import ast, os, re, subprocess

FILE_LIMIT     = 600
PYFLAKES_LIMIT = 60  # sn
CHUNK          = 100  # dosya
# Yerleşik sözdizimi ya da collections.abc karşılığı olan typing adları
TYPING_ALIASES = set(
    "Optional Union List Dict Tuple Set FrozenSet Type Text Deque DefaultDict OrderedDict Counter ChainMap Callable Iterable Iterator Generator "
    "AsyncIterable AsyncIterator AsyncGenerator Awaitable Coroutine Mapping MutableMapping Sequence MutableSequence AbstractSet MutableSet "
    "Collection Container Hashable Sized Reversible".split()
)


def reasoned(line, mark):
    """Satırda `mark` işareti ve ardında en az birkaç harflik gerekçe var mı (`# noqa: lazy — neden`)?"""
    match = re.search(rf"{mark}\b(.*)$", line)
    return bool(match and len(re.sub(r"[\s—:().,\-]", "", match[1])) >= 3)


def _imported_names(tree):
    names = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module != "__future__":
            names |= {alias.asname or alias.name : node.lineno for alias in node.names if alias.name != "*"}
        elif isinstance(node, ast.Import):
            names |= {alias.asname or alias.name.split(".")[0] : node.lineno for alias in node.names}

    return names


def _used_names(tree):
    # pytest fikstürü içe aktarılır ve yalnız test parametresinin adıyla kullanılır
    used = {node.id if isinstance(node, ast.Name) else node.arg for node in ast.walk(tree) if isinstance(node, (ast.Name, ast.arg))}
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id == "__all__" for target in node.targets):
            used |= {item.value for item in ast.walk(node.value) if isinstance(item, ast.Constant) and isinstance(item.value, str)}

    return used


def unused_imports(file_path, lines, offset):
    """Kullanılmayan import'lar: (satır, ad). `__init__.py` dışa aktarır, bakılmaz. `# py_format: yan-etki — neden` işaretli satırda
    içe aktarımın kendisi iştir."""
    if os.path.basename(file_path) == "__init__.py":
        return []

    source = "".join(lines)
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    kept = {number for number, line in enumerate(source.splitlines(), 1) if "noqa" in line or reasoned(line, r"#\s*py_format:\s*yan-etki")}
    used = _used_names(tree)
    # Metin içindeki tip ve f-string adı da kullanımdır: import satırları dışındaki ham kaynak taranır
    rest = re.sub(r"(?m)^[ \t]*(?:import\s|from\s+\S+\s+import\s).*$", "", source)

    return [
        (number + offset, name) for name, number in sorted(_imported_names(tree).items(), key=lambda item: item[1])
        if number not in kept and name not in used and not re.search(rf"\b{re.escape(name)}\b", rest)
    ]


def _flake_output(file_paths):
    return subprocess.run(["uvx", "pyflakes", *file_paths], capture_output=True, text=True, timeout=PYFLAKES_LIMIT).stdout


def pyflakes(file_paths):
    """`uvx pyflakes` uyarıları, {dosya : [uyarı]}. Dosyalar işlemci başına bir çağrıya bölünür, CHUNK'tan küçük parça açılmaz. Kullanılmayan
    import `unused_imports`ındır. Denetim koşamadıysa nedeni (metin) döner."""
    found = {path : [] for path in file_paths}
    if not file_paths:
        return found

    size   = max(CHUNK, -(-len(file_paths) // (os.cpu_count() or 1)))
    chunks = [file_paths[start:start + size] for start in range(0, len(file_paths), size)]
    try:
        with ThreadPoolExecutor(len(chunks)) as pool:
            output = "".join(pool.map(_flake_output, chunks))
    except OSError:
        return "uvx yok"
    except subprocess.TimeoutExpired:
        return f"{PYFLAKES_LIMIT} sn'de bitmedi"

    for line in output.splitlines():
        path, _, message = line.partition(".py:")
        if f"{path}.py" in found and "imported but unused" not in line and "unable to detect undefined names" not in line:
            found[f"{path}.py"].append(message.strip())

    return {path : _without_fixtures(path, messages) for path, messages in found.items()}


def _without_fixtures(file_path, messages):
    """Test modülünde içe aktarılan fikstür parametreyle istenir, pyflakes bunu yeniden tanım sayar: uyarı tam o adlı parametredeyse düşer."""
    name = os.path.basename(file_path)
    if not (name.startswith("test_") or name == "conftest.py") or not any("redefinition of unused" in message for message in messages):
        return messages

    try:
        with open(file_path, encoding="utf-8") as file:
            tree = ast.parse(file.read())
    except (SyntaxError, OSError, UnicodeDecodeError):
        return messages

    signatures = [node.args for node in ast.walk(tree) if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))]
    params     = {(str(arg.lineno), str(arg.col_offset + 1), arg.arg) for args in signatures for arg in [*args.posonlyargs, *args.args, *args.kwonlyargs]}
    found      = [re.match(r"(\d+):(\d+):\s*redefinition of unused '(\w+)'", message) for message in messages]

    return [message for message, match in zip(messages, found) if not (match and match.groups() in params)]


def _style_lines(lines, offset):
    """Eski typing adı alan ve işlev içinde kalan import satırlarının numaraları."""
    aliases, lazy, body = [], [], 0
    _, in_string        = line_context(lines)
    for k, line in enumerate(lines):
        stripped = line.strip()
        indent   = len(line) - len(line.lstrip())
        if in_string[k] or (line.count('"""') + line.count("'''")) % 2:
            continue

        if re.match(r"(async\s+def|def|class)\b", stripped):
            body = indent + 4
        elif stripped and indent < body and not stripped.startswith(("#", '"', "'", ")", "]", "}")):
            body = 0

        if re.match(r"from\s+typing\s+import\b", stripped):
            names = stripped.split("import", 1)[1]
            if "(" in names:
                names += "".join(lines[k + 1:k + 2 + next((i for i, rest in enumerate(lines[k + 1:]) if ")" in rest), 0)])

            if set(re.findall(r"\w+", names.split("#")[0])) & TYPING_ALIASES:
                aliases.append(k + 1 + offset)

        if body and re.match(r"(import|from)\s+\S", stripped) and not reasoned(line, r"noqa:\s*lazy"):
            lazy.append(k + 1 + offset)

    return aliases, lazy


def _branches(value):
    """`if/else`in iki dalı ya da `or`/`and`in terimleri; koşul sayılmaz, `x if a and b else c` okunaklıdır."""
    if isinstance(value, ast.IfExp):
        return [value.body, value.orelse]

    return value.values if isinstance(value, ast.BoolOp) else []


def _tangled(value):
    """`if/else`in dalında başka `if/else` ya da `or`/`and`, `or`/`and`in teriminde `if/else` var mı?"""
    return any(
        isinstance(part, ast.IfExp) or (isinstance(part, ast.BoolOp) and isinstance(value, ast.IfExp)) or _tangled(part)
        for part in _branches(value)
    )


def _tree_warnings(lines, offset):
    try:
        nodes = list(ast.walk(ast.parse("".join(lines))))
    except SyntaxError:
        return []

    out     = long_functions([
        (node.name, node.lineno + offset, node.end_lineno + offset)
        for node in nodes
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    ])
    tangled = sorted(node.lineno + offset for node in nodes if isinstance(node, ast.Return) and _tangled(node.value))
    if tangled:
        out.append(f"iç içe `return` → `if` satırlarına aç → satır {', '.join(map(str, tangled))}")

    return out


def warnings(lines, unused, flakes, offset):
    """Biçimlenen dosyanın ekrana yazılacak uyarı satırları."""
    aliases, lazy = _style_lines(lines, offset)
    out           = []
    if len(lines) > FILE_LIMIT:
        out.append(f"{len(lines)} satır → çok büyük, parçalanması gerekebilir (nasıl bölüneceğini gözden geçir)")

    out += _tree_warnings(lines, offset)
    if unused:
        rows = defaultdict(list)
        for number, name in unused:
            rows[number].append(name)

        shown = "   ".join(f"satır {number}: {', '.join(names)}" for number, names in sorted(rows.items()))
        out.append(f"kullanılmayan import (kontrol et; side-effect/dinamik olabilir) → {shown}")

    if lazy:
        advice = "dosya başına taşı; kasıtlıysa satıra `# noqa: lazy — <neden>` ekle (gerekçe zorunlu)"
        out.append(f"fonksiyon içi (lazy) import → {advice} → satır {', '.join(map(str, lazy))}")

    if aliases:
        out.append(f"`from typing import` eski alias → modern sözdizimi (str | None, list[dict], collections.abc) → satır {', '.join(map(str, aliases))}")

    texts = defaultdict(list)
    for message in flakes or []:
        match = re.match(r"(\d+):\d+:\s*(.+)$", message)
        texts[match[2] if match else message].append(match and match[1])

    return out + [f"pyflakes → {text}{f' → satır {', '.join(numbers)}' if all(numbers) else ''}" for text, numbers in texts.items()]
