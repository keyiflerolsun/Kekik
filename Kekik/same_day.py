# Bu araç @keyiflerolsun tarafından | @KekikAkademi için yazılmıştır.

from datetime import date, timedelta


def next_same_day(day: date) -> date:
    """Ay gününün sonraki gelişi; o günü olmayan ay atlanır."""
    return next(later for offset in range(28, 63) if (later := day + timedelta(days=offset)).day == day.day)
