"""Short-lived in-process cache for feed queries (cache-aside)."""

import threading
import time
from typing import Callable

Loader = Callable[[str | None, int], list[dict]]

# each replica keeps its own copy, fine for a feed that refreshes every few seconds
_rows: dict[tuple[str | None, int], tuple[float, list[dict]]] = {}
_lock = threading.Lock()
# tags are user input, so the number of keys is capped
MAX_KEYS = 100


def _fresh(key: tuple[str | None, int], ttl: float) -> list[dict] | None:
    got = _rows.get(key)
    if got and time.monotonic() - got[0] < ttl:
        return got[1]
    return None


def get_feed(tag: str | None, n: int, load: Loader, ttl: float) -> tuple[list[dict], bool]:
    """Returns (docs, hit). A miss calls load() once and keeps the rows for ttl seconds."""
    if ttl <= 0:
        return load(tag, n), False
    key = (tag, n)
    rows = _fresh(key, ttl)
    if rows is not None:
        return rows, True
    with _lock:
        # another request may have filled it while this one waited on the lock
        rows = _fresh(key, ttl)
        if rows is not None:
            return rows, True
        rows = load(tag, n)
        if len(_rows) >= MAX_KEYS:
            oldest = min(_rows, key=lambda k: _rows[k][0])
            del _rows[oldest]
        _rows[key] = (time.monotonic(), rows)
    return rows, False


def clear() -> None:
    with _lock:
        _rows.clear()
