# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo

def datetime_now() -> datetime:
    """UTC zaman damgası döndürür (tz_aware)"""
    return datetime.now(timezone.utc)

def datetime_str() -> str:
    """ISO 8601 UTC zaman damgası döndürür"""
    return datetime_now().isoformat()

def str2datetime(date_str: str) -> datetime:
    """ISO 8601 formatındaki bir tarih stringini UTC datetime objesine çevirir"""
    # Eğer timezone bilgisi yoksa, UTC olarak kabul et
    dt = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)

def to_turkey_time(dt: datetime) -> datetime:
    """UTC datetime objesini İstanbul zamanına çevirir"""
    TURKEY_TZ = timezone(timedelta(hours=3))
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(TURKEY_TZ)

def to_usa_time(dt: datetime) -> datetime:
    """UTC datetime objesini Amerika Doğu Zamanına çevirir (yaz saatiyle)"""
    USA_TZ = ZoneInfo("America/New_York")
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(USA_TZ)

def turkey_date_to_utc(date_str: str) -> datetime:
    """
    Türkiye tarih stringini (YYYY-MM-DD) UTC datetime objesine çevirir.
    Kullanıcı "2024-12-14" dediğinde, bu Türkiye saatiyle 2024-12-14 00:00:00 anlamına gelir.
    Bu fonksiyon bunu UTC'ye çevirip veritabanı sorguları için kullanılabilir hale getirir.
    """
    TURKEY_TZ = timezone(timedelta(hours=3))
    # Tarihi parse et ve Türkiye timezone'unu ekle
    naive_dt  = datetime.strptime(date_str, "%Y-%m-%d")
    turkey_dt = naive_dt.replace(tzinfo=TURKEY_TZ)
    # UTC'ye çevir
    return turkey_dt.astimezone(timezone.utc)
