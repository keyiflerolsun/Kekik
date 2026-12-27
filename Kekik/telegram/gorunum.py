# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Botun terminal görünümü: açılış paneli ve olay satırı."""

from Kekik.konsol        import konsol
from Kekik.konsol.gunluk import BLUE, COMMENT, COPPER, CORAL, CYAN, GOLD, GREEN, MINT, ORANGE, PURPLE, RED, YELLOW, duration_text
from .girdi              import MEDYA
from .uye                import TUR_ADLARI
from rich                import box
from rich.console        import Group
from rich.cells          import cell_len, set_cell_size
from rich.panel          import Panel
from rich.table          import Table
from rich.text           import Text
from itertools           import zip_longest
from pathlib             import Path

# Olay metninin başındaki simge → renk.
OLAY_RENGI = {"🔘" : MINT, "⛔" : RED, "🔍" : ORANGE, "✏️" : YELLOW, "↪️" : YELLOW} | dict.fromkeys((simge for simge, _ in MEDYA.values()), YELLOW)

DAMGA = len("[00:00:00] ")  # `konsol.show`un satırın başına yazdığı zaman damgası.


def acilis(ad: str, ozet: dict) -> Panel:
    """Terminal görünümü: başlıkta kullanıcı adı ve id, ilk satırda sürümler, altında eklentiler klasör sütunlarında (`_` ile başlayan iç
    işleyiciler soluk; kökteki dosyalar "Genel" sütununda)."""
    klasorler = {}
    for eklenti in map(Path, ozet["eklentiler"]):
        klasorler.setdefault(eklenti.parts[0] if len(eklenti.parts) > 1 else "Genel", []).append(eklenti.name)

    # Sütunlar terminale sığdırılır (docker logs 80 sütun): uzun klasör alt sütunlara bölünür (başlık yalnız ilkinde), sığmayan sütun
    # alta yeni tabloya iner; her bölme yüksekliği denenir, toplam satırı en az olan düzen seçilir. Ad kırpılmaz.
    sigan = konsol.width - 6  # Panel kenarı ve iç boşluğu.

    def genislik(sutun: tuple[str, list[str]]) -> int:
        baslik, adlar = sutun
        return max(cell_len(Text.from_markup(baslik).plain), *(cell_len(f"📂 {ad}") for ad in adlar)) + 3

    def duzen(yukseklik: int) -> list[list[tuple[str, list[str]]]]:
        gruplar, dolu = [[]], 0
        for klasor, adlar in klasorler.items():
            for i in range(0, len(adlar), yukseklik):
                sutun = (f"{klasor} [{YELLOW}]({len(adlar)})[/]" if i == 0 else "", adlar[i : i + yukseklik])
                if gruplar[-1] and dolu + genislik(sutun) > sigan:
                    gruplar.append([])
                    dolu = 0
                gruplar[-1].append(sutun)
                dolu += genislik(sutun)
        return gruplar

    def satir_sayisi(gruplar: list) -> int:
        return sum(max(len(adlar) for _, adlar in grup) + 3 for grup in gruplar)  # Başlık, çizgi ve ara boşluk.

    en_uzun = max((len(adlar) for adlar in klasorler.values()), default=1)
    gruplar = min((duzen(y) for y in range(1, en_uzun + 1)), key=satir_sayisi)

    tablolar = []
    for grup in gruplar:
        tablo = Table(box=box.SIMPLE_HEAD, show_edge=False, pad_edge=False, header_style=f"bold {PURPLE}", border_style=COMMENT)
        for baslik, _ in grup:
            tablo.add_column(Text.from_markup(baslik), no_wrap=True, overflow="ellipsis")
        for satir in zip_longest(*(adlar for _, adlar in grup), fillvalue=""):
            tablo.add_row(*(Text(f"📂 {ad}" if ad else "", style=COMMENT if ad.startswith("_") else CYAN) for ad in satir))
        tablolar.append(tablo)

    bilgi = Text.from_markup(
        f"[{RED}]Python[/] [{GREEN}]{ozet['python']}[/] [{COMMENT}]·[/] [{BLUE}]telethon[/] [{GREEN}]{ozet['telethon']}[/] [{COMMENT}]·[/] "
        f"[{PURPLE}]{ozet['veritabanı']}[/] [{COMMENT}]·[/] [{YELLOW}]{len(ozet['eklentiler'])}[/] [{CYAN}]eklenti[/]\n"
    )
    return Panel(
        Group(bilgi, *[parca for tablo in tablolar for parca in (tablo, Text(""))][:-1]),
        title        = f"[bold {GOLD}]🐦 @{ad}[/] [{COMMENT}]· {ozet['id']}[/]",
        title_align  = "left",
        border_style = COMMENT,
        expand       = False,
        padding      = (0, 2),
    )


def _sutun(deger, genislik: int) -> str:
    """Terminalde tam `genislik` hücre (emoji ve CJK iki hücredir); uzun değer `…` ile kırpılır, sınırda kalan geniş karakter yazılmaz."""
    deger = str(deger)
    if cell_len(deger) > genislik:
        deger = set_cell_size(deger, genislik - 1).rstrip("\u200d") + "…"
    return set_cell_size(deger, genislik)


def _renkli(metin: str) -> Text:
    """Olayın türü renginden okunur: komut ile değeri istek satırının yöntemi ve yolu gibi, düğme, izinsiz düğme, satır içi arama,
    medya, düzenleme ve iletilen tek renk, düz mesaj terminalin kendi renginde."""
    ilk, bosluk, kalan = " ".join(metin.split()).partition(" ")
    if ilk[:1] in ("/", "!", ".") and ilk[1:2].isalnum():  # "... tamam" ve "!!!" düz mesajdır.
        return Text.assemble((ilk, f"bold {CORAL}"), bosluk, (kalan, f"bold {CYAN}"))
    return Text(ilk + bosluk + kalan, style=f"bold {OLAY_RENGI.get(ilk, '')}".strip())


def olay_satiri(sohbet: str, uye_id, kisi: str, metin: str) -> Text:
    """Terminalde olay satırı tablo gibi hizalı: sohbet türünün simgesi, id ve kişi sabit genişlikte önde, uzunluğu değişen mesaj ile
    grubun ya da kanalın adı sonda. Renkler istek satırıyla aynı anlamdadır: hesap altın, kimlik bakır."""
    simge, _, ad = sohbet.partition(" ")
    return Text.assemble(
        ("» ", f"bold {BLUE}"),
        _sutun(simge, 2),
        "  ",
        (_sutun(uye_id, 11), COPPER),
        " ",
        (_sutun(kisi, 17), f"bold {GOLD}"),
        "  ",
        _renkli(metin),
        (f"  · {ad}" if ad and ad not in TUR_ADLARI else "", ORANGE),
    )


def olcumlu(satir: Text, sonuc: int, sure: float) -> Text:
    """Arama satırı, sağ kenara yaslı soluk sonuç sayısı ve süreyle. Sığmayan metin kırpılmaz, ölçüm iki boşlukla ardından gelir."""
    olcum  = f"{sonuc} sonuç · {duration_text(sure)}"
    bosluk = konsol.width - DAMGA - satir.cell_len - cell_len(olcum)
    return Text.assemble(satir, " " * max(bosluk, 2), (olcum, COMMENT))
