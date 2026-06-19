"""Command-line interface for whos-cooking."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from .core import (
    ArgumentError,
    FetchError,
    UserNotFoundError,
    contributions,
    resolve_dates,
)

_PROG = "whos-cooking"

_EPILOG = """\
examples:
  %(prog)s --users vorpus steipete --start-date 2026-01-01 --end-date 2026-06-19
  %(prog)s --users vorpus --period 1m
  %(prog)s --users vorpus steipete --period 1y --json
  %(prog)s --users vorpus --start-date 2026-06-14 --end-date 2026-06-14 --plain

With no date flags, the window defaults to the last year (GitHub's default graph).
"""


def build_parser():
    parser = argparse.ArgumentParser(
        prog=_PROG,
        description="Count GitHub contribution-graph squares for one or more users "
        "over a date range, in the order given.",
        epilog=_EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--users",
        nargs="+",
        required=True,
        metavar="USER",
        help="one or more GitHub usernames (output preserves this order)",
    )
    parser.add_argument(
        "--start-date", metavar="YYYY-MM-DD", help="inclusive start of the range"
    )
    parser.add_argument(
        "--end-date",
        metavar="YYYY-MM-DD",
        help="inclusive end of the range (defaults to today)",
    )
    parser.add_argument(
        "--period",
        metavar="N[d|w|m|y]",
        help="relative window ending today, e.g. 7d, 1w, 3m, 1y "
        "(mutually exclusive with --start-date/--end-date)",
    )
    parser.add_argument(
        "--json", action="store_true", dest="as_json", help="emit machine-readable JSON"
    )
    parser.add_argument(
        "--plain",
        action="store_true",
        help="emit one bare count per line (stable for scripts)",
    )
    return parser


def _render(results, start, end, as_json, plain):
    if as_json:
        return json.dumps(
            {
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "users": [
                    {"user": user, "contributions": count} for user, count in results
                ],
            },
            indent=2,
        )
    if plain:
        return "\n".join(str(count) for _, count in results)
    width = max((len(user) for user, _ in results), default=0)
    return "\n".join("{}  {}".format(user.ljust(width), count) for user, count in results)


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        start, end = resolve_dates(
            args.start_date, args.end_date, args.period, date.today()
        )
    except ArgumentError as exc:
        parser.error(str(exc))  # prints usage to stderr and exits 2

    results = []
    try:
        for user in args.users:
            results.append((user, contributions(user, start, end)))
    except UserNotFoundError as exc:
        print("{}: error: {}".format(_PROG, exc), file=sys.stderr)
        return 1
    except FetchError as exc:
        print("{}: error: {}".format(_PROG, exc), file=sys.stderr)
        return 1

    print(_render(results, start, end, args.as_json, args.plain))
    return 0


if __name__ == "__main__":
    sys.exit(main())
