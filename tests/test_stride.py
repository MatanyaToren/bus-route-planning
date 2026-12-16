import json
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse
import pytest
from transit.stride import StrideClient, StrideError

T0 = datetime(2026, 12, 10, 6, tzinfo=timezone.utc)

def test_truncated_windows_are_split_and_no_row_is_lost(tmp_path):
    """40,000 rows over 10 minutes, behind a server that silently cuts at 15,000."""
    times = [T0 + timedelta(seconds=600 * i / 40_000) for i in range(40_000)]
    def server(url):
        q = parse_qs(urlparse(url).query)
        lo, hi = (datetime.fromisoformat(q[k][0]) for k in ("t_from", "t_to"))
        rows = [{"id": i} for i, t in enumerate(times) if lo <= t <= hi]
        return 200, json.dumps(rows[:15_000]).encode()
    client = StrideClient(tmp_path, fetch=server, min_interval_s=0)
    rows = client.list_window("/x", {}, "t", T0, T0 + timedelta(minutes=10), timedelta(minutes=10))
    assert sorted(r["id"] for r in rows) == list(range(40_000))      # complete, no duplicates

def test_error_payload_raises_and_is_never_cached(tmp_path):
    answers = [(200, b'{"message": "error", "traceback": []}'), (200, b'[{"id": 1}]')]
    client = StrideClient(tmp_path, fetch=lambda url: answers.pop(0), min_interval_s=0)
    with pytest.raises(StrideError):
        client.get("/x", {})
    assert client.get("/x", {}) == [{"id": 1}]      # asked again, not served the cached error
    assert client.get("/x", {}) == [{"id": 1}]      # now cached: the server has no answers left
