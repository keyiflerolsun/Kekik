# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Barrel atlama: `from A.B.c import X` yazan dosya `A.B` paketinin dışındaysa ve `A/B/__init__.py` aynı `X`'i (aynı kökene
çözülen adı) dışa veriyorsa, ad barrel'dan alınmalıdır. Paketin kendi içindeki derin import serbesttir (barrel'ın kendisi ve kardeş
modüller döngüye girmesin diye derinden alır). Dışa verilen ad, `__init__.py`'nin modül düzeyinde bağladığı addır."""

from .depo    import cached, files, tree, of_type, module_name, module_path
import ast


def absolute(importer, node):
    """`from ..x import y`'nin mutlak modülü; göreli yol içe aktaran dosyanın paketinden çözülür."""
    if not node.level:
        return node.module
    package = module_name(importer) if importer.endswith("__init__.py") else module_name(importer).rpartition(".")[0]
    base    = package.rsplit(".", node.level - 1)[0] if node.level > 1 else package
    return f"{base}.{node.module}" if node.module else base


@cached
def bindings(module):
    """Modül düzeyinde bağlanan adlar: içe aktarılanın kaynağı (modül, ad), yerel tanımda `None`."""
    path  = module_path(module)
    found = {}
    for node in tree(path).body if path else []:
        if isinstance(node, ast.ImportFrom):
            source  = absolute(path, node)
            found  |= {alias.asname or alias.name : (source, alias.name) for alias in node.names}
        elif isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef | ast.ClassDef):
            found[node.name] = None
        elif isinstance(node, ast.Assign | ast.AnnAssign):
            found |= {target.id : None for target in (node.targets if isinstance(node, ast.Assign) else [node.target]) if isinstance(target, ast.Name)}
    return found


@cached
def origin(module, name):
    """Adın tanımlandığı yer; barrel zinciri izlenir, alt modül adı (`from . import records`) modülün kendisine çözülür."""
    link = bindings(module).get(name)
    if link and link[0] != module:
        return origin(*link) if module_path(link[0]) else link
    if (link or name not in bindings(module)) and module_path(f"{module}.{name}"):
        return (f"{module}.{name}", "")
    return (module, name)


def bypasses(importer, node):
    target = absolute(importer, node)
    inside = module_name(importer)
    parts  = target.split(".")
    for size in range(1, len(parts)):
        barrel = ".".join(parts[:size])
        if inside == barrel or inside.startswith(f"{barrel}.") or not (module_path(barrel) or "").endswith("__init__.py"):
            continue
        if any(alias.name in bindings(barrel) and origin(barrel, alias.name) == origin(target, alias.name) for alias in node.names):
            return True
    return False


def barrel_bypasses():
    return {path for path in files(".py") if any(bypasses(path, node) for node in of_type(path, ast.ImportFrom))}
