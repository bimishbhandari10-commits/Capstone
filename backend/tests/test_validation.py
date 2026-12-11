from datetime import date, datetime, timedelta, timezone

import pytest

from app.validation import (
    MAX_SIGNED_INT32,
    MAX_SIGNED_INT64,
    as_utc_naive,
    is_future_timestamp,
    is_positive_int,
    is_valid_date_range,
    parse_bounded_positive_int,
    parse_iso_date,
    parse_positive_int,
)


@pytest.mark.parametrize(
    'value',
    [
        True,
        False,
        0,
        -1,
        1.5,
        None,
        MAX_SIGNED_INT64 + 1,
        str(MAX_SIGNED_INT64 + 1),
        '9' * 5000,
    ],
)
def test_positive_integer_validation_rejects_invalid_and_out_of_range_values(value):
    assert not is_positive_int(value)
    assert parse_positive_int(value) is None


def test_positive_integer_parsing_accepts_valid_ints_and_decimal_strings():
    assert parse_positive_int(1) == 1
    assert parse_positive_int('001') == 1
    assert parse_positive_int(str(MAX_SIGNED_INT64)) == MAX_SIGNED_INT64
    assert is_positive_int(MAX_SIGNED_INT32, MAX_SIGNED_INT32)
    assert not is_positive_int(MAX_SIGNED_INT32 + 1, MAX_SIGNED_INT32)


def test_bounded_integer_parsing_uses_default_and_rejects_values_outside_query_limit():
    assert parse_bounded_positive_int(None, 20, 100) == 20
    assert parse_bounded_positive_int('100', 20, 100) == 100
    assert parse_bounded_positive_int('101', 20, 100) is None


@pytest.mark.parametrize(
    ('value', 'expected'),
    [
        ('2030-01-07', date(2030, 1, 7)),
        ('2030-1-07', None),
        ('2030-02-30', None),
        ('2030-01-07T00:00:00', None),
        (None, None),
    ],
)
def test_iso_date_parser_accepts_only_valid_canonical_dates(value, expected):
    assert parse_iso_date(value) == expected


def test_date_range_validation_enforces_order_and_inclusive_maximum():
    assert is_valid_date_range(date(2030, 1, 1), date(2030, 1, 31), max_days=31)
    assert not is_valid_date_range(date(2030, 1, 1), date(2030, 2, 1), max_days=31)
    assert not is_valid_date_range(date(2030, 1, 2), date(2030, 1, 1), max_days=31)
    assert not is_valid_date_range(datetime(2030, 1, 1), date(2030, 1, 1), max_days=31)


def test_utc_normalization_and_future_boundary_use_utc_naive_values():
    instant = datetime(2030, 1, 1, 12, 0, tzinfo=timezone(timedelta(hours=5, minutes=45)))
    assert as_utc_naive(instant) == datetime(2030, 1, 1, 6, 15)
    assert is_future_timestamp(
        datetime(2030, 1, 1, 6, 16),
        datetime(2030, 1, 1, 6, 15, tzinfo=timezone.utc),
    )
    assert not is_future_timestamp(
        datetime(2030, 1, 1, 6, 15),
        datetime(2030, 1, 1, 6, 15, tzinfo=timezone.utc),
    )
