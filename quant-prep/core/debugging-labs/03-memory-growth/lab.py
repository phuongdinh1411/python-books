"""Lab 3: an enrichment worker whose memory grows until the container is OOM-killed.

Ticket: "The trade-enrichment worker restarts every few hours with exit code 137.
RSS climbs steadily from startup. Throughput is fine until it dies."

Reference data changes at most once per session (UTC date), so a lookup for
(symbol, session) may be cached. Keep `enrich` and `reset` working; change how
caching is done. Run `python lab_check.py` from this folder. On failure it
prints the top allocation sites from a tracemalloc snapshot diff.
"""
from datetime import datetime
from functools import lru_cache

calls_to_reference_store = 0


def load_reference(symbol: str, session: str) -> dict:
    """Expensive lookup against the reference store (simulated)."""
    global calls_to_reference_store
    calls_to_reference_store += 1
    return {"symbol": symbol, "session": session, "sector": f"S{hash(symbol) % 11}",
            "lot_size": 100, "currency": "USD"}


@lru_cache(maxsize=None)
def reference_for(symbol: str, event_time: datetime) -> dict:
    return load_reference(symbol, event_time.date().isoformat())


def enrich(event: dict) -> dict:
    ref = reference_for(event["symbol"], event["event_time"])
    return {**event, "sector": ref["sector"], "lot_size": ref["lot_size"]}


def reset() -> None:
    """Clear all caches and counters (used by the checks)."""
    global calls_to_reference_store
    reference_for.cache_clear()
    calls_to_reference_store = 0
