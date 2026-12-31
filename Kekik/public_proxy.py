# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Yalnız herkese açık adreslere bağlanan yerel SOCKS5 sunucusu; HTTP istemcisi ya da tarayıcı dışarıya bunun üzerinden çıkar.

Adres istek hazırlanırken değil bağlantı kurulurken denetlenir: yönlendirme de buradan geçer. Ad bir kez çözülür ve denetlenen adrese bağlanılır."""

from asyncio    import FIRST_COMPLETED, IncompleteReadError, Server, StreamReader, StreamWriter, create_task, current_task, get_running_loop, open_connection, start_server, timeout, wait
from contextlib import suppress
from ipaddress  import ip_address
from socket     import AF_INET, AF_INET6, SOCK_STREAM, inet_ntop

_CONNECT_SECONDS = 10

# asyncio akışı okuyucusunu zayıf tutar: süren bağlantının görevi burada tutulmazsa çöp toplayıcı onu yarıda kesebilir
_connections = set()

# SOCKS5 yanıtı: durum baytından sonra adres türü (IPv4) ve kullanılmayan bağlı adres
_OK, _REFUSED, _UNREACHABLE = (b"\5" + bytes([code]) + b"\0\1" + bytes(6) for code in (0, 2, 4))


class PrivateAddressError(RuntimeError):
    """Adres herkese açık değil, bağlanılmaz."""


async def public_addresses(host: str, port: int) -> list[str]:
    """Adın IPv4 adresleri. Biri bile herkese açık değilse `PrivateAddressError`. IPv6 kullanılmaz: yerel makinenin
    IPv6'sı da herkese açık aralıkta olabilir."""
    if ":" in host:
        raise PrivateAddressError("IPv6 adresi açılmaz")

    found     = await get_running_loop().getaddrinfo(host, port, family=AF_INET, type=SOCK_STREAM)
    addresses = [item[4][0] for item in found]
    if any(not (address := ip_address(text)).is_global or address.is_multicast for text in addresses):
        raise PrivateAddressError("İç ağ adresi açılmaz")

    return addresses


async def _target(reader: StreamReader) -> tuple[str, int]:
    """SOCKS5 selamlaşmasından sonraki CONNECT isteğinin adı ve portu."""
    _, command, _, kind = await reader.readexactly(4)
    if kind == 3:
        host = (await reader.readexactly((await reader.readexactly(1))[0])).decode("ascii")
    else:
        host = inet_ntop(AF_INET, await reader.readexactly(4)) if kind == 1 else inet_ntop(AF_INET6, await reader.readexactly(16))

    port = int.from_bytes(await reader.readexactly(2))
    if command != 1:
        raise PrivateAddressError("Yalnız TCP bağlantısı kurulur")

    return host, port


async def _connect(host: str, port: int) -> tuple[StreamReader, StreamWriter]:
    addresses = await public_addresses(host, port)
    for address in addresses[:-1]:
        with suppress(OSError):
            async with timeout(_CONNECT_SECONDS):
                return await open_connection(address, port)

    async with timeout(_CONNECT_SECONDS):
        return await open_connection(addresses[-1], port)


async def _pump(reader: StreamReader, writer: StreamWriter):
    with suppress(OSError):
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()


async def _serve(reader: StreamReader, writer: StreamWriter):
    remote = None
    _connections.add(task := current_task())
    try:
        _, methods = await reader.readexactly(2)
        await reader.readexactly(methods)
        writer.write(b"\5\0")
        try:
            remote_reader, remote = await _connect(*await _target(reader))
        except PrivateAddressError:
            writer.write(_REFUSED)
        except (OSError, ValueError):
            writer.write(_UNREACHABLE)
        else:
            writer.write(_OK)
            # Bir uç kapanınca öteki de kapanır: istemci yarım kapatmaz, beklenseydi kapatmayan sitenin bağlantısı açık kalırdı
            pumps = [create_task(_pump(reader, remote)), create_task(_pump(remote_reader, writer))]
            try:
                await wait(pumps, return_when=FIRST_COMPLETED)
            finally:
                for pump in pumps:
                    pump.cancel()
    except (OSError, IncompleteReadError):
        # İstemci ya da site bağlantıyı kesti
        pass
    finally:
        _connections.discard(task)
        for side in (writer, remote):
            if side:
                side.close()


async def start_public_proxy() -> tuple[Server, str]:
    """Sunucuyu boş bir yerel portta açar; ikinci değer istemciye verilecek adrestir (`127.0.0.1:<port>`)."""
    server = await start_server(_serve, "127.0.0.1", 0)

    return server, f"127.0.0.1:{server.sockets[0].getsockname()[1]}"
