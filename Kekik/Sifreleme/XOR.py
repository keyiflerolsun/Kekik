# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from .Cipher import to_bytes

class XOR:
    """Yinelenen anahtarla XOR; şifreleyen ve çözen aynı işlemdir. Sıra `(data, key)`."""

    # Bayt bayt döngü yerine parçalar tam sayı olarak işlenir; parça işlemci önbelleğine sığar
    BLOCK_SIZE = 8192

    @staticmethod
    def encrypt(data: bytes, key: str | bytes) -> bytes:
        if not (key := to_bytes(key)):
            raise ValueError("XOR anahtarı boş")

        size   = len(data)
        repeat = min(XOR.BLOCK_SIZE, size) // len(key) + 1
        block  = repeat * len(key)
        full   = size - size % block
        stream = key * repeat
        number = int.from_bytes(stream) if full else 0
        parts  = [(int.from_bytes(data[start:start + block]) ^ number).to_bytes(block) for start in range(0, full, block)]
        rest   = size - full
        parts.append((int.from_bytes(data[full:]) ^ int.from_bytes(stream[:rest])).to_bytes(rest))

        return b"".join(parts)

    decrypt = encrypt
