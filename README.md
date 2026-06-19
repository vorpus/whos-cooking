# whos-cooking

Who's shipping? `whos-cooking` counts GitHub **contribution-graph squares** (the
green ones) for one or more users over a date range — the same number you see on
a profile, including the anonymized private-contribution counts when a user has
that profile setting enabled.

It reads GitHub's public, unauthenticated contributions HTML — **no token
required** — and sums the per-day counts itself.

## Install

```sh
uv sync                 # create the env and install dev deps
uv run whos-cooking --help
```

Or run without installing:

```sh
python -m whos_cooking --help
```

## Usage

```
whos-cooking --users USER [USER ...] [--start-date YYYY-MM-DD --end-date YYYY-MM-DD]
             [--period N[d|w|m|y]] [--json] [--plain]
```

- `--users` — one or more usernames. Output preserves this order.
- `--start-date` / `--end-date` — explicit inclusive range. `--end-date`
  defaults to today.
- `--period` — a relative window ending today: `7d`, `1w`, `3m`, `1y`, …
- `--period` and `--start-date`/`--end-date` are **mutually exclusive** (error if
  both are given). With no date flags at all, the window defaults to the **last
  year** (GitHub's default graph).
- `--json` — machine-readable output. `--plain` — one bare count per line.

### Examples

```sh
# Explicit range, two users (counts printed in the order given)
whos-cooking --users vorpus steipete --start-date 2026-01-01 --end-date 2026-06-19
# vorpus    487
# steipete  1203

# Last month
whos-cooking --users vorpus --period 1m

# Last year as JSON
whos-cooking --users vorpus steipete --period 1y --json

# A single day, just the number (good for scripts)
whos-cooking --users vorpus --start-date 2026-06-14 --end-date 2026-06-14 --plain
# 34

# Default window (last year)
whos-cooking --users vorpus
```

JSON shape:

```json
{
  "start_date": "2026-01-01",
  "end_date": "2026-06-19",
  "users": [
    { "user": "vorpus", "contributions": 487 },
    { "user": "steipete", "contributions": 1203 }
  ]
}
```

## Exit codes

| code | meaning |
| ---- | ------- |
| 0    | success |
| 1    | runtime error (GitHub unreachable, user not found) |
| 2    | usage error (bad flags, conflicting options, invalid date/period) |

## How it works

GitHub serves the contribution calendar as HTML at
`https://github.com/users/<user>/contributions`. The `to=` parameter selects a
**calendar year** and the endpoint returns that whole year's grid (it ignores
`from`). The per-day count isn't on the day cell — the cell's `data-level` is
only a 0–4 color bucket — so each day's `<tool-tip>` (joined by element id) is
parsed for the real number. Multi-year ranges are fetched one year at a time and
each date is counted once, so year-boundary days never double-count.

## Tests

```sh
uv run pytest                    # all tests (includes a live GitHub check)
uv run pytest -m 'not network'   # offline only (fixture-based, deterministic)
```

The `network`-marked test in `tests/test_live.py` compares the CLI's output
against the value GitHub serves live, satisfying the "compare CLI output vs the
value on GitHub" requirement. Offline tests run against a saved HTML fixture so
they're deterministic.
