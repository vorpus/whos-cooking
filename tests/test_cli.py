"""End-to-end CLI tests with the network fetch stubbed by the fixture."""

import json
from datetime import date
from pathlib import Path

import pytest

import whos_cooking.core as core
from whos_cooking.cli import main
from whos_cooking.core import UserNotFoundError

from ._helpers import tooltip_counts

HTML = (Path(__file__).parent / "fixtures" / "vorpus_2026.html").read_text("utf-8")
JUNE_1_14 = sum(
    c for d, c in tooltip_counts(HTML, 2026).items()
    if date(2026, 6, 1) <= d <= date(2026, 6, 14)
)


@pytest.fixture
def stub_github(monkeypatch):
    """Serve the fixture for 2026; empty (zero) grid for any other year."""
    def fake_fetch(user, year):
        if user == "ghost":
            raise UserNotFoundError(user)
        return HTML if year == 2026 else ""

    monkeypatch.setattr(core, "fetch_year_html", fake_fetch)


def test_text_output_preserves_user_order(stub_github, capsys):
    # Any non-"ghost" user resolves to the same fixture, so both report JUNE_1_14;
    # this test is about ordering and formatting, not distinct values.
    code = main(
        ["--users", "vorpus", "alice",
         "--start-date", "2026-06-01", "--end-date", "2026-06-14"]
    )
    assert code == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].startswith("vorpus")
    assert lines[1].startswith("alice")
    assert lines[0].split()[-1] == str(JUNE_1_14)


def test_json_output(stub_github, capsys):
    code = main(
        ["--users", "vorpus", "--start-date", "2026-06-01",
         "--end-date", "2026-06-14", "--json"]
    )
    assert code == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["start_date"] == "2026-06-01"
    assert payload["end_date"] == "2026-06-14"
    assert payload["users"] == [{"user": "vorpus", "contributions": JUNE_1_14}]


def test_plain_output_is_bare_counts(stub_github, capsys):
    code = main(
        ["--users", "vorpus", "bob", "--start-date", "2026-06-14",
         "--end-date", "2026-06-14", "--plain"]
    )
    assert code == 0
    assert capsys.readouterr().out.splitlines() == ["34", "34"]


def test_period_and_dates_together_exits_2(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--users", "vorpus", "--period", "1w", "--start-date", "2026-01-01"])
    assert exc.value.code == 2
    assert "not both" in capsys.readouterr().err


def test_missing_users_exits_2(capsys):
    with pytest.raises(SystemExit) as exc:
        main(["--period", "1w"])
    assert exc.value.code == 2


def test_user_not_found_exits_1(stub_github, capsys):
    code = main(["--users", "ghost", "--period", "1w"])
    assert code == 1
    assert "not found" in capsys.readouterr().err
