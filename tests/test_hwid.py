# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Donanım kimliği: ekran kartı varsa onun kimliğinden, yoksa makine kimliğinden; aynı makinede hep aynı."""

from types         import SimpleNamespace
from unittest      import TestCase, main
from unittest.mock import patch
import runpy

KART   = "GPU-8f6a1c2e-0000-4111-8222-123456789abc"
MAKINE = "0123456789abcdef0123456789abcdef\n"


class HwidTesti(TestCase):
    def _kimlik(self, kart: str | None) -> tuple[str, bool]:
        def komut(satir, **_):
            if satir[0] == "nvidia-smi":
                if kart is None:
                    raise FileNotFoundError(satir[0])
                return f"{kart}\nGPU-ikinci\n".encode()
            return MAKINE.encode()

        yanit = SimpleNamespace()
        with patch("subprocess.check_output", komut), patch.dict("sys.modules", {"requests" : SimpleNamespace(get=lambda url: yanit)}):
            modul      = runpy.run_module("Kekik.hwid_kontrol")
            kimlik     = modul["benim_hwid"]()
            yanit.text = f"A\n{kimlik}\n"
            return kimlik, modul["hwid_kontrol"]("https://ornek.com/kimlikler.txt")

    def test_kimlik(self):
        self.assertEqual(self._kimlik(KART), ("72A2284F-2F5A-56F9-99DF-611A17C3AD9F", True))
        self.assertEqual(self._kimlik(None), ("E2C602D2-3319-5331-A902-DD837EA07C2C", True))


if __name__ == "__main__":
    main()
