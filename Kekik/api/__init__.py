# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""FastAPI uygulamalarının ortak çekirdeği: uvicorn yöneticisi, statik dosya, şablon ortamı, hata gövdeleri, güvenlik başlıkları,
paylaşımlı HTTP istemcisi, arka plan görevleri, canlı akış (SSE), istemci adresi, bot tespiti, istek günlüğü ve zaman yardımcıları.
Ek: `Kekik[api]`; paket kökü (Kekik) bu modülü içe aktarmaz."""

from .sunucu   import SERVER, basla, log_worker_ready
from .guvenlik import SECURITY_HEADERS, add_security_headers
from .yayin    import Signal, event, event_stream
from .statik   import BuiltOnlyStaticFiles
from .sablon   import html_templates
from .hata     import add_error_handlers
from .ag       import USER_AGENT, RequestLimiter, GlobalClient, global_request
from .gorev    import spawn_task, wait_spawned_tasks, cancel_spawned_tasks, prune_bounded_cache, cache_miss_protection, async_singleton_task, scheduler_lock
from .bot      import BOT_UA_PATTERNS, detect_bot, bot_chart
from .istemci  import TRUSTED_PROXIES, trusted_proxy, request_ip
from .seri     import day_window, hourly_counts
from .zaman    import datetime_now, datetime_str, str2datetime, to_turkey_time, to_usa_time, turkey_date_to_utc
from .istek    import add_request_logging, masked_data, request_document
from .konum    import ip_location
