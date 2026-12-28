# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Oturum üretimi: telethon'un kendi giriş kodu koşar, yalnız ağ (bağlantı ve istek) ile klavye sahtedir."""

from telethon          import errors
from telethon.sessions import StringSession
from telethon.tl       import functions, types
from unittest.mock     import patch
import Kekik.telegram.session
import tempfile, unittest, os

CONFIG = "Telegram:\n    API_ID   : 1\n    API_HASH : abc\n"
USER   = types.User(id=42, username="deneme", access_hash=1)


class SessionTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(folder.name)

    def run_script(self, answers, replies=(), config=CONFIG):
        """`answers` klavyeden gelenler, `replies` giriş isteklerine sırayla Telegram'ın yanıtlarıdır. (çıkış kodu, ekran) döner."""
        with open("AYAR.yml", "w", encoding="utf-8") as file:
            file.write(config)

        answers, replies = iter(answers), iter(replies)

        async def request(client, call, *args, **kwargs):
            if isinstance(call, functions.users.GetUsersRequest):
                raise errors.UnauthorizedError(call, "AUTH_KEY_UNREGISTERED")

            if isinstance(call, functions.account.GetPasswordRequest):
                return None

            reply = next(replies)
            if isinstance(reply, type):
                raise reply(call)

            return reply

        def answer(*_, **__):
            value = next(answers)
            if isinstance(value, type):
                raise value

            return value

        client = Kekik.telegram.session.TelegramClient
        with (
            patch.object(client, "connect", lambda _: None),
            patch.object(client, "disconnect", lambda _: None),
            patch.object(client, "__call__", request),
            patch.object(client, "_on_login", self.logged_in),
            patch.object(StringSession, "save", lambda _: "DIZE" * 90),
            patch("telethon.client.auth.pwd_mod.compute_check", lambda *_: types.InputCheckPasswordEmpty()),
            patch("builtins.input", answer),
            patch("getpass.getpass", answer),
            Kekik.telegram.session.konsol.capture() as screen
        ):
            code = Kekik.telegram.session.main()

        return code, screen.get()

    @staticmethod
    async def logged_in(_, user):
        return user

    def sent(self):
        return types.auth.SentCode(type=types.auth.SentCodeTypeApp(5), phone_code_hash="hash")

    def test_wrong_answers_are_asked_again(self):
        code, screen = self.run_script(
            ["", "abc", "+90 555", "+90 555 000 00 00", "1", "2", "yanlış", "doğru"],
            [
                errors.PhoneNumberInvalidError,
                self.sent(),
                errors.PhoneCodeInvalidError,
                errors.SessionPasswordNeededError,
                errors.PasswordHashInvalidError,
                types.auth.Authorization(USER),
            ],
        )
        self.assertEqual(code, 0, screen)
        for text in ("Telefon numarası geçersiz", "Telegram uygulaması", "Kod yanlış", "Parola yanlış", "@deneme"):
            self.assertIn(text, screen)

        self.assertIn(f'STRING_SESSION : "{"DIZE" * 90}"\n', screen)

    def test_collectible_username_is_shown(self):
        # Koleksiyon adlı hesapta `username` boş gelir, ad `usernames`'tedir.
        user         = types.User(id=42, usernames=[types.Username("koleksiyon", active=True)], access_hash=1)
        code, screen = self.run_script(["+905550000000", "1"], [self.sent(), types.auth.Authorization(user)])
        self.assertEqual(code, 0, screen)
        self.assertIn("@koleksiyon", screen)

    def test_failures_are_one_line(self):
        for reply, text in ((errors.ApiIdInvalidError, "API_HASH yanlış"), (errors.PhoneNumberBannedError, "yasaklı")):
            code, screen = self.run_script(["+905550000000"], [reply])
            self.assertEqual(code, 1)
            self.assertIn(text, screen)
            self.assertNotIn("Traceback", screen)

    def test_missing_key_is_named(self):
        code, screen = self.run_script([], config="Telegram:\n    API_ID : 1\n")
        self.assertEqual(code, 1)
        self.assertIn("eksik anahtar: API_HASH", screen)

    def test_cancel(self):
        for signal in (KeyboardInterrupt, EOFError):
            code, screen = self.run_script([signal])
            self.assertEqual(code, 130)
            self.assertIn("Vazgeçildi", screen)


if __name__ == "__main__":
    unittest.main()
