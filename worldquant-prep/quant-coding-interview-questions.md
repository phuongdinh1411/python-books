# Example Quant Coding Interview Questions (20)

Source: Quantt, [Quant Coding Interview Questions: 20 Real Examples 2026](https://www.quantt.co.uk/resources/quant-coding-interview-questions) (24 May 2026). Copied here as example coding questions for practice. The source attributes the questions to recent HRT, Jane Street, Citadel, Two Sigma, DRW, Jump, and XTX interviews. That claim comes from the source and has not been verified, and these are not known WorldQuant questions.

Companion set: [Python quant interview questions](python-quant-interview-questions.md).

## What quant coding interviews test

Quant coding interviews look like FAANG interviews but differ in three ways:

1. **Higher bar:** harder problems, solved cleaner and faster.
2. **Finance flavour:** order books, time series, and risk computations.
3. **Latency and memory matter:** O(n log n) is necessary but not sufficient if you allocate on the hot path.

Rounds optimise for correctness first, then complexity, then clarity. Boring, correct code you can explain beats a clever one-liner that hides a bug.

Common Python gotchas: mutable default arguments, float equality, and dict/set hashing semantics. Know why each one bites.

Quick check: what does `print(0.1 + 0.2 == 0.3)` print? (`False`, because of binary floating-point rounding. Compare with `math.isclose`.)

---

## Section 1: Data structures (1–7)

### 1. Stream median

Implement a class that supports `add(x)` and `median()` over a growing stream.

```python
import heapq

class StreamMedian:
    def __init__(self):
        self.lo = []  # max-heap (negated)
        self.hi = []  # min-heap

    def add(self, x):
        heapq.heappush(self.lo, -x)
        heapq.heappush(self.hi, -heapq.heappop(self.lo))
        if len(self.hi) > len(self.lo):
            heapq.heappush(self.lo, -heapq.heappop(self.hi))

    def median(self):
        if len(self.lo) > len(self.hi):
            return -self.lo[0]
        return (-self.lo[0] + self.hi[0]) / 2
```

Two heaps whose sizes differ by at most 1. Add: O(log n). Median: O(1).

### 2. LRU cache

Implement a least-recently-used cache with O(1) `get` and `put`.

**Approach:** a doubly linked list (most recent at the head) plus a hash map from key to list node. On `get`, move the node to the head. On `put` at capacity, evict the tail.

### 3. Order book

Implement an order book supporting `add(side, price, qty)`, `cancel(order_id)`, and `get_top_of_book()` in O(log N).

**Approach:** two sorted maps (e.g. `std::map` in C++), bids descending by price and asks ascending. Each price level is a doubly linked list of orders, which keeps time priority. A hash map from `order_id` to `(side, price, list_node)` gives O(1) cancel lookup.

### 4. Sliding window maximum

Given a stream of integers and a window size N, return the rolling maximum in O(n) total.

```python
from collections import deque

def rolling_max(arr, n):
    window = deque()
    out = []
    for i, x in enumerate(arr):
        while window and arr[window[-1]] <= x:
            window.pop()
        window.append(i)
        if window[0] <= i - n:
            window.popleft()
        if i >= n - 1:
            out.append(arr[window[0]])
    return out
```

Monotonic deque: each element is added and removed at most once.

### 5. Top-K elements from a stream

Given a stream of integers, return the K largest seen so far on demand.

**Approach:** keep a min-heap of size K. If a new element is larger than the heap minimum, pop and push. O(log K) per insert.

### 6. Concurrent hash map

Design a thread-safe hash map for mostly-read workloads.

**Approach:** a read-write lock per bucket, or a lock-free design (e.g. open addressing with atomic CAS). Bucket-level locking is simpler. Lock-free is faster under high contention but harder to debug.

### 7. Skip list

Why might a quant firm prefer a skip list over a balanced BST for an order book?

**Answer:** the implementation is simpler, concurrency is easier, and constant-factor performance is often comparable. Skip lists also support range queries naturally, which helps with queries like "all bids within X bp of best".

---

## Section 2: Algorithms (8–14)

### 8. Maximum subarray sum

Given an array of integers, return the maximum sum of any contiguous subarray.

**Answer:** Kadane's algorithm. Track the running max and the current sum, and reset the current sum to zero when it goes negative. O(n).

### 9. Two sum target (sorted)

Given a sorted array, return whether any two elements sum to a target.

**Answer:** two pointers, one at each end. Move the left pointer right when the sum is too small and the right pointer left when it is too large. O(n).

### 10. Find a duplicate in O(1) space

Given an array of N integers in the range [1, N-1], find any duplicate without modifying the array.

**Answer:** Floyd's tortoise-and-hare cycle detection. Treat the array as a function where index i maps to `arr[i]`. The duplicate creates a cycle, and the cycle entry is the duplicate.

### 11. Median of two sorted arrays

Given two sorted arrays of total length n+m, find the median in O(log(min(n, m))).

**Answer:** binary search on the partition point, with careful edge cases. The idea is easy and the implementation is hard, so practise writing it.

### 12. Merge K sorted lists

Given K sorted lists with N total elements, merge them in O(N log K).

**Answer:** a min-heap holding one head from each list. Pop the smallest, then push the next element from the same list.

### 13. Merge intervals

Given a list of intervals, merge the overlapping ones.

**Approach:** sort by start. Walk the list. If the current interval overlaps the last one in the result, extend it; otherwise append. O(n log n).

### 14. Longest increasing subsequence

Find the length of the longest strictly increasing subsequence in O(n log n).

**Answer:** patience sorting. Keep an array of the smallest tail value for an increasing subsequence of each length. For each element, binary search for the first tail >= it and replace that tail (or append).

---

## Section 3: Concurrency and low latency (15–20)

### 15. Producer-consumer queue

Implement a thread-safe single-producer single-consumer ring buffer.

**Approach:** atomic head and tail indices. The producer stores head with release semantics and the consumer loads head with acquire semantics. That release-acquire pair guarantees the consumer sees the data the producer wrote before publishing.

```cpp
template <typename T, size_t N>
class SPSCQueue {
    std::atomic<size_t> head{0};
    std::atomic<size_t> tail{0};
    T buffer[N];

public:
    bool push(const T& item) {
        size_t h = head.load(std::memory_order_relaxed);
        size_t next = (h + 1) % N;
        if (next == tail.load(std::memory_order_acquire)) return false;
        buffer[h] = item;
        head.store(next, std::memory_order_release);
        return true;
    }

    bool pop(T& item) {
        size_t t = tail.load(std::memory_order_relaxed);
        if (t == head.load(std::memory_order_acquire)) return false;
        item = buffer[t];
        tail.store((t + 1) % N, std::memory_order_release);
        return true;
    }
};
```

### 16. False sharing

Two threads each increment their own counter, and the counters share a cache line. What goes wrong, and how do you fix it?

**Answer:** cache-line ping-pong. Each write invalidates the other core's copy and forces a fetch, which can make the loop 10–100x slower. Fix it by padding the counters onto separate cache lines (usually 64 bytes) or using `alignas(64)`.

### 17. Memory ordering

Explain `memory_order_relaxed`, `memory_order_acquire`, `memory_order_release`, and `memory_order_seq_cst`.

**Answer:**
- **Relaxed:** atomicity only, no ordering.
- **Acquire:** later reads and writes cannot move before the load.
- **Release:** earlier reads and writes cannot move after the store.
- **Seq_cst:** a single total order across all seq_cst atomic operations.

Use the weakest ordering that is correct.

### 18. Cache-friendly traversal

You can traverse an N×N matrix by rows or by columns. Which is faster, and why?

**Answer:** with row-major storage, row traversal. Sequential access is cache-friendly, while column traversal jumps N elements per access and misses cache. The gap can be 5–10x for large matrices.

### 19. Branch prediction

A tight loop has an `if` that is true less than 1% of the time. How do you optimise it?

**Answer:** mark the branch `[[unlikely]]` (C++20) or use `__builtin_expect` (GCC/Clang) so the compiler lays out the common path first, or restructure the code to remove the branch. Modern CPUs already predict well, so profile first.

### 20. Memory pool

Why might a low-latency system use a custom memory pool instead of `malloc`?

**Answer:**
1. **Consistent latency:** `malloc` has unpredictable tail latency from fragmentation, system calls, and lock contention.
2. **Cache locality:** pooled objects can sit next to each other in memory.
3. **No global synchronisation:** a thread-local pool avoids contention with other threads.

---

## How to use these for this prep

- For a Python/data-platform role, focus on 1–14. Write out the "approach only" answers (2, 3, 5, 8–14) as working Python with tests.
- Questions 15–20 are essential for C++ low-latency tracks (HRT, Jump, Radix). Here, treat them as concurrency and hardware fundamentals. Be able to explain false sharing, memory ordering, and cache locality, and how they relate to the GIL, `multiprocessing`, and NumPy memory layout.
- Related local material: [Week 5 coding patterns](week-05-coding.md) (order book), [first-round coding track](first-round-coding.md), [quant-research coding](quant-research-coding.md), and [rapid-fire fundamentals](rapid-fire-fundamentals.md).
