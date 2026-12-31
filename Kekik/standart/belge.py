# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Belgenin bayatlığı ve boyu (`docs/*.md`, `README.md`, `CLAUDE.md`). Ters tırnaklı yol (`Libs/store.py`, `tests/core`) ilk
bölümü izlenen bir kök dizinse git'te bulunur; uzantısız modül yolu `.py` ile de aranır. Noktalı ad (`Libs.store`, `Store.read`)
ilk bölümü kök paket ya da tanımlı sınıfsa, `ad()` her zaman: modül ya da tanımlı ad (def, class, sabit) olmalıdır. Komut, örnek
değer, URL, yer tutuculu yol (`<dal>`, `…`), CSS değişkeni, kod bloğu ve depo dışı yol (`../başka/…`) denetlenmez. Yanlış pozitif
ölçümü: kök dizinsiz eğik çizgili yazımın çoğu madde ve hata kodudur ("50/A", "RATE_LIMIT/429"); tek dosya adı dış aracın
dosyası olabilir; noktalı ad çoğu kez veri alanıdır."""

from .depo    import cached, files, file_set, text, tree, module_name
import ast, re

LONG_DOC = 300
FENCE    = re.compile(r"^```.*?^```", re.S | re.M)
TICK     = re.compile(r"`([^`\n]+)`")
SKIPPED  = re.compile(r"[\s*<>{}…|$]")
SUFFIX   = re.compile(r"(?::\d+(?:-\d+)?|::\w+)$")
DOTTED   = re.compile(r"[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+(?:\(\))?|[A-Za-z_]\w*\(\)")
DEFINED  = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)
FILES    = (".py", ".md", ".sh", ".json", ".css", ".js", ".j2", ".html", ".txt", ".yml")


def documents():
    roots = [path for path in ("README.md", "CLAUDE.md") if path in file_set()]
    return [path for path in files(".md") if path.startswith("docs/") and path.count("/") == 1] + roots


@cached
def known():
    """Depodaki kök dizinler, dizinler, modüller, tanımlı adlar ve sınıflar."""
    paths   = file_set()
    folders = {"/".join(path.split("/")[:depth]) for path in paths for depth in range(1, path.count("/") + 1)}
    names, classes = set(), set()
    for path in files(".py"):
        for node in ast.walk(tree(path)):
            if isinstance(node, DEFINED):
                names.add(node.name)
                classes |= {node.name} if isinstance(node, ast.ClassDef) else set()
            elif isinstance(node, ast.Assign):
                names |= {target.id for target in node.targets if isinstance(target, ast.Name)}
            elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
                names.add(node.target.id)

    roots = {path.split("/")[0] for path in paths if "/" in path}

    return roots, folders, {module_name(path) for path in files(".py")}, names, classes


def dead(span):
    """Ters tırnaklı yazım depoda yoksa True; denetlenmeyen yazımda False."""
    roots, folders, modules, names, classes = known()
    written = SUFFIX.sub("", span.strip()).rstrip("/")
    if SKIPPED.search(written) or written.startswith(("-", "/", ".", "http")):
        return False

    if "/" in written:
        return written.split("/")[0] in roots and not {written, f"{written}.py"} & file_set() and written not in folders

    if not DOTTED.fullmatch(written) or written.endswith(FILES):
        return False

    parts = written.removesuffix("()").split(".")
    if len(parts) > 1 and parts[0] not in roots and parts[0] not in classes:
        return False

    return ".".join(parts) not in modules and parts[-1] not in names


def dead_references():
    """Belge başına depoda olmayan ters tırnaklı yol ve ad sayısı (kod bloğu dışında)."""
    found = {path : sum(dead(span) for span in TICK.findall(FENCE.sub("", text(path)))) for path in documents()}
    return {path : count for path, count in found.items() if count}


def long_documents():
    """LONG_DOC satırı aşan belge: satır sayısı."""
    return {path : lines for path in documents() if path.startswith("docs/") and (lines := text(path).count("\n")) > LONG_DOC}
