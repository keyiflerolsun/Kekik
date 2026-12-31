# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from contextlib import asynccontextmanager
import asyncio


class RequestLimiter:
    """Eşzamanlı istek sınırı: bütün istekler için `global_limit`, alan adı başına `domain_limit`."""

    def __init__(self, global_limit: int = 200, domain_limit: int = 50):
        self.global_semaphore                   = asyncio.Semaphore(global_limit)
        self.domain_limit                       = domain_limit
        # Alan adı → [semafor, tutan + bekleyen sayısı]; son çıkan kaydı siler, sözlük yalnız o an kullanılan alanları tutar.
        self.domains          : dict[str, list] = {}

    @asynccontextmanager
    async def slot(self, domain: str):
        """Alan adının semaforunu tutar. Kayıt bekleyenlerle birlikte sayılır: bekleyen varken silinip aynı alana ikinci semafor
        açılmaz. Sayım await'siz adımlarda yapılır, kilit gerekmez."""
        entry     = self.domains.setdefault(domain, [asyncio.Semaphore(self.domain_limit), 0])
        entry[1] += 1
        try:
            async with entry[0]:
                yield
        finally:
            entry[1] -= 1
            if not entry[1]:
                del self.domains[domain]
