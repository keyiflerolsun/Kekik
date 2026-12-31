# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""konsol.jsonl okuyucu: `python -m Kekik.konsol [yol] [-n N] [-f] [süzgeçler]`. Her kayıt terminaldeki görünümüyle basılır: istek
kaydı `request_text`'ten, olay kaydı `event_text`'ten, ikisi de `konsol.show`'dan geçer; ayrı biçimlendirici yoktur. Süzgeçler VE
ile birleşir. Boruya yazınca ve NO_COLOR'da renk yoktur. Bozuk ya da yarım satır atlanır, sayısı sonda standart hataya yazılır.
Okuyucu günlüğe yazmaz (`konsol.log` çağrılmaz): okuduğu dosyayı büyütmez."""

from argparse  import ArgumentParser, ArgumentTypeError
from ast       import literal_eval
from datetime  import datetime, timedelta, timezone
from rich.text import Text
from .gunluk   import request_text
from .konsol   import LEVELS, event_text, konsol
import json, os, re, sys, time

KINDS    = {"istek" : "web_istek", "mcp" : "mcp_istek", "olay" : "olay"}
REQUESTS = ("web_istek", "mcp_istek")
SPANS    = {"s" : 1, "m" : 60, "h" : 3600, "d" : 86400}
BLOCK    = 1 << 16  # `-n` dosyayı sondan bu büyüklükte bloklarla okur: büyük dosya belleğe alınmaz.
TAIL     = 10  # `-f` tek başına verilince tail gibi son 10 kayıttan başlar.
POLL     = 0.25  # `-f` yeni satır yokken bekleme (sn).


def status_test(text):
    """`4xx`, `>=400`, `<500`, `404` biçimindeki durum süzgeci."""
    if match := re.fullmatch(r"([1-5])xx", text):
        low = int(match[1]) * 100
        return lambda code: low <= code < low + 100

    if match := re.fullmatch(r"(>=|<=|>|<|=)?(\d{3})", text):
        sign, value = match[1] or "=", int(match[2])
        return {
            ">=" : lambda code: code >= value,
            "<=" : lambda code: code <= value,
            ">"  : lambda code: code > value,
            "<"  : lambda code: code < value,
            "="  : lambda code: code == value,
        }[sign]

    raise ArgumentTypeError(f"geçersiz durum süzgeci: {text!r} (ör. 4xx, 5xx, >=400, 404)")


def span(text):
    """`30m`, `2h`, `1d`, `45s` biçimindeki süre."""
    if not (match := re.fullmatch(r"(\d+)([smhd])", text)):
        raise ArgumentTypeError(f"geçersiz süre: {text!r} (ör. 45s, 30m, 2h, 1d)")

    return timedelta(seconds=int(match[1]) * SPANS[match[2]])


def arguments(argv=None):
    parser = ArgumentParser(prog="python -m Kekik.konsol", description="konsol.jsonl kayıtlarını terminal görünümüyle basar.")
    parser.add_argument("yol", nargs="?", default="./Logs/konsol.jsonl", help="jsonl dosyası (varsayılan ./Logs/konsol.jsonl)")
    parser.add_argument("-n", type=int, metavar="N", help="süzgeçten geçen son N kayıt")
    parser.add_argument("-f", action="store_true", help="dosyayı izle (tail -f gibi; -n yoksa son 10 kayıttan başlar)")
    parser.add_argument("--tur", choices=KINDS, help="kayıt türü")
    parser.add_argument("--kod", type=status_test, help="durum kodu: 4xx, 5xx, >=400, 404")
    parser.add_argument("--yol", dest="url", metavar="ALT_DIZGI", help="URL'de (MCP'de araç adında) geçen dizgi")
    parser.add_argument("--ip", metavar="ALT_DIZGI", help="istemci IP'sinde geçen dizgi")
    parser.add_argument("--hesap", metavar="ALT_DIZGI", help="hesapta geçen dizgi")
    parser.add_argument("--yavas", type=float, metavar="SN", help="süresi en az SN saniye olan istekler")
    parser.add_argument("--since", type=span, metavar="SÜRE", help="son SÜRE içindeki kayıtlar (45s, 30m, 2h, 1d)")
    args = parser.parse_args(argv)
    if args.n is not None and args.n < 1:
        parser.error("-n en az 1 olmalı")

    return args


def parse(raw):
    """Satırdan kayıt; bozuk, yarım ya da görünümü çizilemeyecek kayıt None. Boş satır `""` (sayılmaz)."""
    if not raw.strip():
        return ""

    try:
        row = json.loads(raw)
        row["_when"] = datetime.fromisoformat(row["ts"])
    except (ValueError, TypeError, KeyError):
        return None

    if row["_when"].tzinfo is None:
        return None

    kind = row.get("format")
    if kind in REQUESTS and not (
        isinstance(row.get("url"), str) and isinstance(row.get("kod"), int) and isinstance(row.get("sure_sn"), (int, float))
    ):
        return None

    if kind == "olay" and not isinstance(row.get("baslik"), str):
        return None

    return row


def matcher(args):
    tests = []
    if args.tur:
        tests.append(lambda row: row.get("format") == KINDS[args.tur])

    if args.kod:
        tests.append(lambda row: row.get("format") in REQUESTS and args.kod(row["kod"]))

    for needle, field in ((args.url, "url"), (args.ip, "ip"), (args.hesap, "hesap")):
        if needle is not None:
            tests.append(lambda row, needle=needle, field=field: isinstance(row.get(field), str) and needle in row[field])

    if args.yavas is not None:
        tests.append(lambda row: row.get("format") in REQUESTS and row["sure_sn"] >= args.yavas)

    if args.since is not None:
        cutoff = datetime.now(timezone.utc) - args.since
        tests.append(lambda row: row["_when"] >= cutoff)

    return lambda row: all(test(row) for test in tests)


def request_args(row):
    """İstek kaydından `request_text` argümanları. `veri` sözlüğün metnidir: çözülürse parametre çiftleri, çözülmezse ham metin. `konum`
    ` | ` ile birleşmiş konum parçalarıdır; ayraçsızsa konumun çözülemeyiş nedenidir (`location_note`)."""
    data = row.get("veri")
    if isinstance(data, str):
        try:
            data = literal_eval(data)
        except (ValueError, TypeError, SyntaxError, MemoryError, RecursionError):
            pass

    place = row.get("konum") or ""
    mcp   = row["format"] == "mcp_istek"

    return {
        "url"           : f"MCP » {row['url']}" if mcp else row["url"],
        "method"        : row.get("metod", ""),
        "status"        : row["kod"],
        "duration"      : row["sure_sn"],
        "ip"            : row.get("ip", ""),
        "device"        : row.get("cihaz", ""),
        "data"          : data,
        "request_id"    : row.get("istek_id"),
        "location"      : tuple(place.split(" | ")) if " | " in place else (),
        "location_note" : place if place and " | " not in place else None,
        "account"       : row.get("hesap"),
        "cred"          : row.get("cred"),
        "total"         : row.get("sonuc"),
        "error"         : row.get("hata"),
    }


def render(row):
    when = row["_when"].astimezone()
    kind = row.get("format")
    if kind in REQUESTS:
        return konsol.show(request_text(**request_args(row)), True, when)

    if kind == "olay":
        level  = row.get("seviye") if row.get("seviye") in LEVELS else "bilgi"
        fields = row.get("alanlar") if isinstance(row.get("alanlar"), dict) else {}

        return konsol.show(event_text(row["baslik"], fields, level), False, when)

    # Bilinmeyen biçim (sonraki sürümün kaydı): düz metni olduğu gibi.
    konsol.show(Text(str(row.get("text", ""))), False, when)


class Reader:
    def __init__(self, args):
        self.args   = args
        self.match  = matcher(args)
        self.broken = 0

    def take(self, raw):
        row = parse(raw.decode("utf-8", "replace"))
        if row is None:
            self.broken += 1

        return row or None

    def emit(self, raw):
        if (row := self.take(raw)) and self.match(row):
            render(row)

    def complete_end(self, handle):
        """Son tam satırın bittiği konum: ardındaki yarım satır izlemede tamamlanınca okunur, izlemesiz okumada bozuk sayılır."""
        end = handle.seek(0, os.SEEK_END)
        pos = end
        while pos > 0:
            step = min(BLOCK, pos)
            pos -= step
            handle.seek(pos)
            if (cut := handle.read(step).rfind(b"\n")) >= 0:
                return pos + cut + 1, end

        return 0, end

    def backwards(self, handle, end):
        """`end`'e kadar olan satırlar sondan başa; dosya BLOCK'luk parçalarla okunur."""
        pos, rest = end, b""
        while pos > 0:
            step = min(BLOCK, pos)
            pos -= step
            handle.seek(pos)
            *lines, rest = (handle.read(step) + rest).split(b"\n")[::-1]
            yield from lines

        yield rest

    def history(self, handle, count):
        complete, end = self.complete_end(handle)
        if complete < end and not self.args.f:
            self.broken += 1  # Sondaki yarım satır.

        if count is None:
            handle.seek(0)
            while handle.tell() < complete:
                self.emit(handle.readline())

            return complete

        rows = []
        for raw in self.backwards(handle, complete):
            if (row := self.take(raw)) and self.match(row):
                rows.append(row)
                if len(rows) == count:
                    break

        for row in reversed(rows):
            render(row)

        return complete

    def follow(self, path, handle, pos):
        """Yeni tam satırları basar. Döndürmede (yol başka dosyayı gösterir ya da dosya kısalır) eskinin kalanı okunur, yenisi baştan."""
        handle.seek(pos)
        buffer = b""
        while True:
            if chunk := handle.read():
                *lines, buffer = (buffer + chunk).split(b"\n")
                for raw in lines:
                    self.emit(raw)

                continue

            try:
                stat = os.stat(path)
            except FileNotFoundError:
                time.sleep(POLL)
                continue

            if stat.st_ino != os.fstat(handle.fileno()).st_ino or stat.st_size < handle.tell():
                handle.close()
                handle, buffer = open(path, "rb"), b""
            else:
                time.sleep(POLL)

    def run(self):
        path  = self.args.yol
        count = self.args.n if self.args.n is not None or not self.args.f else TAIL
        try:
            handle = open(path, "rb")
        except OSError as hata:
            sys.exit(f"{path}: {hata.strerror}")

        try:
            pos = self.history(handle, count)
            if self.args.f:
                self.follow(path, handle, pos)
        except KeyboardInterrupt:
            pass
        finally:
            handle.close()
            if self.broken:
                print(f"atlanan bozuk satır: {self.broken}", file=sys.stderr)


def main(argv=None):
    Reader(arguments(argv)).run()


if __name__ == "__main__":
    main()
