# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from starlette.templating import Jinja2Templates
from pathlib              import Path


def html_templates(*directories: str | Path, **options) -> Jinja2Templates:
    """HTML kaçışı her şablonda açık ortam; önce yazılan dizinin şablonu öne geçer. Starlette'in varsayılanı kaçışı yalnız `.html`, `.htm`
    ve `.xml` uzantısında açar, `.html.j2` şablonuna değer olduğu gibi yazılır. Hazır HTML'i görünüm `Markup` ile verir."""
    templates                = Jinja2Templates(directory=[*directories], **options)
    templates.env.autoescape = True

    return templates
