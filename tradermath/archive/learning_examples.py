"""Executable reference examples for the SWE-first learning notes (Python 3.12+).

These are independent teaching implementations, not production trading systems.
Costs assume constant-cost hashing/arithmetic unless stated otherwise.
Solutions that follow a published Tradermath statement live in tradermath_free.py.
"""
from __future__ import annotations

from collections import OrderedDict
from dataclasses import dataclass
import math


class HashMap:
    """Chained map with resizing; expected amortized O(1), worst-case O(n)."""
    def __init__(self, capacity=16):
        if capacity <= 0:
            raise ValueError("capacity must be positive")
        self._buckets = [[] for _ in range(capacity)]
        self._size = 0

    def put(self, key, value):
        bucket = self._buckets[hash(key) % len(self._buckets)]
        for i, (old, _) in enumerate(bucket):
            if old == key:
                bucket[i] = (key, value)
                return
        bucket.append((key, value))
        self._size += 1
        if self._size > .75 * len(self._buckets):
            old_buckets = self._buckets
            self._buckets = [[] for _ in range(2 * len(old_buckets))]
            for old_bucket in old_buckets:
                for k, v in old_bucket:
                    self._buckets[hash(k) % len(self._buckets)].append((k, v))

    def get(self, key):
        for k, v in self._buckets[hash(key) % len(self._buckets)]:
            if k == key:
                return v
        raise KeyError(key)


def longest_subarray(nums, k):
    """Longest sum<=k window: nonnegative finite values and k only; O(n)."""
    if not math.isfinite(k) or k < 0 or any(not math.isfinite(x) or x < 0 for x in nums):
        raise ValueError("nonnegative finite values and bound required")
    left = total = best = 0
    for right, value in enumerate(nums):
        total += value
        while total > k:
            total -= nums[left]
            left += 1
        best = max(best, right - left + 1)
    return best


def next_greater(nums):
    result = [-1] * len(nums)
    stack = []
    for i, value in enumerate(nums):
        while stack and nums[stack[-1]] < value:
            result[stack.pop()] = value
        stack.append(i)
    return result


def merge(intervals):
    """Merge closed intervals (touching endpoints merge); input is not mutated."""
    if any(start > end for start, end in intervals):
        raise ValueError("reversed interval")
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def max_overlap(intervals):
    """Peak occupancy of half-open [start,end) intervals; empty spans ignored."""
    events = []
    for start, end in intervals:
        if start > end:
            raise ValueError("reversed interval")
        if start < end:
            events.extend([(start, 1), (end, -1)])
    active = peak = 0
    for _, delta in sorted(events):  # endings precede starts at a shared timestamp
        active += delta
        peak = max(peak, active)
    return peak


@dataclass
class Position:
    symbol: str
    qty: float = 0.0
    avg_price: float = 0.0
    realised_pnl: float = 0.0

    def fill(self, qty: float, price: float):
        """Signed quantity; finite positive price; zero quantity is a no-op."""
        if not math.isfinite(qty) or not math.isfinite(price) or price <= 0:
            raise ValueError("finite quantity and positive finite price required")
        if qty == 0:
            return
        old = self.qty
        if old == 0 or (old > 0) == (qty > 0):
            self.avg_price = (abs(old) * self.avg_price + abs(qty) * price) / (abs(old) + abs(qty))
        else:
            closed = min(abs(old), abs(qty))
            self.realised_pnl += closed * (price - self.avg_price) * (1 if old > 0 else -1)
            remaining = old + qty
            if remaining == 0:
                self.avg_price = 0.0
            elif (remaining > 0) != (old > 0):
                self.avg_price = price  # residual opens at this fill, not the old basis
        self.qty = old + qty

    def unrealised_pnl(self, market_price: float):
        if not math.isfinite(market_price) or market_price <= 0:
            raise ValueError("positive finite mark required")
        return self.qty * (market_price - self.avg_price)


def welford_variance(data):
    n = 0
    mean = m2 = 0.0
    for x in data:
        if not math.isfinite(x):
            raise ValueError("finite observations required")
        n += 1
        delta = x - mean
        mean += delta / n
        m2 += delta * (x - mean)
    if n < 2:
        raise ValueError("sample variance requires at least two observations")
    return m2 / (n - 1)


class RollingMean:
    """O(1) updates; NaN/Inf propagate only while present in the last window."""
    def __init__(self, window: int):
        if window <= 0:
            raise ValueError("window must be positive")
        self._buf = [0.] * window
        self._pos = self._count = 0
        self._total = 0.
        self._nan = self._posinf = self._neginf = 0

    def _adjust(self, value, direction):
        if math.isnan(value):
            self._nan += direction
        elif value == math.inf:
            self._posinf += direction
        elif value == -math.inf:
            self._neginf += direction
        else:
            self._total += direction * value

    def update(self, value: float):
        self._adjust(self._buf[self._pos], -1)
        self._buf[self._pos] = value
        self._adjust(value, 1)
        self._pos = (self._pos + 1) % len(self._buf)
        self._count = min(self._count + 1, len(self._buf))
        if self._nan or (self._posinf and self._neginf):
            return math.nan
        if self._posinf:
            return math.inf
        if self._neginf:
            return -math.inf
        return self._total / self._count


class Framer:
    """Four-byte big-endian length header; copied immutable payloads, bounded frame."""
    def __init__(self, max_payload_bytes=1_000_000):
        if max_payload_bytes < 0:
            raise ValueError("negative size limit")
        self.max_payload_bytes = max_payload_bytes
        self._buf = bytearray()
        self._expected = None
        self._closed = False

    def feed(self, chunk: bytes) -> list[bytes]:
        if self._closed:
            raise ValueError("framer is closed")
        # Consume incrementally: even a large caller-supplied chunk does not
        # require a second equally large internal buffer allocation.
        result = []
        offset = 0
        while offset < len(chunk) or self._expected == 0:
            target = 4 if self._expected is None else self._expected
            take = min(target - len(self._buf), len(chunk) - offset)
            self._buf.extend(memoryview(chunk)[offset:offset + take])
            offset += take
            if len(self._buf) < target:
                break
            if self._expected is None:
                self._expected = int.from_bytes(self._buf, "big")
                self._buf.clear()
                if self._expected > self.max_payload_bytes:
                    self._closed = True
                    raise ValueError("oversized frame")
            else:
                result.append(bytes(self._buf))  # callers own independent immutable data
                self._buf.clear()
                self._expected = None
        return result

    def finish(self):
        self._closed = True
        if self._buf or self._expected is not None:
            raise ValueError("truncated frame at EOF")


class OrderBook:
    """Teaching book: integer ticks/lots, FIFO levels, expected O(1) ID unlink.

    Price discovery scans levels: O(L). OrderedDict enables O(1)-expected
    cancellation inside a level; this does NOT promise O(1) best-price lookup.
    Single-threaded. add_order rests without matching, even if it crosses.
    """
    def __init__(self):
        self.bids = {}
        self.asks = {}
        self._orders = {}

    @staticmethod
    def _validate(side, price, qty):
        if side not in {"buy", "sell"}:
            raise ValueError("side must be buy or sell")
        if not isinstance(price, int) or not isinstance(qty, int) or price <= 0 or qty <= 0:
            raise ValueError("positive integer ticks and lots required")

    def best_bid(self):
        return max(self.bids, default=None)

    def best_ask(self):
        return min(self.asks, default=None)

    def add_order(self, side, price, qty, order_id):
        self._validate(side, price, qty)
        if order_id in self._orders:
            raise ValueError("duplicate live order ID")
        book = self.bids if side == "buy" else self.asks
        book.setdefault(price, OrderedDict())[order_id] = qty
        self._orders[order_id] = (side, price)

    def cancel(self, order_id):
        side, price = self._orders.pop(order_id)  # unknown/filled IDs raise KeyError
        book = self.bids if side == "buy" else self.asks
        del book[price][order_id]
        if not book[price]:
            del book[price]

    def match(self, side, qty, price):
        self._validate(side, price, qty)
        fills = []
        opposite = self.asks if side == "buy" else self.bids
        while qty and opposite:
            best = min(opposite) if side == "buy" else max(opposite)
            if (side == "buy" and price < best) or (side == "sell" and price > best):
                break
            level = opposite[best]
            order_id = next(iter(level))
            filled = min(qty, level[order_id])
            fills.append({"price": best, "qty": filled, "passive_id": order_id})
            qty -= filled
            level[order_id] -= filled
            if level[order_id] == 0:
                self.cancel(order_id)  # update both representations through one path
        return fills, qty  # caller may rest any remainder with a new live ID

    def amend(self, order_id, new_price=None, new_qty=None):
        side, price = self._orders[order_id]
        book = self.bids if side == "buy" else self.asks
        old_qty = book[price][order_id]
        price = price if new_price is None else new_price
        qty = old_qty if new_qty is None else new_qty
        self._validate(side, price, qty)
        if price == self._orders[order_id][1] and qty <= old_qty:
            book[price][order_id] = qty  # quantity reduction retains queue position
        else:
            self.cancel(order_id)
            self.add_order(side, price, qty, order_id)
