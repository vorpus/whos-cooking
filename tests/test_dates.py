"""Unit tests for period parsing and date resolution (no network)."""

from datetime import date

import pytest

from whos_cooking.core import ArgumentError, parse_period, resolve_dates

TODAY = date(2026, 6, 19)


def test_parse_period_units():
    assert parse_period("7d") == (0, 0, 7)
    assert parse_period("1w") == (0, 0, 7)
    assert parse_period("2w") == (0, 0, 14)
    assert parse_period("3m") == (0, 3, 0)
    assert parse_period("1y") == (1, 0, 0)


@pytest.mark.parametrize("bad", ["", "abc", "1", "d", "-1d", "0w", "1.5y", "1mo"])
def test_parse_period_rejects_garbage(bad):
    with pytest.raises(ArgumentError):
        parse_period(bad)


def test_resolve_period_week():
    start, end = resolve_dates(None, None, "1w", TODAY)
    assert end == TODAY
    assert start == date(2026, 6, 12)


def test_resolve_period_month_and_year():
    assert resolve_dates(None, None, "1m", TODAY) == (date(2026, 5, 19), TODAY)
    assert resolve_dates(None, None, "1y", TODAY) == (date(2025, 6, 19), TODAY)


def test_resolve_month_clamps_day():
    # 1m before Mar 31 -> Feb 28 (2026 is not a leap year).
    start, _ = resolve_dates(None, None, "1m", date(2026, 3, 31))
    assert start == date(2026, 2, 28)


def test_resolve_explicit_dates():
    start, end = resolve_dates("2026-01-01", "2026-06-19", None, TODAY)
    assert (start, end) == (date(2026, 1, 1), date(2026, 6, 19))


def test_resolve_start_only_defaults_end_to_today():
    start, end = resolve_dates("2026-01-01", None, None, TODAY)
    assert (start, end) == (date(2026, 1, 1), TODAY)


def test_resolve_no_args_defaults_to_last_year():
    assert resolve_dates(None, None, None, TODAY) == (date(2025, 6, 19), TODAY)


def test_period_and_dates_together_is_error():
    with pytest.raises(ArgumentError, match="not both"):
        resolve_dates("2026-01-01", None, "1w", TODAY)
    with pytest.raises(ArgumentError, match="not both"):
        resolve_dates(None, "2026-06-19", "1m", TODAY)


def test_end_without_start_is_error():
    with pytest.raises(ArgumentError, match="--start-date is required"):
        resolve_dates(None, "2026-06-19", None, TODAY)


def test_start_after_end_is_error():
    with pytest.raises(ArgumentError, match="must not be after"):
        resolve_dates("2026-06-20", "2026-06-19", None, TODAY)


@pytest.mark.parametrize("bad", ["2026-13-01", "not-a-date", "2026/01/01", "2026-2-1"])
def test_invalid_date_format(bad):
    with pytest.raises(ArgumentError):
        resolve_dates(bad, None, None, TODAY)
