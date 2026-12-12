"""Chapter 5 reference: algorithm patterns under complexity bounds (original teaching code)."""
from __future__ import annotations

import heapq
import math
from bisect import bisect_left
from collections import defaultdict, deque
from itertools import pairwise

# --------------------------------------------------------------------------- windows & stacks

def sliding_window_max(nums: list[float], k: int) -> list[float]:
    """Max of every length-k window. Monotonic deque of indices, values decreasing. O(n)."""
    if k <= 0:
        raise ValueError("k must be positive")
    dq: deque[int] = deque()
    out = []
    for i, x in enumerate(nums):
        while dq and nums[dq[-1]] <= x:  # smaller-or-equal older values can never be a max again
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(nums[dq[0]])
    return out


def count_subarrays_with_sum(nums: list[int], target: int) -> int:
    """Prefix sums + hash map; works with negatives. O(n) expected."""
    seen = defaultdict(int)
    seen[0] = 1
    prefix = count = 0
    for x in nums:
        prefix += x
        count += seen[prefix - target]
        seen[prefix] += 1
    return count


def longest_window_sum_at_most(nums: list[int], limit: int) -> int:
    """Longest contiguous run with sum <= limit, for NON-NEGATIVE nums. Two pointers, O(n).
    (With negatives, shrinking the window can increase the sum, so this breaks.)"""
    if any(x < 0 for x in nums):
        raise ValueError("two-pointer method needs non-negative values")
    best = left = total = 0
    for right, x in enumerate(nums):
        total += x
        while total > limit and left <= right:
            total -= nums[left]
            left += 1
        best = max(best, right - left + 1)
    return best


def stock_span(prices: list[float]) -> list[int]:
    """Span[i] = days ending at i with price <= prices[i]. Monotonic stack, O(n)."""
    stack: list[int] = []  # indices with strictly decreasing prices
    out = []
    for i, p in enumerate(prices):
        while stack and prices[stack[-1]] <= p:
            stack.pop()
        out.append(i - stack[-1] if stack else i + 1)
        stack.append(i)
    return out


def largest_rectangle(heights: list[int]) -> int:
    """Largest rectangle in a histogram. Each bar pushed/popped once, O(n)."""
    stack: list[int] = []
    best = 0
    for i, h in enumerate([*heights, 0]):  # sentinel flushes the stack
        while stack and heights[stack[-1]] >= h:
            top = stack.pop()
            width = i - stack[-1] - 1 if stack else i
            best = max(best, heights[top] * width)
        stack.append(i)
    return best


# --------------------------------------------------------------------------- intervals

def merge_intervals(intervals: list[tuple[int, int]]) -> list[tuple[int, int]]:
    """CLOSED intervals [s, e]; touching ones ([1,2],[2,3]) merge. O(n log n)."""
    out: list[list[int]] = []
    for s, e in sorted(intervals):
        if s > e:
            raise ValueError(f"bad interval {(s, e)}")
        if out and s <= out[-1][1]:
            out[-1][1] = max(out[-1][1], e)
        else:
            out.append([s, e])
    return [tuple(x) for x in out]


def max_concurrent(intervals: list[tuple[int, int]]) -> int:
    """HALF-OPEN [s, e): something ending at t and something starting at t don't overlap.
    Sweep: sort events, ends (-1) before starts (+1) at equal times."""
    events: list[tuple[int, int]] = []
    for s, e in intervals:
        if s > e:
            raise ValueError(f"bad interval {(s, e)}")
        if s < e:  # empty intervals never overlap anything
            events += [(s, 1), (e, -1)]
    events.sort()
    best = cur = 0
    for _, d in events:
        cur += d
        best = max(best, cur)
    return best


def assign_rooms(meetings: list[tuple[int, int]]) -> list[int]:
    """Room index for each half-open meeting, reusing the lowest-numbered free room.
    Two heaps: busy (end, room) and free room ids. O(n log n)."""
    order = sorted(range(len(meetings)), key=lambda i: meetings[i])
    busy: list[tuple[int, int]] = []
    free: list[int] = []
    rooms = [0] * len(meetings)
    n_rooms = 0
    for i in order:
        s, e = meetings[i]
        while busy and busy[0][0] <= s:
            heapq.heappush(free, heapq.heappop(busy)[1])
        if free:
            room = heapq.heappop(free)
        else:
            room, n_rooms = n_rooms, n_rooms + 1
        rooms[i] = room
        heapq.heappush(busy, (e, room))
    return rooms


# --------------------------------------------------------------------------- graphs

def find_arbitrage(rates: dict[tuple[str, str], float]) -> list[str] | None:
    """rates[(a, b)] = units of b per unit of a. Return a currency cycle whose rate
    product > 1 (e.g. ['USD','EUR','JPY','USD']), or None.
    Weight w = -log(rate): product > 1  <=>  sum of weights < 0  -> Bellman-Ford. O(V*E)."""
    nodes = sorted({c for pair in rates for c in pair})
    if not nodes:
        return None
    dist = dict.fromkeys(nodes, 0.0)  # virtual source to every node: finds cycles anywhere
    parent: dict[str, str | None] = dict.fromkeys(nodes)
    edges = [(a, b, -math.log(r)) for (a, b), r in rates.items()]
    eps = 1e-12  # ignore float noise on break-even loops
    last = None
    for _ in range(len(nodes)):
        last = None
        for a, b, w in edges:
            if dist[a] + w < dist[b] - eps:
                dist[b], parent[b], last = dist[a] + w, a, b
        if last is None:
            return None
    # `last` was relaxed on the V-th pass: walk back V steps to land inside the cycle
    x = last
    for _ in range(len(nodes)):
        x = parent[x]
    cycle, y = [x], parent[x]
    while y != x:
        cycle.append(y)
        y = parent[y]
    cycle.append(x)
    return cycle[::-1]


def topo_order(deps: dict[str, list[str]]) -> list[str]:
    """deps[x] = things x depends on. Returns a build order (dependencies first),
    lexicographically smallest among valid orders; raises on a cycle. Kahn + heap."""
    nodes = set(deps) | {d for ds in deps.values() for d in ds}
    indeg = dict.fromkeys(nodes, 0)
    users = defaultdict(list)
    for x, ds in deps.items():
        for d in set(ds):
            indeg[x] += 1
            users[d].append(x)
    ready = [n for n in nodes if indeg[n] == 0]
    heapq.heapify(ready)
    out = []
    while ready:
        n = heapq.heappop(ready)
        out.append(n)
        for u in users[n]:
            indeg[u] -= 1
            if indeg[u] == 0:
                heapq.heappush(ready, u)
    if len(out) != len(nodes):
        raise ValueError("dependency cycle")
    return out


def dijkstra(graph: dict[str, list[tuple[str, float]]], src: str) -> dict[str, float]:
    """Non-negative weights only. O((V + E) log V) with a lazy heap."""
    dist = {src: 0.0}
    pq = [(0.0, src)]
    while pq:
        d, u = heapq.heappop(pq)
        if d > dist.get(u, math.inf):
            continue  # stale entry
        for v, w in graph.get(u, []):
            if w < 0:
                raise ValueError("negative edge")
            if d + w < dist.get(v, math.inf):
                dist[v] = d + w
                heapq.heappush(pq, (d + w, v))
    return dist


# --------------------------------------------------------------------------- dynamic programming

def max_profit_k_trades(prices: list[float], k: int) -> float:
    """At most k buy-then-sell round trips, one share, no overlap.
    State per j in 1..k: best cash after j-th buy / j-th sell. O(n*k) time, O(k) space."""
    if k <= 0 or len(prices) < 2:
        return 0.0
    if k >= len(prices) // 2:  # effectively unlimited: take every up-move
        return sum(max(0, b - a) for a, b in pairwise(prices))
    buy = [-math.inf] * (k + 1)
    sell = [0.0] * (k + 1)
    for p in prices:
        for j in range(1, k + 1):
            buy[j] = max(buy[j], sell[j - 1] - p)
            sell[j] = max(sell[j], buy[j] + p)
    return sell[k]


def max_profit_cooldown(prices: list[float], fee: float = 0.0) -> float:
    """Unlimited trades, must wait one day after selling, `fee` paid per sale.
    Three states: holding, just sold (cooldown), free to buy."""
    hold, sold, free = -math.inf, -math.inf, 0.0
    for p in prices:
        hold, sold, free = max(hold, free - p), hold + p - fee, max(free, sold)
    return max(0.0, sold, free)


def lis_length(nums: list[int]) -> int:
    """Longest strictly increasing subsequence. Patience sorting, O(n log n).
    tails[i] = smallest possible tail of an increasing run of length i+1."""
    tails: list[int] = []
    for x in nums:
        i = bisect_left(tails, x)
        if i == len(tails):
            tails.append(x)
        else:
            tails[i] = x
    return len(tails)


def count_compositions(n_parts: int, allowed: list[int], target: int) -> int:
    """Number of ordered sequences of exactly n_parts values from `allowed`
    (repeats ok) summing to target. dp over (parts used, sum). O(n * target * |allowed|).
    Values must be non-negative: the table only spans sums 0..target, which is only
    safe when partial sums can never go above target and come back down."""
    if n_parts < 0 or target < 0 or any(a < 0 for a in allowed):
        raise ValueError("n_parts, target and allowed values must be non-negative")
    dp = [0] * (target + 1)
    dp[0] = 1
    for _ in range(n_parts):
        new = [0] * (target + 1)
        for s, ways in enumerate(dp):
            if ways:
                for a in allowed:
                    if 0 <= s + a <= target:
                        new[s + a] += ways
        dp = new
    return dp[target]
