# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Ham hata metni: `except … as hata` bloğunda yakalanan hatanın kendi metni (`str(hata)`, `f"{hata}"`, `hata.args`) web yanıtına ya da
bot iletisine girmez; okur kütüphanenin iç cümlesini görür. Metni okur için yazılmış hata sınıfları projenin ayarındadır
(`reader_errors`). Hatayı okur metnine çeviren işlev (`okur_metni(hata)`) ve hatanın öteki alanları (`hata.status`) serbesttir."""

from .depo import files, of_type, setting, is_test
import ast

RESPONSES = {"HTTPException", "Response", "JSONResponse", "ORJSONResponse", "PlainTextResponse", "HTMLResponse"}
MESSAGES  = {"reply", "reply_text", "reply_html", "respond", "answer", "edit", "edit_text", "edit_caption", "edit_message_text", "send_message"}
# Metni değiştirmeden taşıyan çağrılar ve alanlar
CARRIERS  = {"str", "repr", "dict", "format", "strip", "splitlines", "split", "replace"}
FIELDS    = {"args", "message", "detail"}


def called(node):
    """Çağrının ya da sınıfın son adı (`fastapi.HTTPException` → `HTTPException`)."""
    return getattr(node, "attr", None) or getattr(node, "id", None)


def carries(node, names):
    """İfade, adlardan birindeki hatanın metnini taşıyor."""
    if isinstance(node, ast.Name):
        return node.id in names

    if isinstance(node, ast.Attribute):
        return node.attr in FIELDS | CARRIERS and carries(node.value, names)

    if isinstance(node, ast.Call) and called(node.func) not in CARRIERS:
        return False

    return any(carries(child, names) for child in ast.iter_child_nodes(node))


def written_for_reader(handler, allowed):
    kinds = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return all(called(kind) in allowed for kind in kinds)


def raw_errors(handler, allowed=frozenset()):
    """Yakalama bloğunda hatanın ham metnini okura gönderen çağrılar."""
    if not handler.name or written_for_reader(handler, allowed):
        return []

    names = {handler.name}
    body  = [node for statement in handler.body for node in ast.walk(statement)]
    for node in body:
        if isinstance(node, ast.Assign) and carries(node.value, names):
            names |= {target.id for target in node.targets if isinstance(target, ast.Name)}

    calls = [node for node in body if isinstance(node, ast.Call) and called(node.func) in RESPONSES | MESSAGES]

    return [call for call in calls if any(carries(value, names) for value in [*call.args, *(keyword.value for keyword in call.keywords)])]


def raw_error_texts():
    found, allowed = {}, set(setting("reader_errors"))
    for path in files(".py"):
        if not is_test(path) and (lines := {call.lineno for node in of_type(path, ast.ExceptHandler) for call in raw_errors(node, allowed)}):
            found[path] = len(lines)

    return found
