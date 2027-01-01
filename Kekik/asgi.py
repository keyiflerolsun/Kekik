# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""ASGI uygulamasını ağa çıkmadan çağıran istemci (httpx2): testler ve uygulamanın kendini çağırması. Dışarı istek `Kekik.http`tedir.
Ek: `Kekik[asgi]`."""

try:
    from httpx2 import ASGITransport, AsyncClient
except ModuleNotFoundError as error:
    raise ModuleNotFoundError("Kekik.asgi için Kekik[asgi] kurulmalı", name=error.name) from error


def app_client(app, ip: str = "127.0.0.1", base_url: str = "http://test", *, raise_app_exceptions: bool = True, root_path: str = "", **options) -> AsyncClient:
    """`async with app_client(app) as client`. `ip` uygulamanın gördüğü istemci adresidir; `raise_app_exceptions=False` uygulamanın hatasını 500
    yanıtı yapar; `options` `AsyncClient`ındır (`headers`, `timeout`). Uygulamanın açılış ve kapanış adımları koşmaz."""
    transport = ASGITransport(app, raise_app_exceptions=raise_app_exceptions, root_path=root_path, client=(ip, 123))

    return AsyncClient(transport=transport, base_url=base_url, **options)
