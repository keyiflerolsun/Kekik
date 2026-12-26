# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""FastAPI uygulamasının API uçlarından MCP sunucusu (FastMCP.from_fastapi): araç sözleşmesi API'nin kendisidir, ikinci yüzey yazılmaz.
Tek adres `/mcp` (durumsuz, JSON yanıt), araç hatası yapılandırılmış sonuç (`code`, `http_status`, `message`, `retryable`). Ek:
`Kekik[mcp]`; paket kökü (Kekik) bu modülü içe aktarmaz."""

from .sunucu import setup_mcp, mount_mcp, operation_id, REQUIRED
from .hata   import ToolErrors, error_data, error_result
