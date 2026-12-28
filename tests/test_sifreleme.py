# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Kekik.Sifreleme: hazır anahtarla çalışan şifreler ve anahtar türetme, yayımlanmış test vektörlerini verir."""

from Kekik.Sifreleme import AESCBC, AESCFB, AESCFB8, AESCTR, AESECB, AESGCM, AESOFB, DES3CBC, DES3ECB, DESCBC, DESECB
from Kekik.Sifreleme import KDF, RC4, XOR, BlowfishCBC, BlowfishECB, StringCodec
from unittest        import TestCase, main

HEX = bytes.fromhex

# NIST SP 800-38A, AES-256
KEY   = HEX("603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4")
IV    = bytes(range(16))
PLAIN = HEX("6bc1bee22e409f96e93d7e117393172aae2d8a571e03ac9c9eb76fac45af8e5130c81c46a35ce411e5fbc1191a0a52eff69f2445df4f9b17ad2b417be66c3710")

DES_KEY   = HEX("0123456789abcdef")
DES_PLAIN = b"Now is the time for all "

# (sınıf, düz metin, anahtar, iv, şifreli metin). Vektörler dolgusuzdur, PKCS7 sona bir blok ekler
VECTORS = (
    (
        AESECB,
        PLAIN,
        KEY,
        (),
        "f3eed1bdb5d2a03c064b5a7e3db181f8591ccb10d410ed26dc5ba74a31362870b6ed21b99ca6f4f9f153e7b1beafed1d23304b7a39f9f3ff067d8d8f9e24ecc7"
    ),
    (
        AESCBC,
        PLAIN,
        KEY,
        (IV,),
        "f58c4c04d6e5f1ba779eabfb5f7bfbd69cfc4e967edb808d679f777bc6702c7d39f23369a9d9bacfa530e26304231461b2eb05e2c39be9fcda6c19078c6a9d1b"
    ),
    (
        AESCFB,
        PLAIN,
        KEY,
        (IV,),
        "dc7e84bfda79164b7ecd8486985d386039ffed143b28b1c832113c6331e5407bdf10132415e54b92a13ed0a8267ae2f975a385741ab9cef82031623d55b1e471"
    ),
    (AESCFB8, PLAIN[:18], KEY, (IV,), "dc1f1a8520a64db55fcc8ac554844e889700"),
    (
        AESOFB,
        PLAIN,
        KEY,
        (IV,),
        "dc7e84bfda79164b7ecd8486985d38604febdc6740d20b3ac88f6ad82a4fb08d71ab47a086e86eedf39d1c5bba97c4080126141d67f37be8538f5a8be740e484"
    ),
    (
        AESCTR,
        PLAIN,
        KEY,
        (bytes(range(0xF0, 0x100)),),
        "601ec313775789a5b7a7f504bbf3d228f443e3ca4d62b59aca84e990cacaf5c52b0930daa23de94ce87017ba2d84988ddfc9c58db67aada613c2dd08457941a6"
    ),
    # FIPS 81
    (DESECB, DES_PLAIN, DES_KEY, (), "3fa40e8a984d48156a271787ab8883f9893d51ec4b563b53"),
    (DESCBC, DES_PLAIN, DES_KEY, (HEX("1234567890abcdef"),), "e5c7cdde872bf27c43e934008c389c0f683788499a7c05f6"),
    # NIST SP 800-67
    (DES3ECB, b"The qufck brown fox jump", HEX("0123456789abcdef23456789abcdef01456789abcdef0123"), (), "a826fd8ce53b855fcce21c8112256fe668d5c05dd9b6b900"),
    # Schneier'in Blowfish vektörleri
    (BlowfishECB, HEX("1111111111111111"), DES_KEY, (), "61f9c3802281b096"),
    (
        BlowfishCBC,
        b"7654321 Now is the time for ".ljust(32, b"\0"),
        HEX("0123456789abcdeff0e1d2c3b4a59687"),
        (HEX("fedcba9876543210"),),
        "6b77b4d63006dee605b156e27403979358deb9e7154616d959f1652bd5ff92cc"
    ),
)


class SifrelemeTesti(TestCase):
    def test_vektorler(self):
        for sinif, plain, key, iv, cipher in VECTORS:
            with self.subTest(sinif=sinif.__name__):
                sifreli = sinif.encrypt(plain, key, *iv)
                self.assertEqual(sifreli[:len(plain)].hex(), cipher)
                self.assertEqual(len(sifreli) - len(plain), sinif.ALGORITHM.block_size // 8 if sinif.PADDED else 0)
                for boy in (0, 1, 7, 8, 15, 16, 17):
                    self.assertEqual(sinif.decrypt(sinif.encrypt(PLAIN[:boy], key, *iv), key, *iv), PLAIN[:boy])

    def test_bozuk_girdi(self):
        for sinif, plain, key, iv, cipher in VECTORS:
            with self.subTest(sinif=sinif.__name__):
                # IV isteyen IV'siz, istemeyen IV'li çağrılamaz; anahtar boyu denetlenir
                for args in ((key,) if iv else (key, bytes(8)), (key[:5] if "AES" in sinif.__name__ else b"abc", *iv)):
                    with self.assertRaises(ValueError):
                        sinif.encrypt(plain, *args)

                if sinif.PADDED:
                    # Dolgusuz, boş ve yarım bloklu veri çözülmüş sayılmaz
                    for data in (HEX(cipher), b"", HEX(cipher)[:5]):
                        with self.assertRaises(ValueError):
                            sinif.decrypt(data, key, *iv)

    def test_3des_anahtar_boyu(self):
        iki = bytes(range(16))
        self.assertEqual(DES3CBC.encrypt(PLAIN, iki, bytes(8)), DES3CBC.encrypt(PLAIN, iki + iki[:8], bytes(8)))
        self.assertEqual(DES3CBC.encrypt(PLAIN, DES_KEY * 3, bytes(8)), DESCBC.encrypt(PLAIN, DES_KEY, bytes(8)))

    def test_gcm(self):
        # NIST GCM belirtimi, 4. örnek
        key, nonce = HEX("feffe9928665731c6d6a8f9467308308"), HEX("cafebabefacedbaddecaf888")
        aad        = HEX("feedfacedeadbeeffeedfacedeadbeefabaddad2")
        plain      = HEX("d9313225f88406e5a55909c5aff5269a86a7a9531534f7da2e4c303d8a318a721c3c0c95956809532fcf0e2449a6b525b16aedf5aa0de657ba637b39")
        cipher     = HEX(
            "42831ec2217774244b7221b784d0d49ce3aa212f2c02a4e035c17e2329aca12e21d514b25466931c7d8f6a5aac84aa051ba30b396a0aac973d58e091"
            "5bc94fbc3221a5db94fae95ae7121a47"
        )
        self.assertEqual(AESGCM.encrypt(plain, key, nonce, aad), cipher)
        self.assertEqual(AESGCM.decrypt(cipher, key, nonce, aad), plain)
        self.assertEqual(AESGCM.decrypt(AESGCM.encrypt(b"", key, nonce), key, nonce), b"")
        for data, ek in ((cipher, b""), (cipher[:-1] + b"\0", aad), (cipher[:10], aad), (b"", aad)):
            with self.subTest(boy=len(data)), self.assertRaises(ValueError):
                AESGCM.decrypt(data, key, nonce, ek)

    def test_rc4(self):
        # RFC 6229: sıfırların şifrelisi anahtar akışının kendisidir
        self.assertEqual(RC4.encrypt(bytes(16), bytes(range(1, 6))).hex(), "b2396305f03dc027ccc3524a0a1118a8")
        self.assertEqual(RC4.decrypt(RC4.encrypt(PLAIN, "k"), b"k"), PLAIN)

    def test_xor(self):
        for boy in (0, 1, 4, 1000, 8191, 8192, 8193, 20000):
            data = bytes(i * 7 % 256 for i in range(boy))
            for key in ("şif", b"k", b"anahtar", bytes(range(256)) * 40):
                with self.subTest(boy=boy, anahtar=len(key)):
                    ham = key.encode() if isinstance(key, str) else key
                    self.assertEqual(XOR.encrypt(data, key), bytes(b ^ ham[i % len(ham)] for i, b in enumerate(data)))
                    self.assertEqual(XOR.decrypt(XOR.encrypt(data, key), key), data)

        # Baştaki sıfır baytlar uzunluktan düşmez
        self.assertEqual(XOR.encrypt(b"aab", b"aa"), b"\0\0\x03")
        with self.assertRaises(ValueError):
            XOR.encrypt(b"a", "")

    def test_anahtar_turetme(self):
        # RFC 5869, RFC 6070, RFC 7914
        self.assertEqual(
            KDF.hkdf(b"\x0b" * 22, bytes(range(13)), bytes(range(0xF0, 0xFA)), 42).hex(),
            "3cb25f25faacd57a90434f64d0362f2a2d2d0a90cf1a5a4c5db02d56ecc4c5bf34007208d5b887185865"
        )
        self.assertEqual(KDF.pbkdf2("password", "salt", 4096, 20, "sha1").hex(), "4b007901b765489abead49d926f721d065a429c1")
        self.assertEqual(
            KDF.scrypt("pleaseletmein", "SodiumChloride", 16384, length=64).hex(),
            "7023bdcb3afd7348461c06cd81fd38ebfda8fbba904f8e3ea9b543f6545da1f2d5432955613f0fcf62d49705242a9af9e61e85dc0d651e40dfcf017b45575887"
        )
        # 64 MB isteyen n, kütüphanenin varsayılan bellek sınırını aşar
        self.assertEqual(len(KDF.scrypt("a", "b", 65536)), 32)

    def test_metin_anahtar_utf8(self):
        key, iv = "ş" * 8, "0123456789abcdef"
        self.assertEqual(AESCBC.encrypt(b"a", key, iv), AESCBC.encrypt(b"a", key.encode(), iv.encode()))
        self.assertEqual(AESGCM.encrypt(b"a", key, "n" * 12), AESGCM.encrypt(b"a", key.encode(), b"n" * 12))

    def test_b64url(self):
        # RFC 4648
        for data, text in ((b"", ""), (b"f", "Zg"), (b"fo", "Zm8"), (b"foo", "Zm9v"), (b"\xfb\xff\xfe", "-__-")):
            with self.subTest(text=text):
                self.assertEqual(StringCodec.b64url_encode(data), text)
                self.assertEqual(StringCodec.b64url_decode(text), data)

        self.assertEqual(StringCodec.b64url_decode("+//+"), b"\xfb\xff\xfe")
        self.assertEqual(StringCodec.b64url_decode("Zg=="), b"f")


if __name__ == "__main__":
    main()
