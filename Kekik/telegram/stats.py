# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Botun kullanım sayıları ve Telegram bağlantısının son yanıtı: `KEKIK_LOG_DIR`deki stats.json. Dosyada yalnız sayı, saat ve koddaki işleyici
adı durur; üyenin kimliği, adı ve yazdığı geçmez."""

from telethon                      import events
from telethon.tl.functions.updates import GetStateRequest
from Kekik.konsol                  import konsol
from .veri                         import dosya_yaz
from bisect                        import bisect_left
from contextlib                    import suppress
from contextvars                   import ContextVar
from dataclasses                   import dataclass, field
from datetime                      import date, datetime
from hashlib                       import blake2b
from pathlib                       import Path
from time                          import monotonic
import asyncio, json, os, secrets

DAYS         = 30
SAVE_SECONDS = 60
PING_SECONDS = 300
PING_TIMEOUT = 60
RECENT       = 5  # son bu kadar komutun sonucu tutulur: hepsi düştüyse bot açık ama çalışmıyordur
TYPING       = 5  # sn; satır içi arama her tuşta gelir, bu arayla süren yazma tek aramadır
INLINE       = "satır içi arama"

# Yanıt süresi (sn) hangi aralığa düştüyse o sayaç artar; son sayaç en büyük sınırı aşanlardır
LIMITS = (0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1, 1.5, 2, 3, 5, 8, 13, 20, 30, 60)


@dataclass
class Call:
    """Süren işleyici. `results` aramanın bildirdiği sonuç sayısıdır."""

    name    : str
    sender  : int | None
    inline  : bool
    began   : float      = field(default_factory=monotonic)
    failed  : bool       = False
    results : int | None = None

    def counts(self) -> dict[str, int]:
        return {"commands" : 1, "failed" : int(self.failed), "searches" : int(self.results is not None), "empty" : int(self.results == 0)}


_current: ContextVar[Call | None] = ContextVar("call", default=None)


class Stats:
    def __init__(self):
        self._folder  = os.environ.get("KEKIK_LOG_DIR")
        self._data    = {"limits" : LIMITS, "since" : date.today().isoformat(), "telegram" : None, "last_reply" : None, "recent" : [], "days" : {}}
        self._people  = {"day" : None, "salt" : "", "seen" : []}
        self._seen    = set()
        self._typing  = {}  # üye → (bitiş, günü, sayılan)
        self._changed = False
        self._broken  = False
        self._saving  = asyncio.Lock()

    # ---- sayım

    def begin(self, event, name: str) -> Call | None:
        """Sayılacak işleyicinin başı. Arama kutusunun açılması (boş sorgu) ve sonuçların devamı (`offset`) arama değildir."""
        inline = isinstance(event, events.InlineQuery.Event)
        call   = None
        if not inline or (event.text.strip() and not event.offset):
            call = Call(INLINE if inline else name, event.sender_id, inline)

        _current.set(call)

        return call

    def fail(self) -> None:
        """Süren komut düştü: işleyici hatayı kendisi yakaladıysa da."""
        if call := _current.get():
            call.failed = True

    def results(self, count: int | None) -> None:
        """Aramanın bulduğu sonuç sayısı; bildirilmeyen (`None`) ne sonuçlu ne sonuçsuz sayılır."""
        if call := _current.get():
            call.results = count

    def end(self, call: Call) -> None:
        # Bitenin ardından bildirilen sonuç sayılmış aramayı değiştirmez
        _current.set(None)
        now    = monotonic()
        today  = self._today()
        counts = call.counts()
        today["durations"][bisect_left(LIMITS, now - call.began)] += 1
        if call.inline:
            self._typing = {sender : typed for sender, typed in self._typing.items() if now - typed[0] < TYPING}
            if (typed := self._typing.get(call.sender)) and typed[1] is today:
                self._add(today, call.name, typed[2], -1)

            self._typing[call.sender] = now, today, counts

        self._add(today, call.name, counts, 1)
        self._count_person(today, call.sender)
        self._data["recent"] = [*self._data["recent"], not call.failed][-RECENT:]
        if not call.failed:
            self._data["last_reply"] = _now()

        self._changed = True

    def _add(self, today: dict, command: str, counts: dict[str, int], sign: int) -> None:
        for name, count in counts.items():
            today[name] += sign * count

        today["names"][command] = today["names"].get(command, 0) + sign

    def _count_person(self, today: dict, sender: int | None) -> None:
        if sender is None:
            return

        digest = blake2b(str(sender).encode(), key=bytes.fromhex(self._people["salt"]), digest_size=8).hexdigest()
        if digest not in self._seen:
            self._seen.add(digest)
            today["people"] += 1

    def _today(self) -> dict:
        """Günün sayıları. Gün dönünce kişi özetleri tuzuyla birlikte silinir, yalnız sayıları kalır."""
        key = date.today().isoformat()
        if self._people["day"] != key:
            self._people = {"day" : key, "salt" : secrets.token_hex(16)}
            self._seen   = set()

        days = self._data["days"]
        if key not in days:
            days[key] = dict.fromkeys(("commands", "failed", "searches", "empty", "people"), 0) | {"durations" : [0] * (len(LIMITS) + 1), "names" : {}}
            for old in sorted(days)[:-DAYS]:
                del days[old]

        return days[key]

    # ---- dosya

    def load(self) -> None:
        """Önceki süreçten kalan sayılar. Okunamayan dosya botu durdurmaz, sayım baştan başlar."""
        if not self._folder:
            return

        try:
            if (path := Path(self._folder, "stats.json")).exists():
                data = json.loads(path.read_text("utf-8"))
                if data["limits"] == list(LIMITS):
                    self._data = data

            if (path := Path(self._folder, "stats-people.json")).exists():
                people       = json.loads(path.read_text("utf-8"))
                self._seen   = set(people.pop("seen"))
                self._people = people
        except (OSError, ValueError, KeyError) as error:
            konsol.log("Kullanım sayıları okunamadı, baştan başlıyor", level="uyari", error=error)

    async def run(self, client) -> None:
        """Bot açıkken sürer: Telegram'ı yoklar, değişen sayıları yazar."""
        if not self._folder:
            return

        pinged = None
        while True:
            if pinged is None or monotonic() - pinged >= PING_SECONDS:
                pinged = monotonic()
                await self._ping(client)

            await self.save()
            await asyncio.sleep(SAVE_SECONDS)

    async def _ping(self, client) -> None:
        """Üyeye görünmeyen durum sorusu. Açık duran ama bağlantısı ölü botta saat ilerlemez; az kullanılan bot böyle ayırt edilir."""
        with suppress(Exception):
            async with asyncio.timeout(PING_TIMEOUT):
                await client(GetStateRequest())

            self._data["telegram"] = _now()
            self._changed          = True

    async def save(self) -> None:
        """Yazma iş parçacığındadır, yanıtları bekletmez. Yazılamayan sayı bir sonraki turda yeniden denenir."""
        if not self._folder:
            return

        async with self._saving:
            if not self._changed:
                return

            self._changed = False
            files         = {"stats.json" : self._data, "stats-people.json" : self._people | {"seen" : sorted(self._seen)}}
            texts         = {name : json.dumps(content, ensure_ascii=False) for name, content in files.items()}
            try:
                for name, text in texts.items():
                    await asyncio.to_thread(dosya_yaz, Path(self._folder, name), text)

                self._broken = False
            except OSError as error:
                self._changed = True
                if not self._broken:
                    konsol.log("Kullanım sayıları yazılamadı", level="uyari", error=error)

                self._broken = True


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")
