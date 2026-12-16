from datetime import datetime, timedelta, timezone

from transit.history import ROW_LIMIT, Rows, fetch_window


def test_an_answer_cut_at_the_row_limit_is_never_kept():
    """The service stops at its limit without saying so. 1 report per 10 ms here, so only windows under 150 s fit."""
    start = datetime(2026, 11, 24, 5, tzinfo=timezone.utc)
    reports = [start + timedelta(milliseconds=10 * i) for i in range(48_000)]

    def ask(a: datetime, b: datetime) -> Rows:
        return [{"id": i} for i, t in enumerate(reports) if a <= t <= b][:ROW_LIMIT]

    kept: Rows = []
    fetch_window(start, start + timedelta(minutes=8), ask, lambda a, b, rows: kept.extend(rows))
    assert {r["id"] for r in kept} == set(range(48_000))
