# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Ekran kırılımı denetimi: listedeki değer, tek sözdizimi ve yazı boyunun piksel sorgusuna ayrılması."""

from unittest       import TestCase, main
from pathlib        import Path
from Kekik.panel    import STATIC
from Kekik.standart import projects, open_project, off_scale, broken_width, media_blocks
import re


def proje(**ek):
    [(kok, ayar)] = projects(Path(__file__).parent)
    open_project(kok, {**ayar, **ek})


class Kirilim(TestCase):
    def test_kirilim_olcekte_ve_aralik_soz_diziminde(self):
        proje()
        olcek = {45.0, 64.0, 26.25}
        uyar  = (" (width < 45em)", "(width >= 64em) and (pointer: fine)", "(45em <= width < 64em)", "(width < 26.25em)", "print")
        uymaz = ("(max-width: 45em)", "(min-width: 64em)", "(width < 44em)", "(width <= 45em)", "(45em < width < 64em)", "(width < 720px)")
        self.assertFalse(any(off_scale(sorgu, olcek) for sorgu in uyar))
        self.assertTrue(all(off_scale(sorgu, olcek) for sorgu in uymaz))

    def test_min_max_width_ayarini_acan_projede_yalniz_o_soz_dizimi(self):
        proje(min_max_width=True)
        olcek = {45.0, 64.0}
        uyar  = (" (max-width: 45em)", "(min-width:64em) and (pointer: fine)", "(min-width: 45em) and (max-width: 64em)", "print")
        uymaz = (
            "(width < 45em)",
            "(width >= 64em)",
            "(45em <= width < 64em)",
            "(max-width: 44em)",
            "(max-width: 720px)",
            "(min-width: 45em) and (width < 64em)"
        )
        self.assertFalse(any(off_scale(sorgu, olcek) for sorgu in uyar))
        self.assertTrue(all(off_scale(sorgu, olcek) for sorgu in uymaz))

    def test_yazi_boyu_piksel_duzen_em_sorgusunda(self):
        proje(min_max_width=True)
        uyar = (
            "@media (max-width: 45em) { .a { padding: 0; } .b { display: none } }",
            "@media (max-width: 720px) { .a { font-size: 1rem; } .b:hover, .c { font-size: var(--kucuk) } }",
            "@media (min-width: 45em) { .a th:last-child { font-size: 0; padding: 0 } }",
            "@media print { .a { font-size: 9pt; color: black } }",
        )
        uymaz = (
            "@media (max-width: 45em) { .a { font-size: 1rem } }",
            "@media (min-width: 45em) { .a { padding: 0; } .b { gap: 0; font-size: 1rem; } }",
            "@media (max-width: 720px) { .a { font-size: 1rem; padding: 0 } }",
            "@media (max-width: 720px) { .a { padding: 0 } }",
            "@media (max-width: 720px) { .a { font-size: 0 } }",
            "@media (max-width: 721px) { .a { font-size: 1rem } }",
            "@media (min-width: 45em) and (max-width: 1024px) { .a { font-size: 1rem } }",
        )
        bozuk = lambda css: any(broken_width(sorgu, ic, {45.0, 64.0}, True) for sorgu, ic in media_blocks(css))
        self.assertEqual([bozuk(css) for css in uyar + uymaz], [False] * len(uyar) + [True] * len(uymaz))

    def test_piksel_yazi_sorgusu_ayar_istemez(self):
        proje()
        uyar  = (
            "@media (width < 720px) { .a { font-size: 1rem } }",
            "@media (720px <= width < 1024px) { .a { font-size: 1rem } }",
            "@media (width < 45em) { .a { font-size: 1rem; padding: 0 } }",
        )
        uymaz = (
            "@media (width < 721px) { .a { font-size: 1rem } }",
            "@media (width < 720px) { .a { font-size: 1rem; padding: 0 } }",
            "@media (max-width: 720px) { .a { font-size: 1rem } }",
            "@media (45em <= width < 1024px) { .a { font-size: 1rem } }",
        )
        bozuk = lambda css: any(broken_width(sorgu, ic, {45.0, 64.0}, False) for sorgu, ic in media_blocks(css))
        self.assertEqual([bozuk(css) for css in uyar + uymaz], [False] * len(uyar) + [True] * len(uymaz))

    def test_kitin_yazi_boyu_piksel_sorgusunda(self):
        # Yazısını büyüten okurda em kırılımı geniş ekranda da açılıyor, kitin yazısı 28 px'ten 22'ye, 18'den 15'e iniyordu
        proje()
        olcek = {float(deger) for deger in re.findall(r"[\d.]+", re.search(r"BREAKPOINTS = \[(.+?)\]", (Path(STATIC) / "JS/kirilim.js").read_text("utf-8"))[1])}
        for yol in sorted((Path(STATIC) / "CSS").glob("*.css")):
            css = re.sub(r"/\*.*?\*/", "", yol.read_text("utf-8"), flags=re.S)
            self.assertEqual([sorgu for sorgu, ic in media_blocks(css) if broken_width(sorgu, ic, olcek, True)], [], yol.name)


if __name__ == "__main__":
    main()
