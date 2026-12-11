from datetime import date, datetime, timezone


MAX_SIGNED_INT32 = 2_147_483_647
MAX_SIGNED_INT64 = 9_223_372_036_854_775_807


def is_positive_int(value, maximum: int = MAX_SIGNED_INT64) -> bool:
    return type(value) is int and 0 < value <= maximum


def parse_positive_int(value, maximum: int = MAX_SIGNED_INT64) -> int | None:
    if isinstance(value, str):
        if not value.isdecimal():
            return None
        try:
            value = int(value)
        except ValueError:
            return None
    return value if is_positive_int(value, maximum) else None


def parse_bounded_positive_int(value, default: int, maximum: int) -> int | None:
    if type(maximum) is not int or maximum < 1:
        return None
    parsed = parse_positive_int(default if value is None else value)
    if parsed is None or parsed > maximum:
        return None
    return parsed


def parse_iso_date(value) -> date | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = date.fromisoformat(value)
    except ValueError:
        return None
    return parsed if parsed.isoformat() == value else None


def is_valid_date_range(start_date, end_date, max_days: int) -> bool:
    return (
        type(start_date) is date
        and type(end_date) is date
        and type(max_days) is int
        and max_days > 0
        and start_date <= end_date
        and (end_date - start_date).days < max_days
    )


def as_utc_naive(value: datetime) -> datetime:
    if not isinstance(value, datetime):
        raise TypeError('value must be a datetime.')
    if value.tzinfo is None or value.utcoffset() is None:
        return value.replace(tzinfo=None)
    return value.astimezone(timezone.utc).replace(tzinfo=None)


def utc_now_naive(now: datetime | None = None) -> datetime:
    return as_utc_naive(now if now is not None else datetime.now(timezone.utc))


def is_future_timestamp(value: datetime, now: datetime | None = None) -> bool:
    return as_utc_naive(value) > utc_now_naive(now)
