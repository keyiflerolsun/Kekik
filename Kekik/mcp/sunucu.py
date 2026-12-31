# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from fastmcp                          import FastMCP
from fastmcp.server.providers.openapi import MCPType, OpenAPIProvider
from fastmcp.server.dependencies      import get_http_headers, get_http_request
from fastmcp.utilities.lifespan       import combine_lifespans
from mcp.server.transport_security    import DEFAULT_MAX_REQUEST_BODY_SIZE
from starlette.requests               import Request
from starlette.responses              import JSONResponse
from starlette.routing                import Route
from Kekik.konsol                     import KutuphaneKaydi
from .hata                            import ToolErrors, raise_refusal
import copy, fastmcp, httpx2, logging, re

# Dinleme akışı (`subscriptions/listen`) kapalı: araç listesi süreç içinde değişmez. FastMCP ayarı sunucu kurulurken okur: sunucusunu
# kendi kuran uygulama (`mount_mcp`) bu modülü ondan önce içe aktarır.
fastmcp.settings.enable_subscriptions_listen = False

# FastMCP içe aktarılırken kendi yazıcılarını kurar, `log_enabled` o andan sonra etkisizdir: yerlerine konsol köprüsü geçer. Araç
# çağrısının hatası (`call_tool`) köprüden geçmez, onu `ToolErrors` ve istek günlüğü yazar.
bridge = KutuphaneKaydi(logging.WARNING)
bridge.addFilter(lambda record: not (record.name == "fastmcp.server.server" and record.funcName == "call_tool"))
logging.getLogger("fastmcp").handlers = [bridge]

PATH            = "/mcp"
# Durumsuz MCP yalnız POST alır; GET (akış), HEAD (GET'in başlığı) ve DELETE (oturum sonu) çatının yanıtı yerine uygulamanın
# biçimiyle reddedilir.
REFUSED_METHODS = ("GET", "HEAD", "DELETE")
API_PREFIX      = re.compile(r"^/api/v\d+/?")
# Eksikliğini kendi iletisiyle söyleyen ucun parametresi (`Query(None, json_schema_extra=REQUIRED)`): uçta isteğe bağlı, araçta zorunlu.
REQUIRED        = {"x-required" : True}


def operation_id(route) -> str:
    """FastAPI `generate_unique_id_function`: MCP araç adı. API uçlarında yol ve yöntem (`/api/v1/hisse/{kod}` GET → `hisse_kod_get`),
    ötekilerde rota adı ve yol; adlar çakışmaz."""
    method = sorted(route.methods or ["get"])[0].lower()
    api    = API_PREFIX.match(route.path)
    slug   = re.sub(r"[{}]", "", route.path[api.end():] if api else route.path).strip("/").replace("/", "_")
    if api:
        return f"{slug or route.name}_{method}"

    return f"{route.name}_{slug}_{method}" if slug else f"{route.name}_{method}"


async def forward_user_agent(request):
    # Araç, API ucunu uygulamanın içinden çağırır: istek günlüğünde cihaz iç istemci (python-httpx) değil MCP istemcisi görünsün.
    if user_agent := get_http_headers().get("user-agent"):
        request.headers["user-agent"] = user_agent


def as_caller(app):
    """Aracın iç isteğini uygulamaya MCP isteğini gönderenin adresiyle (`scope["client"]`) verir. Başlıklar da aynı olduğundan uç
    istemci adresini dış istekteki gibi çözer: proxy başlığına güvenen kural iç isteği yerel proxy sanmaz. HTTP dışı (bellek içi)
    istemcide iç istek yerel adresle kalır."""

    async def asgi(scope, receive, send):
        try:
            peer = get_http_request().client
        except RuntimeError:
            peer = None

        if peer is not None and scope["type"] == "http":
            scope = dict(scope, client=(peer.host, peer.port))

        await app(scope, receive, send)

    return asgi


def refuse(request, status: int, message: str):
    """405 ve 413 yanıtının varsayılan gövdesi; `mount_mcp(refuse=...)` uygulamanın kendi hata biçimini verir."""
    return JSONResponse({"detail" : message}, status_code=status)


class Scoped:
    """MCP uygulamasının bir yolu, uygulamanın router'ında. Kapsam kopyalanır: iç router uygulamanın kapsamını
    (`endpoint`, `route`) ezmez."""

    def __init__(self, app, path):
        self.app, self.path = app, path

    async def __call__(self, scope, receive, send):
        await self.app(dict(scope, path=self.path), receive, send)


class Endpoint(Scoped):
    """`/mcp` ucu: GET/HEAD/DELETE 405, bildirilen gövde `body_limit`'i aşarsa 413 (gövde okunmadan); `/mcp/` istekleri `/mcp`'ye gelir.
    `body_limit` öznitelik olarak durur: uygulamanın gövde sınırı katmanı uç başına sınırı buradan okuyabilir. Sayı olmayan
    content-length ön denetimi atlar; okunan gövdeyi aynı sınırla MCP uygulaması sayar."""

    def __init__(self, app, refuse, body_limit):
        super().__init__(app, PATH)
        self.refuse, self.body_limit = refuse, body_limit

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            if scope["method"] in REFUSED_METHODS:
                response = self.refuse(Request(scope), 405, "Bu adres yalnız POST isteğiyle kullanılır.")
                response.headers["Allow"] = "POST"

                return await response(scope, receive, send)

            length = dict(scope["headers"]).get(b"content-length", b"")
            if length.isdigit() and int(length) > self.body_limit:
                return await self.refuse(Request(scope), 413, "İstek gövdesi çok büyük.")(scope, receive, send)

        await super().__call__(scope, receive, send)


def mount_mcp(app, server: FastMCP, refuse=refuse, body_limit: int = DEFAULT_MAX_REQUEST_BODY_SIZE, slash: bool = True):
    """MCP sunucusunu uygulamanın kendi router'ına `/mcp` yoluyla ekler, alt yola bağlamaz: istek uygulamanın middleware'lerinden
    (istek günlüğü, hız sınırı) geçer. Sunucunun öteki yolları (yetkilendirme, `.well-known`) da eklenir. `refuse(request, status,
    message)`: 405/413 yanıtı. `slash`: `/mcp/` de aynı uç (uygulamanın eğik çizgi yönlendirmesi, 307, bazı istemcilerde POST'u
    düşürüyordu). Eklenen rotaların adı `mcp:` ile başlar (`mcp:/mcp`): Python işlev adında `:` olmadığından uygulamanın
    rotalarıyla karışmaz. Sunucusunu kendi kuran uygulama araç hatasını kendi middleware'iyle (`ToolErrors` gibi) yazar: çatının araç
    hatası satırı günlüğe geçmez."""
    mcp_app = server.http_app(path=PATH, stateless_http=True, json_response=True, transport="http", max_request_body_size=body_limit)
    routes  = []
    for route in mcp_app.routes:
        endpoint = Endpoint(mcp_app, refuse, body_limit) if route.path == PATH else Scoped(mcp_app, route.path)
        routes  += [Route(route.path, endpoint=endpoint, name=f"mcp:{route.path}")]
        if route.path == PATH and slash:
            routes += [Route(PATH + "/", endpoint=endpoint, name=f"mcp:{PATH}/")]

    # Sabit yollar uygulamanın rotalarından önce: uygulamanın genel yolu (`/{dil}` gibi) `/mcp`'yi önce yakalamasın.
    app.router.routes[:0] = routes
    app.router.lifespan_context = combine_lifespans(app.router.lifespan_context, mcp_app.lifespan)

    return mcp_app


def tool_spec(spec: dict) -> dict:
    """OpenAPI belgesinin araçlara giden kopyası. Başlık parametresi araçta görünmez: değeri MCP bağlantısının başlığından gelir.
    `REQUIRED` işaretli parametre araçta zorunludur."""
    spec = copy.deepcopy(spec)
    for path in spec.get("paths", {}).values():
        for operation in path.values():
            if not isinstance(operation, dict) or "parameters" not in operation:
                continue

            operation["parameters"] = [parameter for parameter in operation["parameters"] if parameter.get("in") != "header"]
            for parameter in operation["parameters"]:
                if parameter.get("schema", {}).pop("x-required", False):
                    parameter["required"] = True

    return spec


def setup_mcp(app, name: str, version: str, instructions: str, tag: str = "api_v1", exclude: tuple[str, ...] = (), **mount) -> FastMCP:
    """`tag` etiketli API uçları araç olur (`exclude`: dışarıda kalacak operation_id'ler); sunucu `mount_mcp` ile bağlanır (`mount`
    onun seçenekleri). `version`: araç sözleşmesinin son değiştiği gün (initialize serverInfo.version); verilmezse çatı kendi
    sürümünü yazardı."""

    def route_map(route, kind):
        return kind if tag in route.tags and route.operation_id not in exclude else MCPType.EXCLUDE

    # İç istek MCP isteğinin başlıklarını (API anahtarı, proxy başlıkları) ve gönderen adresini taşır: uç aracı doğrudan çağrılmış
    # gibi yetkilendirir ve sınırlar. Çatı authorization ve cookie'yi geçirmez; user-agent'ı kanca yazar (çatı kendisininkini öne koyar).
    client   = httpx2.AsyncClient(
        transport   = httpx2.ASGITransport(app=as_caller(app)),
        base_url    = "http://fastapi",
        event_hooks = {"request" : [forward_user_agent], "response" : [raise_refusal]},
    )
    provider = OpenAPIProvider(openapi_spec=tool_spec(app.openapi()), client=client, route_map_fn=route_map)
    server   = FastMCP(name=name, version=version, instructions=instructions, providers=[provider])
    server.add_middleware(ToolErrors())
    mount_mcp(app, server, **mount)

    return server
