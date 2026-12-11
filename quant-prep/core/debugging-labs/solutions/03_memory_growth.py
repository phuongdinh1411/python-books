"""Reference fix for Lab 3. Compare after you have a passing fix of your own.

Diagnosis: the tracemalloc diff points at `lru_cache`. Two bugs compound:
1. The cache key includes the full timestamp, so almost every event is a miss
   and adds an entry: the cache never helps and grows with event count.
2. `maxsize=None` means nothing is ever evicted, so even a correct key grows
   with the number of distinct (symbol, session) pairs over a worker's life.

Fix: key by what the value actually depends on, (symbol, session), and bound
the cache. Size it from the working set (symbols active today) and measure the
hit rate; `cache_info()` exposes it. If reference data can change intraday,
add a TTL or a version to the key rather than an unbounded cache.
"""
from datetime import datetime
from functools import lru_cache

calls_to_reference_store = 0
CACHE_SIZE = 1024


def load_reference(symbol: str, session: str) -> dict:
    """Expensive lookup against the reference store (simulated)."""
    global calls_to_reference_store
    calls_to_reference_store += 1
    return {"symbol": symbol, "session": session, "sector": f"S{hash(symbol) % 11}",
            "lot_size": 100, "currency": "USD"}


@lru_cache(maxsize=CACHE_SIZE)
def _reference(symbol: str, session: str) -> dict:
    return load_reference(symbol, session)


def reference_for(symbol: str, event_time: datetime) -> dict:
    return _reference(symbol, event_time.date().isoformat())


def enrich(event: dict) -> dict:
    ref = reference_for(event["symbol"], event["event_time"])
    return {**event, "sector": ref["sector"], "lot_size": ref["lot_size"]}


def reset() -> None:
    """Clear all caches and counters (used by the checks)."""
    global calls_to_reference_store
    _reference.cache_clear()
    calls_to_reference_store = 0
