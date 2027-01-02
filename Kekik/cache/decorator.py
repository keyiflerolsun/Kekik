# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Cache Decorator"""

from collections.abc import Callable
from functools       import wraps
from typing          import Any

from .backends    import MemoryCache, AsyncMemoryCache
from .hybrid      import HybridCache, AsyncHybridCache
from .serializers import make_cache_key

import asyncio, inspect

def kekik_cache[F: Callable[..., Any]](
    ttl: int | None = None,
    unless: Callable[[Any], bool] | None = None,
    use_redis: bool = True,
    max_size: int = 10000,
) -> Callable[[F], F]:
    """
    Fonksiyon sonuçlarını cache'leyen decorator.

    Yöntemde `self` ve `cls` anahtara girmez: sınıfın bütün nesneleri aynı değeri paylaşır. Sonucu nesnenin durumuna bağlı yöntemde
    o durum parametre olarak verilir.

    Asenkron fonksiyonda aynı anda gelen aynı çağrılar tek hesabı bekler; bekleyen kalmasa da hesap sürer, sonucu saklanır.
    `use_redis=False` iken `fonksiyon.cache_clear()` önbelleği boşaltır.

    Args:
        ttl       : Cache geçerlilik süresi (saniye). None = süresiz, 0 ve altı = saklanmaz.
        unless    : True dönerse sonuç cache'lenmez.
        use_redis : True                                   = Redis + memory fallback, False = sadece memory.
        max_size  : Maksimum cache boyutu (LRU eviction).

    Örnekler:
        >>> @kekik_cache(ttl=300)
        ... def hesapla(x, y):
        ...     return x + y

        >>> @kekik_cache(ttl=600, use_redis=False)
        ... async def veri_al(id):
        ...     return await db.fetch(id)

        >>> @kekik_cache(ttl=300, unless=lambda r: r.get("error"))
        ... async def api_call():
        ...     return {"data": "..."}
    """

    # Parametresiz kullanım: @kekik_cache
    if callable(ttl):
        func = ttl
        return kekik_cache(ttl=None, unless=unless, use_redis=use_redis, max_size=max_size)(func)

    def decorator(func: F) -> F:

        if inspect.iscoroutinefunction(func):
            return _wrap_async(func, ttl, unless, use_redis, max_size)

        return _wrap_sync(func, ttl, unless, use_redis, max_size)

    return decorator


def _wrap_sync(
    func      : Callable,
    ttl       : int | None,
    unless    : Callable | None,
    use_redis : bool,
    max_size  : int,
) -> Callable:
    """Senkron fonksiyonu cache wrapper'ı ile sar."""

    cache          = HybridCache(ttl, max_size) if use_redis else MemoryCache(ttl, max_size)
    func.__cache__ = cache

    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            key = make_cache_key(func, args, kwargs)
        except TypeError:
            return func(*args, **kwargs)

        # Cache hit?
        try:
            return cache.get(key)
        except KeyError:
            pass

        # Cache miss - hesapla
        result = func(*args, **kwargs)

        # Unless kontrolü
        if unless is None or not unless(result):
            cache.set(key, result)

        return result

    if not use_redis:
        wrapper.cache_clear = cache.clear

    return wrapper


def _wrap_async(
    func      : Callable,
    ttl       : int | None,
    unless    : Callable | None,
    use_redis : bool,
    max_size  : int,
) -> Callable:
    """Asenkron fonksiyonu cache wrapper'ı ile sar."""

    cache          = AsyncHybridCache(ttl, max_size) if use_redis else AsyncMemoryCache(ttl, max_size)
    func.__cache__ = cache

    @wraps(func)
    async def wrapper(*args, **kwargs):
        try:
            key = make_cache_key(func, args, kwargs)
        except TypeError:
            return await func(*args, **kwargs)

        # Cache hit?
        try:
            return await cache.get(key)
        except KeyError:
            pass

        async def compute():
            result = await func(*args, **kwargs)

            # Önbellek bu sırada boşaltıldıysa eski sonuç geri yazılmaz
            if cache.futures.get(key) is asyncio.current_task() and (unless is None or not unless(result)):
                await cache.set(key, result)

            return result

        def forget(task):
            if cache.futures.get(key) is task:
                del cache.futures[key]

            # İstisna okunmuş sayılır: bekleyeni kalmayan işin hatasını döngü günlüğe yazmasın
            _ = task.cancelled() or task.exception()

        if (task := cache.futures.get(key)) is None:
            task = cache.futures[key] = asyncio.create_task(compute())
            task.add_done_callback(forget)

        # Bekleyenin iptali hesaba geçmez
        await asyncio.wait((task,))

        return task.result()

    if not use_redis:
        wrapper.cache_clear = cache.clear

    return wrapper
