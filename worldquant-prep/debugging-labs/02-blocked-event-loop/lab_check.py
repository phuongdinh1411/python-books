"""Checks for Lab 2. Do not edit; run `python lab_check.py`."""
import asyncio
import time
import unittest

import lab

SYMBOLS = [f"SYM{i}" + "X" * (i % 3) for i in range(12)]
# 12 calls, 4 at a time, 0.1 s each: about 0.3 s is achievable. Serial is about 1.2 s.
TIME_LIMIT = 0.75
MAX_LOOP_STALL = 0.06


async def run_with_heartbeat(client):
    stalls = []
    done = asyncio.Event()

    async def heartbeat():
        last = time.perf_counter()
        while not done.is_set():
            await asyncio.sleep(0.01)
            now = time.perf_counter()
            stalls.append(now - last - 0.01)
            last = now

    beat = asyncio.create_task(heartbeat())
    await asyncio.sleep(0)                      # let the heartbeat start
    start = time.perf_counter()
    try:
        results = await lab.enrich_all(client, SYMBOLS)
    finally:
        elapsed = time.perf_counter() - start
        done.set()
        await beat
    return results, elapsed, max(stalls, default=0.0)


class Lab2(unittest.TestCase):
    def test_results_concurrency_and_responsiveness(self):
        client = lab.VendorClient()
        results, elapsed, stall = asyncio.run(run_with_heartbeat(client))
        self.assertEqual([r["symbol"] for r in results], SYMBOLS, "results must keep input order")
        self.assertLessEqual(client.max_in_flight, lab.MAX_VENDOR_CONCURRENCY, "vendor limit exceeded")
        self.assertLess(stall, MAX_LOOP_STALL,
                        f"event loop stalled for {stall:.3f}s: something blocks the loop")
        self.assertLess(elapsed, TIME_LIMIT, f"batch took {elapsed:.2f}s")

    def test_concurrent_batches_share_the_vendor_limit(self):
        client = lab.VendorClient()

        async def two_batches():
            return await asyncio.gather(lab.enrich_all(client, SYMBOLS[:6]),
                                        lab.enrich_all(client, SYMBOLS[6:]))

        first, second = asyncio.run(two_batches())
        self.assertEqual([r["symbol"] for r in first + second], SYMBOLS)
        self.assertLessEqual(client.max_in_flight, lab.MAX_VENDOR_CONCURRENCY,
                             "the limit must hold across concurrent requests, not per batch")


if __name__ == "__main__":
    unittest.main(verbosity=2)
