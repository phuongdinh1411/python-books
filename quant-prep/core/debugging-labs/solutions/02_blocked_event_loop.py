"""Reference fix for Lab 2. Compare after you have a passing fix of your own.

Diagnosis: `enrich` is `async def` but calls a blocking SDK, so each call holds
the event loop for the full round trip. `gather` gives no concurrency, and the
health check (the heartbeat) cannot run. The obvious "fix", `asyncio.to_thread`
alone, unblocks the loop but sends up to the default executor's thread count at
the vendor at once, which is where the 429s came from.

Fix: run the blocking call in a worker thread, and bound in-flight calls with
one semaphore per client, shared by every request (a semaphore created inside
`enrich_all` would only limit a single batch). A dedicated bounded executor is
an equally good answer.
"""
import asyncio
import threading
import time
import weakref

VENDOR_LATENCY = 0.1
MAX_VENDOR_CONCURRENCY = 4


class TooManyConnections(RuntimeError):
    pass


class VendorClient:
    """Synchronous SDK. Do not modify."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.in_flight = 0
        self.max_in_flight = 0

    def fetch(self, symbol: str) -> dict:
        with self._lock:
            self.in_flight += 1
            self.max_in_flight = max(self.max_in_flight, self.in_flight)
            over = self.in_flight > MAX_VENDOR_CONCURRENCY
        try:
            if over:
                raise TooManyConnections(f"{symbol}: more than {MAX_VENDOR_CONCURRENCY} connections")
            time.sleep(VENDOR_LATENCY)          # network round trip inside the SDK
            return {"symbol": symbol, "sector": f"S{len(symbol)}"}
        finally:
            with self._lock:
                self.in_flight -= 1


# One limiter per client. In a real service this lives on the object that owns
# the client (created at startup, inside the running loop).
_limits: "weakref.WeakKeyDictionary[VendorClient, asyncio.Semaphore]" = weakref.WeakKeyDictionary()


def _limit_for(client: VendorClient) -> asyncio.Semaphore:
    if client not in _limits:
        _limits[client] = asyncio.Semaphore(MAX_VENDOR_CONCURRENCY)
    return _limits[client]


async def enrich(client: VendorClient, symbol: str) -> dict:
    async with _limit_for(client):
        return await asyncio.to_thread(client.fetch, symbol)


async def enrich_all(client: VendorClient, symbols: list[str]) -> list[dict]:
    """Return one result per symbol, in input order."""
    return await asyncio.gather(*(enrich(client, s) for s in symbols))
