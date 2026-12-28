# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.api.html_templates: `.html.j2` şablonunda HTML kaçışı, dizin önceliği ve bağlam işleyicisi."""

from fastapi            import FastAPI, Request
from fastapi.testclient import TestClient
from markupsafe         import Markup
from pathlib            import Path
from tempfile           import TemporaryDirectory
from Kekik.api          import html_templates
import unittest

SAYFA = '{% macro kalin(x) %}<b>{{ x }}</b>{% endmacro %}<i title="{{ q }}">{{ q }}</i>{{ hazir }}{{ kalin(q) }}'


class Sablon(unittest.TestCase):
    def test_deger_nitelikten_ve_etiketten_cikamaz(self):
        with TemporaryDirectory() as uygulama, TemporaryDirectory() as ortak:
            Path(uygulama, "sayfa.html.j2").write_text(f"uygulama {SAYFA}")
            Path(ortak, "sayfa.html.j2").write_text(SAYFA)
            app       = FastAPI()
            templates = html_templates(uygulama, Path(ortak), context_processors=[lambda request: {"hazir" : Markup("<hr>")}])

            @app.get("/")
            async def sayfa(request: Request, q: str):
                return templates.TemplateResponse(request=request, name="sayfa.html.j2", context={"q" : q})

            metin = TestClient(app).get("/", params={"q" : '"><u>'}).text

        # Markup ve makro çıktısı olduğu gibi kalır, içlerindeki değer kaçar
        self.assertEqual(metin, 'uygulama <i title="&#34;&gt;&lt;u&gt;">&#34;&gt;&lt;u&gt;</i><hr><b>&#34;&gt;&lt;u&gt;</b>')


if __name__ == "__main__":
    unittest.main()
