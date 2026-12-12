"""Reference solutions for the 34 free, Python-supported Tradermath problems.

Each function or class follows the public statement at its URL (read
2026-04-12): same name, signature, tie rules and return shapes. Only the
standard library and numpy are used, matching the site's judge (CPython 3.12,
numpy 2, pandas 2). These are independent solutions checked against the
published examples and local oracles in practice/test_free.py, not the site's
editorial code or hidden tests.

Two problems both call their class ``RingBuffer`` on the site. Here the
Circular Buffer Queue version is ``CircularQueue``; the two LRU/queue drivers
that are both called ``run_ops`` on the site are ``run_lru_ops`` and
``run_circular_ops``.
"""
from __future__ import annotations

import heapq
import itertools
import math
import random
import re
import sqlite3
from collections import Counter, OrderedDict, defaultdict, deque
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

import numpy as np

# --- Order Books -------------------------------------------------------------

def top_of_book(events):
    """https://www.tradermath.org/coding/problems/top-of-book-ticker"""
    live = {}
    counts = {"B": Counter(), "S": Counter()}
    bids, asks = [], []  # lazy-deletion heaps; bids store negated prices
    in_heap = {"B": set(), "S": set()}  # prices with an entry (live or stale) in the heap
    out = []
    for event in events:
        if event[0] == "add":
            _, order_id, side, price, _qty = event
            live[order_id] = (side, price)
            if price not in in_heap[side]:  # push once; a stale entry is reused
                heapq.heappush(bids if side == "B" else asks, -price if side == "B" else price)
                in_heap[side].add(price)
            counts[side][price] += 1
        else:
            if (entry := live.pop(event[1], None)) is not None:
                side, price = entry
                counts[side][price] -= 1
        while bids and counts["B"][-bids[0]] == 0:
            in_heap["B"].discard(-heapq.heappop(bids))
        while asks and counts["S"][asks[0]] == 0:
            in_heap["S"].discard(heapq.heappop(asks))
        out.append((-bids[0] if bids else None, asks[0] if asks else None))
    return out


def fill_order(levels, qty, limit_price, side):
    """https://www.tradermath.org/coding/problems/limit-order-fills"""
    fills = []
    for price, available in levels:
        if qty == 0 or (price > limit_price if side == "B" else price < limit_price):
            break
        take = min(qty, available)
        if take:
            fills.append((price, take))
            qty -= take
    return fills, qty


# --- Data Structures ---------------------------------------------------------

class RingBuffer:
    """https://www.tradermath.org/coding/problems/ring-buffer-from-scratch"""

    def __init__(self, capacity: int) -> None:
        self._buf = [None] * capacity
        self._head = self._size = 0

    def push(self, value: int) -> bool:
        if self._size == len(self._buf):
            return False
        self._buf[(self._head + self._size) % len(self._buf)] = value
        self._size += 1
        return True

    def pop(self) -> int | None:
        if not self._size:
            return None
        value, self._buf[self._head] = self._buf[self._head], None
        self._head = (self._head + 1) % len(self._buf)
        self._size -= 1
        return value

    def front(self) -> int | None:
        return self._buf[self._head] if self._size else None

    def size(self) -> int:
        return self._size

    def empty(self) -> bool:
        return self._size == 0

    def full(self) -> bool:
        return self._size == len(self._buf)


def run_ring_buffer(capacity: int, ops: list[tuple[Any, ...]]) -> list[int | bool | None]:
    """The site's provided driver, reproduced verbatim in behaviour."""
    rb = RingBuffer(capacity)
    out = []
    for op in ops:
        name = op[0]
        if name == "push":
            out.append(rb.push(op[1]))
        elif name in {"pop", "front", "size", "empty", "full"}:
            out.append(getattr(rb, name)())
        elif name == "rotate":
            if rb.push(op[1]):
                out.append(None)
            else:
                popped = rb.pop()
                rb.push(op[1])
                out.append(popped)
        elif name == "swap":
            popped = rb.pop()
            rb.push(op[1])
            out.append(popped)
    return out


class CircularQueue:
    """https://www.tradermath.org/coding/problems/circular-buffer-queue

    Named ``RingBuffer`` on the site; renamed here to avoid clashing with the
    Ring Buffer From Scratch class above.
    """

    def __init__(self, capacity: int) -> None:
        self._buf = [None] * capacity
        self._head = self._size = 0

    def enqueue(self, item: int) -> bool:
        if self._size == len(self._buf):
            return False
        self._buf[(self._head + self._size) % len(self._buf)] = item
        self._size += 1
        return True

    def dequeue(self) -> int | None:
        if not self._size:
            return None
        item, self._buf[self._head] = self._buf[self._head], None
        self._head = (self._head + 1) % len(self._buf)
        self._size -= 1
        return item

    def peek(self) -> int | None:
        return self._buf[self._head] if self._size else None

    def size(self) -> int:
        return self._size


def run_circular_ops(capacity: int, ops: list[tuple[Any, ...]]) -> list:
    """The site's ``run_ops`` driver for Circular Buffer Queue."""
    q = CircularQueue(capacity)
    return [q.enqueue(op[1]) if op[0] == "enqueue" else getattr(q, op[0])() for op in ops]


class LRUCache:
    """https://www.tradermath.org/coding/problems/lru-cache-then-extend"""

    def __init__(self, capacity: int) -> None:
        self._cap = capacity
        self._data: OrderedDict[int, int] = OrderedDict()

    def get(self, key: int) -> int:
        if key not in self._data:
            return -1
        self._data.move_to_end(key)
        return self._data[key]

    def put(self, key: int, value: int) -> None:
        if key in self._data:
            self._data.move_to_end(key)
        elif len(self._data) == self._cap:
            self._data.popitem(last=False)
        self._data[key] = value

    def get_stale(self) -> int:
        return next(iter(self._data), -1)


def run_lru_ops(capacity: int, ops: list[tuple[Any, ...]]) -> list[int | None]:
    """The site's ``run_ops`` driver for LRU Cache, Then Extend It."""
    cache = LRUCache(capacity)
    out = []
    for op in ops:
        if op[0] == "get":
            out.append(cache.get(op[1]))
        elif op[0] == "put":
            cache.put(op[1], op[2])
            out.append(None)
        else:
            out.append(cache.get_stale())
    return out


# --- Parsing & Data ----------------------------------------------------------

def run_program(lines: list[str]):
    """https://www.tradermath.org/coding/problems/command-interpreter"""
    stack = []
    required = {"POP": 1, "DUP": 1, "SWAP": 2, "ADD": 2, "SUB": 2, "MUL": 2}
    for number, line in enumerate(lines, 1):
        tokens = line.split()
        if not tokens:
            return "ERROR", number
        cmd = tokens[0]
        if cmd == "PUSH":
            # [0-9], not \d: Unicode digits such as '٣' are not valid arguments.
            if len(tokens) != 2 or re.fullmatch(r"-?[0-9]+", tokens[1]) is None:
                return "ERROR", number
            stack.append(int(tokens[1]))
            continue
        if len(tokens) != 1 or cmd not in required or len(stack) < required[cmd]:
            return "ERROR", number
        if cmd == "POP":
            stack.pop()
        elif cmd == "DUP":
            stack.append(stack[-1])
        elif cmd == "SWAP":
            stack[-2], stack[-1] = stack[-1], stack[-2]
        else:
            a, b = stack.pop(), stack.pop()
            stack.append(b + a if cmd == "ADD" else b - a if cmd == "SUB" else b * a)
    return "OK", tuple(stack)


_ORDER = re.compile(r"([BS]) ([1-9][0-9]*) ([A-Z]{1,6}) @ (MKT|[0-9]+(?:\.[0-9]{1,2})?)")


def parse_order(s: str):
    """https://www.tradermath.org/coding/problems/trading-term-parser"""
    m = _ORDER.fullmatch(s)
    if m is None:
        return None
    side, qty, symbol, price = m.groups()
    value = None if price == "MKT" else float(price)
    if value is not None and value <= 0:
        return None
    return ("BUY" if side == "B" else "SELL"), int(qty), symbol, value


_EMAIL = re.compile(
    r"[A-Za-z0-9](?:[A-Za-z0-9._+]{0,62}[A-Za-z0-9])?"
    r"@(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63}"
)


def is_valid_email(s: str) -> bool:
    """https://www.tradermath.org/coding/problems/email-address-regex

    Explicit ASCII classes, not \\w, so accented letters fail; fullmatch, not
    ``$``, so a trailing newline fails.
    """
    return _EMAIL.fullmatch(s) is not None and ".." not in s.split("@", 1)[0]


def find_gaps(seqs: list[int], first_seq: int):
    """https://www.tradermath.org/coding/problems/sequence-gap-detector

    O(n log n) in packets; never proportional to the sequence span.
    """
    seen = set(seqs)
    duplicates = len(seqs) - len(seen)
    missing = []
    previous = first_seq - 1
    for s in sorted(seen):
        if s > previous + 1:
            missing.append((previous + 1, s - 1))
        previous = s
    return missing, duplicates, len(seen)


def employee_pairs(conn: sqlite3.Connection):
    """https://www.tradermath.org/coding/problems/sql-employee-pairs"""
    return conn.execute(EMPLOYEE_PAIRS_QUERY).fetchall()


EMPLOYEE_PAIRS_QUERY = """
SELECT a.manager_id,
       m.first_name || ' ' || m.last_name,
       a.employee_id, a.first_name || ' ' || a.last_name,
       b.employee_id, b.first_name || ' ' || b.last_name
FROM employees a
JOIN employees b ON b.manager_id = a.manager_id AND a.employee_id < b.employee_id
JOIN employees m ON m.employee_id = a.manager_id
WHERE a.end_date IS NULL AND b.end_date IS NULL
ORDER BY a.manager_id, a.employee_id, b.employee_id
"""


def load_employees(rows) -> sqlite3.Connection:
    """The site's provided loader."""
    conn = sqlite3.connect(":memory:")
    conn.execute(
        "CREATE TABLE employees (employee_id INTEGER PRIMARY KEY, "
        "first_name TEXT NOT NULL, last_name TEXT NOT NULL, "
        "manager_id INTEGER, end_date TEXT)"
    )
    conn.executemany("INSERT INTO employees VALUES (?, ?, ?, ?, ?)", rows)
    return conn


# --- Intervals, scheduling, algorithms ---------------------------------------

def schedule_tasks(tasks: list[tuple[int, int]]):
    """https://www.tradermath.org/coding/problems/single-cpu-task-scheduler"""
    incoming = sorted((arrival, duration, i) for i, (arrival, duration) in enumerate(tasks))
    ready, result = [], []
    i = now = 0
    while i < len(incoming) or ready:
        if not ready:
            now = max(now, incoming[i][0])
        while i < len(incoming) and incoming[i][0] <= now:
            arrival, duration, index = incoming[i]
            heapq.heappush(ready, (duration, arrival, index))
            i += 1
        duration, _, index = heapq.heappop(ready)
        now += duration
        result.append((index, now))
    return result


def decode_feed(encoded: str) -> str:
    """https://www.tradermath.org/coding/problems/custom-encoded-string-decode"""
    out = []
    previous = ""
    i = 0
    while i < len(encoded):
        if encoded[i] == "^":
            shift = int(encoded[i + 1])
            previous = "".join(chr((ord(c) - 97 + shift) % 26 + 97) for c in previous)
            i += 2
        else:
            start = i
            while encoded[i] != "~":
                i += 1
            count = int(encoded[start:i])
            start = i = i + 1
            while i < len(encoded) and "a" <= encoded[i] <= "z":
                i += 1
            previous = encoded[start:i] * count
        out.append(previous)
    return "".join(out)


def max_subarray_sum(values: list[int]) -> int:
    """https://www.tradermath.org/coding/problems/max-sum-subarray (Kadane)"""
    best = current = values[0]
    for v in itertools.islice(values, 1, None):  # no slice copy
        current = max(v, current + v)
        best = max(best, current)
    return best


def count_subarrays(values: list[int], target: int) -> int:
    """https://www.tradermath.org/coding/problems/subarrays-summing-target"""
    seen = Counter({0: 1})
    prefix = count = 0
    for v in values:
        prefix += v
        count += seen[prefix - target]
        seen[prefix] += 1
    return count


_CUMULATIVE_DAYS = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]


def _day_number(date: str) -> int:
    y, m, d = int(date[:4]), int(date[5:7]), int(date[8:10])
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    prior = y - 1
    return (365 * prior + prior // 4 - prior // 100 + prior // 400
            + _CUMULATIVE_DAYS[m - 1] + (leap and m > 2) + d)


def days_between(start: str, end: str) -> int:
    """https://www.tradermath.org/coding/problems/days-between-dates (no datetime)"""
    return _day_number(end) - _day_number(start)


def top_k_symbols(trades: list[tuple[str, int]], k: int) -> list[str]:
    """https://www.tradermath.org/coding/problems/top-k-symbols-by-volume"""
    totals: Counter[str] = Counter()
    for symbol, qty in trades:
        totals[symbol] += qty
    return [s for _, s in heapq.nsmallest(k, ((-v, s) for s, v in totals.items()))]


def max_events_in_window(timestamps: list[int], window: int) -> int:
    """https://www.tradermath.org/coding/problems/max-events-in-window ([t, t+w))"""
    best = left = 0
    for right, t in enumerate(timestamps):
        while t - timestamps[left] >= window:
            left += 1
        best = max(best, right - left + 1)
    return best


def group_anagrams(words: list[str]) -> list[list[str]]:
    """https://www.tradermath.org/coding/problems/group-anagrams"""
    groups: dict[str, list[str]] = {}
    for w in words:
        groups.setdefault("".join(sorted(w)), []).append(w)
    return list(groups.values())


def search_sorted_grid(grid: list[list[int]], target: int) -> bool:
    """https://www.tradermath.org/coding/problems/sorted-grid-search, O(R+C)"""
    if not grid or not grid[0]:
        return False
    r, c = 0, len(grid[0]) - 1
    while r < len(grid) and c >= 0:
        value = grid[r][c]
        if value == target:
            return True
        if value > target:
            c -= 1
        else:
            r += 1
    return False


def min_descent_cost(grid: list[list[int]]) -> int:
    """https://www.tradermath.org/coding/problems/cheapest-descent-path"""
    best = list(grid[0])
    for row in grid[1:]:
        best = [cost + min(best[max(c - 1, 0):c + 2]) for c, cost in enumerate(row)]
    return min(best)


def min_crossing_cost(costs: list[int]) -> int:
    """https://www.tradermath.org/coding/problems/min-cost-lily-pads"""
    two_back, one_back = float("inf"), 0  # position -2 is unreachable; -1 is the near bank
    for c in costs:
        two_back, one_back = one_back, c + min(one_back, two_back)
    return min(one_back, two_back)


# --- Quant Python ------------------------------------------------------------

def probability_hits_total(n: int) -> float:
    """https://www.tradermath.org/coding/problems/dice-hitting-a-total

    Tends to 2/7 (one over the mean roll, 3.5) as n grows.
    """
    window = deque([1.0], maxlen=6)  # p[t-6..t-1]; p[0] = 1
    for _ in range(n):
        window.append(sum(window) / 6)  # summed afresh: no running-total drift
    return round(window[-1], 6)


def reservoir_sample(stream: Iterable[Any], k: int, seed: int) -> list[Any]:
    """https://www.tradermath.org/coding/problems/reservoir-sampling-stream"""
    if k < 1:
        raise ValueError("k must be at least 1")
    rng = random.Random(seed)
    reservoir = []
    for i, item in enumerate(stream):
        if i < k:
            reservoir.append(item)
        else:
            j = rng.randrange(i + 1)
            if j < k:
                reservoir[j] = item
    return reservoir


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


def realized_pnl(trades: list[dict]) -> list[tuple[str, float]]:
    """https://www.tradermath.org/coding/problems/pnl-from-trade-blotter

    Average-cost accounting via Position (above), which applies the
    statement's weighted-average formula in the same operand order.
    """
    positions: dict[str, Position] = {}
    for t in trades:
        p = positions.setdefault(t["symbol"], Position(t["symbol"]))
        p.fill(t["qty"] if t["side"] == "B" else -t["qty"], t["price"])
    return [(s, round(p.realised_pnl, 2)) for s, p in sorted(positions.items())]


def rank_cross_section(rows):
    """https://www.tradermath.org/coding/problems/cross-sectional-rank (dense, descending)"""
    by_date: defaultdict[Any, list] = defaultdict(list)
    for symbol, date, value in rows:
        if value is not None:
            by_date[date].append((symbol, value))
    out = []
    for date in sorted(by_date):
        entries = by_date[date]
        rank_of = {v: r for r, v in enumerate(sorted({v for _, v in entries}, reverse=True), 1)}
        out.extend((date, s, rank_of[v]) for s, v in sorted(entries))
    return out


def crossing_cost(fills):
    """https://www.tradermath.org/coding/problems/spread-crossing-cost (half-ticks)"""
    totals: defaultdict[str, int] = defaultdict(int)
    for symbol, side, qty, price, mid2 in fills:
        totals[symbol] += qty * (2 * price - mid2 if side == "B" else mid2 - 2 * price)
    return sorted(totals.items())


def max_drawdown(equity: list[int]) -> tuple[int, int, int, int]:
    """https://www.tradermath.org/coding/problems/drawdown-and-recovery"""
    if not equity:
        return 0, -1, -1, -1
    peak_index = 0
    depth, best_peak, trough = 0, -1, -1
    for j, value in enumerate(equity):
        if value > equity[peak_index]:  # strict: a repeated peak keeps its first index
            peak_index = j
        if equity[peak_index] - value > depth:  # strict: ties keep the earliest trough
            depth, best_peak, trough = equity[peak_index] - value, peak_index, j
    if depth == 0:
        return 0, -1, -1, -1
    recovery = next((j for j in range(trough + 1, len(equity)) if equity[j] >= equity[best_peak]), -1)
    return depth, best_peak, trough, recovery


def chunk_order(total: int, weights: list[int]) -> list[int]:
    """https://www.tradermath.org/coding/problems/order-chunking-schedule"""
    weight_sum = sum(weights)
    if weight_sum == 0:
        return [0] * len(weights)
    slices = [total * w // weight_sum for w in weights]
    leftover = total - sum(slices)
    by_remainder = sorted(range(len(weights)), key=lambda i: (-(total * weights[i] % weight_sum), i))
    for i in by_remainder[:leftover]:
        slices[i] += 1
    return slices


def net_backtest(returns_bp: list[int], positions: list[int], cost_bp: int):
    """https://www.tradermath.org/coding/problems/cost-adjusted-backtest"""
    gross = turnover = 0
    previous = 0
    for r, p in zip(returns_bp, positions, strict=True):
        gross += previous * r  # yesterday's position earns today's return
        turnover += abs(p - previous)
        previous = p
    cost = turnover * cost_bp
    return gross, cost, gross - cost, turnover


def ols_fit(X, y):
    """https://www.tradermath.org/coding/problems/ols-from-scratch

    Site contract: intercept first, 4-decimal rounding, constant y gives R^2 = 1.0.
    """
    X = np.asarray(X, dtype=float)
    if X.ndim == 1:
        X = X[:, None]
    y = np.asarray(y, dtype=float)
    design = np.column_stack([np.ones(len(y)), X])
    coeffs = np.linalg.lstsq(design, y, rcond=None)[0]
    ss_res = float(((y - design @ coeffs) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    r2 = 1.0 if ss_tot == 0 else 1 - ss_res / ss_tot
    return [round(float(c), 4) for c in coeffs], round(float(r2), 4)


class Matrix:
    """https://www.tradermath.org/coding/problems/matrix-class (no numpy)"""

    def __init__(self, rows: list[list[float]]) -> None:
        self._rows = [list(r) for r in rows]
        if len({len(r) for r in self._rows}) > 1:
            raise ValueError("ragged rows")

    @property
    def shape(self) -> tuple[int, int]:
        return len(self._rows), len(self._rows[0]) if self._rows else 0

    def matmul(self, other: Matrix) -> Matrix:
        if self.shape[1] != other.shape[0]:
            raise ValueError("inner dimensions disagree")
        columns = list(zip(*other._rows, strict=True))
        return Matrix([[sum(a * b for a, b in zip(row, col, strict=True)) for col in columns]
                       for row in self._rows])

    def transpose(self) -> Matrix:
        return Matrix([list(col) for col in zip(*self._rows, strict=True)])

    def trace(self) -> float:
        rows, cols = self.shape
        if rows != cols:
            raise ValueError("trace needs a square matrix")
        return sum(row[i] for i, row in enumerate(self._rows))

    def tolist(self) -> list[list[float]]:
        return [list(r) for r in self._rows]


def expected_exit_time(up: int, down: int, p_bp: int, n_paths: int, seed: int):
    """https://www.tradermath.org/coding/problems/random-walk-stopping-time

    Follows the statement's exact draw order so the digits match.
    """
    rng = np.random.default_rng(seed)
    p = p_bp / 10_000
    level = np.zeros(n_paths, dtype=np.int64)
    steps = np.zeros(n_paths, dtype=np.int64)
    exited_up = np.zeros(n_paths, dtype=bool)
    live = np.arange(n_paths)
    width = up + down
    while live.size:
        moves = np.where(rng.random((live.size, width)) < p, 1, -1)
        path = level[live, None] + np.cumsum(moves, axis=1)
        hit = (path >= up) | (path <= -down)
        stopped = hit.any(axis=1)
        first = hit.argmax(axis=1)
        done = live[stopped]
        steps[done] += first[stopped] + 1
        exited_up[done] = path[stopped, first[stopped]] >= up
        survivors = ~stopped
        steps[live[survivors]] += width
        level[live[survivors]] = path[survivors, -1]
        live = live[survivors]
    return round(float(steps.mean()), 4), round(float(exited_up.mean()), 4)


# --- Machine learning ----------------------------------------------------------

def roc_auc(scores: list[float], labels: list[int]) -> float | None:
    """https://www.tradermath.org/coding/problems/roc-auc-from-scores

    Mann-Whitney U with average ranks for ties; O(n log n).
    """
    n_pos = sum(labels)
    n_neg = len(labels) - n_pos
    if n_pos == 0 or n_neg == 0:
        return None
    ranked = sorted(zip(scores, labels, strict=True))
    positive_rank_sum = 0.0
    position = 0  # 0-based rank of the first item in the current tie group
    for _, group in itertools.groupby(ranked, key=lambda pair: pair[0]):
        group_labels = [label for _, label in group]
        average_rank = position + (len(group_labels) + 1) / 2  # 1-based mean rank of the ties
        positive_rank_sum += average_rank * sum(group_labels)
        position += len(group_labels)
    auc = (positive_rank_sum - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)
    return round(float(auc), 4)


def kfold_splits(n: int, k: int, mode: str):
    """https://www.tradermath.org/coding/problems/k-fold-split (never shuffles)"""
    if k < 2 or k > n or mode not in {"standard", "forward"}:
        raise ValueError("need 2 <= k <= n and mode 'standard' or 'forward'")
    base, extra = divmod(n, k)
    edges = list(itertools.accumulate((base + (b < extra) for b in range(k)), initial=0))
    bounds = list(itertools.pairwise(edges))
    if mode == "standard":
        return [(list(range(lo)) + list(range(hi, n)), list(range(lo, hi))) for lo, hi in bounds]
    return [(list(range(lo)), list(range(lo, hi))) for lo, hi in bounds[1:]]
