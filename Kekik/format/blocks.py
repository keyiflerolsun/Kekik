# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .text import line_context, split_comment, top_level
import re

KEYWORD = re.compile(r"(if|elif|else|for|while|except|finally|with)[ :]")


def tidy_assignment(statement):
    """Basit atamada fazla boşluğu alır: `x     = y`, `x   +=  y`."""
    if statement.count("=") != 1 or (at := next(top_level(statement, "="), None)) is None:
        return statement

    left, right = statement[:at].strip(), statement[at + 1:].strip()
    operator    = re.search(r"[-+*/%&|^<>]*$", left).group()

    return f"{left.removesuffix(operator).strip()} {operator}= {right}"


def block_colon(code):
    """Ardında deyim olan blok iki noktasının yeri (`:=` ve `::` değil); yoksa None."""
    return next((i for i in top_level(code, ":") if code[i + 1:i + 2] != "=" and code[max(i - 1, 0):i] != ":" and code[i + 1:].strip()), None)


def expand_single_line_blocks(lines):
    """Tek satırlık if, for, except … bloklarını iki satıra yayar, anahtar sözcükten sonraki fazla boşluğu alır."""
    out          = []
    _, in_string = line_context(lines)
    for k, line in enumerate(lines):
        code, comment = split_comment(line.rstrip())
        body          = code.lstrip()
        keyword       = KEYWORD.match(body)
        if in_string[k] or not keyword:
            out.append(line)
            continue

        indent = code[:len(code) - len(body)]
        if body[len(keyword[1])] == " ":
            code = f"{indent}{keyword[1]} {body[len(keyword[1]):].lstrip()}"

        note  = f"  {comment.strip()}" if comment else ""
        colon = block_colon(code)
        if colon is None:
            out.append(f"{code}{note}\n")
        else:
            out += [f"{indent}{code[:colon].strip()}:\n", f"{indent}    {tidy_assignment(code[colon + 1:].strip())}{note}\n"]

    return out
