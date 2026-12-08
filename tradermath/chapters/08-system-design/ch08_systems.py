"""Chapter 8 reference: small, testable cores of trading-infrastructure designs.

Original teaching code (see chapters/08-system-design/README.md). Each class is the
"inner loop" of a component you'd draw on a whiteboard:

* Sequencer + MatchingEngine: the sequenced-log pattern (deterministic core,
  replay, snapshot + tail recovery, idempotent apply, gap detection).
* TokenBucket + PreTradeRisk: the order gateway's risk checks and kill switch.
* LatencyHistogram: bounded-error percentiles in fixed memory (HDR-style).
* reconcile: the start-of-day / end-of-day position check.

Every time-dependent piece takes `now` as an argument, so tests are deterministic.
"""
from __future__ import annotations

import copy
import math
from collections import Counter
from dataclasses import dataclass, field
from typing import Any

from orderbook import TIF, OrderBook, Side

# ------------------------------------------------------------------ sequenced log


@dataclass(frozen=True)
class Command:
    """An inbound request. `kind` is "submit" or "cancel"."""
    kind: str
    oid: int
    side: str = "B"
    qty: int = 0
    price: int | None = None
    tif: str = "GTC"


@dataclass(frozen=True)
class Sequenced:
    seq: int
    command: Command


class Sequencer:
    """Assigns one total order to all inputs and appends them to a log.

    In production the log is durable (disk/replicated) and written *before* the
    engine applies the command, so any replica that replays it reaches the same state.
    """

    def __init__(self) -> None:
        self.log: list[Sequenced] = []

    def append(self, command: Command) -> Sequenced:
        event = Sequenced(len(self.log) + 1, command)
        self.log.append(event)
        return event


class GapError(RuntimeError):
    pass


@dataclass
class Output:
    seq: int
    kind: str                 # "fill", "rested", "done", "cancelled", "reject"
    detail: tuple[Any, ...] = ()


class MatchingEngine:
    """A deterministic state machine over the sequenced log.

    Rules that make replay work:
    * The only input is the log. No clock reads, no randomness, no dict-order
      dependence, no I/O inside `apply`.
    * A bad command (unknown cancel id, duplicate id) is *not* an exception:
      it produces a deterministic `reject` output. Otherwise one bad message
      would crash every replica at the same seq.
    * `apply` is idempotent for seq <= last_seq (a resent event is ignored), and
      refuses to skip ahead (a gap means we've lost input; recover, don't guess).
    """

    def __init__(self) -> None:
        self.book = OrderBook()
        self.last_seq = 0

    def apply(self, event: Sequenced) -> list[Output]:
        if event.seq <= self.last_seq:
            return []                                    # duplicate delivery
        if event.seq != self.last_seq + 1:
            raise GapError(f"expected seq {self.last_seq + 1}, got {event.seq}")
        self.last_seq = event.seq
        c, s = event.command, event.seq
        try:
            if c.kind == "submit":
                res = self.book.submit(c.oid, Side(c.side), c.qty, c.price, TIF(c.tif))
                out = [Output(s, "fill", (f.aggressor_id, f.passive_id, f.price, f.qty))
                       for f in res.fills]
                out.append(Output(s, "rested" if res.rested else "done", (c.oid, res.remaining)))
                return out
            if c.kind == "cancel":
                order = self.book.cancel(c.oid)
                return [Output(s, "cancelled", (c.oid, order.qty))]
            return [Output(s, "reject", (c.oid, f"unknown command {c.kind!r}"))]
        except (KeyError, ValueError) as exc:
            return [Output(s, "reject", (c.oid, type(exc).__name__))]

    def snapshot(self) -> dict[str, Any]:
        """A consistent copy of state *and* the seq it corresponds to."""
        return {"last_seq": self.last_seq, "book": copy.deepcopy(self.book)}

    @classmethod
    def restore(cls, snap: dict[str, Any]) -> MatchingEngine:
        engine = cls()
        engine.last_seq = snap["last_seq"]
        engine.book = copy.deepcopy(snap["book"])
        return engine

    def state(self) -> tuple[int, tuple[Any, ...]]:
        """Comparable fingerprint: L2 depth plus every live order in FIFO order."""
        levels = tuple(
            (side.is_bid, price, tuple((o.id, o.qty) for o in side.levels[price].values()))
            for side in (self.book.bids, self.book.asks)
            for price in sorted(side.levels)
        )
        return self.last_seq, levels


def replay(log: list[Sequenced], snapshot: dict[str, Any] | None = None) -> tuple[MatchingEngine, list[Output]]:
    """Rebuild an engine from an optional snapshot plus the log tail after it."""
    engine = MatchingEngine.restore(snapshot) if snapshot else MatchingEngine()
    outputs: list[Output] = []
    for event in log:
        outputs += engine.apply(event)       # events <= snapshot seq are skipped
    return engine, outputs


# ------------------------------------------------------------------ order gateway


class TokenBucket:
    """Rate limiter: `rate` tokens/s refill, up to `burst`. Clock is passed in."""

    def __init__(self, rate: float, burst: int, now: float = 0.0):
        if rate <= 0 or burst <= 0:
            raise ValueError("rate and burst must be positive")
        self.rate, self.burst = rate, burst
        self.tokens = float(burst)
        self.updated = now

    def try_take(self, now: float, n: int = 1) -> bool:
        if now < self.updated:
            raise ValueError("clock went backwards")  # use a monotonic clock
        self.tokens = min(self.burst, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens >= n:
            self.tokens -= n
            return True
        return False


@dataclass
class RiskLimits:
    max_order_qty: int = 1_000
    max_order_notional: int = 1_000_000      # qty * price, in ticks
    price_band_bps: int = 500                # reject limits > 5% away from reference
    max_position: int = 5_000                # worst-case |position| if all open orders fill
    orders_per_sec: float = 50
    order_burst: int = 20
    max_rejects_before_kill: int = 10        # a runaway strategy trips the kill switch


@dataclass
class _Open:
    side: str
    qty: int


@dataclass
class PreTradeRisk:
    """Checks every order before it leaves the building (cf. SEC Rule 15c3-5).

    The order of checks matters: the cheapest, most absolute checks first
    (kill switch, rate limit), then per-order, then position-based.
    Returns (accepted, reason). Accepted orders reserve worst-case exposure until
    they fill or are cancelled. A cancelled order's leaves are kept in `_closed` so
    a fill that crosses the cancel on the wire still moves the position (a late
    fill is a real trade). Ids are therefore never reused; a production system
    would expire `_closed` at end of day.

    Every non-kill reject counts toward the kill switch, including rate-limit
    rejects: a strategy that keeps hitting the throttle is treated as runaway.
    """
    limits: RiskLimits = field(default_factory=RiskLimits)
    position: int = 0
    killed: bool = False
    kill_reason: str = ""
    rejects: int = 0
    open_orders: dict[int, _Open] = field(default_factory=dict)
    _closed: dict[int, _Open] = field(default_factory=dict)  # cancelled/filled: leaves at close
    _seen_exec_ids: set[str] = field(default_factory=set)
    _bucket: TokenBucket = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._bucket = TokenBucket(self.limits.orders_per_sec, self.limits.order_burst)

    # -- worst-case exposure: position plus every open order on one side filling
    def _open_qty(self, side: str) -> int:
        return sum(o.qty for o in self.open_orders.values() if o.side == side)

    def check(self, oid: int, side: str, qty: int, price: int, reference: int, now: float) -> tuple[bool, str]:
        reason = self._reason(oid, side, qty, price, reference, now)
        if reason is None:
            self.open_orders[oid] = _Open(side, qty)
            self.rejects = 0  # consecutive-reject counter resets on an accepted order
            return True, "ok"
        if reason != "killed":
            self.rejects += 1
            if self.rejects >= self.limits.max_rejects_before_kill:
                self.kill(f"{self.rejects} consecutive rejects")
        return False, reason

    def _reason(self, oid: int, side: str, qty: int, price: int, reference: int,
                now: float) -> str | None:
        lim = self.limits
        if self.killed:
            return "killed"
        if not self._bucket.try_take(now):
            return "rate_limit"
        if oid in self.open_orders or oid in self._closed:
            return "duplicate_id"
        if side not in ("B", "S") or qty <= 0 or price <= 0 or reference <= 0:
            return "invalid"
        if qty > lim.max_order_qty:
            return "max_qty"
        if qty * price > lim.max_order_notional:
            return "max_notional"
        if abs(price - reference) * 10_000 > lim.price_band_bps * reference:
            return "price_band"                      # fat-finger protection
        if side == "B" and self.position + self._open_qty("B") + qty > lim.max_position:
            return "max_position"
        if side == "S" and self.position - self._open_qty("S") - qty < -lim.max_position:
            return "max_position"
        return None

    def on_fill(self, oid: int, qty: int, exec_id: str | None = None) -> bool:
        """Apply a fill. If `exec_id` is supplied, duplicate reports are ignored (idempotent).

        Fills on a cancelled order (up to its leaves at cancel time) are applied to the
        position: the cancel and the trade crossed on the wire. Unknown ids raise KeyError."""
        if exec_id is not None and exec_id in self._seen_exec_ids:
            return False
        live = oid in self.open_orders
        o = self.open_orders[oid] if live else self._closed[oid]
        if qty <= 0 or qty > o.qty:
            raise ValueError("overfill" if qty > o.qty else "invalid fill qty")
        if exec_id is not None:
            self._seen_exec_ids.add(exec_id)
        self.position += qty if o.side == "B" else -qty
        o.qty -= qty
        if live and o.qty == 0:
            self._closed[oid] = self.open_orders.pop(oid)  # any further fill is an overfill
        return True

    def on_cancelled(self, oid: int) -> None:
        if (o := self.open_orders.pop(oid, None)) is not None:
            self._closed[oid] = o  # late fills may still arrive against these leaves

    def kill(self, reason: str) -> list[int]:
        """Stop new orders and return the ids to cancel. Reset is a manual, human action."""
        self.killed, self.kill_reason = True, reason
        return sorted(self.open_orders)

    def reset(self, operator: str) -> None:
        if not operator:
            raise ValueError("a named operator must reset the kill switch")
        self.killed, self.kill_reason, self.rejects = False, "", 0


# ------------------------------------------------------------------ latency histogram


class LatencyHistogram:
    """Log-linear buckets with relative error <= 1/(2 * sub_buckets) (HDR-style).

    Values are non-negative ints (e.g. nanoseconds). Memory is O(sub_buckets * log2(max)),
    independent of how many values you record, and two histograms merge by adding counts,
    so you can aggregate across hosts/processes without shipping raw samples.
    """

    def __init__(self, sub_buckets: int = 64):
        if sub_buckets < 2 or sub_buckets & (sub_buckets - 1):
            raise ValueError("sub_buckets must be a power of two >= 2")
        self.sub = sub_buckets
        self.sub_bits = sub_buckets.bit_length() - 1
        self.counts: Counter[int] = Counter()
        self.total = 0
        self.max = 0

    def _index(self, v: int) -> int:
        if v < self.sub:
            return v                                 # exact for small values
        exp = v.bit_length() - 1 - self.sub_bits     # how far above the exact range
        return (exp + 1) * self.sub + ((v >> exp) - self.sub)

    def _bounds(self, idx: int) -> tuple[int, int]:
        if idx < self.sub:
            return idx, idx
        exp, m = divmod(idx, self.sub)
        exp -= 1
        lo = (self.sub + m) << exp
        return lo, lo + (1 << exp) - 1

    def record(self, v: int, count: int = 1) -> None:
        if v < 0:
            raise ValueError("latency can't be negative (check your clocks)")
        self.counts[self._index(v)] += count
        self.total += count
        self.max = max(self.max, v)

    def percentile(self, p: float) -> int:
        """Value at percentile p in [0, 100]: the bucket midpoint (the exact max for p100)."""
        if not 0 <= p <= 100:
            raise ValueError("percentile must be in [0, 100]")
        if not self.total:
            raise ValueError("empty histogram")
        rank = max(1, math.ceil(p / 100 * self.total))
        if rank >= self.total:
            return self.max                          # p100 is the exact max we saw
        seen = 0
        for i in sorted(self.counts):
            seen += self.counts[i]
            if seen >= rank:
                lo, hi = self._bounds(i)
                return min((lo + hi) // 2, self.max)
        return self.max

    def merge(self, other: LatencyHistogram) -> None:
        if other.sub != self.sub:
            raise ValueError("incompatible bucket layouts")
        self.counts.update(other.counts)  # Counter.update adds counts
        self.total += other.total
        self.max = max(self.max, other.max)


# ------------------------------------------------------------------ reconciliation


@dataclass(frozen=True)
class Break:
    account: str
    symbol: str
    ours: int
    theirs: int

    @property
    def diff(self) -> int:
        return self.ours - self.theirs


def reconcile(ours: dict[tuple[str, str], int], theirs: dict[tuple[str, str], int],
              tolerance: int = 0) -> list[Break]:
    """Compare our positions with the broker/clearer's, keyed by (account, symbol).

    A key missing on one side counts as 0 there, which is exactly the break you most
    need to see (a position you don't know you have). Sorted for stable reports.
    """
    breaks = []
    for key in sorted(ours.keys() | theirs.keys()):
        a, b = ours.get(key, 0), theirs.get(key, 0)
        if abs(a - b) > tolerance:
            breaks.append(Break(*key, a, b))
    return breaks
