# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Hybrid önbellek: Redis + süreç belleği yedeği (senkron ve asenkron)."""

from typing       import Any
from .backends    import BaseCache, MemoryCache, AsyncMemoryCache, ItemAccess
from .redis_pool  import get_sync_redis, get_async_redis, redis_failed
from .serializers import serialize, deserialize


def _decoded(data) -> tuple[bool, Any]:
    """Redis'ten okunan değer: (bulundu mu, değer); boş ya da çözülemeyen değer bulunmamış sayılır, bellek denenir."""
    if data is None:
        return False, None

    try:
        return True, deserialize(data)
    except ValueError:
        return False, None


def _encoded(client, value: Any):
    """Redis'e yazılacak metin; Redis yoksa ya da değer JSON'a çevrilemiyorsa None (değer yalnız bellekte durur)."""
    try:
        return serialize(value) if client else None
    except TypeError:
        return None


# -----------------------------------------------------
# Hybrid Cache (Redis + Memory Fallback)
# -----------------------------------------------------
class HybridCache(ItemAccess, BaseCache):
    """
    Senkron hybrid cache.
    Önce Redis'e yazar/okur; Redis yoksa ya da düşerse süreç belleğini kullanır. JSON'a çevrilemeyen değer yalnız bellekte durur.
    Redis'in her hatası (bağlantı, zaman aşımı, beklenmeyen yanıt) çağrıyı düşürmez: önbellek bellekle sürer.
    """

    def __init__(self, ttl: int | None = None, max_size: int = 10000):
        self._ttl    = ttl
        self._memory = MemoryCache(ttl, max_size)

    def get(self, key: str) -> Any:
        if self._memory.off:
            raise KeyError(key)

        if client := get_sync_redis():
            try:
                data = client.get(key)
            except Exception:
                redis_failed()
            else:
                found, value = _decoded(data)
                if found:
                    return value

        return self._memory.get(key)

    def set(self, key: str, value: Any) -> None:
        if self._memory.off:
            return

        client = get_sync_redis()
        if (data := _encoded(client, value)) is not None:
            try:
                client.set(key, data, ex=self._ttl)
                return
            except Exception:
                redis_failed()

        self._memory.set(key, value)


# -----------------------------------------------------
# Async Hybrid Cache
# -----------------------------------------------------
class AsyncHybridCache(BaseCache):
    """
    Asenkron hybrid cache.
    Önce Redis'e yazar/okur; Redis yoksa ya da düşerse süreç belleğini kullanır. JSON'a çevrilemeyen değer yalnız bellekte durur.
    Redis'in her hatası (bağlantı, zaman aşımı, beklenmeyen yanıt) çağrıyı düşürmez: önbellek bellekle sürer.
    """

    def __init__(self, ttl: int | None = None, max_size: int = 10000):
        self._ttl    = ttl
        self._memory = AsyncMemoryCache(ttl, max_size)
        self.futures = self._memory.futures  # Decorator için

    async def get(self, key: str) -> Any:
        if self._memory.off:
            raise KeyError(key)

        if client := await get_async_redis():
            try:
                data = await client.get(key)
            except Exception:
                redis_failed()
            else:
                found, value = _decoded(data)
                if found:
                    return value

        return await self._memory.get(key)

    async def set(self, key: str, value: Any) -> None:
        if self._memory.off:
            return

        client = await get_async_redis()
        if (data := _encoded(client, value)) is not None:
            try:
                await client.set(key, data, ex=self._ttl)
                return
            except Exception:
                redis_failed()

        await self._memory.set(key, value)
