"""Core logic: fetch, parse, and sum GitHub contribution-graph counts.

GitHub serves the contribution calendar as plain HTML (no auth required) at
``https://github.com/users/<user>/contributions``. Two facts about that endpoint
shape this module:

1. The ``to=`` query parameter's *calendar year* selects the data; the endpoint
   always returns the full Jan 1 - Dec 31 grid for that year and ignores ``from``.
   So a multi-year span is fetched one calendar year at a time.
2. The per-day count is not on the day cell (its ``data-level`` is only a 0-4
   color bucket). The number lives in a sibling ``<tool-tip>`` whose ``for``
   attribute references the day cell's ``id``. We join the two.

The summed total mirrors the green squares exactly, including the anonymized
private-contribution counts when the user has enabled that profile setting.
"""

from __future__ import annotations

import re
from datetime import date, timedelta
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

USER_AGENT = "whos-cooking/0.1 (+https://github.com/vorpus/whos-cooking)"
_BASE_URL = "https://github.com/users/{user}/contributions?to={year}-12-31"

# A day cell: any tag carrying data-date="YYYY-MM-DD". We grab the whole opening
# tag so we can pull its id out regardless of attribute order.
_DAY_CELL_RE = re.compile(r'<[^>]*\bdata-date="(\d{4}-\d{2}-\d{2})"[^>]*>')
_ID_RE = re.compile(r'\bid="([^"]+)"')
# A tooltip: <tool-tip ... for="<cell-id>" ...>34 contributions on June 14th.</tool-tip>
_TOOLTIP_RE = re.compile(r'<tool-tip\b[^>]*\bfor="([^"]+)"[^>]*>([^<]*)</tool-tip>')
_COUNT_RE = re.compile(r'(No|[\d,]+)')
_PERIOD_RE = re.compile(r'(\d+)([dwmy])')


class ArgumentError(ValueError):
    """Raised for invalid argument combinations or values."""


class FetchError(RuntimeError):
    """Raised when GitHub cannot be reached or returns an unexpected status."""


class UserNotFoundError(FetchError):
    """Raised when GitHub returns 404 for a username."""

    def __init__(self, user):
        self.user = user
        super().__init__("user {!r} not found".format(user))


def _parse_iso(value):
    return date(int(value[0:4]), int(value[5:7]), int(value[8:10]))


def parse_day_counts(html):
    """Parse calendar HTML into a ``{date: count}`` map for every day cell.

    Days with no tooltip (or "No contributions") map to 0. The returned grid may
    include a few days from adjacent calendar years; callers filter by date.
    """
    id_to_date = {}
    for match in _DAY_CELL_RE.finditer(html):
        tag, day = match.group(0), match.group(1)
        id_match = _ID_RE.search(tag)
        if id_match:
            id_to_date[id_match.group(1)] = _parse_iso(day)

    counts = {day: 0 for day in id_to_date.values()}
    for cell_id, text in _TOOLTIP_RE.findall(html):
        day = id_to_date.get(cell_id)
        if day is None:
            continue
        token_match = _COUNT_RE.match(text.strip())
        if not token_match:
            continue
        token = token_match.group(1)
        counts[day] = 0 if token == "No" else int(token.replace(",", ""))
    return counts


def fetch_year_html(user, year):
    """Fetch the contribution-calendar HTML for one calendar year (unauthenticated)."""
    url = _BASE_URL.format(user=quote(user, safe=""), year=year)
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html"})
    try:
        with urlopen(request, timeout=30) as response:
            return response.read().decode("utf-8", "replace")
    except HTTPError as exc:
        if exc.code == 404:
            raise UserNotFoundError(user) from exc
        raise FetchError(
            "GitHub returned HTTP {} for user {!r}".format(exc.code, user)
        ) from exc
    except URLError as exc:
        raise FetchError("could not reach GitHub: {}".format(exc.reason)) from exc


def contributions(user, start, end, fetcher=None):
    """Total contributions for ``user`` over the inclusive ``[start, end]`` range.

    Fetches one HTML page per calendar year spanned and counts each date exactly
    once (from the fetch of its own year), so year-boundary days never double.
    """
    if start > end:
        raise ArgumentError("start date must not be after end date")
    fetcher = fetcher or fetch_year_html
    total = 0
    for year in range(start.year, end.year + 1):
        for day, count in parse_day_counts(fetcher(user, year)).items():
            if day.year == year and start <= day <= end:
                total += count
    return total


def _shift_back(anchor, years=0, months=0, days=0):
    """Return ``anchor`` shifted backward by a calendar offset (day-clamped)."""
    month_index = (anchor.year * 12 + (anchor.month - 1)) - years * 12 - months
    year, month0 = divmod(month_index, 12)
    month = month0 + 1
    # Clamp the day to the target month's length (e.g. Mar 31 -> Feb 28).
    next_month_first = date(year + (month == 12), (month % 12) + 1, 1)
    last_day = (next_month_first - timedelta(days=1)).day
    shifted = date(year, month, min(anchor.day, last_day))
    return shifted - timedelta(days=days)


def parse_period(value):
    """Parse a period like ``7d``/``1w``/``3m``/``1y`` into ``(years, months, days)``."""
    match = _PERIOD_RE.fullmatch(value.strip())
    if not match:
        raise ArgumentError(
            "invalid --period {!r}; expected an integer followed by d, w, m, or y "
            "(e.g. 7d, 1w, 3m, 1y)".format(value)
        )
    amount, unit = int(match.group(1)), match.group(2)
    if amount <= 0:
        raise ArgumentError("--period must be a positive amount")
    return {
        "d": (0, 0, amount),
        "w": (0, 0, 7 * amount),
        "m": (0, amount, 0),
        "y": (amount, 0, 0),
    }[unit]


def _parse_date_arg(value, flag):
    if not _DATE_ARG_RE.fullmatch(value.strip()):
        raise ArgumentError(
            "invalid {} {!r}; expected YYYY-MM-DD".format(flag, value)
        )
    try:
        return _parse_iso(value.strip())
    except ValueError as exc:
        raise ArgumentError("invalid {} {!r}: {}".format(flag, value, exc)) from exc


_DATE_ARG_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def resolve_dates(start_arg, end_arg, period_arg, today):
    """Resolve CLI date inputs into a concrete inclusive ``(start, end)`` pair.

    Either ``--period`` or explicit dates may be given, never both. With neither,
    the default window is the last year (matching GitHub's default graph).
    """
    if period_arg and (start_arg or end_arg):
        raise ArgumentError(
            "provide either --period or --start-date/--end-date, not both"
        )
    if period_arg:
        years, months, days = parse_period(period_arg)
        return _shift_back(today, years=years, months=months, days=days), today
    if not start_arg and not end_arg:
        return _shift_back(today, years=1), today
    if end_arg and not start_arg:
        raise ArgumentError("--start-date is required when --end-date is given")
    start = _parse_date_arg(start_arg, "--start-date")
    end = _parse_date_arg(end_arg, "--end-date") if end_arg else today
    if start > end:
        raise ArgumentError(
            "--start-date ({}) must not be after --end-date ({})".format(start, end)
        )
    return start, end
