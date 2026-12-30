# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""CSS denetimleri: frontend kökündeki (`frontend`) `**/Static/CSS/**/*.css`, `.min.css` hariç,
üçüncü taraf dosya hariç, yorumlar atılmış metin. Desenler bildirim değerine uygulanır (`özellik: değer`), seçicideki `#kimlik` renk sayılmaz."""

from .depo import files, text, setting, front, vendored
import re

COMMENT    = re.compile(r"/\*.*?\*/", re.S)
DECLARED   = re.compile(r"(?<=[{;])\s*(-{0,2}[a-zA-Z][\w-]*)\s*:\s*([^;{}]*)")
# Token'dan türeyen renk (`oklch(from var(--x) …)`, `rgba(var(--rgb-x), 0.4)`) ham değildir.
RAW_COLOUR = re.compile(r"#[0-9a-fA-F]{3,8}\b|\b(rgba?|hsla?|oklch|oklab|lab|lch|hwb|color)\((?!\s*(?:from\s+)?var\()")
RAW_SIZE   = re.compile(r"\d+(\.\d+)?(px|rem)")
# 0–2 px çizgi ve kenar payı serbest; `1.5px` gibi ondalık da 2 px altıdır.
RAW_SPACE  = re.compile(r"(?<![\d.])([3-9]|[1-9]\d+)px\b")
# rem ve konumda yalnız ölçekteki değer (`--space-2…10`) sayılır: `calc(50% - 7px)` gibi optik ofset ve negatif dokunma payı
# ölçeğin işi değil; kök yazı boyu genişte büyüdüğünden rem ölçekle ancak 1440 px'e dek eşittir.
ON_SCALE   = re.compile(r"(?<![\d.-])((4|8|12|16|24|32|40|48|64)px|(0\.25|0\.5|0\.75|1|1\.5|2|2\.5|3|4)rem)\b")
RAW_RADIUS = re.compile(r"\d+(\.\d+)?px")
# Göreli yazı boyu ölçekten (`--em-*`); ham em dosya başına sayılır (sayılı denetim).
RAW_EM     = re.compile(r"\d+(\.\d+)?em\b")
# Token tanımının ham yazımı: değeri tokens.css'teki bir --em-* ya da ton karışımı token'ına birebir eşit yazım token'la yazılır. Tek
# ve iki kullanımlık değer yerinde kalır; üçüncü kullanımda token olur (`css-tekrar-*`). Temaya göre değişen token sayılmaz.
SPACES     = re.compile(r"\s+")
# Ham karışım (bir düzey iç içe parantezle: `color-mix(in srgb, var(--x) 8%, transparent)`).
MIX        = re.compile(r"color-mix\((?:[^()]|\([^()]*\))*\)")
# En içteki kural bloğu: seçici ve bildirimleri (iç içe @media'nın kendisi değil, içindeki kural).
RULE_BLOCK = re.compile(r"([^{}]+)\{([^{}]*)\}")
LOCAL_VAR  = re.compile(r"(--[\w-]+)\s*:")
# Kök seçici: yalnız `:root` ve tema varyantı (`:root[data-theme="dark"]`, `:root:not([data-theme])`); listede başka seçici varsa kök sayılmaz.
ROOT       = re.compile(r":root(\[[^\]]*\]|:not\(\[[^\]]*\]\))*")
ROOT_TOKEN = re.compile(r"--[\w-]+\s*:[^;]*(;|$)")
REPEATED   = 3
# Ton ölçeğinin karışım token'ları (rol token'ı değil: --thumb-hover gibi rol değeri tesadüfen eşit karışımı sahiplenmez).
TONE_MIX   = re.compile(r"--[a-z-]+-(wash|tint)-\d+|--mask-\d+")
# Sayfa üstü katman (7 ve üstü) ölçekten (`--z-*`) gelir; bileşen içi yığın 1–6 ve -1 serbest.
RAW_LAYER  = re.compile(r"^\s*([7-9]|[1-9]\d+)\s*$")
SPACING    = re.compile(r"(scroll-)?(margin|padding)(-[a-z-]+)?|(row-|column-)?gap")
POSITION   = re.compile(r"top|right|bottom|left|inset(-[a-z-]+)?")
INNERMOST  = re.compile(r"\b([a-z-]+)\(([^()]*)\)")
TOP_COMMA  = re.compile(r",(?![^\[]*\])")
CALM       = re.compile(r"(?:@media[^{]*prefers-reduced-motion\s*:\s*reduce|:root\[data-theme-swap\])[^{]*\{")
# Satır aralığı ölçekten (`--leading-*`) gelir: `line-height` değerindeki birimsiz sayı (`calc()` çarpanı dahil), `font` kısayolunda
# `/` sonrası sayı ve satır aralığına giden yerel değişkenin sayı değeri ham sayılır; 0 serbest.
BARE       = re.compile(r"(?<![\w.-])(\d*\.?\d+)(?![\w.%])")
SHORT_LEAD = re.compile(r"/\s*(\d*\.?\d+)(?![\w.%])")
VAR_REF    = re.compile(r"var\((--[\w-]+)")


def tokens():
    return setting("tokens")


def prints():
    return set(setting("print_styles"))


def sheets():
    if not front():
        return []

    return [path for path in files(".css", front()) if "/Static/CSS/" in path and not path.endswith(".min.css") and not vendored(path)]


def plain(path):
    return COMMENT.sub("", text(path))


def declarations(path):
    return DECLARED.findall(plain(path))


def ends_only(value):
    """`clamp()`/`max()`/`min()` içinde yalnız ilk ve son terim token olmalı; ara terimler (`0.5rem + 2.6cqi`) serbest."""
    while found := INNERMOST.search(value):
        name, body = found[1], found[2]
        if name in ("clamp", "max", "min"):
            parts = TOP_COMMA.split(body)
            body  = f"{parts[0]} {parts[-1]}"

        value = f"{value[:found.start()]}{name}[{body}]{value[found.end():]}"

    return value


def block_end(css, start):
    """`start`'tan önce açılan bloğun kapanan ayracının ardı."""
    depth, end = 1, start
    while depth and end < len(css):
        depth += {"{" : 1, "}" : -1}.get(css[end], 0)
        end   += 1

    return end


def without_calm(css):
    """Hareketi kapatan blokların içi `!important` denetiminden düşer: hareket azaltma (`prefers-reduced-motion: reduce`) ve tema
    değişiminin karesi (`:root[data-theme-swap]`, motion.css). İkisi de bütün geçişleri bitirmelidir; önemsiz kural `.card.is-compact`
    gibi özgül seçicideki geçişi ezemiyordu (öznitelik açıkken geçişli öğelerin %30'u)."""
    while found := CALM.search(css):
        css = css[:found.start()] + css[block_end(css, found.end()):]

    return css


def violating(rule, skipped=frozenset()):
    return {path for path in sheets() if path not in skipped and any(rule(name, value) for name, value in declarations(path))}


def without_root_tokens(css):
    """Kökteki özel değişken rengin tanımıdır, ham renk değil: `:root` kurallarının `--ad: değer` bildirimleri düşer, öteki bildirimleri kalır."""
    def bare(rule):
        parts = rule[1].rsplit(";", 1)[-1].split(",")
        body  = ROOT_TOKEN.sub("", rule[2]) if all(ROOT.fullmatch(part.strip()) for part in parts) else rule[2]

        return f"{rule[1]}{{{body}}}"

    return RULE_BLOCK.sub(bare, css)


def raw_colours():
    skipped = {tokens(), *prints()}
    return {
        path
        for path in sheets()
        if path not in skipped and any(RAW_COLOUR.search(value) for _, value in DECLARED.findall(without_root_tokens(plain(path))))
    }


def importants():
    return {path for path in sheets() if path not in prints() and "!important" in without_calm(plain(path))}


def scaleless(family):
    """Projenin tokens.css'i var ama bu ailede (`--space-`, `--leading-`) token tanımlamıyor: ham değerin yerine yazılacak token yok."""
    return bool(tokens()) and not any(name.startswith(family) for name, _ in declarations(tokens()))


def counted(rule):
    """Dosya başına sayı (tokens.css dışında): kural dosyanın bildirimlerini alır, sayı döner; sıfır olan dosya listeye girmez."""
    found = {}
    for path in sheets():
        if path != tokens() and (count := rule(declarations(path))):
            found[path] = count

    return found


def token_values(kind):
    """tokens.css'te tek tanımlı (temayla değişmeyen) token'ların boşluğu sadeleşmiş değerleri; `kind(ad, değer)` token'ı seçer."""
    values = {}
    for name, value in declarations(tokens()) if tokens() else ():
        values.setdefault(name, []).append(SPACES.sub(" ", value.strip()))

    return {only[0] for name, only in values.items() if name.startswith("--") and len(set(only)) == 1 and kind(name, only[0])}


def raw_ems():
    """Değeri bir --em-* token'ına eşit ham em (yazı boyunda)."""
    known = token_values(lambda name, value: name.startswith("--em-"))
    found = lambda value: [em for em in RAW_EM.finditer(ends_only(value)) if em[0] in known]

    return counted(lambda pairs: sum(len(found(value)) for name, value in pairs if name in ("font-size", "font")))


def raw_mixes():
    """Metni ton ölçeğindeki bir karışım token'ının değerine eşit ham color-mix."""
    known = token_values(lambda name, value: TONE_MIX.fullmatch(name))
    return counted(lambda pairs: sum(SPACES.sub(" ", value).count(mix) for name, value in pairs for mix in known))


def local_variables():
    """tokens.css dışında `:root` olmayan bir seçicide ezilen değişkenler (bant, iskelet, baskıda bant). Böyle değişkenin karışımı
    token olamaz: token kökte çözülür, kapsamın değerini görmez. Kökte ezilen değişken (baskının :root'u) token'la çözülür."""
    found = set()
    for path in sheets():
        if path != tokens():
            for selector, body in RULE_BLOCK.findall(plain(path)):
                if selector.strip().rsplit("}", 1)[-1].strip() != ":root":
                    found.update(LOCAL_VAR.findall(body))

    return found


def repeated(values, threshold=REPEATED):
    """Bütün dosyalarda `threshold` ve üstü geçen değerler; `values(bildirimler)` dosyanın değerlerini verir."""
    total = {}
    for path in sheets():
        if path != tokens():
            for value in values(declarations(path)):
                total[value] = total.get(value, 0) + 1

    return {value for value, count in total.items() if count >= threshold}


def raw_values_counted(values, common):
    return counted(lambda pairs: sum(value in common for value in values(pairs)))


def repeated_mixes():
    """Üç ve üstü yerde aynı yazılan ham karışım token'dır (tokens.css ton ölçeği); yerelde ezilen değişkenin karışımı sayılmaz."""
    local  = local_variables()
    values = lambda pairs: [mix for name, value in pairs for mix in MIX.findall(SPACES.sub(" ", value)) if not set(VAR_REF.findall(mix)) & local]

    return raw_values_counted(values, repeated(values))


def repeated_ems():
    """Üç ve üstü yerde aynı yazı boyu em'i token'dır (`--em-*`)."""
    values = lambda pairs: [em[0] for name, value in pairs if name in ("font-size", "font") for em in RAW_EM.finditer(ends_only(value))]
    return raw_values_counted(values, repeated(values))


def named_measures(wanted, values, family=None, skipped=frozenset()):
    """Adı olması gereken ham ölçüler, dosya başına sayı: üç ve üstü yerde geçen ya da aynı işte kullanılan token'ın değerine eşit olan. Bir
    ya da iki kez geçen değer yerinde kalır, ad verilmez. `wanted(ad)` özelliği seçer, `values(bildirimler)` ham değerleri,
    `family` token'ın ad önekini (projede daha hiç kullanılmamışsa da tanınsın diye) verir."""
    used   = {ref for path in sheets() for name, value in declarations(path) if wanted(name) for ref in VAR_REF.findall(value)}
    common = repeated(values) | token_values(lambda name, value: name in used or bool(family) and name.startswith(family))

    return {path : count for path, count in raw_values_counted(values, common).items() if path not in skipped}


def raw_font_sizes():
    wanted = lambda name: name in ("font-size", "font")
    values = lambda pairs: [size[0] for name, value in pairs if wanted(name) for size in RAW_SIZE.finditer(ends_only(value))]

    return named_measures(wanted, values, skipped=prints())


def raw_radii():
    wanted = lambda name: re.fullmatch(r"border(-[a-z]+)*-radius", name)
    return named_measures(wanted, lambda pairs: [size[0] for name, value in pairs if wanted(name) for size in RAW_RADIUS.finditer(value)])


def raw_spacing():
    """Ölçekteki değer her yerde token'la yazılır; ölçek dışı boşluk üç ve üstü yerde geçince."""
    if scaleless("--space-"):
        return {}

    values = lambda pairs: [size[0] for name, value in pairs if SPACING.fullmatch(name) for size in RAW_SPACE.finditer(value)]
    common = repeated(values)
    scaled = lambda name, value: (SPACING.fullmatch(name) or POSITION.fullmatch(name)) and len(ON_SCALE.findall(value))
    off    = lambda pairs: sum(value in common and not ON_SCALE.fullmatch(value) for value in values(pairs))

    return counted(lambda pairs: off(pairs) + sum(scaled(name, value) or 0 for name, value in pairs))


def raw_layers():
    return violating(lambda name, value: name == "z-index" and RAW_LAYER.match(value), {tokens()})


def leading_value(name, value):
    """Bildirimin satır aralığı kısmı: `line-height` değerinin tamamı, `font` kısayolunda `/` sonrası; başka özellikte boş."""
    if name == "line-height":
        return value

    return value.split("/", 1)[1] if name == "font" and "/" in value else ""


def raw_leading(name, value):
    if name == "font":
        return SHORT_LEAD.findall(value)

    return BARE.findall(VAR_REF.sub("", leading_value(name, value)))


def raw_line_heights():
    """Ham satır aralığı (sıfırdan büyük sayılar); yerel değişken o dosyada satır aralığına gidiyorsa sayılır."""
    if scaleless("--leading-"):
        return {}

    def values(pairs):
        feeds = {ref for name, value in pairs for ref in VAR_REF.findall(leading_value(name, value))}
        local = [value.strip() for name, value in pairs if name in feeds and BARE.fullmatch(value.strip())]

        return [number for number in local + [number for name, value in pairs for number in raw_leading(name, value)] if float(number) > 0]

    return named_measures(lambda name: name in ("line-height", "font"), values, "--leading-")
