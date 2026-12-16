# Chapter 8: Robustness and performance

## Core idea
Once a program is correct, the next work is keeping it correct under failures and making it fast enough. This chapter covers exception blocks and context managers for cleanup, time zones, serialization, exact decimal arithmetic, profiling, and the standard-library structures (`deque`, `bisect`, `heapq`, `memoryview`) that fix common performance problems.

## Items summary

### Item 65: Take advantage of each block in `try/except/else/finally`
Each block has a distinct, non-overlapping purpose:

| Block | When it runs | Use for |
|---|---|---|
| `try` | Always | Code that might raise |
| `except` | On exception | Handle specific errors |
| `else` | Only if no exception was raised | Code that should run only on success |
| `finally` | Always, even after exception/return | Cleanup (close files, release locks) |

```python
def read_config(path):
    try:
        handle = open(path, encoding="utf-8")
    except FileNotFoundError:
        return default_config()
    else:
        try:
            data = handle.read()  # runs only if open succeeded
            return parse(data)
        finally:
            handle.close()  # close only after successful acquisition
```
The `else` block is often overlooked but important: it prevents accidentally catching exceptions thrown by the *success* path code.

### Item 66: Consider `contextlib` and `with` statements for reusable `try/finally` behavior
- The `with` statement encapsulates `try/finally` for resource management
- Make your own context managers with `contextlib.contextmanager`:
  ```python
  from contextlib import contextmanager

  @contextmanager
  def managed_resource():
      resource = acquire()
      try:
          yield resource
      finally:
          release(resource)

  with managed_resource() as r:
      use(r)
  ```
- Cleaner than subclassing `contextlib.AbstractContextManager`
- Also use `contextlib.ExitStack` to manage a variable number of context managers

### Item 67: Use `datetime` instead of `time` for local clocks
- `time.localtime()` and `time.mktime()` depend on the OS timezone and have many edge cases
- `datetime` with explicit time zones is reliable. The book uses `pytz`; since Python 3.9 the standard library's `zoneinfo` does the job and avoids pytz's `localize()` pitfalls:
  ```python
  from datetime import datetime, UTC          # datetime.UTC: Python 3.11+
  from zoneinfo import ZoneInfo

  dt = datetime(2023, 6, 15, 16, 0, tzinfo=UTC)
  dt.astimezone(ZoneInfo("America/New_York"))   # 2023-06-15 12:00:00-04:00
  ```
  Use IANA names such as `America/New_York`; aliases such as `US/Eastern` still work but are deprecated
- Always work in UTC internally; convert to local time only for display

### Item 68: Make `pickle` reliable with `copyreg`
- `pickle` serializes Python objects but is fragile across code changes (class renames, field removals)
- Use `copyreg.pickle()` to register custom pickling functions:
  ```python
  import copyreg

  def pickle_game_state(state):
      kwargs = state.__dict__
      kwargs.setdefault("version", 2)  # add versioning
      return unpickle_game_state, (kwargs,)

  copyreg.pickle(GameState, pickle_game_state)
  ```
- Add version fields to pickle representations to handle schema evolution
- Security: never unpickle untrusted data: loading a pickle can execute arbitrary code. Versioning does not make it safe.
- Consider alternatives (JSON, protobuf, msgpack) for cross-language or long-term storage

### Item 69: Use `decimal` when precision is paramount
- Floating-point arithmetic has rounding errors: `0.1 + 0.2 != 0.3`
- `decimal.Decimal` provides exact decimal arithmetic:
  ```python
  from decimal import Decimal, ROUND_UP

  rate = Decimal("0.05")
  seconds = Decimal("5.5")
  cost = rate * seconds
  cost = cost.quantize(Decimal("0.01"), rounding=ROUND_UP)
  ```
- Use `Decimal` where results must match decimal rules exactly: money, fees, taxes, and anything reconciled against a ledger. Scientific and statistical code uses binary floats (and NumPy), where speed matters more and errors are handled numerically
- Initialize from strings, not floats: `Decimal("0.1")` not `Decimal(0.1)`

### Item 70: Profile before optimizing
- Never guess where the bottleneck is: always measure first
- Use `cProfile` for accurate profiling:
  ```python
  import cProfile
  profiler = cProfile.Profile()
  profiler.runcall(my_function, *args)
  profiler.print_stats(sort="cumulative")
  ```
- Or from the command line: `python -m cProfile -s cumtime my_script.py`
- `cumtime` includes time spent in everything a function calls, so it shows which call path is expensive; `tottime` is time inside the function itself, so it shows where the work actually happens. Read both
- Profile realistic workloads, not microbenchmarks, to get actionable data

### Item 71: Prefer `deque` for producer-consumer queues
- `list.pop(0)` is O(n): shifts every remaining element
- `collections.deque` provides O(1) `append` and `popleft`:
  ```python
  from collections import deque
  q = deque()
  q.append(item)    # O(1)
  item = q.popleft()  # O(1)
  ```
- Use `deque` for local FIFO operations; use `queue.Queue` for threaded coordination and `asyncio.Queue` for coroutine coordination

### Item 72: Consider searching sorted sequences with `bisect`
- `in` on a list is O(n); `bisect` uses binary search for O(log n) on sorted lists:
  ```python
  import bisect
  index = bisect.bisect_left(sorted_list, target)
  ```
- `bisect_left` / `bisect_right` find insertion points
- `insort` finds the position in O(log n), but inserting into a list still costs O(n) because elements shift
- Only use when data is already sorted and random access by index is needed

### Item 73: Know how to use `heapq` for priority queues
- A priority queue always returns the smallest (or highest-priority) item first
- `heapq` provides an efficient min-heap in O(log n) push/pop:
  ```python
  import heapq

  heap = []
  heapq.heappush(heap, (priority, item))
  priority, item = heapq.heappop(heap)
  ```
- For a max-heap, negate priorities: `heappush(heap, (-priority, item))`
- Key operations: `heappush`, `heappop`, `heapify` (O(n) to turn a list into a heap), `nlargest`, `nsmallest`

### Item 74: Consider `memoryview` and `bytearray` for zero-copy interactions with `bytes`
- `bytes` is immutable: any slice creates a new copy (expensive for large data)
- `memoryview` provides a zero-copy view into a buffer:
  ```python
  data = b"Hello World" * 1_000_000
  view = memoryview(data)
  chunk = view[1000:2000]  # no copy made
  ```
- `bytearray` is a mutable bytes buffer: combine with `memoryview` for efficient in-place editing
- Use for: network protocol parsing, video/audio processing, large binary data pipelines
- Reduces memory allocations and copies in high-throughput I/O code

## Key takeaways
- Use `else` in `try/except` to separate success-path code from error handling
- Use `@contextmanager` for clean resource management
- Store and compute in UTC; convert with `zoneinfo` for display or for exchange-local dates
- Use `Decimal` for money that must reconcile exactly; floats are fine for research and statistics
- Profile before optimizing: always measure, never guess
- Use `deque` for FIFO queues, `heapq` for priority queues, `bisect` for sorted search
- Use `memoryview` for zero-copy slicing of large binary data

## Since the book: profiling tools

`cProfile` adds overhead to every function call and cannot attach to a running process. Other tools fill the gaps:

| Tool | What it does | When to use it |
|---|---|---|
| `python -m cProfile -o out.prof` with `snakeviz` | Deterministic call profile with a browser view | A script or test you can rerun |
| `py-spy top --pid N`, `py-spy record -o flame.svg --pid N` | Sampling profiler; attaches to a running process without code changes | A slow production worker or a hung job (`py-spy dump` prints every thread's stack) |
| `line_profiler` (`@profile`, `kernprof -l`) | Time per line | You know the function, not the line |
| `scalene` | CPU, memory, and time split between Python and native code | Deciding whether vectorizing will help |
| `timeit` | Microbenchmark of a snippet | Comparing two small implementations |
| `tracemalloc`, `memray` | Memory allocations by line | Memory growth (see Item 81) |

Python 3.12 added `sys.monitoring`, a lower-overhead hook API that newer profilers and coverage tools use.

## Interview questions

1. A batch job became twice as slow after a release. How do you find out why?
   <details><summary>Answer</summary>

   Reproduce with the same input on both versions and time the stages to locate the slow one. Then profile that stage: `cProfile` or `py-spy` for CPU, and check whether the time is CPU at all, since waits on I/O or a database do not show up as Python CPU. Compare profiles between versions, look at what changed in the diff for that path, and confirm the fix with the same measurement.

   </details>

2. Why `Decimal("0.1")` and not `Decimal(0.1)`?
   <details><summary>Answer</summary>

   `0.1` as a float is already the nearest binary approximation, 0.1000000000000000055511151231257827..., and `Decimal(0.1)` preserves that exact value. Constructing from the string gives exactly one tenth.

   </details>

3. When should you use `heapq`, `bisect`, and `deque`?
   <details><summary>Answer</summary>

   `heapq` when you repeatedly need the smallest item from a changing collection (a priority queue, merging k sorted streams, top-k). `bisect` when you search a sorted list that rarely changes. `deque` when you add and remove at both ends (a FIFO queue or a sliding window); `list.pop(0)` is O(n).

   </details>
