# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from base64       import b64decode
from .StringCodec import StringCodec
import re

class StreamDecoder:
    """Paketi açılmış JS'teki `value_parts` işlevini okur: şifreli parçaları ve onları çözen işlemlerin sırasını koddan çıkarıp uygular."""

    DEFAULT_SHIFT      = 399756995
    DEFAULT_OPERATIONS = ("reverse", "base64", "base64", "shift")

    def __init__(self, script_text: str):
        self.script_text = script_text
        shift            = re.search(r"charCode-\((\d+)%\(i\+(\d+)\)", script_text)
        self.shift_const = int(shift[1]) if shift else self.DEFAULT_SHIFT
        self.operations  = self._parse_operations()
        self.parts       = self._extract_parts()

    def _body(self) -> str | None:
        """`value_parts` alan işlevin gövdesi; süslü ayraçlar sayılarak bulunur."""
        if not (start := re.search(r"function\s+\w+\s*\(\s*value_parts\s*\)\s*\{", self.script_text)):
            return None

        depth = 1
        for brace in re.finditer(r"[{}]", self.script_text[start.end():]):
            depth += 1 if brace[0] == "{" else -1
            if not depth:
                return self.script_text[start.end():start.end() + brace.start()]

        return self.script_text[start.end():-1]

    def _parse_operations(self) -> list[str]:
        body       = self._body() or ""
        operations = []
        for statement in body.split(";"):
            if ".reverse()" in statement and (".join(" in statement or ".split(" not in statement):
                operations.append("reverse")
            elif "atob(" in statement:
                operations += ["base64"] * statement.count("atob(")
            elif "replace(" in statement and re.search(r"charCodeAt\(0\)[+-]13", statement):
                operations.append("rot13")
            elif "for(" in statement and "charCode" in statement and "%" in statement:
                operations.append("shift")

        # `for(…;…;…)` noktalı virgülden bölünür, döngünün parçaları tek deyim olarak tanınmaz
        if "shift" not in operations and "for(" in body and "charCode" in body:
            operations.append("shift")

        return operations or list(self.DEFAULT_OPERATIONS)

    def _extract_parts(self) -> list[str]:
        if not (function := re.search(r"function\s+(\w+)\s*\(\s*value_parts\s*\)", self.script_text)):
            raise ValueError("Çözücü işlev bulunamadı")

        array = re.search(rf"{re.escape(function[1])}\(\s*\[(.*?)\]\s*\)", self.script_text, re.DOTALL)
        parts = re.findall(r"[\"']([^\"']+)[\"']", array[1]) if array else []
        if not parts:
            raise ValueError(f"{function[1]}(...) parçaları bulunamadı")

        return parts

    def _base64(self, text: str) -> str:
        """JS `atob`: her bayt bir harf olur, dolgu istenmez. Base64 olmayan metin çözülmez, dolgusuyla kalır."""
        text += "=" * (-len(text) % 4)
        try:
            return b64decode(text).decode("latin-1")
        except ValueError:
            return text

    def _shift(self, text: str) -> str:
        return bytes((ord(char) - self.shift_const % (i + 5)) % 256 for i, char in enumerate(text)).decode("utf-8", errors="ignore")

    def decode(self) -> str:
        result = "".join(self.parts)
        for operation in self.operations:
            match operation:
                case "reverse":
                    result = result[::-1]
                case "base64":
                    result = self._base64(result)
                case "rot13":
                    result = StringCodec.rtt(result)
                case "shift":
                    result = self._shift(result)

        return result

    @classmethod
    def extract_stream_url(cls, script_text: str) -> str:
        """Paketi açılmış JS kodundaki yayın adresi."""
        return cls(script_text).decode()
