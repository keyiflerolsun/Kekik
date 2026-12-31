# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from fastmcp.server.middleware import Middleware
from fastmcp.exceptions        import NotFoundError, ToolError, ValidationError
from fastmcp.tools             import ToolResult
from Kekik.konsol              import konsol, failure
import json, pydantic

# HTTP durumunun hata kodu; API gövdesi kendi `code`'unu verirse o geçerlidir. Tabloda olmayan durum sınıfının genel koduna düşer.
CODES     = {
    400 : "INVALID_REQUEST", 401 : "UNAUTHORIZED", 403 : "FORBIDDEN", 404 : "NOT_FOUND", 405 : "METHOD_NOT_ALLOWED", 409 : "CONFLICT",
    413 : "TOO_LARGE", 422 : "INVALID_ARGUMENT", 429 : "RATE_LIMIT", 500 : "INTERNAL", 502 : "UPSTREAM_ERROR", 503 : "UNAVAILABLE",
    504 : "UPSTREAM_TIMEOUT",
}
# Aynı çağrının yeniden denenmesi anlamlı mı: hız sınırı ve geçici hizmet hataları evet; doğrulama ve bulunamadı hayır.
RETRYABLE = {"RATE_LIMIT", "UPSTREAM_ERROR", "UNAVAILABLE", "UPSTREAM_TIMEOUT"}
# Hata iletisinin üst sınırı: API'nin düz metin gövdesi (HTML hata sayfası) sonuca bütün girmesin.
MESSAGE   = 500


def error_data(status, message, code=None, retry_after=None, **extra):
    code = code or CODES.get(status) or ("REQUEST_ERROR" if status < 500 else "SERVER_ERROR")
    data = {"code" : code, "http_status" : status, "message" : message, "retryable" : code in RETRYABLE}
    if retry_after:
        data["retry_after"] = retry_after

    return data | extra


def error_result(status, message, code=None, retry_after=None, **extra):
    """Hata JSON'u metin olarak ve aynı veri structuredContent olarak: istemci metni ayrıştırmadan `code` ve `retryable` okur."""
    data = error_data(status, message, code, retry_after, **extra)
    return ToolResult(content=json.dumps(data, ensure_ascii=False, separators=(",", ":")), structured_content=data, is_error=True)


def body_message(response):
    """API'nin hata gövdesinden ileti ve kod: `message`, `detail` (FastAPI doğrulamasında liste) ya da `hata`; 4xx'te `error` ve `usage`
    de okunur. Gövde JSON değilse düz metin."""
    try:
        body = response.json()
    except ValueError:
        return response.text[:MESSAGE] or response.reason_phrase, None

    if not isinstance(body, dict):
        return str(body)[:MESSAGE], None

    # 5xx gövdesindeki `error` ham istisna metni taşıyabilir: istemciye geçmez.
    keys   = ("message", "detail", "hata") + (("error", "usage") if response.status_code < 500 else ())
    detail = next((body[key] for key in keys if body.get(key)), response.reason_phrase)
    if isinstance(detail, list):
        detail = "; ".join(f"{'.'.join(map(str, item.get('loc', ())[1:]))}: {item.get('msg')}" if isinstance(item, dict) else str(item) for item in detail)

    code = body.get("code")

    return str(detail)[:MESSAGE], code if isinstance(code, str) else None


def timed_out(error):
    # HTTP istemcisi sınıfla değil adla tanınır: FastMCP sürümüne göre httpx ya da httpx2 kullanır (HTTPStatusError, TimeoutException).
    return any("Timeout" in kind.__name__ for kind in type(error).__mro__)


def causes(error):
    while error is not None:
        yield error
        error = error.__cause__ or error.__context__


class Refusal(ToolError):
    """API ucunun 4xx yanıtı (yetki, kota, bulunamadı, doğrulama): beklenen ret, hata değil."""

    def __init__(self, response):
        super().__init__(f"HTTP {response.status_code}")
        self.response = response


async def raise_refusal(response):
    """API istemcisinin yanıt kancası: 4xx, FastMCP'nin durum denetiminden önce `Refusal` olur; gövdeyi `ToolErrors` okur."""
    if 400 <= response.status_code < 500:
        await response.aread()
        raise Refusal(response)


class ToolErrors(Middleware):
    """Araç hatası yapılandırılmış sonuca çevrilir. API ucunun HTTP hatası (4xx `Refusal`, 5xx FastMCP'nin sardığı ToolError; yanıt
    `response`'tadır) durumu, iletisi ve Retry-After'ıyla; argüman doğrulaması 422 ve hatalı alanlarla; bilinmeyen araç adı 404.
    Beklenmeyen hatanın metni yalnız günlüğe yazılır, istemciye genel 500 döner. Zaman aşımı ve beklenmeyen hata iziyle günlüğe yazılır;
    API ucunun yanıtı (4xx, 5xx) yazılmaz, istek günlüğünün satırıdır (`add_request_logging`)."""

    async def on_call_tool(self, context, call_next):
        try:
            return await call_next(context)
        except Exception as hata:
            if isinstance(hata, NotFoundError):
                return error_result(404, "Araç bulunamadı.")

            chain = list(causes(hata))
            if response := next((response for item in chain if hasattr(response := getattr(item, "response", None), "status_code")), None):
                message, code = body_message(response)
                return error_result(response.status_code, message, code, response.headers.get("retry-after"))

            if isinstance(hata, ValidationError):
                # Eksik yol parametresini FastMCP kendi metniyle bildirir, altında pydantic hatası yoktur.
                if not isinstance(cause := hata.__cause__, pydantic.ValidationError):
                    return error_result(422, str(hata))

                errors = cause.errors(include_url=False, include_input=False)
                fields = sorted({".".join(map(str, error["loc"])) for error in errors if error.get("loc")})

                return error_result(422, "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in errors), fields=fields)

            # FastMCP aracın istisnasını kendi ToolError'ıyla sarar: günlüğe sarılan yazılır.
            fields = {"araç" : context.message.name, **failure(hata.__cause__ or hata)}
            if any(timed_out(item) for item in chain):
                konsol.log("MCP aracı zaman aşımına uğradı", fields, "hata")
                return error_result(504, "API ucu zamanında yanıt vermedi.")

            konsol.log("MCP aracı düştü", fields, "hata")

            return error_result(500, "Beklenmeyen bir hata oluştu.")
