"""Client for the Open Bus Stride API: paced, safe against cut-off answers, and asks each thing only once.

Answers are saved as received and reused for good, so never ask about a day that is still changing.
"""

import gzip
import hashlib
import http.client
import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

from transit.config import STRIDE_MAX_ROWS, STRIDE_MIN_INTERVAL_S, STRIDE_URL

type Params = dict[str, str | int | float]
type Row = dict[str, Any]

MAX_ATTEMPTS = 4
MIN_WINDOW = timedelta(seconds=1)


class StrideError(Exception):
    pass


def _http_get(url: str) -> tuple[int, bytes]:
    request = urllib.request.Request(url, headers={"User-Agent": "transit-research/0.1"})
    try:
        with urllib.request.urlopen(request, timeout=180) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as error:
        return error.code, error.read()
    except (OSError, http.client.HTTPException) as error:
        return 599, str(error).encode()  # treated like a server error, so retried


class StrideClient:
    def __init__(
        self,
        cache_dir: Path,
        fetch: Callable[[str], tuple[int, bytes]] | None = None,
        min_interval_s: float = STRIDE_MIN_INTERVAL_S,
    ) -> None:
        self._cache_dir = cache_dir
        self._fetch = fetch or _http_get
        self._min_interval_s = min_interval_s
        self._last_request = float("-inf")
        self.requests_sent = 0

    def get(self, path: str, params: Params) -> list[Row]:
        query = f"{path}?{urlencode(sorted(params.items()))}"
        key = hashlib.sha256(query.encode()).hexdigest()
        cached = self._cache_dir / key[:2] / f"{key}.json.gz"
        if cached.exists():
            return json.loads(gzip.decompress(cached.read_bytes()))

        body = self._request(STRIDE_URL + query)
        rows = json.loads(body)
        if not isinstance(rows, list):  # the API reports some errors as an object with status 200
            raise StrideError(f"{query}: {str(rows)[:300]}")
        cached.parent.mkdir(parents=True, exist_ok=True)
        partial = cached.with_suffix(".partial")
        partial.write_bytes(gzip.compress(body, compresslevel=5))  # kept exactly as received
        partial.rename(cached)
        return rows

    def list_window(
        self, path: str, params: Params, time_key: str, start: datetime, end: datetime, window: timedelta
    ) -> list[Row]:
        """All rows between start and end, unique by id. A full answer was cut off, so it is split."""
        rows: dict[int, Row] = {}
        at, size = start, window
        while at < end:
            until = min(at + size, end)
            times: Params = {f"{time_key}_from": at.isoformat(), f"{time_key}_to": until.isoformat()}
            answer = self.get(path, {**params, **times, "limit": STRIDE_MAX_ROWS})
            if len(answer) >= STRIDE_MAX_ROWS:
                size = (until - at) / 2
                if size < MIN_WINDOW:
                    raise StrideError(f"{path}: over {STRIDE_MAX_ROWS} rows within {2 * size} at {at}")
                continue
            for row in answer:
                rows.setdefault(row["id"], row)
            at, size = until, window
        return list(rows.values())

    def list_batched(self, path: str, params: Params, key: str, values: list[int], size: int) -> list[Row]:
        """All rows whose `key` is one of the values, asked for in batches. A full answer is split."""
        rows: dict[int, Row] = {}
        batches = [values[i : i + size] for i in range(0, len(values), size)]
        while batches:
            batch = batches.pop(0)
            answer = self.get(path, {**params, key: ",".join(map(str, batch)), "limit": STRIDE_MAX_ROWS})
            if len(answer) >= STRIDE_MAX_ROWS:
                if len(batch) == 1:
                    raise StrideError(f"{path}: over {STRIDE_MAX_ROWS} rows for {key}={batch[0]}")
                half = len(batch) // 2
                batches[:0] = [batch[:half], batch[half:]]
                continue
            for row in answer:
                rows.setdefault(row["id"], row)
        return list(rows.values())

    def _request(self, url: str) -> bytes:
        failure = ""
        for attempt in range(MAX_ATTEMPTS):
            if attempt:
                time.sleep(30 * attempt)
            time.sleep(max(0.0, self._last_request + self._min_interval_s - time.monotonic()))
            status, body = self._fetch(url)
            self._last_request = time.monotonic()
            self.requests_sent += 1
            if status == 200:
                return body
            failure = f"HTTP {status} for {url}: {body[:300]!r}"
            if status != 429 and status < 500:
                break
        raise StrideError(failure)
