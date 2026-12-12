# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Önbelleğin Redis bağlantısı. Redis isteğe bağlıdır: yoksa, kapalıysa ya da yanıt vermiyorsa önbellek süreç belleğiyle sürer."""

import asyncio
import threading
import time
import weakref

import redis
import redis.asyncio as redis_async
from redis.retry         import Retry
from redis.asyncio.retry import Retry as AsyncRetry
from redis.backoff       import NoBackoff


class RedisConfig:
    """Redis bağlantı ayarları; uygulama ilk önbellek çağrısından önce verir (`RedisConfig.HOST = "redis"`). Önbellek işlemi kısa
    sürelidir: zaman aşımı ve hatada yeniden deneme yok, bekleyen istek uzamaz. Redis hata verince `PAUSE` saniye denenmez, sonra
    yeniden denenir (açılışta kapalı olan Redis de)."""
    HOST            : str          = "127.0.0.1"
    PORT            : int          = 6379
    DB              : int          = 0
    PASSWORD        : str   | None = None
    MAX_CONNECTIONS : int          = 50
    # Canlı ölçüm (aynı ağdaki Redis): GET p99.9 0,74 ms, ilk bağlantı 12 ms. 0,25 sn bunun yüzlerce katı; yanıt vermeyen Redis'te
    # çağrı başına bekleme 5 sn zaman aşımı ve yeniden denemeyle 20 sn'ydi, bu sınırla en çok bir kez 0,25 sn.
    TIMEOUT         : float        = 0.25
    PAUSE           : float        = 30


_lock                                      = threading.Lock()
_down_until                                = 0.0
_sync_pool   : redis.ConnectionPool | None = None
_async_pools : weakref.WeakKeyDictionary   = weakref.WeakKeyDictionary()


def _pool_kwargs(asynchronous: bool = False) -> dict:
    return {
        "host"                   : RedisConfig.HOST,
        "port"                   : RedisConfig.PORT,
        "db"                     : RedisConfig.DB,
        "password"               : RedisConfig.PASSWORD,
        "max_connections"        : RedisConfig.MAX_CONNECTIONS,
        "socket_timeout"         : RedisConfig.TIMEOUT,
        "socket_connect_timeout" : RedisConfig.TIMEOUT,
        "retry"                  : (AsyncRetry if asynchronous else Retry)(NoBackoff(), 0),
    }


def redis_failed() -> None:
    """Redis işlemi düştü: `PAUSE` saniye Redis denenmez."""
    global _down_until
    _down_until = time.monotonic() + RedisConfig.PAUSE


def _paused() -> bool:
    return time.monotonic() < _down_until


def get_sync_redis() -> redis.Redis | None:
    """Senkron istemci; Redis ara verdiyse None."""
    global _sync_pool
    if _paused():
        return None
    with _lock:
        if _sync_pool is None:
            _sync_pool = redis.ConnectionPool(**_pool_kwargs())
    return redis.Redis(connection_pool=_sync_pool)


async def get_async_redis() -> redis_async.Redis | None:
    """Asenkron istemci; Redis ara verdiyse None. Havuz olay döngüsü başınadır: bağlantı açıldığı döngüye bağlıdır."""
    if _paused():
        return None
    loop = asyncio.get_running_loop()
    with _lock:
        if (pool := _async_pools.get(loop)) is None:
            pool = _async_pools[loop] = redis_async.ConnectionPool(**_pool_kwargs(asynchronous=True))
    return redis_async.Redis(connection_pool=pool)


def close_pools() -> None:
    """Havuzları bırakır (süreç kapanışı); ara durumu da sıfırlanır."""
    global _sync_pool, _down_until
    with _lock:
        if _sync_pool is not None:
            _sync_pool.disconnect()
        _sync_pool, _down_until = None, 0.0
        _async_pools.clear()


async def aclose_pools() -> None:
    """Bu döngünün asenkron havuzunu kapatır, ötekileri bırakır."""
    with _lock:
        pool = _async_pools.pop(asyncio.get_running_loop(), None)
    if pool is not None:
        await pool.disconnect()
    close_pools()
