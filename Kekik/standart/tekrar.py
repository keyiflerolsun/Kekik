# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Tekrar: aynı CSS bildirim kümesini taşıyan kurallar (ortak sınıfa ya da değişkene çıkmamış görünüm) ve kod, betik ya da
şablonda kopyalanmış satır bloğu (makroya, yardımcıya çıkmamış parça). Çekirdek işlevler metin alır; wrapper'lar depoyu okur."""

from .depo       import files, text, logical, setting, vendored, is_test
from .css        import sheets, plain
from collections import defaultdict
import re

RULE       = re.compile(r"([^{}]+)\{([^{}]*)\}")
SPACES     = re.compile(r"\s+")
# Kümeyi kural sayar: dört bildirimden azı (ör. `display:flex; gap; align-items`) bileşen değil, yerleşim deyimidir.
DECLS, USES = 4, 3
# Pencere: anlamlı sekiz satır; altısında kapanış ve içe aktarma dizileri birbirine benzeyip gürültü olur.
WINDOW     = 8
TRIVIAL    = {"}", "});", ")", "]", "{% endif %}", "{% endfor %}", "{% endblock %}", "{% endmacro %}", "else:", "try:", "</div>"}
MARKS      = ("#", "//", "{#", "/*", "*")


def rule_sets(sheet):
    """Yorumsuz CSS'in `@` olmayan kuralları: (sıralı bildirim kümesi, seçici); `DECLS` bildirimden azı atlanır."""
    found = []
    for selector, body in RULE.findall(sheet):
        items = tuple(sorted({SPACES.sub(" ", part).strip() for part in body.split(";") if ":" in part}))
        if len(items) >= DECLS and not selector.strip().startswith("@"):
            found.append((items, selector.strip()))

    return found


def repeated_sets(sheets_by_path, allowed=None):
    """`{yol: yorumsuz CSS}` içinde aynı bildirim kümesi `USES` ya da daha çok kuralda: dosya başına bu kuralların sayısı. `allowed`
    `{yol: {seçici}}` adlı istisnadır, sayıma girmez."""
    owners = defaultdict(list)
    for path, sheet in sheets_by_path.items():
        for items, selector in rule_sets(sheet):
            if selector not in (allowed or {}).get(path, ()):
                owners[items].append(path)

    found = defaultdict(int)
    for paths in owners.values():
        if len(paths) >= USES:
            for path in paths:
                found[path] += 1

    return dict(found)


def meaningful(source):
    """Boşluğu sıkıştırılmış, yorum ve tek başına kapanış satırı atılmış satırlar."""
    lines = (SPACES.sub(" ", line).strip() for line in source.splitlines())
    return [line for line in lines if len(line) > 3 and line not in TRIVIAL and not line.startswith(MARKS)]


def copied_blocks(sources):
    """`{yol: metin}` içinde `WINDOW` ardışık anlamlı satırı başka bir yerde (aynı dosya dahil) birebir tekrarlanan pencereler:
    dosya başına pencere sayısı."""
    seen = defaultdict(set)
    for path, source in sources.items():
        lines = meaningful(source)
        for start in range(len(lines) - WINDOW + 1):
            seen["\n".join(lines[start:start + WINDOW])].add((path, start))

    found = defaultdict(int)
    for places in seen.values():
        if len(places) >= 2:
            for path, _ in places:
                found[path] += 1

    return dict(found)


def css_sets():
    return repeated_sets({path : plain(path) for path in sheets()}, {path : set(rules) for path, rules in setting("allowed_sets").items()})


def copied_code():
    paths = [
        path
        for suffix in (".py", ".js", ".mjs", ".j2")
        for path in files(suffix)
        if not is_test(path) and not path.endswith(".min.js") and not vendored(path)
    ]
    return copied_blocks({path : logical(path) if path.endswith(".py") else text(path) for path in paths})
