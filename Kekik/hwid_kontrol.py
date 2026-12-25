# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import os
from subprocess import CalledProcessError, check_output, STDOUT
from requests   import get
from uuid       import uuid5, NAMESPACE_DNS

def str2uuid(metin) -> str:
    return str(uuid5(NAMESPACE_DNS, str(metin))).upper()

def _ekran_karti() -> str | None:
    try:
        return check_output(["nvidia-smi", "--query-gpu=uuid", "--format=csv,noheader"], stderr=STDOUT).decode().split("\n")[0].strip() or None
    except (OSError, CalledProcessError):
        return None

def benim_hwid() -> str:
    # HWID Yakala
    if os.name == "nt":
        benim_hwid = str2uuid(check_output("wmic csproduct get uuid").decode().split("\n")[1])
    else:
        if ekran_karti := _ekran_karti():
            benim_hwid = str2uuid(ekran_karti[4:])
        else:
            try:
                benim_hwid = str2uuid(check_output(["cat", "/var/lib/dbus/machine-id"], stderr=STDOUT).decode())
            except Exception:
                benim_hwid = str2uuid(check_output("lscpu").decode() + check_output(["uname", "-a"]).decode())

    return benim_hwid

def hwid_kontrol(kontrol_url:str) -> bool:
    # Çevrimiçi HWID Kontrolü
    return benim_hwid() in get(kontrol_url).text
