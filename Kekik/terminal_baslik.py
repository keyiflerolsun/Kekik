# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

import ctypes, os

def terminal_baslik(mesaj: str) -> None:
    if os.name == "nt":
        ctypes.windll.kernel32.SetConsoleTitleW(mesaj)
        return

    # Konsole sekme adını kendi koduyla (30) alır, öteki uçbirimler pencere adıyla (0)
    kod = 30 if "KONSOLE_VERSION" in os.environ else 0
    print(f"\033]{kod};{mesaj}\a", end="", flush=True)
