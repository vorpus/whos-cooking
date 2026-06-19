"""whos-cooking: count GitHub contribution-graph squares for a set of users."""

from .core import (
    ArgumentError,
    FetchError,
    UserNotFoundError,
    contributions,
    parse_day_counts,
    parse_period,
    resolve_dates,
)

__version__ = "0.1.0"

__all__ = [
    "ArgumentError",
    "FetchError",
    "UserNotFoundError",
    "contributions",
    "parse_day_counts",
    "parse_period",
    "resolve_dates",
    "__version__",
]
