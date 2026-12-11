"""Lab 2: an async enrichment service that stalls.

Ticket: "Since we added reference enrichment, /health times out under load and
a batch of 12 symbols takes over a second. The vendor also started returning
'429 too many connections' after someone tried to make it faster."

`VendorClient` is a synchronous third-party SDK: you cannot change it or make it
async. The vendor allows at most MAX_VENDOR_CONCURRENCY calls in flight; more
raises `TooManyConnections`. Change only `enrich_all` (and add helpers if you like).
Run `python lab_check.py` from this folder.
"""
import asyncio
import threading
import time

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


async def enrich(client: VendorClient, symbol: str) -> dict:
    return client.fetch(symbol)


async def enrich_all(client: VendorClient, symbols: list[str]) -> list[dict]:
    """Return one result per symbol, in input order."""
    return await asyncio.gather(*(enrich(client, s) for s in symbols))
