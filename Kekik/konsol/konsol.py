# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from rich.cells   import cell_len
from rich.color   import ColorSystem
from rich.console import Console
from rich.control import Control
from rich.segment import ControlType
from rich.text    import Text
from .sayi        import thousands
from .gunluk      import COMMENT, CYAN, GREEN, ORANGE, RED, clean, open_logs, record, write_logs
from traceback    import format_exception
from datetime     import datetime
import io, json, logging, os, sys

# Seviyenin rengi ve simgesi: istek satırının "»" simgesinden ayrı, olay istek blokları arasında gözle ayrılır. Olay kendi rengini ve
# simgesini verebilir (log color/mark); seviye jsonl'de yine yazılır.
LEVELS = {"bilgi" : (GREEN, "●"), "uyari" : (ORANGE, "▲"), "hata" : (RED, "✖")}
# KEKIK_KONSOL=jsonl: terminale rich metni yerine dosyadaki kaydın aynısı yazılır (satır başına bir JSON); betikler bu kipte okur.
MODES  = ("", "jsonl")
MODE   = os.environ.get("KEKIK_KONSOL", "")
if MODE not in MODES:
    raise RuntimeError(f"KEKIK_KONSOL bilinmeyen değer: {MODE!r} (geçerli: boş ya da jsonl)")


def shown(value):
    # Liste ve sözlük okunur biçimde birleşir, repr basılmaz; JSON kaydında değer kendi türüyle kalır. Beş ve daha çok haneli tam sayı
    # binlik ayraçla okunur ("107.673"); yıl ve HTTP kodu gibi kısa sayılar olduğu gibi kalır.
    if isinstance(value, (list, tuple, set)):
        return ", ".join(map(shown, value))

    if isinstance(value, dict):
        return ", ".join(f"{key} {shown(item)}" for key, item in value.items())

    if isinstance(value, int) and not isinstance(value, bool) and abs(value) >= 10000:
        return thousands(value)

    return str(value)


def event_text(title, fields, level, color=None, mark=None):
    """Olayın terminal metni tek satırdır: simge ve renkle kalın başlık (verilmezse seviyeninki), ardından soluk mavi ` · alan:` ayraçlarıyla
    değerler (camgöbeği). Çok satırlı değer (traceback, satır satır liste) alanın altında girintili sürer. Metin
    markup'sız kurulur: değerdeki `[x]` ve `\\` olduğu gibi görünür; satır sonu dışındaki denetim karakterleri `\\xNN` yazılır."""
    level_color, level_mark = LEVELS[level]
    text   = Text().append(f"{mark or level_mark} {title}", style=f"bold {color or level_color}")
    blocks = []
    for key, value in fields.items():
        first, *rest = clean(shown(value), "\n").split("\n")
        text.append(f" · {key}:", style=COMMENT)
        text.append(f" {first}", style=CYAN)
        blocks += [Text(f"\n    {line}", style=CYAN) for line in rest]

    return text.append_text(Text("").join(blocks)) if blocks else text


class SagKenar:
    """Metin ve sağ kenara yaslı soluk not. Kenarı terminal bulur: Docker'da çalışan süreç, günlüğü izleyen pencerenin genişliğini bilmez.
    İmleç son sütuna gidip notun boyu kadar geri gelir; öndeki boşluk yer kalmadığında notu alt satıra indirir, metnin üstüne binmez.
    Renksiz çıktıda ve dosyada not iki boşlukla metnin ardından gelir."""

    def __init__(self, text, note):
        self.text, self.note = text, note

    def __rich_console__(self, console, options):
        width = cell_len(self.note)
        moves = console.is_terminal and console.color_system and not console.no_color
        yield Text.assemble(self.text, " " * (width + 2 if moves else 2), end="")
        if moves:
            yield Control((ControlType.CURSOR_FORWARD, 999), *[(ControlType.CURSOR_BACKWARD, width - 1)] * (width > 1))

        yield Text(self.note, COMMENT)


class Konsol(Console):
    """Uygulamanın tek çıktı yolu `log`'dur: terminal (ya da KEKIK_KONSOL=jsonl kipinde standart çıktıya JSON kaydı) ve KEKIK_LOG_DIR'deki
    konsol.log (zaman damgalı düz metin) ile konsol.jsonl. Olay sabit başlık ve alanlarla yazılır; istek satırı hazır metnini
    `prepared=True` ile verir, jsonl'deki yapısal alanları satırın `fields`'ıdır. Dosya satırı 200 genişlikte ANSI kodsuz çizilir (FORCE_COLOR da açmaz). Yazım
    çağıranın thread'inde yapılır: arka plan thread'i GIL ortak olduğundan CPU kazandırmaz ve kuyrukta kalan kayıt süreç
    çıkışında kaybolur."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Docker / SSH ortamında COLORTERM ve xterm-256color yoksa rich 16 renge (standard) düşer;
        # modern terminallerde truecolor açılır (açıkça color_system verilmemişse ve TERM=linux değilse).
        if "color_system" not in kwargs and self.color_system == "standard" and os.environ.get("TERM") != "linux":
            self._color_system = ColorSystem.TRUECOLOR

        self.logs    = open_logs()
        self.plain   = Console(file=io.StringIO(), color_system=None, width=200, highlight=False, soft_wrap=True)
        self.request = False

    def show(self, view, request=False, when=None, note=None):
        """Terminal görünümü (`log` ve kayıttan yeniden çizen `python -m Kekik.konsol` ortak yolu): soluk mavi zaman damgası, ardından metin.
        İstek bloğu öteki satırlardan boş satırla ayrılır: istekten önce ve istekten sonraki ilk olaydan önce. Boş satır metinle tek
        yazımda çıkar: ayrı yazılınca aynı terminale yazan süreçlerin satırları araya giriyordu. İstek ayrıntıları kendi
        girintisini (`  │`) taşır; olayın devam satırları damga genişliğinde girintilidir. `note` sağ kenara yaslanır (`SagKenar`)."""
        blank, self.request = request or self.request, request
        with self:  # rich tamponu: içindeki yazımlar çıkışta birlikte basılır.
            if blank:
                self.print()

            if isinstance(view, (str, Text)):
                self.print(self.stamped(view, request, when, note), soft_wrap=True)
            else:
                self.print(view)

    def stamped(self, view, request, when, note):
        shown  = Text.from_markup(view) if isinstance(view, str) else view
        stamp  = Text.assemble((f"[{when or datetime.now():%H:%M:%S}] ", COMMENT))  # `Text(style=)` rengi eklenen renksiz metne de geçerdi.
        indent = "" if request else " " * len(stamp)
        text   = stamp + Text("\n" + indent).join(shown.split("\n", allow_blank=True))

        return SagKenar(text, note) if note else text

    def log(self, title, fields=None, level=None, prepared=False, color=None, mark=None, note=None, error=None):
        """`prepared=True`: başlık hazır markup metindir (istek satırı), alanlar metinden çıkar. `prepared` bir rich nesnesiyse (tablo)
        olayın terminal ve dosya görünümüdür; jsonl kaydı yine başlık ve alanlarıyla olaydır. `color` ve `mark` yalnız görünümdür;
        `note` olay satırının sağ kenarında soluk durur. `error` yakalanan istisnadır: türü ve iletisi `hata` alanına yazılır, düzey
        verilmezse "hata" olur ve düştüğü yerin izi de eklenir; "uyari" düzeyinde iz yazılmaz."""
        fields = fields or {}
        level  = level or ("bilgi" if error is None else "hata")
        if error is not None:
            fields = fields | (failure(error) if level == "hata" else {"hata" : error_text(error)})

        view   = title if prepared is True else prepared or event_text(title, fields, level, color, mark)
        # capture thread'e yerel tampon kullanır: eşzamanlı çağrılar birbirinin metnini karıştırmaz.
        with self.plain.capture() as captured:
            self.plain.print(SagKenar(view, note) if note else view)

        plain = captured.get().rstrip("\n")
        row   = record(
            plain,
            getattr(title, "fields", None) if prepared is True else {"format" : "olay", "seviye" : level, "baslik" : title, "alanlar" : fields}
        )
        if MODE == "jsonl":
            sys.stdout.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
            sys.stdout.flush()
        else:
            self.show(view, prepared is True, note=note)

        if self.logs:
            write_logs(self.logs, row)


konsol = Konsol()


def error_text(error) -> str:
    return f"{type(error).__name__}: {error}"


def failure(error) -> dict[str, str]:
    """Yakalanan istisnanın günlük alanları: türü ve iletisi, düştüğü dosya ve satırı gösteren izi. Yakalanan istisnayı
    uvicorn görmez: yeri yalnız bu izde kalır."""
    return {"hata" : error_text(error), "iz" : "".join(format_exception(error)).rstrip()}


def hata_yakala(kind, hata, iz):
    """Yakalanmayan istisnanın tek yolu (`sys.excepthook`): konsolu içe aktaran her giriş (sunucu açılışı, `python -m …`, betikler) ham
    traceback yerine aynı olayı yazar; traceback markup sayılmaz. Çıkış kodunu Python verir (1). Ctrl-C varsayılan yolda kalır: kesilen
    komut olay değildir ve çıkış kodu sinyalinkidir."""
    if issubclass(kind, KeyboardInterrupt):
        return sys.__excepthook__(kind, hata, iz)

    konsol.log("Süreç düştü", {"hata" : f"{kind.__name__}: {hata}", "iz" : "".join(format_exception(kind, hata, iz)).rstrip()}, "hata")


sys.excepthook = hata_yakala


class KutuphaneKaydi(logging.Handler):
    """Kendi günlük ayarı olmayan süreçte kütüphanelerin (telethon, apscheduler …) uyarı ve hataları: Python bunları son çare olarak ham
    metinle standart hataya basar, günlük dosyasına düşmezdi. `logging` ayarı yapan uygulamada devreye girmez. Günlükçüsünü kendi kuran
    kütüphaneye (fastmcp) doğrudan takılır."""

    def emit(self, record):
        try:
            iz = "".join(format_exception(*record.exc_info)).rstrip() if record.exc_info and record.exc_info[0] else None
            konsol.log(record.getMessage(), {"kaynak" : record.name} | ({"iz" : iz} if iz else {}), "hata" if record.levelno >= logging.ERROR else "uyari")
        except Exception:
            self.handleError(record)


logging.lastResort = KutuphaneKaydi(logging.WARNING)
