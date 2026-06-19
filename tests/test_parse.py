"""Parser tests against a saved real-world fixture (offline, deterministic)."""

from datetime import date
from pathlib import Path

from whos_cooking.core import contributions, parse_day_counts

from ._helpers import tooltip_counts

FIXTURE = Path(__file__).parent / "fixtures" / "vorpus_2026.html"
HTML = FIXTURE.read_text(encoding="utf-8")


def test_known_day_value():
    counts = parse_day_counts(HTML)
    # Verified live on 2026-06-19: vorpus had 34 on June 14.
    assert counts[date(2026, 6, 14)] == 34


def test_cell_join_matches_independent_tooltip_parse():
    # The production parser (id-join) must agree with a direct tooltip-text parse
    # for every day of the year.
    produced = parse_day_counts(HTML)
    direct = tooltip_counts(HTML, 2026)
    all_days = set(produced) | set(direct)
    assert all_days  # fixture actually parsed something
    for day in all_days:
        assert produced.get(day, 0) == direct.get(day, 0), day


def test_full_year_has_365_days():
    counts = parse_day_counts(HTML)
    days_2026 = [d for d in counts if d.year == 2026]
    assert len(days_2026) == 365


def test_contributions_sums_window_inclusive():
    direct = tooltip_counts(HTML, 2026)
    start, end = date(2026, 6, 1), date(2026, 6, 14)
    expected = sum(c for d, c in direct.items() if start <= d <= end)
    got = contributions(
        "vorpus", start, end, fetcher=lambda user, year: HTML if year == 2026 else ""
    )
    assert got == expected
    assert got >= 34  # at least the June 14 value falls in the window
