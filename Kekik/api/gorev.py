# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from Kekik.konsol import konsol
import asyncio, functools


_bg_tasks : set[asyncio.Task] = set()

def spawn_task(coro) -> asyncio.Task:
    """
    Fire-and-forget bir coroutine'i güvenli şekilde başlatır.
    asyncio.create_task()'in dönüş değeri saklanmazsa event loop task'a yalnızca
    weak reference tutar - hiçbir güçlü referans kalmazsa GC task'ı ÇALIŞIRKEN silebilir.
    """
    task = asyncio.create_task(coro)
    _bg_tasks.add(task)
    task.add_done_callback(_bg_tasks.discard)
    return task


async def wait_spawned_tasks():
    """Bu döngüde spawn_task() ile başlatılmış görevler bitene dek bekler; beklerken başlatılanlar da beklenir. Başka döngünün
    görevi beklenemez, atlanır. İptal edilen görev hata sayılmaz; ötekilerin ilk hatası, hepsi bittikten sonra yükselir."""
    loop, seen = asyncio.get_running_loop(), {asyncio.current_task()}
    # Her görev bir kez beklenir: bitmiş görevleri alan gather döngüye dönmeden biter, kümeden çıkaran geri çağrı çalışmadan aynı
    # görevler yeniden bulunurdu.
    while tasks := [task for task in _bg_tasks if task.get_loop() is loop and task not in seen]:
        seen.update(tasks)
        results = await asyncio.gather(*tasks, return_exceptions=True)
        if error := next((r for r in results if isinstance(r, Exception)), None):
            raise error


def cancel_spawned_tasks():
    """Shutdown sırasında spawn_task() ile başlatılmış tüm task'ları iptal eder."""
    for task in list(_bg_tasks):
        task.cancel()


def prune_bounded_cache(cache: dict, max_entries: int = 5000):
    """
    Basit boyut sınırı: limit aşılırsa en eski kayıtları sil (FIFO, insertion-order dict).
    Negative-cache / inflight sözlüklerinin süresiz büyümesini engellemek için.
    """
    overflow = len(cache) - max_entries
    if overflow > 0:
        for key in list(cache.keys())[:overflow]:
            cache.pop(key, None)


# Thundering Herd Protection: Aynı parametrelerle gelen eşzamanlı istekleri birleştir
_inflight_requests : dict[str, asyncio.Future] = {}
_inflight_lock                                 = asyncio.Lock()

def cache_miss_protection(func):
    """
    Cache miss durumunda aynı parametrelerle gelen eşzamanlı istekleri birleştirir.
    İlk istek API'ye gider, diğerleri aynı sonucu bekler.
    Bu sayede 1000 eşzamanlı istek = 1 API çağrısı olur.

    Hem class metodları (self ile) hem de standalone fonksiyonlar için çalışır.
    """
    @functools.wraps(func)
    async def wrapper(*args, **kwargs):
        # Anahtar: modül ve tam ad (aynı adlı iki işlev ayrışır) + parametreler
        key = f"{func.__module__}.{func.__qualname__}:{args}:{sorted(kwargs.items())}"

        is_leader = False
        async with _inflight_lock:
            if key in _inflight_requests:
                # Başka bir istek zaten bu veriyi çekiyor - ona katıl
                future = _inflight_requests[key]
            else:
                # İlk istek - lider ol
                future = asyncio.get_running_loop().create_future()
                _inflight_requests[key] = future
                is_leader = True

        if is_leader:
            # API'den veriyi çek (lock dışında - non-blocking)
            try:
                result = await func(*args, **kwargs)
                future.set_result(result)
            except asyncio.CancelledError:
                # Lider iptal olursa (request timeout) future çözülmeden kalıp takipçileri kilitlemesin
                future.cancel()
                raise
            except Exception as e:
                future.set_exception(e)
            finally:
                async with _inflight_lock:
                    _inflight_requests.pop(key, None)

        # Bekleyenin iptali ortak sonucu iptal etmez: lider ve öteki bekleyenler sonucunu alır.
        return await asyncio.shield(future)

    return wrapper


def async_singleton_task(timeout: float = 7.5):
    """
    Aynı fonksiyon + parametreler için gelen eşzamanlı çağrıları tek bir async task'e çevirir.
    Task bitene kadar gelen çağrılar aynı task'in sonucunu bekler.
    Hata veya timeout durumunda task iptal edilir ve None döner.

    Hem class metodları (self ile) hem de standalone fonksiyonlar için çalışır.
    """
    # Global storage for standalone functions
    _standalone_tasks : dict[str, asyncio.Task] = {}
    _standalone_lock                            = asyncio.Lock()

    def decorator(func):
        name       = f"{func.__module__}.{func.__qualname__}"
        tasks_attr = f"__singleton_tasks__{name}"
        lock_attr  = f"__singleton_lock__{name}"

        def _make_key(args, kwargs) -> str:
            """Parametrelerden unique key oluştur"""
            try:
                return f"{name}:{args}:{sorted(kwargs.items())}"
            except TypeError:
                # Hashlenemez parametreler için repr kullan
                return f"{name}:{repr(args)}:{repr(sorted(kwargs.items(), key=str))}"

        def _is_method_call(args) -> bool:
            """İlk argüman bir instance mı kontrol et (self)"""
            if not args:
                return False
            first_arg = args[0]
            # __dict__ veya __slots__ varsa muhtemelen bir instance
            return hasattr(first_arg, '__dict__') or hasattr(first_arg, '__slots__')

        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            # Class metodu mu yoksa standalone fonksiyon mu?
            if _is_method_call(args):
                # Class metodu - instance üzerinde storage
                self = args[0]

                # Lock yoksa oluştur
                lock = getattr(self, lock_attr, None)
                if lock is None:
                    lock = asyncio.Lock()
                    setattr(self, lock_attr, lock)

                # Tasks dict yoksa oluştur
                tasks = getattr(self, tasks_attr, None)
                if tasks is None:
                    tasks = {}
                    setattr(self, tasks_attr, tasks)
            else:
                # Standalone fonksiyon - global storage
                lock  = _standalone_lock
                tasks = _standalone_tasks

            # Parametrelere göre unique key
            key = _make_key(args, kwargs)

            # Task yoksa veya bitmişse oluştur
            async with lock:
                task = tasks.get(key)
                if task is None or task.done():
                    task = asyncio.create_task(func(*args, **kwargs))
                    tasks[key] = task

            # Kilit dışında task'in sonucunu bekle. Bekleyenin kendi iptali ortak görevi iptal etmez (shield); süre aşımı ve hata ise
            # görevi herkes için bitirir, görevi bu yüzden iptal edilmiş bekleyen de None alır.
            try:
                result = await asyncio.wait_for(asyncio.shield(task), timeout=timeout)
            except asyncio.CancelledError:
                if asyncio.current_task().cancelling() or not task.cancelled():
                    raise
                konsol.log("Görev düştü", {"görev" : name, "hata" : "başka bekleyenin süre aşımında iptal edildi"}, "hata")
                return None
            except Exception as exc:
                # Task temizle
                async with lock:
                    current = tasks.get(key)
                    if current is task:
                        tasks.pop(key, None)

                # Task hâlâ çalışıyorsa iptal et
                if not task.done():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)

                konsol.log("Görev düştü", {"görev" : name, "hata" : f"{type(exc).__name__}: {exc}"}, "hata")
                return None

            # Başarılı tamamlanma - biten task'i dict'ten çıkar (memory leak önleme)
            async with lock:
                if tasks.get(key) is task:
                    tasks.pop(key, None)

            return result

        return wrapper

    return decorator


def scheduler_lock(redis, ttl_seconds: int, scope: str):
    """Zamanlanmış görev bütün işçilerde aynı dönemde bir kez koşar: Redis SET NX kilidini alan işçi koşar, ötekiler atlar (None).
    `scope` kilidin sahibidir (uygulama adı): aynı Redis'i paylaşan uygulamaların aynı adlı görevleri birbirinin kilidini almaz.
    Kilit başarıda dönem (`ttl_seconds`, görevin aralığı) boyunca tutulur: işçilerin zamanlayıcıları farklı anlarda tetiklenir, erken
    bırakılan kilidi geç tetiklenen işçi yeniden alıp görevi ikinci kez koşuyordu. Hata olursa kilit bırakılır, sonraki tetik yeniden
    dener."""
    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            key = f"lock:scheduler:{scope}:{func.__name__}"
            if not await redis.set(key, "locked", ex=ttl_seconds, nx=True):
                return None
            try:
                return await func(*args, **kwargs)
            except Exception:
                await redis.delete(key)
                raise

        return wrapper
    return decorator
