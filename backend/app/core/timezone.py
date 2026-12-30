"""Utilidades deterministas de fecha y zona horaria (RN-TIME-01, RN-TIME-02, RN-MEM-01)."""

import calendar
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def get_zone(tz_name: str = "America/Bogota") -> ZoneInfo:
    try:
        return ZoneInfo(tz_name)
    except ZoneInfoNotFoundError:
        return ZoneInfo("America/Bogota")


def utc_now() -> datetime:
    return datetime.now(UTC)


def today_in_tz(tz_name: str = "America/Bogota", now: datetime | None = None) -> date:
    ref = now.astimezone(UTC) if now else utc_now()
    return ref.astimezone(get_zone(tz_name)).date()


def day_bounds_utc(target_date: date, tz_name: str = "America/Bogota") -> tuple[datetime, datetime]:
    """Retorna [inicio_utc, fin_exclusivo_utc) para un día local en la zona horaria del gimnasio."""
    tz = get_zone(tz_name)
    start_local = datetime.combine(target_date, time.min, tzinfo=tz)
    end_local = datetime.combine(target_date + timedelta(days=1), time.min, tzinfo=tz)
    return start_local.astimezone(UTC), end_local.astimezone(UTC)


def date_range_bounds_utc(
    from_date: date, to_date: date, tz_name: str = "America/Bogota"
) -> tuple[datetime, datetime]:
    """Retorna [inicio_utc, fin_exclusivo_utc) cubriendo desde from_date 00:00 hasta to_date 24:00 local."""
    start_utc, _ = day_bounds_utc(from_date, tz_name)
    _, end_utc = day_bounds_utc(to_date, tz_name)
    return start_utc, end_utc


def add_months(source_date: date, months: int) -> date:
    """Suma meses calendario ajustando fin de mes (ej. 2026-01-31 + 1 mes -> 2026-02-28)."""
    month_index = source_date.month - 1 + months
    year = source_date.year + month_index // 12
    month = month_index % 12 + 1
    last_day = calendar.monthrange(year, month)[1]
    return date(year, month, min(source_date.day, last_day))


def calculate_end_date(start_date: date, duration_unit: str, duration_value: int) -> date:
    """RN-MEM-01: DAYS es inclusivo (1 día vence el mismo día); MONTHS es mes calendario."""
    if duration_value <= 0:
        raise ValueError("duration_value debe ser mayor que 0")
    if duration_unit == "DAYS":
        return start_date + timedelta(days=duration_value - 1)
    if duration_unit == "MONTHS":
        return add_months(start_date, duration_value)
    raise ValueError(f"Unidad de duración inválida: {duration_unit}")
