# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Proje ayarı: depo kökündeki `standart.toml`. Ayar yalnız depoya özgü yolu ve gerekçeli içerik istisnasını taşır; eşikler kit
sabitidir. Dosyası olmayan depo tek projedir (kök), frontend'i yoktur.

    team_traces = ["\\bOTURUM-\\d+"]                  # projenin kendi iz kalıpları (yorum izi), bütün projelerde
    [[project]]
    root        = "Uygulama"                          # depo köküne göre; yoksa "."
    frontend    = "Public"                            # CSS, JS ve şablon kökü (proje köküne göre)
    tokens      = "Paket.alt:Static/CSS/tokens.css"   # proje yolu ya da kurulu paketin dosyası
    kit         = "Paket.alt"                         # tüketilen bileşen paketi; `tokens` paketten geliyorsa yazılmaz
    breakpoints = "Public/Static/JS/kirilim.js"       # `BREAKPOINTS` dizisi
    min_max_width = true                              # aralık sözdizimini tanımayan tarayıcı desteklenir: yalnız `min-width`, `max-width`
    api_doc     = "KULLANIM.md"                       # yayımlanan kütüphanenin API belgesi: adı geçen işlev kullanılır
    consumers   = ["Uygulama"]                        # bu projeyi içe aktaran kardeş projeler: oradaki kullanım sayılır
    template_texts = true                             # metin sözlüğü yok, görünen metin şablonda yazılır
    archived    = ["Eski"]                            # yayında olmayan dizinler: denetlenmez, oradaki kullanım sayılmaz
    reader_errors = ["KaynakHatasi"]                  # metni okur için yazılmış hata sınıfları: yanıta olduğu gibi girer
    own_client  = { "Araclar/kur.py" = "Kekik'siz makinede koşar" }  # kendi HTTP istemcisini kullanan dosya ve nedeni
    page_listeners = true                             # dinleyici sayfayla ölür (sayfa yerinde değişmez): `signal` aranmaz

Bilinmeyen anahtar hata verir: yanlış yazılmış ayar sessizce varsayılana düşmez."""

from importlib.util import find_spec
from pathlib        import Path
import tomllib

FILE     = "standart.toml"
DEFAULTS = {
    "root"            : ".",
    "frontend"        : None,
    "extra_templates" : [],
    "tokens"          : None,
    "kit"             : None,
    "print_styles"    : [],
    "breakpoints"     : None,
    "min_max_width"   : False,
    "internal_layers" : [],
    "boundary"        : [],
    "transport"       : [],
    "heavy"           : [],
    "reader_errors"   : [],
    "own_client"      : {},
    "calendar"        : [],
    "allowed_classes" : {},
    "allowed_sets"    : {},
    "api_doc"         : None,
    "consumers"       : [],
    "archived"        : [],
    "page_listeners"  : False,
    "template_texts"  : False,
}
RESOLVED = ("tokens", "breakpoints")


def package_root(package):
    """Kurulu paketin dizini."""
    spec = find_spec(package)
    if spec is None or not spec.submodule_search_locations:
        raise ValueError(f"{FILE}: paket bulunamadı: {package}")

    return Path(next(iter(spec.submodule_search_locations)))


def package_of(value):
    """`Paket.alt:yol` değerinin paketi; proje köküne göre yolda ve boş değerde None."""
    return value.partition(":")[0] if value and ":" in value else None


def resolve(value):
    """`Paket.alt:yol` kurulu paketin dosyasıdır (mutlak yol); öteki değer proje köküne göre yoldur."""
    package = package_of(value)
    return str(package_root(package) / value.partition(":")[2]) if package else value


def read(repo):
    return tomllib.loads((repo / FILE).read_text("utf-8")) if (repo / FILE).is_file() else {}


def archives(repo):
    """Deponun bütün projelerinin `archived` dizinleri (mutlak yol): kardeş projenin arşivindeki kullanım da sayılmaz."""
    repo  = Path(repo)
    found = [repo / entry.get("root", ".") / folder for entry in read(repo).get("project", []) for folder in entry.get("archived", [])]
    if missing := [folder.relative_to(repo).as_posix() for folder in found if not folder.is_dir()]:
        raise ValueError(f"{FILE}: arşiv dizini bulunamadı: {', '.join(missing)}")

    return found


def projects(repo):
    """Deponun projeleri: `(proje kökü, ayar)`; ayar `team_traces` alanını da taşır."""
    repo = Path(repo)
    data = read(repo)
    if unknown := set(data) - {"team_traces", "project"}:
        raise ValueError(f"{FILE}: bilinmeyen anahtar: {', '.join(sorted(unknown))}")

    found, archived = [], archives(repo)
    for entry in data.get("project", [{}]):
        if unknown := set(entry) - set(DEFAULTS):
            raise ValueError(f"{FILE}: bilinmeyen proje anahtarı: {', '.join(sorted(unknown))}")

        merged = {**DEFAULTS, **entry, "team_traces" : data.get("team_traces", [])}
        # Kitin JS'i ve şablonu ürün CSS'inin sınıfını yazabilir. Token'ları kurulu paketten alan proje o paketin kitini tüketir; kendi
        # token'ıyla çizen proje kiti adıyla söyler
        kit           = merged["kit"] or package_of(merged["tokens"])
        merged["kit"] = package_root(kit) if kit else None
        merged.update({key : resolve(merged[key]) for key in RESOLVED})
        # Kardeşler kendiliğinden sayılmaz: aynı adlı dosyaları olan uygulamalar birbirinin ölü kodunu gizlerdi
        merged["consumers"] = [repo / consumer for consumer in merged["consumers"]]
        merged["archived"]  = archived
        found.append((repo / merged["root"], merged))

    return found
