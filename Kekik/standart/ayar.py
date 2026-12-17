# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Proje ayarı: depo kökündeki `standart.toml`. Ayar yalnız depoya özgü yolu ve gerekçeli içerik istisnasını taşır; eşikler kit
sabitidir. Dosyası olmayan depo tek projedir (kök), ön yüzü yoktur.

    team_traces = ["\\bOTURUM-\\d+"]                  # projenin kendi iz kalıpları (yorum izi), bütün projelerde
    [[project]]
    root        = "Uygulama"                          # depo köküne göre; yoksa "."
    frontend    = "Public"                            # CSS, JS ve şablon kökü (proje köküne göre)
    tokens      = "Paket.alt:Static/CSS/tokens.css"   # proje yolu ya da kurulu paketin dosyası
    breakpoints = "Public/Static/JS/kirilim.js"       # `BREAKPOINTS` dizisi
    api_doc     = "KULLANIM.md"                       # yayımlanan kütüphanenin API belgesi: adı geçen işlev kullanılır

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
    "print_styles"    : [],
    "breakpoints"     : None,
    "internal_layers" : [],
    "boundary"        : [],
    "transport"       : [],
    "heavy"           : [],
    "calendar"        : [],
    "allowed_classes" : {},
    "allowed_sets"    : {},
    "api_doc"         : None,
}
RESOLVED = ("tokens", "breakpoints")


def package_root(value):
    """`Paket.alt:yol` değerinin kurulu paket dizini; paket biçiminde olmayan değerde None."""
    if value is None or ":" not in value:
        return None
    package = value.partition(":")[0]
    spec    = find_spec(package)
    if spec is None or not spec.submodule_search_locations:
        raise ValueError(f"{FILE}: paket bulunamadı: {package}")
    return Path(next(iter(spec.submodule_search_locations)))


def resolve(value):
    """`Paket.alt:yol` kurulu paketin dosyasıdır (mutlak yol); öteki değer proje köküne göre yoldur."""
    root = package_root(value)
    return value if root is None else str(root / value.partition(":")[2])


def projects(repo):
    """Deponun projeleri: `(proje kökü, ayar)`; ayar `team_traces` alanını da taşır."""
    repo = Path(repo)
    data = tomllib.loads((repo / FILE).read_text("utf-8")) if (repo / FILE).is_file() else {}
    if unknown := set(data) - {"team_traces", "project"}:
        raise ValueError(f"{FILE}: bilinmeyen anahtar: {', '.join(sorted(unknown))}")
    found = []
    for entry in data.get("project", [{}]):
        if unknown := set(entry) - set(DEFAULTS):
            raise ValueError(f"{FILE}: bilinmeyen proje anahtarı: {', '.join(sorted(unknown))}")
        merged = {**DEFAULTS, **entry, "team_traces" : data.get("team_traces", [])}
        # Belirteçleri kurulu paketten alan proje o paketin kitini tüketir: kitin JS'i ve şablonu ürün CSS'inin sınıfını yazabilir
        merged["kit"] = package_root(merged["tokens"])
        merged.update({key : resolve(merged[key]) for key in RESOLVED})
        found.append((repo / merged["root"], merged))
    return found
