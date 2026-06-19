"""Live integration test: CLI/core output vs the value GitHub serves right now.

Marked ``network`` so it can be skipped offline with ``-m 'not network'``.
The independent value is read directly from the tooltip text (a different code
path than production), so a match validates the whole fetch+parse pipeline
against GitHub rather than against itself.
"""

from datetime import date

import pytest

from whos_cooking.core import FetchError, contributions, fetch_year_html

from ._helpers import tooltip_counts

# A fixed, already-past day whose value is stable. Update if vorpus rewrites
# history, but for a past date this is effectively immutable.
USER = "vorpus"
TARGET = date(2026, 6, 14)


pytestmark = pytest.mark.network


def test_cli_matches_live_github_single_day():
    try:
        html = fetch_year_html(USER, TARGET.year)
    except FetchError as exc:
        pytest.skip("GitHub unreachable: {}".format(exc))

    github_value = tooltip_counts(html, TARGET.year)[TARGET]
    assert github_value > 0, "expected nonzero activity on the reference day"

    computed = contributions(USER, TARGET, TARGET)
    assert computed == github_value


def test_cli_matches_live_github_window():
    start, end = date(2026, 6, 1), date(2026, 6, 14)
    try:
        html = fetch_year_html(USER, 2026)
    except FetchError as exc:
        pytest.skip("GitHub unreachable: {}".format(exc))

    expected = sum(
        c for d, c in tooltip_counts(html, 2026).items() if start <= d <= end
    )
    assert contributions(USER, start, end) == expected
