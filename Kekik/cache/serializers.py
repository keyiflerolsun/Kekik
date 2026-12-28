# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

"""Serileştirme ve Cache Key Yardımcıları"""

import json
from collections.abc import Callable
from inspect         import signature
from typing          import Any


# -----------------------------------------------------
# Serileştirme Fonksiyonları
# -----------------------------------------------------
def serialize(value: Any) -> bytes:
    """Redis'e yazılan biçim JSON'dur; JSON'a çevrilemeyen değer TypeError verir ve önbellek onu yalnız süreç belleğinde tutar."""
    return json.dumps(value, ensure_ascii=False, sort_keys=True).encode("utf-8")


def deserialize(data: bytes) -> Any:
    """Redis'ten okunan JSON; çözülemeyen kayıt (eski biçim) hata verir ve önbellek onu ıska sayar."""
    return json.loads(data)


# -----------------------------------------------------
# Cache Key Oluşturma
# -----------------------------------------------------
def normalize_value(value: Any) -> Any:
    """
    Cache key için değeri normalize eder; ayırt edici metni olmayan nesnede TypeError.
    """
    # Primitif tipler
    if isinstance(value, (int, float, str, bool, type(None))):
        return value

    # Dict: Anahtarları sırala
    if isinstance(value, dict):
        return {k : normalize_value(v) for k, v in sorted(value.items())}

    # List/Tuple: Elemanları normalize et
    if isinstance(value, (list, tuple)):
        return [normalize_value(item) for item in value]

    # Öteki nesne kendi metniyle anahtara girer. Metni varsayılan gösterimse (`<… at 0x…>`) nesneyi ayırmaz: anahtar kurulmaz,
    # çağrı önbelleksiz koşar (ayrı nesneler aynı anahtarda buluşmasın).
    kind = type(value)
    if kind.__str__ is object.__str__ and kind.__repr__ is object.__repr__:
        raise TypeError(f"{kind.__name__} önbellek anahtarına çevrilemez")

    return f"{kind.__module__}.{kind.__qualname__}:{value}"


def _filter_self_from_args(func: Callable, args: tuple) -> tuple:
    """
    Class method'lardaki self/cls parametresini args'tan çıkarır.
    """
    try:
        params = list(signature(func).parameters.keys())
        if params and params[0] in ("self", "cls") and args:
            return args[1:]
    except (ValueError, TypeError):
        pass

    return args


def make_cache_key(func: Callable, args: tuple, kwargs: dict) -> str:
    """
    Fonksiyon ve parametrelerden benzersiz cache key oluşturur.

    Format: module:class:method:[args]:[kwargs]
    """
    # Base key: module:qualname
    base_key = f"{func.__module__}.{func.__qualname__}"
    base_key = ":".join(base_key.split("."))

    # self/cls parametresini hariç tut
    filtered_args = _filter_self_from_args(func, args)

    # Args ekle
    if filtered_args:
        norm_args = [normalize_value(arg) for arg in filtered_args]
        base_key += f":{norm_args}"

    # Kwargs ekle
    if kwargs:
        norm_kwargs = {k : normalize_value(v) for k, v in kwargs.items()}
        base_key   += f":{sorted(norm_kwargs.items())}"

    return base_key
