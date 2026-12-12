"""Chapter 6 reference: quant Python that survives review (original teaching code).

Vectorisation, point-in-time joins, a blotter, Monte Carlo, numerics,
streaming statistics, threads and asyncio.
"""
from __future__ import annotations

import asyncio
import math
import queue
import threading
from bisect import bisect_left, insort
from collections import deque
from collections.abc import AsyncIterator, Callable, Iterable
from dataclasses import dataclass, field
from typing import Any, Literal

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------- L21 vectorising

def cross_sectional_rank_loop(x: np.ndarray) -> np.ndarray:
    """Reference loop: rank in [0, 1] of each value within its row = (# strictly smaller
    valid values) / (n_valid - 1). Ties share the low rank; NaN stays NaN; a row with
    one valid value gets 0."""
    out = np.full(x.shape, np.nan)
    for t in range(x.shape[0]):
        valid = [v for v in x[t] if not np.isnan(v)]
        for j, v in enumerate(x[t]):
            if not np.isnan(v):
                smaller = sum(u < v for u in valid)
                out[t, j] = smaller / (len(valid) - 1) if len(valid) > 1 else 0.0
    return out


def cross_sectional_rank(x: np.ndarray) -> np.ndarray:
    """Same contract, fully vectorised: one sort per row in C, no Python loop over rows.
    O(T N log N) instead of O(T N^2) Python steps.

    After sorting a row (NaN goes last), the count of strictly smaller values at sorted
    position j is the position where j's run of equal values starts. A running max of
    "run start" positions gives that for every j; then scatter back to original order."""
    x = np.asarray(x, dtype=float)
    if x.size == 0:
        return x.copy()
    order = np.argsort(x, axis=1, kind="stable")
    srt = np.take_along_axis(x, order, axis=1)
    cols = np.arange(x.shape[1])
    new_run = np.ones(x.shape, dtype=bool)
    new_run[:, 1:] = srt[:, 1:] != srt[:, :-1]   # NaN != NaN, but NaNs are masked below
    smaller_sorted = np.maximum.accumulate(np.where(new_run, cols, 0), axis=1)
    smaller = np.empty_like(smaller_sorted)
    np.put_along_axis(smaller, order, smaller_sorted, axis=1)
    n_valid = (~np.isnan(x)).sum(axis=1, keepdims=True)
    denom = np.where(n_valid > 1, n_valid - 1, 1)
    out = np.where(n_valid > 1, smaller / denom, 0.0)
    return np.where(np.isnan(x), np.nan, out)


def causal_zscore(s: pd.Series, window: int) -> pd.Series:
    """z_t = (x_t - mean(x_{t-w..t-1})) / std(x_{t-w..t-1}): only *past* data in the
    reference stats. Zero std -> 0. Leading values are NaN until history exists."""
    past = s.shift(1).rolling(window)
    mu, sd = past.mean(), past.std(ddof=1)
    z = (s - mu) / sd
    return z.mask(sd == 0, 0.0)


# --------------------------------------------------------------------------- L22 alignment

def attach_quotes(trades: pd.DataFrame, quotes: pd.DataFrame, max_staleness: str) -> pd.DataFrame:
    """For each trade, the latest quote at or before the trade time (per symbol), but only
    if it is no older than max_staleness; otherwise NaN. Never uses a future quote."""
    t = trades.sort_values("time")
    q = quotes.sort_values("time")
    return pd.merge_asof(t, q, on="time", by="symbol", direction="backward",
                         tolerance=pd.Timedelta(max_staleness))


def backtest_sign_strategy(prices: pd.Series, lag: bool = True) -> float:
    """Toy: hold +1 after an up move, -1 after a down move. Return total PnL.
    With lag=False the position at t uses the return *ending* at t, i.e. it trades on
    information it could only know after the fact: the classic lookahead bug."""
    ret = prices.diff()
    signal = np.sign(ret)
    position = signal.shift(1) if lag else signal
    return float((position * ret).sum())


def adjust_for_splits(prices: pd.Series, splits: dict[Any, float]) -> pd.Series:
    """splits[date] = ratio new_shares/old_shares effective at the open of `date`.
    Divide every price strictly before `date` by the ratio so the series is continuous."""
    factor = pd.Series(1.0, index=prices.index)
    for date, ratio in splits.items():
        factor.loc[prices.index < date] *= ratio
    return prices / factor


# --------------------------------------------------------------------------- L23 blotter

@dataclass(slots=True)
class PositionState:
    qty: int = 0
    avg_price: float = 0.0
    realized: float = 0.0
    fees: float = 0.0


@dataclass
class Blotter:
    """Average-cost positions from fills processed in execution order.

    Uses float for teaching simplicity; in production store integer ticks or
    `decimal.Decimal` with an explicit rounding context (see §5)."""
    positions: dict[str, PositionState] = field(default_factory=dict)
    seen_exec_ids: dict[str, tuple[str, int, float, float]] = field(default_factory=dict)

    def fill(self, exec_id: str, symbol: str, qty: int, price: float, fee: float = 0.0) -> bool:
        """qty > 0 buy, < 0 sell. Returns False for an exact resend (ignored, so replay is
        idempotent). A reused exec_id with different content is corruption and raises,
        matching ch04.replay_positions."""
        fact = (symbol, qty, price, fee)
        if (prev := self.seen_exec_ids.get(exec_id)) is not None:
            if prev != fact:
                raise ValueError(f"conflicting duplicate {exec_id}: {prev} vs {fact}")
            return False
        if qty == 0:
            raise ValueError("zero-quantity fill")
        self.seen_exec_ids[exec_id] = fact
        p = self.positions.setdefault(symbol, PositionState())
        p.fees += fee
        if p.qty == 0 or (p.qty > 0) == (qty > 0):  # opening or adding
            p.avg_price = (p.avg_price * abs(p.qty) + price * abs(qty)) / (abs(p.qty) + abs(qty))
            p.qty += qty
            return True
        closed = min(abs(qty), abs(p.qty))
        p.realized += (price - p.avg_price) * closed * (1 if p.qty > 0 else -1)
        old = p.qty
        p.qty += qty
        if p.qty == 0:
            p.avg_price = 0.0
        elif (p.qty > 0) != (old > 0):  # flipped through zero: residual opens at fill price
            p.avg_price = price
        return True

    def unrealized(self, marks: dict[str, float]) -> float:
        return sum((marks[s] - p.avg_price) * p.qty for s, p in self.positions.items() if p.qty)

    def total_pnl(self, marks: dict[str, float]) -> float:
        return sum(p.realized - p.fees for p in self.positions.values()) + self.unrealized(marks)


# --------------------------------------------------------------------------- L24 Monte Carlo

def norm_cdf(x: float) -> float:
    return 0.5 * math.erfc(-x / math.sqrt(2))


def bs_call(S: float, K: float, r: float, sigma: float, T: float) -> float:
    if S <= 0 or K <= 0:
        raise ValueError("S and K must be positive")
    if T <= 0 or sigma <= 0:  # no time or no vol: the option is worth its discounted intrinsic
        if T < 0 or sigma < 0:
            raise ValueError("T and sigma must be non-negative")
        return max(S - K * math.exp(-r * T), 0.0)
    d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    return S * norm_cdf(d1) - K * math.exp(-r * T) * norm_cdf(d2)


def mc_call(S: float, K: float, r: float, sigma: float, T: float, n: int, seed: int = 0,
            method: Literal["plain", "antithetic", "control"] = "plain") -> tuple[float, float]:
    """European call under risk-neutral GBM. Returns (estimate, standard error).

    plain     : n independent paths
    antithetic: n/2 pairs (Z, -Z); SE from the n/2 *pair averages* (pairs are the
                independent unit, the two halves of a pair are not)
    control   : plain paths with the discounted terminal price as control variate
                (its expectation is exactly S under the risk-neutral measure)
    """
    rng = np.random.default_rng(seed)
    disc = math.exp(-r * T)

    def terminal(z: np.ndarray) -> np.ndarray:
        return S * np.exp((r - 0.5 * sigma ** 2) * T + sigma * math.sqrt(T) * z)

    if method == "antithetic":
        if n % 2:
            raise ValueError("antithetic needs even n")
        z = rng.standard_normal(n // 2)
        pay = disc * 0.5 * (np.maximum(terminal(z) - K, 0) + np.maximum(terminal(-z) - K, 0))
        return float(pay.mean()), float(pay.std(ddof=1) / math.sqrt(n // 2))
    z = rng.standard_normal(n)
    st = terminal(z)
    pay = disc * np.maximum(st - K, 0)
    if method == "control":
        ctrl = disc * st                       # E[ctrl] = S exactly
        beta = np.cov(pay, ctrl)[0, 1] / ctrl.var(ddof=1)
        pay = pay - beta * (ctrl - S)
    elif method != "plain":
        raise ValueError(method)
    return float(pay.mean()), float(pay.std(ddof=1) / math.sqrt(n))


# --------------------------------------------------------------------------- L25 numerics

@dataclass(slots=True)
class Welford:
    """Streaming mean/variance, numerically stable. merge() combines two partial
    results exactly (Chan et al.), so it parallelises across chunks/processes."""

    n: int = 0
    mean: float = 0.0
    m2: float = 0.0

    def add(self, x: float) -> None:
        self.n += 1
        d = x - self.mean
        self.mean += d / self.n
        self.m2 += d * (x - self.mean)

    def merge(self, other: Welford) -> Welford:
        n = self.n + other.n
        if n == 0:
            return Welford()
        d = other.mean - self.mean
        return Welford(
            n=n,
            mean=self.mean + d * other.n / n,
            m2=self.m2 + other.m2 + d * d * self.n * other.n / n,
        )

    @property
    def variance(self) -> float:
        if self.n < 2:
            raise ValueError("need at least 2 observations")
        return self.m2 / (self.n - 1)


def naive_variance(xs: list[float]) -> float:
    """E[x^2] - E[x]^2: catastrophic cancellation for large-mean data. For comparison only."""
    n = len(xs)
    s, ss = sum(xs), sum(x * x for x in xs)
    return (ss - s * s / n) / (n - 1)


def logsumexp(xs: Iterable[float]) -> float:
    """log(sum(exp(x))) without overflow: factor out the max."""
    xs = list(xs)
    m = max(xs)
    if math.isinf(m):
        return m
    return m + math.log(sum(math.exp(x - m) for x in xs))


def ols(X: np.ndarray, y: np.ndarray) -> tuple[float, np.ndarray]:
    """Least squares with intercept via lstsq (SVD), never inv(X.T @ X)."""
    A = np.column_stack([np.ones(len(X)), X])
    beta, *_ = np.linalg.lstsq(A, y, rcond=None)
    return float(beta[0]), beta[1:]


# --------------------------------------------------------------------------- L29 streaming

class RollingStats:
    """Mean and sample variance of the last `window` values, O(1) per update,
    using Welford add/remove (stabler than running sum and sum of squares)."""

    def __init__(self, window: int):
        if window < 2:
            raise ValueError("window must be >= 2")
        self.window = window
        self._q: deque[float] = deque()
        self.mean = 0.0
        self._m2 = 0.0

    def update(self, x: float) -> None:
        self._q.append(x)
        n = len(self._q)
        d = x - self.mean
        self.mean += d / n
        self._m2 += d * (x - self.mean)
        if n > self.window:
            old = self._q.popleft()
            n -= 1
            d = old - self.mean
            self.mean -= d / n
            self._m2 -= d * (old - self.mean)

    @property
    def variance(self) -> float:
        n = len(self._q)
        return max(self._m2, 0.0) / (n - 1) if n > 1 else math.nan


class EWMA:
    """m_t = alpha * x_t + (1 - alpha) * m_{t-1}; first value seeds m. alpha = 1 - 0.5**(1/halflife)."""

    def __init__(self, halflife: float):
        if halflife <= 0:
            raise ValueError("halflife must be positive")
        self.alpha = 1 - 0.5 ** (1 / halflife)
        self.value: float | None = None

    def update(self, x: float) -> float:
        self.value = x if self.value is None else self.alpha * x + (1 - self.alpha) * self.value
        return self.value


class RollingMedian:
    """Sorted window via bisect: O(log W) search + O(W) list shift per update. In Python
    this usually beats a two-heap-with-lazy-deletion design for W up to ~10^4."""

    def __init__(self, window: int):
        if window <= 0:
            raise ValueError("window must be positive")
        self.window = window
        self._q: deque[float] = deque()
        self._sorted: list[float] = []

    def update(self, x: float) -> float:
        self._q.append(x)
        insort(self._sorted, x)
        if len(self._q) > self.window:
            old = self._q.popleft()
            del self._sorted[bisect_left(self._sorted, old)]
        s, n = self._sorted, len(self._sorted)
        return s[n // 2] if n % 2 else 0.5 * (s[n // 2 - 1] + s[n // 2])


# --------------------------------------------------------------------------- L27 threads

_STOP = object()


def threaded_pipeline(items: Iterable[Any], work: Callable[[Any], Any], n_workers: int = 4,
                      maxsize: int = 8) -> list[Any]:
    """Producer -> bounded queue -> N worker threads -> results (in input order).

    * Bounded queue gives backpressure: the producer blocks instead of buffering everything.
    * One sentinel per worker for clean shutdown.
    * A worker exception is captured and re-raised in the caller after all threads join.
    Threads help when `work` blocks on I/O; for pure-Python CPU work the GIL serialises them.
    """
    tasks: queue.Queue[Any] = queue.Queue(maxsize=maxsize)
    results: dict[int, Any] = {}
    errors: list[BaseException] = []
    lock = threading.Lock()
    failed = threading.Event()

    def worker() -> None:
        while True:
            job = tasks.get()
            if job is _STOP:
                return
            i, item = job
            if failed.is_set():
                continue  # drain remaining jobs quickly after a failure
            try:
                r = work(item)
                with lock:
                    results[i] = r
            except BaseException as e:
                with lock:
                    errors.append(e)
                failed.set()

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(n_workers)]
    for t in threads:
        t.start()
    try:
        for i, item in enumerate(items):
            if failed.is_set():
                break
            tasks.put((i, item))
    finally:
        for _ in threads:
            tasks.put(_STOP)
        for t in threads:
            t.join()
    if errors:
        raise errors[0]
    return [results[i] for i in range(len(results))]


class LockedCounter:
    """`self.n += 1` is read-modify-write: not atomic even with the GIL. Lock it."""

    def __init__(self) -> None:
        self.n = 0
        self._lock = threading.Lock()

    def incr(self) -> None:
        with self._lock:
            self.n += 1


# --------------------------------------------------------------------------- L28 asyncio

async def merge_feeds(feeds: dict[str, AsyncIterator[Any]], queue_size: int = 100,
                      idle_timeout: float | None = None) -> list[tuple[str, Any]]:
    """Fan-in several async feeds into one ordered-by-arrival list.

    One task per feed pushes into a bounded asyncio.Queue (backpressure); a feed that
    raises cancels the rest (TaskGroup semantics). If no message arrives for
    `idle_timeout` seconds, stop and cancel everything (a stale-feed watchdog)."""
    q: asyncio.Queue[tuple[str, Any]] = asyncio.Queue(maxsize=queue_size)
    done = object()

    async def pump(name: str, feed: AsyncIterator[Any]) -> None:
        # No try/finally here: if the feed raises, TaskGroup cancels the consumer and the
        # other pumps, so nobody waits for this feed's end marker.
        async for msg in feed:
            await q.put((name, msg))
        await q.put((name, done))

    out: list[tuple[str, Any]] = []
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(pump(n, f)) for n, f in feeds.items()]
        remaining = len(tasks)
        while remaining:
            try:
                name, msg = await asyncio.wait_for(q.get(), idle_timeout)
            except TimeoutError:
                for t in tasks:
                    t.cancel()
                break
            if msg is done:
                remaining -= 1
            else:
                out.append((name, msg))
    return out
