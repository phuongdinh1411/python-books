# Effective Python: learner guide

[All books](../README.md)

## The book in one minute

The book asks which everyday Python choices make code clearer and prevent subtle bugs. Its answer is a catalog of decisions, not a tutorial: idiomatic collection operations, explicit function contracts, simple object interfaces, the right concurrency model for the bottleneck, and disciplined testing. You do not need to read it in order.

For each item, learn four things: the trap, the preferred pattern, the reason, and the exception. Treat the recommendations as defaults that depend on context, not as rules of the language.

These summaries follow the 90 items of the second edition (2019, Python 3.8). The third edition (2024) reorganizes the book into 125 items, so item numbers do not match. Each chapter here ends with a "Since the book" section on later Python versions (up to 3.14) and with interview questions.

## For the WorldQuant interview

The [Senior Software Engineer posting](https://job-boards.greenhouse.io/worldquant/jobs/4672066006) asks for "mastery of at least one major programming language" including its internals, and lists as a nice-to-have "advanced knowledge of Python internals, concurrency (asyncio, threading, multiprocessing), performance profiling, packaging, and strong experience with frameworks such as FastAPI/Flask, SQLAlchemy, pytest, and mypy/type annotations". This book covers most of that list:

| Posting topic | Where |
|---|---|
| Python internals | Ch. 2 (cost of operations, how `dict` works), Ch. 3 (closures, decorators), Ch. 5 (MRO, `super()`), Ch. 6 (attribute lookup, descriptors) |
| Concurrency: asyncio, threading, multiprocessing | Ch. 7, including `TaskGroup`, bounded concurrency, how the GIL behaves, free-threaded builds, and start methods |
| Performance profiling | Ch. 8 (cProfile, py-spy, line_profiler, scalene, tracemalloc, memray) |
| Packaging | Ch. 10 (`pyproject.toml`, uv, lock files, src layout, stable APIs) |
| pytest | Ch. 9 (the unittest and pytest equivalents, mocks, autospec) |
| mypy and type annotations | Ch. 10 Item 90, then [Robust Python](../robust-python/README.md) Ch. 3 to 7 |

Study order before an interview: Ch. 7, 8, 2, 3, 6, 9, 10, then the rest. Answer every interview question aloud before opening the answer. The [Quant SWE course](../quant-swe-course/README.md) modules 04, 06, 10, and 12 go deeper on the same topics.

## Quick route (30 to 45 minutes)

1. [Ch. 1: Pythonic thinking](chapter-01-pythonic-thinking-summary.md): unpacking, `enumerate`, `zip`, and readability.
2. [Ch. 2: Lists and dictionaries](chapter-02-lists-and-dictionaries-summary.md): sorting, missing keys, ordering, and operation costs.
3. [Ch. 3: Functions](chapter-03-functions-summary.md): dynamic defaults, exceptions, and keyword-only options.
4. [Ch. 4: Comprehensions and generators](chapter-04-comprehensions-and-generators-summary.md): laziness and exhausted inputs.
5. [Ch. 9: Testing and debugging](chapter-09-testing-and-debugging-summary.md): make behavior observable and testable.

Read Ch. 7 for concurrency work and Ch. 8 for production robustness. Leave Ch. 6's class machinery until you need it.

## Chapter map

| Chapter and items | What to retain |
|---|---|
| [1, items 1-10: Pythonic thinking](chapter-01-pythonic-thinking-summary.md) | Prefer clear idioms to manual indexing and clever expressions |
| [2, items 11-18: Lists and dictionaries](chapter-02-lists-and-dictionaries-summary.md) | Use collection semantics deliberately: slice, sort, default, order |
| [3, items 19-26: Functions](chapter-03-functions-summary.md) | Named contracts, safe defaults, explicit argument modes, wrapper metadata |
| [4, items 27-36: Comprehensions and generators](chapter-04-comprehensions-and-generators-summary.md) | Keep expressions simple and handle single-pass inputs |
| [5, items 37-43: Classes and interfaces](chapter-05-classes-and-interfaces-summary.md) | Compose state and behavior; cooperate with Python protocols |
| [6, items 44-51: Metaclasses and attributes](chapter-06-metaclasses-and-attributes-summary.md) | Attributes first, then properties, then descriptors and hooks only as needed |
| [7, items 52-64: Concurrency and parallelism](chapter-07-concurrency-and-parallelism-summary.md) | Choose by I/O or CPU bottleneck and the concurrency you need |
| [8, items 65-74: Robustness and performance](chapter-08-robustness-and-performance-summary.md) | Cleanup, precision, profiling, and structures that fit the workload |
| [9, items 75-81: Testing and debugging](chapter-09-testing-and-debugging-summary.md) | Isolation, targeted mocks, debugging, and allocation tracing |
| [10, items 82-90: Collaboration](chapter-10-collaboration-summary.md) | Stable package APIs, documented contracts, controlled dependencies |

## Do not confuse

- A guideline vs. a guarantee: "prefer", "consider", and "avoid" describe trade-offs. `map` with a named function or a loop `else` can still be the right choice.
- `dict` vs. any mapping: insertion order is guaranteed for `dict` since 3.7, not for every custom mapping.
- `get` vs. default creation: `d.get(key, [])` does not store that list. Use `defaultdict` when a missing-key access should create state.
- Thread offloading vs. CPU parallelism: `run_in_executor(None, ...)` and `asyncio.to_thread` use threads. CPU-bound Python on a standard (GIL) build needs a process pool.
- The GIL vs. thread safety: the GIL serializes bytecode, not your read-modify-write sequences. You still need locks.

## Practice (10 to 20 minutes)

Build an API with an explicit keyword-only choice and a safe dynamic default:

```python
def record_visit(name, city, *, visits=None):
    if visits is None:
        visits = {}
    visits.setdefault(name, []).append(city)
    return visits

first = record_visit("Alice", "Paris")
second = record_visit("Bob", "Rome")
assert first == {"Alice": ["Paris"]}
assert second == {"Bob": ["Rome"]}  # no shared default state
record_visit("Alice", "Berlin", visits=first)
assert first["Alice"] == ["Paris", "Berlin"]
```

Replace the default with `{}` and explain why the isolation assertion fails. Then build a stateful version backed by `defaultdict(list)` and document whether callers may mutate the returned collection.

## Self-check

1. When is a default argument evaluated?
2. Why can a two-pass algorithm silently fail on a generator?
3. Does `bisect.insort` make list insertion O(log n)?
4. Why can a `finally` block introduce a new bug if acquisition failed?
5. Why does a coroutine that calls `requests.get()` slow down every other coroutine?

Answer cues: when the `def` runs; the first pass exhausts the input; the search is O(log n) but shifting elements is O(n); the resource may not exist, and the cleanup error can hide the original one; it blocks the event loop's only thread.

Next: [Robust Python](../robust-python/README.md) for larger-scale contracts, or [High Performance Python](../high-performance-python/README.md) when measurement shows a bottleneck.
