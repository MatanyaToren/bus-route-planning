from datetime import datetime, timedelta, timezone

import pytest

from transit.history import ROW_LIMIT, HistoryError, Rows, fetch_window


def test_an_answer_cut_at_the_row_limit_is_never_kept():
    """The service stops at its limit without saying so. 1 report per 10 ms here, so only windows under 150 s fit."""
    start = datetime(2026, 11, 24, 5, tzinfo=timezone.utc)
    reports = [start + timedelta(milliseconds=10 * i) for i in range(48_000)]

    def ask(a: datetime, b: datetime) -> Rows:
        return [{"id": i} for i, t in enumerate(reports) if a <= t <= b][:ROW_LIMIT]

    kept: Rows = []
    fetch_window(start, start + timedelta(minutes=8), ask, lambda a, b, rows: kept.extend(rows))
    assert {r["id"] for r in kept} == set(range(48_000))


def test_more_rows_at_one_instant_than_an_answer_holds_stops_with_an_error():
    """1 September 2026, 19:43:03: one report stored thousands of times. Halving the window never got below the limit."""
    start = datetime(2026, 9, 1, 16, 40, tzinfo=timezone.utc)
    stuck = start + timedelta(seconds=183)
    asked = []

    def ask(a, b):
        asked.append((a, b))
        assert len(asked) < 100, "goes on halving for ever"
        return [{"id": i} for i in range(ROW_LIMIT)] if a <= stuck <= b else []

    with pytest.raises(HistoryError, match="at one instant"):
        fetch_window(start, start + timedelta(minutes=4), ask, lambda a, b, rows: None)
