# Python quant interview question bank (20)

[Guide index](guide.md) · [Coding question bank](quant-coding-interview-questions.md) · [pandas/NumPy drills](pandas-numpy-drills.md) · [Week 2 Python performance](week-02-python-performance.md)

Twenty Python-depth questions of the kind that public prep sites and candidate reports list for quant research and quant-developer roles: language semantics, NumPy and pandas internals, and concurrency/performance. The topics are standard; the wording and answers are original to this repository and written against Python 3.12+, NumPy 2.5 and pandas 3.1 (see the [version matrix](guide.md#environment-and-version-matrix)). None of them is a known question from any particular firm.

Every claim here is cheap to check. Run it (`timeit`, `np.shares_memory`, `sys.getsizeof`, `df.memory_usage(deep=True)`) rather than memorizing it.

## What separates answers

- Semantics count for more than trivia. "Tuples are immutable" is only the start; a full answer covers hashability, intent, and what immutability does *not* protect (a tuple holding a list).
- Most NumPy/pandas questions are about memory: views versus copies, dtypes, contiguity, and when a temporary array is allocated.
- Concurrency questions ask you to choose a primitive: threads, processes, asyncio, or native code that releases the GIL, and what changes on free-threaded builds.

## Section 1: Language (1–7)

### 1. list or tuple?

**Answer:** a list is a mutable sequence; a tuple is immutable. Consequences: a tuple is hashable when all its elements are, so it can be a dict key or set member; it's slightly smaller and cheap to create; and it signals "fixed record" to the reader (`(symbol, price, qty)`), while a list signals "collection that grows". Immutability is shallow: `t = ([],)` can't be rebound element-wise, but `t[0].append(1)` works, and `hash(t)` then raises `TypeError`. For named records, prefer `NamedTuple` or a frozen `dataclass`.

### 2. A mutable default argument

```python
def append_to(x, acc=[]):
    acc.append(x)
    return acc
```

What do `append_to(1)` and then `append_to(2)` return?

**Answer:** `[1]` and then `[1, 2]`: defaults are evaluated once, when `def` runs, so every call that omits `acc` shares one list (it lives in `append_to.__defaults__`). Use `acc=None` and create the list inside. The same trap applies to `dict`, `set` and any mutable object, including dataclass fields, which is why `dataclasses.field(default_factory=list)` exists.

### 3. Comprehension or `map`?

**Answer:** `[x * x for x in xs]` is usually faster than `list(map(lambda x: x * x, xs))`, because the lambda costs a Python function call per element while the comprehension evaluates the expression inline (and since 3.12 comprehensions are inlined into the enclosing function, PEP 709). With a built-in callable and no lambda, `map(int, strings)` is about even or slightly faster. If the difference matters, the loop belongs in NumPy or compiled code anyway. Measure with `timeit` on your interpreter.

### 4. How CPython frees memory

**Answer:** reference counting frees most objects the moment their count hits zero. Objects that refer to each other (parent/child links, a closure referencing itself, exception tracebacks) keep each other's counts positive after the program drops them; the cyclic garbage collector finds and frees those unreachable groups. Collection passes cost time proportional to the tracked objects they examine, so programs that allocate many container objects can see pauses; `gc.freeze()` after start-up, fewer cycles (weak references, `__slots__`) or tuning thresholds are the usual remedies. Freed memory often stays in the allocator, so RSS need not fall.

### 5. A timing decorator

```python
import functools
import time

def timed(fn):
    @functools.wraps(fn)  # keep __name__, __doc__, __wrapped__
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        try:
            return fn(*args, **kwargs)
        finally:
            print(f"{fn.__qualname__}: {time.perf_counter() - start:.6f}s")
    return wrapper
```

**Points to make:** `perf_counter`, not `time.time` (monotonic, high resolution); `try`/`finally` so failures are timed too; `functools.wraps` for introspection and stacking. In production, record to a metric or logger instead of printing. A decorator with arguments adds one more level (`def timed(label): def decorate(fn): ...`). For `async def` functions, the wrapper must itself be `async` and `await` the call.

### 6. A context manager that restores state

**Answer:** use `contextlib.contextmanager` with `try`/`finally` around the `yield`, so the old state is restored even when the body raises:

```python
import os
from contextlib import contextmanager

@contextmanager
def working_directory(path):
    previous = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(previous)
```

Python 3.11+ ships this as `contextlib.chdir`. The working directory is process-wide state, so neither version is safe when other threads depend on it. A class-based manager (`__enter__`/`__exit__`) can inspect or suppress the exception through `__exit__`'s arguments; returning a true value suppresses it.

### 7. `*args` and `**kwargs`

**Answer:** in a definition, `*args` gathers extra positional arguments into a tuple and `**kwargs` gathers extra keyword arguments into a dict; at a call site, `*` and `**` unpack them again. Together they let wrappers forward any signature. Related syntax worth knowing: a bare `*` makes the following parameters keyword-only (`def order(*, qty, price)`), and `/` makes the preceding ones positional-only. Use them to keep public APIs unambiguous.

## Section 2: NumPy and pandas (8–14)

### 8. Why NumPy arithmetic beats a Python loop

**Answer:** a Python loop pays interpreter dispatch, a type check and a boxed object per element. A NumPy ufunc runs one compiled loop over a contiguous buffer of raw `float64`/`int64` values: no per-element objects, good cache and prefetcher behaviour, and SIMD where the CPU supports it. The win shrinks or disappears when the array is tiny (call overhead dominates), when the data is `object` dtype, or when chained expressions allocate many large temporaries (use `out=` or in-place operators, or `numexpr`).

### 9. Broadcasting

`a.shape == (3, 1)` and `b.shape == (1, 4)`. What is `(a + b).shape`?

**Answer:** `(3, 4)`. Align shapes from the right; two dimensions are compatible if they're equal or one of them is 1, and a missing leading dimension counts as 1. Size-1 dimensions are repeated with stride 0, so the inputs aren't copied, but the result is a new full-size array. The common bug is the silent one: a `(n,)` array minus an `(n, 1)` array gives an `(n, n)` matrix, not an error.

### 10. View or copy?

**Answer (NumPy):** basic slicing (`a[2:5]`, `a[:, 0]`) returns a view sharing memory, so writes through it change `a`. Fancy indexing (`a[[2, 3, 4]]`) and boolean masks (`a[a > 0]`) return copies. `np.shares_memory(a, b)` settles it; `.copy()` makes independence explicit. A small view keeps the whole parent buffer alive.

**Answer (pandas 3):** Copy-on-Write is the only mode. Every object derived from another (a column, a slice, a filtered frame) *behaves* as a copy; data is shared lazily and copied on the first write. Chained assignment such as `df[df.x > 0]["y"] = 1` never modifies `df`, and `SettingWithCopyWarning` no longer exists. Write `df.loc[df.x > 0, "y"] = 1`.

### 11. `.loc`, `.iloc` and `[]`

**Answer:** `.loc` selects by label (slices include the end label); `.iloc` selects by integer position (slices exclude the end, like Python). Plain `[]` is overloaded: a string or list of strings selects columns, a slice or boolean mask selects rows. Use `.loc`/`.iloc` in code that others read, especially with an integer index, where label and position are easy to confuse.

### 12. Vectorize a loop

```python
notional = []
for i in range(len(prices)):
    notional.append(prices[i] * qty[i] / 100)
```

**Answer:** `notional = prices * qty / 100` on NumPy arrays (or Series aligned on the same index). Points to make: check the dtypes first (an `object` array makes the vectorized version slow as well); integer inputs multiply in `int64` and can overflow silently before the division; and in pandas, arithmetic aligns on the index, so two Series with different indexes produce NaNs rather than an error. Expect one to two orders of magnitude speed-up on large arrays; measure it.

### 13. Memory of a mixed-dtype DataFrame

1M rows: 5 `float64` columns and 5 string columns.

**Answer:** the float columns hold 8 bytes per value (40 MB together), stored in contiguous NumPy blocks, typically one consolidated 2-D block per dtype. In pandas 3, string columns default to the dedicated `str` dtype, backed by PyArrow when it is installed: one contiguous buffer of characters plus offsets, far smaller and faster than the old `object` dtype, which held a pointer per value to a separate Python `str` object (~50+ bytes each). Low-cardinality strings (symbols, venues) are smaller still as `category`. Always check with `df.memory_usage(deep=True)`; without `deep=True`, object columns report only their pointers.

### 14. A slow `groupby` on 100M rows

**Answer:** measure first, then, in rough order of payoff:
1. **Key dtype:** `category` (or integer codes) instead of strings, with `observed=True` so unused categories don't appear.
2. **Do less:** select only the needed columns before grouping; `sort=False` if output order doesn't matter; compute several aggregations in one `.agg(...)` call; avoid `apply` with a Python function, which runs per group.
3. **Engine:** Polars or DuckDB run multi-threaded, columnar group-bys and are often much faster at this size; out-of-core engines help when the data doesn't fit in memory.
4. **Don't recompute:** cache or materialize aggregates that are queried repeatedly.

## Section 3: Concurrency and performance (15–20)

### 15. The GIL

**Answer:** on the default CPython build, the global interpreter lock lets only one thread execute Python bytecode at a time. Threads still help I/O-bound work and native code that releases the GIL (many NumPy operations, compression, hashing); CPU-bound pure Python needs processes, or compiled code that releases the GIL (Numba with `nogil=True`, Cython `with nogil`, C extensions). The GIL makes single bytecodes atomic, not your invariants: `counter += 1` is a read-modify-write and can lose updates. Free-threaded builds (experimental in 3.13, officially supported but optional since 3.14) remove the GIL; extensions must opt in, and single-threaded code runs somewhat slower.

### 16. asyncio or threads?

**Answer:** both suit I/O-bound work. asyncio scales to thousands of concurrent connections cheaply (a task is a small object, not an OS thread with its own stack), and cancellation and timeouts are structured (`TaskGroup`, `asyncio.timeout`). The price is that every call on the path must be non-blocking: one synchronous call (a blocking SDK, `time.sleep`, heavy CPU work) stalls every task on the loop. Wrap unavoidable blocking calls with `asyncio.to_thread`, and bound concurrency with a shared semaphore. Threads are simpler when you have tens of blocking calls and libraries that are only synchronous. See [debugging lab 2](debugging-labs/README.md).

### 17. Numba for a hot numerical loop

**Answer:** `@numba.njit` compiles a function to machine code through LLVM on first call, specialized to the argument types. Explicit loops over NumPy arrays and scalars can then run at C speed, often far faster than the Python loop. Limits: only a subset of Python and NumPy is supported (no pandas, limited object use); the first call pays compilation (`cache=True` stores it on disk); `parallel=True` with `prange` adds multi-core loops; `nogil=True` lets threads run it concurrently. Check whether plain vectorized NumPy already solves it before adding a compiler dependency.

### 18. When Cython

**Answer:** when you need compiled speed for code that Numba can't handle well (complex classes, string-heavy logic), when you are wrapping an existing C or C++ library, or when you want to type-annotate an existing Python module incrementally. It compiles to a C extension, so you take on a build step and per-platform wheels. For new bindings to C++, pybind11 or nanobind are common alternatives; for new compiled code, Rust with PyO3 is increasingly used.

### 19. A script uses 5 GB instead of 1 GB

**Answer:** reproduce on a smaller input and measure, separating *what Python allocates* from *what the process holds*:
1. `tracemalloc` snapshots compared before and after the suspect phase show the allocation sites that grew.
2. `memray` also records native allocations (NumPy, Arrow buffers) and draws flame graphs.
3. Look for retention: an unbounded cache or dict keyed by something unique, lists accumulating results, a small view or slice pinning a large buffer, exceptions holding frames.
4. In pandas, check `memory_usage(deep=True)`, `object` columns and intermediate copies; read in chunks or columns.

If RSS stays high after objects are freed, that may be allocator fragmentation rather than a leak. Practice: [debugging lab 3](debugging-labs/README.md).

### 20. A pandas step takes minutes, not seconds

**Answer:** profile it (`line_profiler`, or `py-spy` against a running process), then look for the usual causes:
1. Row-wise Python: `iterrows`, `apply(axis=1)`, loops with `.loc` inside.
2. `object` dtypes where numbers or `category` were intended.
3. Growing a DataFrame in a loop (`concat` or `append` each iteration is quadratic); collect pieces in a list and `pd.concat` once.
4. Unintended many-to-many merges that multiply rows; check row counts after every join (`validate="one_to_one"`).
5. Repeated work that could be one vectorized or grouped operation, or a step that belongs in Polars/DuckDB/SQL.

Use `.to_numpy()` rather than `.values` when dropping to NumPy.

## How to use this bank

- **Data-platform roles:** Sections 2 and 3 carry the most weight (dtypes, views and copies, group-by cost, the GIL, memory diagnosis).
- **Quant-research roles:** all three sections, with Section 2 at depth.
- Answer aloud first, then verify one claim per question by running code.
- Related local material: [pandas/NumPy drills](pandas-numpy-drills.md), [Python craft drills](python-craft-drills.md), [Week 2 Python performance](week-02-python-performance.md), and [rapid-fire fundamentals](rapid-fire-fundamentals.md).
