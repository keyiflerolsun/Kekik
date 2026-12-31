# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Bozuk adres isteğe dönüşmez, `InvalidURL` olur (`Kekik.http`)."""

from Kekik.http import HttpClient, InvalidURL
import asyncio, gc, unittest

URLS = (
    "http://", "http:///a", "http://.", "http://[::1/a.vtt", "http://[::1]x/", "http://[g::1]/", "http://a:99999/x", "http://a:x/",
    "http://a b/", "http://a\0b/", "http://a\nb/", "http://a%zz/", "http://a|b/", "http://ad:sifre@/"
)


class InvalidUrl(unittest.IsolatedAsyncioTestCase):
    async def test_bozuk_adres(self):
        unretrieved = []
        asyncio.get_running_loop().set_exception_handler(lambda _, context: unretrieved.append(context["message"]))
        for public_only in (False, True):
            async with HttpClient("Deneme", public_only=public_only) as http:
                for url in URLS:
                    for stream in (False, True):
                        with self.subTest(url, public_only=public_only, stream=stream), self.assertRaises(InvalidURL):
                            await http.get(url, stream=stream)

        gc.collect()
        self.assertEqual(unretrieved, [])


if __name__ == "__main__":
    unittest.main()
