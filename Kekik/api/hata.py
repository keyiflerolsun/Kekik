# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from starlette.exceptions import HTTPException
from starlette.responses  import JSONResponse
from pydantic             import ValidationError


async def http_error(request, error):
    return JSONResponse({"detail" : error.detail}, status_code=error.status_code, headers=getattr(error, "headers", None))


async def validation_error(request, error):
    messages = [f"{'.'.join(map(str, item['loc']))}: {item['msg']}" for item in error.errors(include_url=False)]
    return JSONResponse({"success" : False, "message" : " | ".join(messages)}, status_code=422)


def add_error_handlers(app):
    """HTTP hatası `{"detail"}`, model doğrulaması 422 `{"success": false, "message"}` JSON gövdesiyle."""
    app.add_exception_handler(HTTPException, http_error)
    app.add_exception_handler(ValidationError, validation_error)
