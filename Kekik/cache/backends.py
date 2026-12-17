# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Cache Backend Sınıfları - In-Memory (senkron ve asenkron); Redis'li hybrid önbellek `hybrid.py`'de."""

import asyncio
import threading
import time
from abc    import ABC, abstractmethod
from typing import Any


# -----------------------------------------------------
# Base Cache Interface
# -----------------------------------------------------
class BaseCache(ABC):
    """Cache interface - tüm cache implementasyonları bu sınıftan türer."""

    @abstractmethod
    def get(self, key: str) -> Any:
        """Cache'ten değer al."""
        ...

    @abstractmethod
    def set(self, key: str, value: Any) -> None:
        """Cache'e değer yaz."""
        ...


# -----------------------------------------------------
# Ortak bellek deposu (LRU + TTL)
# -----------------------------------------------------
class _MemoryStore:
    """Senkron ve asenkron bellek önbelleğinin ortak deposu: değer, yazım zamanı ve erişim sayısı; TTL ve LRU eviction."""

    def __init__(self, ttl: int | None = None, max_size: int = 10000):
        self._ttl                         = ttl
        self._max_size                    = max_size
        self._data     : dict[str, Any]   = {}
        self._times    : dict[str, float] = {}
        self._access   : dict[str, int]   = {}

    def _drop_expired(self) -> None:
        """Süresi dolmuş entry'leri temizle."""
        for key in list(self._data.keys()):
            if self._is_expired(key):
                self._remove(key)

    def _is_expired(self, key: str) -> bool:
        """Key'in süresinin dolup dolmadığını kontrol et."""
        if self._ttl is None:
            return False
        timestamp = self._times.get(key)
        return timestamp is not None and (time.time() - timestamp > self._ttl)

    def _remove(self, key: str) -> None:
        """Key'i cache'ten sil."""
        self._data.pop(key, None)
        self._times.pop(key, None)
        self._access.pop(key, None)

    def _evict_lru(self) -> None:
        """En az kullanılan entry'yi sil (LRU)."""
        if self._access:
            lru_key = min(self._access, key=self._access.get)
            self._remove(lru_key)

    def _read(self, key: str) -> Any:
        if self._is_expired(key):
            self._remove(key)

        if key not in self._data:
            raise KeyError(key)

        self._access[key] = self._access.get(key, 0) + 1
        return self._data[key]

    def _write(self, key: str, value: Any) -> None:
        # Kapasite kontrolü
        if len(self._data) >= self._max_size and key not in self._data:
            self._evict_lru()

        self._data[key]   = value
        self._access[key] = 0
        if self._ttl:
            self._times[key] = time.time()


class ItemAccess:
    """`cache[key]` okuması ve yazımı (senkron önbellekler)."""

    def __getitem__(self, key: str) -> Any:
        return self.get(key)

    def __setitem__(self, key: str, value: Any) -> None:
        self.set(key, value)


# -----------------------------------------------------
# In-Memory Cache (LRU + TTL)
# -----------------------------------------------------
class MemoryCache(_MemoryStore, ItemAccess, BaseCache):
    """
    Thread-safe in-memory cache.
    TTL ve LRU eviction destekler.
    """

    def __init__(self, ttl: int | None = None, max_size: int = 10000):
        super().__init__(ttl, max_size)
        self._lock = threading.RLock()

        # Cleanup thread
        if ttl:
            self._start_cleanup_thread(min(ttl, 3600))

    def _start_cleanup_thread(self, interval: int) -> None:
        """Arka plan temizlik thread'i başlat."""
        def cleanup_loop():
            while True:
                time.sleep(interval)
                self._cleanup_expired()

        thread = threading.Thread(target=cleanup_loop, daemon=True)
        thread.start()

    def _cleanup_expired(self) -> None:
        with self._lock:
            self._drop_expired()

    def get(self, key: str) -> Any:
        with self._lock:
            return self._read(key)

    def set(self, key: str, value: Any) -> None:
        with self._lock:
            self._write(key, value)


# -----------------------------------------------------
# Async Memory Cache
# -----------------------------------------------------
class AsyncMemoryCache(_MemoryStore, BaseCache):
    """
    Asenkron in-memory cache.
    TTL ve LRU eviction destekler.
    """

    def __init__(self, ttl: int | None = None, max_size: int = 10000):
        super().__init__(ttl, max_size)
        self.futures       : dict[str, asyncio.Future] = {}
        self._cleanup_task : asyncio.Task | None       = None

    def _ensure_cleanup(self) -> None:
        """Cleanup task'in çalıştığından emin ol."""
        if self._cleanup_task is None and self._ttl:
            try:
                loop               = asyncio.get_running_loop()
                self._cleanup_task = loop.create_task(self._cleanup_loop())
            except RuntimeError:
                pass

    async def _cleanup_loop(self) -> None:
        """Periyodik temizlik döngüsü."""
        interval = min(self._ttl, 3600) if self._ttl else 3600
        while True:
            await asyncio.sleep(interval)
            self._drop_expired()

    def _remove(self, key: str) -> None:
        super()._remove(key)
        self.futures.pop(key, None)

    async def get(self, key: str) -> Any:
        self._ensure_cleanup()
        return self._read(key)

    async def set(self, key: str, value: Any) -> None:
        self._ensure_cleanup()
        self._write(key, value)
