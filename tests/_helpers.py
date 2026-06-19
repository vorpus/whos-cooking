"""Test helpers shared across the suite.

``tooltip_counts`` is an *independent* parser: it reads the count straight from
the tooltip text (e.g. "34 contributions on June 14th."), a different code path
from the production parser (which joins day-cell ids to tooltips). Agreement
between the two is a meaningful cross-check rather than a tautology.
"""

import re
from datetime import date

_MONTHS = {
    "January": 1, "February": 2, "March": 3, "April": 4, "May": 5, "June": 6,
    "July": 7, "August": 8, "September": 9, "October": 10, "November": 11,
    "December": 12,
}
_TOOLTIP_TEXT_RE = re.compile(
    r"<tool-tip\b[^>]*>\s*(No|[\d,]+) contributions? on "
    r"(January|February|March|April|May|June|July|August|September|October|"
    r"November|December) (\d{1,2})\w{2}\.?\s*</tool-tip>"
)


def tooltip_counts(html, year):
    """Return ``{date: count}`` for ``year`` parsed directly from tooltip text."""
    counts = {}
    for token, month_name, day in _TOOLTIP_TEXT_RE.findall(html):
        value = 0 if token == "No" else int(token.replace(",", ""))
        counts[date(year, _MONTHS[month_name], int(day))] = value
    return counts
