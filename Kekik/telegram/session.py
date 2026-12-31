# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Telefon numarasıyla giriş yapıp telethon STRING_SESSION üretir; çıktıyı AYAR.yml'ye yazın. Oturum dosyası açılmaz.
Giriş telethon'un `start()`'ı yerine burada yürür: `start()` soruları ve hataları İngilizce, konsolun dışından basar."""

from Kekik.konsol           import konsol
from Kekik.konsol.gunluk    import COMMENT, CYAN, GOLD, GREEN
from Kekik.telegram.uye     import nick_ver
from rich.text              import Text
from telethon               import errors
from telethon.sessions      import StringSession
from telethon.sync          import TelegramClient
from telethon.tl.types.auth import SentCodeTypeApp, SentCodeTypeEmailCode, SentCodeTypeSms
from telethon.utils         import parse_phone
from datetime               import datetime
from pathlib                import Path
import sys, yaml

CODE_PLACES = {SentCodeTypeApp : "Telegram uygulaması", SentCodeTypeSms : "SMS", SentCodeTypeEmailCode : "e-posta"}
REASONS     = {
    errors.ApiIdInvalidError          : "AYAR.yml'deki API_ID ya da API_HASH yanlış",
    errors.PhoneNumberBannedError     : "Bu numara Telegram'da yasaklı",
    errors.PhoneNumberUnoccupiedError : "Bu numarada Telegram hesabı yok",
    errors.PhoneCodeExpiredError      : "Kodun süresi doldu, betiği yeniden çalıştırın",
}


def ask(label: str, secret: bool = False) -> str:
    """Boş yanıtta yeniden sorar. Soru, olay satırlarıyla aynı damga ve simge düzenindedir; `secret` yanıtı ekrana yazmaz."""
    while True:
        prompt = Text.assemble((f"[{datetime.now():%H:%M:%S}] ", COMMENT), (f"? {label}", f"bold {GOLD}"), (" : ", COMMENT))
        answer = konsol.input(prompt, password=secret)
        if answer.strip():
            return answer if secret else answer.strip()  # Paroladaki boşluk parolaya dahildir.


def read_api() -> tuple[int, str]:
    # Kekik'in `Ayar.oku`'su STRING_SESSION ister; bu betik onu üretmek için koşar.
    telegram = (yaml.safe_load(Path("AYAR.yml").read_text("utf-8")) or {}).get("Telegram") or {}
    if missing := [key for key in ("API_ID", "API_HASH") if not telegram.get(key)]:
        raise ValueError(f"AYAR.yml'nin Telegram bölümünde eksik anahtar: {', '.join(missing)}")

    return int(telegram["API_ID"]), str(telegram["API_HASH"])


def send_code(client: TelegramClient) -> str:
    while True:
        phone = parse_phone(ask("Telefon (ülke koduyla, +90…)"))
        try:
            if phone:
                sent = client.send_code_request(phone)
                konsol.log("Giriş kodu gönderildi", {"yer" : CODE_PLACES.get(type(sent.type), "telefon")})

                return phone
        except errors.PhoneNumberInvalidError:
            pass

        konsol.log("Telefon numarası geçersiz", level="uyari")


def sign_in(client: TelegramClient, phone: str):
    """Giriş yapan hesabı döndürür; yanlış kod ve parola yeniden sorulur, deneme sınırını Telegram koyar (FloodWaitError)."""
    while True:
        try:
            return client.sign_in(phone, ask("Giriş kodu"))
        except errors.PhoneCodeInvalidError:
            konsol.log("Kod yanlış", level="uyari")
        except errors.SessionPasswordNeededError:
            break

    while True:
        try:
            return client.sign_in(password=ask("İki adımlı doğrulama parolası (yazarken görünmez)", secret=True))
        except errors.PasswordHashInvalidError:
            konsol.log("Parola yanlış", level="uyari")


def create_session() -> None:
    client = TelegramClient(StringSession(), *read_api())
    try:
        client.connect()
        user = sign_in(client, send_code(client))
        konsol.log("Oturum oluşturuldu", {"hesap" : nick_ver(user) or str(user.id)}, mark="✓")
        # Dize `konsol.log`'a verilmez: KEKIK_LOG_DIR açıksa günlük dosyasına düşerdi. Bölünmeden tek satır basılır, olduğu gibi kopyalanır.
        line = Text.assemble(("STRING_SESSION", f"bold {CYAN}"), (" : ", COMMENT), (f'"{client.session.save()}"', GREEN))
        konsol.print("\n", line, "\n", sep="", soft_wrap=True)
        konsol.log("Satırı AYAR.yml'nin Telegram bölümüne yazın; hesaba tam erişim verir, paylaşmayın", level="uyari")
    finally:
        client.disconnect()


def main() -> int:
    """Çıkış kodu: 0 oturum üretildi, 1 hata, 130 kullanıcı vazgeçti."""
    try:
        create_session()
        return 0
    except (KeyboardInterrupt, EOFError):
        konsol.print()
        konsol.log("Vazgeçildi, oturum oluşturulmadı", level="uyari")

        return 130
    except errors.FloodWaitError as error:
        reason = f"Çok deneme yapıldı, {error.seconds} saniye sonra yeniden deneyin"
    except (errors.RPCError, OSError, ValueError, yaml.YAMLError) as error:
        reason = REASONS.get(type(error)) or f"{type(error).__name__}: {error}"

    konsol.log("Oturum oluşturulamadı", {"neden" : reason}, "hata")

    return 1


if __name__ == "__main__":
    sys.exit(main())
