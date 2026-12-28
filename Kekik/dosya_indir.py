# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from httpx         import HTTPError, stream
from pathlib       import Path, PurePosixPath
from rich.progress import BarColumn, DownloadColumn, Progress, TextColumn, TimeRemainingColumn, TransferSpeedColumn
from urllib.parse  import unquote, urlsplit
from Kekik.konsol  import konsol

SUTUNLAR = (TextColumn("{task.description}", markup=False), BarColumn(), DownloadColumn(), TransferSpeedColumn(), TimeRemainingColumn())

def dosya_indir(url: str, dosya_adi: str | None = None) -> str | None:
    """Dosyayı ilerleme çubuğuyla indirir, yazdığı yolu verir. Adres metin ya da sayfa döndürüyorsa ve indirme düşerse `None`.

    Ad verilmezse adresteki ad, uzantısı yoksa adresteki uzantı kullanılır."""
    kaynak = PurePosixPath(unquote(urlsplit(url).path))
    hedef  = Path(dosya_adi or kaynak.name or "dosya")
    if not hedef.suffix:
        hedef = hedef.with_name(hedef.name + kaynak.suffix)

    # Yarım kalan indirme tamamlanmış dosyanın yerine geçmez
    yarim = hedef.with_name(f"{hedef.name}.part")
    try:
        # identity: sıkıştırılmış yanıtta Content-Length yazılan bayt sayısını göstermez
        with stream("GET", url, headers={"Accept-Encoding" : "identity"}, follow_redirects=True) as yanit:
            yanit.raise_for_status()
            tur = yanit.headers.get("content-type", "").lower()
            if "text" in tur or "html" in tur:
                konsol.log("Adres dosya değil", {"adres" : url, "tür" : tur}, "hata")
                return None

            with yarim.open("wb") as dosya, Progress(*SUTUNLAR, console=konsol, disable=not konsol.is_terminal) as ilerleme:
                gorev = ilerleme.add_task(hedef.name, total=int(yanit.headers.get("content-length", 0)) or None)
                for veri in yanit.iter_bytes():
                    dosya.write(veri)
                    ilerleme.advance(gorev, len(veri))

        yarim.replace(hedef)
    except HTTPError as hata:
        konsol.log("Dosya indirilemedi", {"adres" : url, "hata" : f"{type(hata).__name__}: {hata}"}, "hata")
        return None
    finally:
        yarim.unlink(missing_ok=True)

    return str(hedef)
