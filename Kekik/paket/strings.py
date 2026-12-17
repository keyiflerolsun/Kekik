# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Derlenmiş JS'in son işlemi (Kekik.paket derlemesi çağırır): kozmetik string gizleme.

Tarama (`scan`) kodu string, şablon (`...`), regex ve tek karakterlik kod parçalarına ayırır; esbuild yalnız tanımlayıcıları kısaltır,
string'lere ve şablonlara dokunmaz."""

import base64, random, re

# Önündeki sözcük bunlardan biriyse `/` bölme değil regex başlangıcıdır.
REGEX_KEYWORDS = frozenset(("return", "case", "typeof", "instanceof", "in", "delete", "void", "throw", "new", "yield", "await", "else"))
# String'den sonra gelen `:` onu nesne anahtarı yapar.
KEY_COLON      = re.compile(r"[ \t\n\r]*:")


def regex_start(code, i):
    """`/` regex mi başlatıyor: önceki anlamlı karakter değer bitirmiyorsa (`)`, `]`, `}`, rakam, ad) regex'tir."""
    k = i - 1
    while k >= 0 and code[k] in " \t\n\r":
        k -= 1
    if k < 0:
        return True
    prev = code[k]
    if prev in ")]}" or prev.isdigit():
        return False
    if prev.isalpha() or prev in "_$":
        end = k + 1
        while k >= 0 and (code[k].isalnum() or code[k] in "_$"):
            k -= 1
        return code[k + 1 : end] in REGEX_KEYWORDS
    return True


def regex_end(code, i):
    """Regex'in (bayraklarıyla) bittiği yer; karakter sınıfındaki `/` regex'i bitirmez."""
    n, j = len(code), i + 1
    while j < n:
        c = code[j]
        if c == "\\":
            j += 2
        elif c == "/":
            j += 1
            while j < n and code[j].isalpha():
                j += 1
            return j
        elif c == "[":
            j += 1
            while j < n and code[j] != "]":
                j += 2 if code[j] == "\\" else 1
            j += 1
        else:
            j += 1
    return n


def string_end(code, i):
    n, quote, j = len(code), code[i], i + 1
    while j < n:
        if code[j] == "\\":
            j += 2
        elif code[j] == quote:
            return j + 1
        else:
            j += 1
    return n


def template_end(code, i):
    n, j = len(code), i + 1
    while j < n:
        c = code[j]
        if c == "\\":
            j += 2
        elif c == "`":
            return j + 1
        elif code.startswith("${", j):
            j = expression_end(code, j + 2)
        else:
            j += 1
    return n


def expression_end(code, start):
    """Şablondaki `${...}` ifadesinin kapanışından sonrası; ifadedeki string, şablon ve regex içindeki parantez sayılmaz."""
    n, j, depth = len(code), start, 1
    while j < n and depth:
        c = code[j]
        if c in "{}":
            depth += 1 if c == "{" else -1
            j     += 1
        elif c in "\"'":
            j = string_end(code, j)
        elif c == "`":
            j = template_end(code, j)
        elif c == "/" and regex_start(code, j):
            j = regex_end(code, j)
        else:
            j += 1
    return j


def scan(code):
    """Kodun parçaları sırayla: ("string" | "template" | "regex" | "code", metin); "code" tek karakterdir."""
    i, n = 0, len(code)
    while i < n:
        c = code[i]
        if c in "\"'":
            kind, j = "string", string_end(code, i)
        elif c == "`":
            kind, j = "template", template_end(code, i)
        elif c == "/" and i + 1 < n and code[i + 1] not in "/*" and regex_start(code, i):
            kind, j = "regex", regex_end(code, i)
        else:
            kind, j = "code", i + 1
        yield kind, code[i:j]
        i = j


def string_encoder():
    """Derleme başına rastgele XOR anahtarı ve çözücü adı: tek bir düzenli ifadeyle bütün projenin string'leri toplu çözülemesin.
    Gerçek koruma değildir (çözücü tarayıcıda çağrılabilir); kaynağı görüntüleyip sihirli metin aramayı zorlaştırır."""
    key  = random.randint(1, 255)
    name = "_" + "".join(random.choices("abcdefghijklmnopqrstuvwxyz", k=6))

    def encode(raw):
        return f'{name}("{base64.b64encode(bytes(byte ^ key for byte in raw.encode("utf-8"))).decode("ascii")}")'

    # Çözücü baytları UTF-8 okur: bayt bayt karaktere çevirmek ASCII dışı harfi bozuyordu ("ç" → "Ã§"; esbuild bu harfleri kaçışla
    # yazdığı için derlenmiş kodda henüz görünmemişti). Her string bir kez çözülür, sonra önbellekten: sıcak döngüdeki string her
    # çağrıda yeniden çözülüyordu (büyük bir sayfada kaydırma karesi başına 1185 çözüm, ~0,7 ms). Önbellek
    # işlevin kendi özelliğinde: bildirim gibi tembel kurulur, işlev modül sırasından önce çağrılsa da hazırdır.
    helper = (f'function {name}(s){{var m={name}.m||({name}.m=new Map),v=m.get(s);'
              f'if(v===void 0)m.set(s,v=new TextDecoder().decode(Uint8Array.from(atob(s),c=>c.charCodeAt(0)^{key})));return v}};')
    return encode, helper


def obfuscate_strings(code):
    """Düz string'ler çözücü çağrısına döner. Atlananlar: şablon ve regex içeriği, kaçış karakterli string, modül adı
    (`from"x"`, `import("x")`). Nesne anahtarı hesaplanan anahtar olur (`{[çöz("a")]:1}`); önceki ad ile çağrı arasına boşluk
    girer (`case"x"` → `case _f(...)`)."""
    encode, helper = string_encoder()
    out, tail, end = [], "", 0  # tail: çıktının son ~12 karakteri (modül adı ve ad bitişmesi denetimi); end: koddaki konum
    for kind, text in scan(code):
        end += len(text)
        if kind == "string":
            probe = tail.rstrip()
            probe = probe[:-1].rstrip() if probe.endswith("(") else probe
            body  = text[1:-1]
            if not probe.endswith(("from", "import")) and len(text) > 1 and text[-1] == text[0] and "\\" not in body:
                prev = tail.rstrip()[-1:]
                key  = prev in ("{", ",") and KEY_COLON.match(code, end) is not None
                text = encode(body)
                text = (" " if prev and (prev.isalnum() or prev in "_$") else "") + (f"[{text}]" if key else text)
        out.append(text)
        tail = (tail + text)[-12:]
    return helper + "".join(out)
