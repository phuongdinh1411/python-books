# Quant Coding Interview Question Bank (20)

[Guide index](guide.md) · [Python question bank](python-quant-interview-questions.md) · [Week 5 reference solutions](week-05-coding.md) · [First-round track](first-round-coding.md)

Twenty questions of the kind that public prep sites and candidate reports list for quant-developer coding rounds. The topics are standard (stream median, LRU, order book, monotonic deque, memory ordering, and so on); the wording, answers and code here are original to this repository. None of them is a known question from any particular firm.

Where a tested implementation exists locally, the answer links to it. Prefer that code over the short sketches here.

## How these rounds are scored

Interviewers at trading firms usually rank, in this order:

1. **Correct on the edge cases they name** (empty input, ties, duplicates, unknown ids). State the contract before coding.
2. **The right complexity, explained.** Say the invariant that makes it work, not just the big-O.
3. **Code someone else could maintain.** Short functions, clear names, no clever one-liners.
4. **Awareness of the machine** for latency roles: allocations, cache behaviour, copies.

Warm-up: `0.1 + 0.2 == 0.3` is `False` in binary floating point. Compare floats with a tolerance (`math.isclose`), and represent prices as integer ticks so the question never arises.

---

## Section 1: Data structures (1–7)

### 1. Median of a growing stream

Support `add(x)` and `median()`.

**Answer:** two heaps. `lower` is a max-heap (store negated values) holding the smaller half, `upper` a min-heap holding the larger half. Invariant: every value in `lower` ≤ every value in `upper`, and `len(lower)` is `len(upper)` or one more. Add is O(log n): push to one side, move the top across if the ordering breaks, then rebalance sizes. Median is O(1): the top of `lower`, or the average of both tops.

Follow-ups: an empty stream must raise rather than return 0; averaging two huge ints should use `Fraction` or integer arithmetic if exactness matters; a *sliding* median needs deletion (lazy-deletion heaps, or a sorted list). Tested versions: [Week 5 running median](week-05-coding.md#2-running-median-two-heaps) and `RollingMedian` in [`ch06_quant.py`](../../tradermath/chapters/06-quant-python/ch06_quant.py).

### 2. LRU cache with O(1) operations

**Answer:** a hash map from key to node, plus a doubly linked list ordered by recency (sentinel head and tail nodes remove the empty-list special cases). `get` moves the node to the front; `put` updates or inserts at the front and, when over capacity, evicts the node before the tail sentinel. In Python, `collections.OrderedDict` with `move_to_end` and `popitem(last=False)` is the idiomatic version; be ready to write the linked list when asked not to use it.

Follow-ups: TTL expiry, per-entry size limits instead of a count, and thread safety (one lock around the whole operation; the map and list must change together). Tested version: [`ch03_structures.py`](../../tradermath/chapters/03-data-structures/ch03_structures.py).

### 3. Limit order book

Support `add(order_id, side, price, qty)`, `cancel(order_id)` and best bid/ask.

**Answer:** per side, a map from price to a FIFO queue of orders, an ordered structure over prices for the best level, and one dict from `order_id` to the order (which records its side and price) for O(1) cancel lookup. In C++ the ordered structure is `std::map` (or a tick-indexed array); in Python, a heap with lazy deletion or `sortedcontainers.SortedDict`.

Say the invariant: every live order is in exactly one level and in the id index; no level is empty; the book is never crossed after matching. If you use a lazy-deletion heap, push each price at most once (track which prices are already in the heap), or level churn behind the best price grows the heap without bound. Tested version with matching, IOC/FOK and amend: [Chapter 7 order book](../../tradermath/chapters/07-order-books/README.md).

### 4. Rolling maximum over a fixed window

Return the maximum of every window of size `k` in O(n) total.

**Answer:** a monotonic deque of *indices* whose values decrease from front to back. For each new index: pop from the back while the back's value is ≤ the new value (those can never be the maximum again), append the new index, pop the front if it has left the window, and emit the front's value once the first window is full. Each index is pushed and popped at most once.

```python
from collections import deque

def window_max(values: list[int], k: int) -> list[int]:
    if k <= 0:
        raise ValueError("k must be positive")
    candidates: deque[int] = deque()  # indices; values decreasing front to back
    out: list[int] = []
    for i, v in enumerate(values):
        while candidates and values[candidates[-1]] <= v:
            candidates.pop()
        candidates.append(i)
        if candidates[0] == i - k:
            candidates.popleft()
        if i >= k - 1:
            out.append(values[candidates[0]])
    return out
```

Expire by index, never by value: repeated values would otherwise evict the wrong element. Minimum is the mirror image ([exercise 3](coding-exercises.md#3-sliding-window-minimum)).

### 5. K largest values from a stream

**Answer:** a min-heap capped at size `k`. Push while it has fewer than `k` items; afterwards replace the top only when the new value is larger (`heapq.heappushpop`). O(log k) per value and O(k) memory; reading the result sorted costs O(k log k). For one-off batches, `heapq.nlargest(k, data)` does the same.

### 6. Thread-safe map for a read-heavy workload

**Answer:** start with the simplest correct thing: one lock, measured. If contention shows up, stripe locks across buckets (lock = `locks[hash(key) % n]`) so unrelated keys don't serialize. For read-mostly data, a reader-writer lock or copy-on-write (readers grab an immutable snapshot reference; writers build a new map and swap the reference) removes reader blocking entirely. Lock-free open addressing with CAS is the last resort: fastest under heavy contention, hardest to get right (resizing and deletion are the hard parts).

In Python, individual `dict` operations are atomic on the default build, but a check-then-act (`if k not in d: d[k] = ...`) is not, and free-threaded builds change the details. Lock around the invariant, not the call.

### 7. Skip list versus balanced tree for price levels

**Answer:** both give O(log n) search, insert and delete, plus ordered iteration for "all levels within X ticks of the best". A skip list is shorter to write, its expected balance comes from randomization rather than rotations, and lock-free concurrent versions are well known (Java's `ConcurrentSkipListMap`). Trees have tighter worst cases. In practice many low-latency books use neither: prices cluster near the touch, so a tick-indexed array with a best-index pointer is O(1) and cache-friendly.

---

## Section 2: Algorithms (8–14)

### 8. Maximum contiguous subarray sum

**Answer:** Kadane. Keep `best_ending_here = max(x, best_ending_here + x)` and the running maximum of that. O(n) time, O(1) space. Decide the all-negative contract up front: the classic version returns the largest single element; "empty subarray allowed" returns 0. Variants (circular arrays, at most one deletion, length limits) are in [max-subarray variants](../../tradermath/guides/max-subarray-variants.md), each checked against brute force.

### 9. Pair with a target sum in a sorted array

**Answer:** two pointers from both ends; move the left one up if the sum is too small and the right one down if it is too large. O(n), O(1) space. Unsorted input: a set of values seen so far, O(n) time and space. Ask whether the same element may be used twice and whether you need indices or values.

### 10. Find a duplicate without extra space or modification

Values are in `[1, n]` and the array has `n + 1` entries.

**Answer:** treat `i -> a[i]` as a linked list; the duplicate value is where two indices point to the same node, so it is the entry of a cycle. Floyd's algorithm: move a slow pointer one step and a fast pointer two steps until they meet, then restart one pointer from index 0 and move both one step at a time; they meet at the duplicate. O(n) time, O(1) space. Alternative: binary search on the value range, counting elements ≤ mid (O(n log n)).

### 11. Median of two sorted arrays in O(log min(m, n))

**Answer:** binary search a cut `i` in the shorter array and set `j = (m + n + 1) // 2 - i` in the other, so the left halves hold half the elements. The cut is right when `A[i-1] ≤ B[j]` and `B[j-1] ≤ A[i]` (use −∞/+∞ past the ends). The median is the max of the left maxima (odd total) or the average of that and the min of the right minima. The idea is short; the off-by-one cases are the test, so practise it with a brute-force checker.

### 12. Merge k sorted lists

**Answer:** a min-heap of `(value, list_index, position)` holding one head per list; pop the smallest, emit it, push that list's next element. O(N log k) for N total elements. The list index in the tuple breaks ties so the heap never compares payloads. Python: `heapq.merge(*lists)` is the lazy library version.

### 13. Merge overlapping intervals

**Answer:** sort by start, then walk: if the next interval starts at or before the current end, extend the end with `max`; otherwise emit and start a new one. O(n log n). State whether touching intervals (`[1, 2]` and `[2, 3]`) merge; for half-open intervals they usually don't.

### 14. Longest strictly increasing subsequence in O(n log n)

**Answer:** keep `tails[L]` = the smallest possible last value of an increasing subsequence of length `L + 1`; it is always sorted. For each value, `bisect_left(tails, v)` finds the first tail ≥ v: replace it, or append if none. The answer is `len(tails)`. For non-decreasing subsequences use `bisect_right`. Recovering the sequence itself needs a parent index per element.

---

## Section 3: Concurrency and low latency (15–20)

These come up most in C++ low-latency loops. For Python roles, know the ideas well enough to explain them and to connect them to the GIL, process pools and NumPy memory layout.

### 15. Single-producer single-consumer ring buffer

**Answer:** a fixed array plus two indices. Only the producer writes `head`; only the consumer writes `tail`. The producer writes the slot and then publishes `head` with a *release* store; the consumer reads `head` with an *acquire* load before reading the slot. That pair makes the slot's contents visible before the index that announces them. One slot stays empty so that `head == tail` means empty and `next(head) == tail` means full.

```cpp
template <class T, std::size_t N>  // N must be a power of two
class Spsc {
    static_assert((N & (N - 1)) == 0);
    alignas(64) std::atomic<std::size_t> head_{0};  // written by the producer only
    alignas(64) std::atomic<std::size_t> tail_{0};  // written by the consumer only
    T slots_[N];
public:
    bool try_push(const T& v) {
        auto h = head_.load(std::memory_order_relaxed);   // our own index
        auto next = (h + 1) & (N - 1);
        if (next == tail_.load(std::memory_order_acquire)) return false;  // full
        slots_[h] = v;
        head_.store(next, std::memory_order_release);     // publish the slot
        return true;
    }
    bool try_pop(T& out) {
        auto t = tail_.load(std::memory_order_relaxed);
        if (t == head_.load(std::memory_order_acquire)) return false;     // empty
        out = slots_[t];
        tail_.store((t + 1) & (N - 1), std::memory_order_release);        // free the slot
        return true;
    }
};
```

Follow-ups: the `alignas(64)` keeps the two indices on separate cache lines (question 16); production versions also cache the other side's index locally to avoid reading a shared line on every call. A Python model with backpressure: [`p05_ring_buffer_backpressure.py`](../algomonster-quant-course/m04_threads/p05_ring_buffer_backpressure.py).

### 16. False sharing

**Answer:** two cores write different variables that happen to share one 64-byte cache line. Each write invalidates the other core's copy (MESI), so the line bounces between cores and the "independent" counters run many times slower than they should. Fix: pad or align each hot variable to its own line (`alignas(64)`, or `std::hardware_destructive_interference_size`), or keep per-thread counters and combine them at the end. Simulation: [`p03_false_sharing_finder.py`](../algomonster-quant-course/m05_machine/p03_false_sharing_finder.py).

### 17. C++ memory orders

**Answer:**
- **relaxed:** the operation is atomic, but it orders nothing else. Fine for a statistics counter.
- **acquire** (on a load): later reads and writes in this thread can't move before it.
- **release** (on a store): earlier reads and writes in this thread can't move after it. A release store that an acquire load reads from creates a happens-before edge.
- **seq_cst** (the default): acquire/release plus one global order over all seq_cst operations. Easiest to reason about, and on x86 the cost is mostly on stores.

Use the weakest order you can justify, and justify it in a comment. Interleaving models: [`l04_atomics_memory_order_intro.py`](../algomonster-quant-course/m04_threads/l04_atomics_memory_order_intro.py).

### 18. Row versus column traversal

**Answer:** C, C++ and NumPy's default layout are row-major, so walking a row reads consecutive addresses: each cache line serves several elements and the hardware prefetcher keeps up. Walking a column jumps a whole row per step, touching a new line (and eventually a new page) each time. The gap grows once the matrix no longer fits in cache. In NumPy, check `arr.flags` and `arr.strides`, and reduce along the contiguous axis.

### 19. A branch that is almost never taken

**Answer:** first measure; modern predictors already handle a 99%-one-way branch well, so the branch itself is rarely the cost. If profiling says otherwise: move the rare path out of line (`[[unlikely]]` in C++20, `__builtin_expect` on GCC/Clang, or a separate cold function) so the hot path stays compact in the instruction cache, or batch the rare checks. Branch-free rewrites help when the branch is *unpredictable*, not when it is rare.

### 20. Why a memory pool instead of `malloc` on the hot path

**Answer:**
1. **Predictable latency.** A general allocator can take locks, search free lists, or call into the kernel (`mmap`, page faults), which shows up as tail latency. A pool of fixed-size blocks allocates by popping a free list.
2. **Locality.** Objects from one pool sit together, so iterating them touches fewer cache lines.
3. **No sharing.** A per-thread pool avoids cross-thread synchronization.

Trade-offs: memory is reserved up front, a fixed block size wastes space for mixed sizes, and use-after-free bugs get harder to spot. Python model: [`p06_pool_allocator.py`](../algomonster-quant-course/m03_data_structures/p06_pool_allocator.py).

---

## How to use this bank

- **Python or data-platform role:** questions 1–14 matter most. Write the answer-only ones as working Python with a brute-force test before you check the linked reference.
- **Low-latency role:** add 15–20 and be able to write question 15 from memory.
- Related local material: [Week 5 coding patterns](week-05-coding.md), [first-round coding track](first-round-coding.md), [quant-research coding](quant-research-coding.md), and [rapid-fire fundamentals](rapid-fire-fundamentals.md).
