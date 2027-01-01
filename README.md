# <img src="https://www.akashtrehan.com/assets/images/emoji/terminal.png" height="32" align="absmiddle"> Kekik

[![Boyut](https://img.shields.io/github/repo-size/keyiflerolsun/Kekik?logo=git&logoColor=white&label=Boyut)](#)
[![Görüntülenme](https://komarev.com/ghpvc/?username=keyiflerolsun-Kekik&label=Görüntülenme&color=007ec6&style=flat)](#)
<a href="https://KekikAkademi.org/Kahve" target="_blank"><img src="https://img.shields.io/badge/☕️-Kahve Ismarla-ffdd00" title="☕️ Kahve Ismarla" style="padding-left:5px;"></a>

[![PyPI](https://img.shields.io/pypi/v/Kekik?logo=pypi&logoColor=white&label=PyPI)](https://pypi.org/project/Kekik)
[![PyPI - Yüklenme](https://img.shields.io/pypi/dm/Kekik?logo=pypi&logoColor=white&label=Yüklenme)](https://pypi.org/project/Kekik)
[![PyPI - Wheel](https://img.shields.io/pypi/wheel/Kekik?logo=pypi&logoColor=white&label=Wheel)](https://pypi.org/project/Kekik)

[![Python Version](https://img.shields.io/pypi/pyversions/Kekik?logo=python&logoColor=white&label=Python)](#)
[![Lisans](https://img.shields.io/pypi/l/Kekik?logo=gnu&logoColor=white&label=Lisans)](#)
[![Durum](https://img.shields.io/pypi/status/Kekik?logo=windowsterminal&logoColor=white&label=Durum)](#)

[![PyPI Yükle](https://github.com/keyiflerolsun/Kekik/actions/workflows/pypiYukle.yml/badge.svg)](https://github.com/keyiflerolsun/Kekik/actions/workflows/pypiYukle.yml)

*İşlerimizi kolaylaştıracak fonksiyonların el altında durduğu kütüphane..*

[![ForTheBadge made-with-python](https://ForTheBadge.com/images/badges/made-with-python.svg)](https://www.python.org/)
[![ForTheBadge built-with-love](https://ForTheBadge.com/images/badges/built-with-love.svg)](https://GitHub.com/keyiflerolsun/)

## Ne nerede

| Yer | Ne |
|---|---|
| `Kekik/` | Modüller; ekler ve her modülün örneği [KULLANIM.md](https://github.com/keyiflerolsun/Kekik/blob/master/KULLANIM.md)'de |
| `Kekik/api`, `Kekik/mcp`, `Kekik/telegram`, `Kekik/mail` | Uygulama iskeletleri (FastAPI, MCP, Telegram botu, posta) |
| [`Kekik/panel/`](Kekik/panel/README.md) | Yönetim paneli arayüz kiti |
| `Kekik/http.py`, `Kekik/asgi.py`, `Kekik/public_proxy.py` | Uygulama boyunca açık kalan HTTP istemcisi; ASGI uygulamasını ağa çıkmadan çağıran istemci; yalnız herkese açık adrese bağlanan yerel SOCKS5 sunucusu |
| `Kekik/search` | Ad listesinde Türkçe arama, sıralama ve yakın yazılış |
| `Kekik/paket` | Statik dosya derlemesi (esbuild) ve sürüm eki (`?v=`) |
| `Kekik/format`, `Kekik/standart` | `py_format`, `go_format`, `sh_format` biçimleyicileri ve kod standardı denetimi (depo ayarı kökteki `standart.toml`) |

## Ne yapmak istiyorsan

| Amaç | Komut |
|---|---|
| Projeye ekle | `uv add Kekik`; ek modüller `uv add "Kekik[cache,api]"` ([ekler](https://github.com/keyiflerolsun/Kekik/blob/master/KULLANIM.md#ekler)) |
| İçe aktar ve kullan | `from Kekik import slugify; slugify("Ömer Faruk")` → `omer-faruk` |
| Güncelle | `uv lock --upgrade-package Kekik && uv sync` |
| Biçimleyicileri kur | `uv tool install Kekik` (`py_format`, `go_format`, `sh_format`) |
| Depoyu kod standardıyla denetle | `python -m Kekik.standart` |
| Yeni sürüm yayımla | `pyproject.toml`'da sürümü artır, push; PyPI iş akışı yayımlar |

## 💸 Bağış Yap

**[☕️ Kahve Ismarla](https://KekikAkademi.org/Kahve)**

## 🌐 Telif Hakkı ve Lisans

* *Copyright (C) 2027 by* [keyiflerolsun](https://github.com/keyiflerolsun) ❤️️
* [GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007](https://github.com/keyiflerolsun/Kekik/blob/master/LICENSE) *Koşullarına göre lisanslanmıştır..*

## ♻️ İletişim

*Benimle iletişime geçmek isterseniz, **Telegram**'dan mesaj göndermekten çekinmeyin;* [@keyiflerolsun](https://t.me/KekikKahve)

##

> **[@KekikAkademi](https://t.me/KekikAkademi)** *için yazılmıştır..*