# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .text import line_context, rewrite_runs
import re

FROM_IMPORT = re.compile(r"^(\s*from\s+[\w\.]+)\s+import\s+(.*)$")
PAREN_START = re.compile(r"^\s*(?:from\s+\S+\s+import|import)\b.*\(")
PAREN_WHOLE = re.compile(r"^(from\s+\S+\s+import|import)\s*\((.*)\)\s*$")


def _aligned(block):
    parsed = [FROM_IMPORT.match(line.rstrip()) for line in block]
    if len(block) < 2 or None in parsed:
        return block

    width = max(len(match[1]) for match in parsed)

    return [f"{match[1]:<{width}} import {match[2].strip()}\n" for match in parsed]


def align_imports(lines):
    """Ardışık `from … import …` satırlarında `import`ları alt alta getirir."""
    _, in_string = line_context(lines)
    return rewrite_runs(lines, lambda k, line: not in_string[k] and "from " in line and " import " in line and not line.strip().startswith("#"), _aligned)


def _joined(block):
    text  = " ".join(re.sub(r"#.*", "", line).strip() for line in block)
    match = PAREN_WHOLE.match(text)
    if not match:
        return block

    indent = re.match(r"\s*", block[0]).group()

    return [f"{indent}{match[1].strip()} {', '.join(name.strip() for name in match[2].split(',') if name.strip())}\n"]


def collapse_paren_imports(lines):
    """Çok satırlı parantezli import'u tek satıra indirir."""
    out, block, depth = [], [], 0
    _, in_string      = line_context(lines)
    for k, line in enumerate(lines):
        balance = line.count("(") - line.count(")")
        if not block and (in_string[k] or balance <= 0 or not PAREN_START.match(line)):
            out.append(line)
            continue

        block.append(line)
        depth += balance
        if depth <= 0:
            out         += _joined(block)
            block, depth = [], 0

    return out + block
