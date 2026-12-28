# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from cryptography.hazmat.decrepit.ciphers.algorithms import Blowfish
from cryptography.hazmat.primitives.ciphers.modes    import CBC
from .Cipher                                         import Cipher

class BlowfishECB(Cipher):
    """Blowfish/ECB/PKCS7; IV almaz."""

    ALGORITHM = Blowfish
    PADDED    = True

class BlowfishCBC(BlowfishECB):
    """Blowfish/CBC/PKCS7; IV 8 bayttır."""

    MODE = CBC
