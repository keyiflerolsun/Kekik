# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Olay döngüsü: `async` işlevin kendi gövdesinde (iç içe `def` ve `lambda` hariç) ağır senkron işlevin (`heavy`) çağrısı. Bu
işlevler belge boyunda CPU harcar; döngüyü tutmamak için `asyncio.to_thread` ya da `run_in_threadpool` ile çağrılır, işleve ad
olarak verilmesi çağrı sayılmaz."""

from .depo import files, of_type, setting
import ast


def own_nodes(node):
    for child in ast.iter_child_nodes(node):
        if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            yield child
            yield from own_nodes(child)


def blocking_calls(function):
    """`function` (AsyncFunctionDef) gövdesinde doğrudan çağrılan ağır işlev adları."""
    return [
        name
        for node in own_nodes(function)
        if isinstance(node, ast.Call)
and (name := getattr(node.func, "id", None) or getattr(node.func, "attr", None)) in set(setting("heavy"))
    ]


def heavy_calls():
    found = {}
    for path in files(".py"):
        if not path.startswith("tests/") and (count := sum(len(blocking_calls(node)) for node in of_type(path, ast.AsyncFunctionDef))):
            found[path] = count
    return found
