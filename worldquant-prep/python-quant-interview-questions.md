# Example Python Quant Interview Questions (20)

Source: Quantt, [Python Quant Interview Questions: 20 Real Examples 2026](https://www.quantt.co.uk/resources/python-quant-interview-questions) (1 June 2026). Copied here as example Python questions for practice. The source attributes the questions to recent Two Sigma, Citadel, XTX, AQR, and DE Shaw interviews. That claim comes from the source and has not been verified, and these are not known WorldQuant questions. Where the source answer is outdated or imprecise, a **Note** follows it.

Companion set: [quant coding interview questions](quant-coding-interview-questions.md).

## Why Python depth matters

At banks and most hedge funds, Python interviews stop at "can you write clean Python and use pandas". At top quant firms the questions go deeper: NumPy broadcasting, pandas memory layout, vectorisation, the GIL, and writing Python that will not be the bottleneck in production research workflows.

Short version:
- **List vs tuple is a filter question.** Cover mutability, hashing, and intent. Tuples can be dict keys and lists cannot.
- **NumPy is the real interview.** Broadcasting, views versus copies, and vectorisation separate people who use pandas from people who understand memory.
- **GIL caveat.** CPU-bound threads do not parallelise well in CPython. Know process pools and native extensions.

---

## Section 1: Language fundamentals (1–7)

### 1. List vs tuple

What's the difference between a list and a tuple? When would you choose each?

**Answer:** lists are mutable and tuples are immutable. Tuples have lower memory overhead and faster creation, and they can be dict keys if all their elements are hashable. Use tuples for fixed-structure, record-like data and lists for sequences you will modify.

### 2. Mutable default arguments

```python
def f(x, lst=[]):
    lst.append(x)
    return lst
```

What's wrong with this? What do `f(1)` and then `f(2)` return?

**Answer:** default values are evaluated once, when the function is defined, so both calls share one list. `f(1)` returns `[1]` and `f(2)` returns `[1, 2]`. Fix: default to `lst=None` and add `if lst is None: lst = []` in the body.

### 3. List comprehension vs map

Compare `[x**2 for x in range(1000)]` with `list(map(lambda x: x**2, range(1000)))`. Which is faster, and why?

**Answer:** the comprehension is usually faster.
1. The lambda adds a function call per element, while the comprehension's expression runs inline.
2. Comprehensions have specialised bytecode (`LIST_APPEND`).
3. With a built-in function and no lambda, `map` can be slightly faster (e.g. `map(int, strings)` vs `[int(x) for x in strings]`).

### 4. Garbage collection

Python uses reference counting plus a cycle collector. What is a cycle here, and why is it special?

**Answer:** a cycle is a group of objects that reference each other but are no longer reachable from the program. Reference counting alone cannot free them, because each object still has a positive count from the others. The cycle collector scans for them periodically and frees them. Detection is expensive, so code that creates many cycles (e.g. custom data structures with parent and child references) can see latency spikes from garbage collection.

### 5. Decorators

Write a decorator that times function execution.

```python
import time
import functools

def timed(func):
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        print(f"{func.__name__} took {elapsed:.4f}s")
        return result
    return wrapper

@timed
def slow_op():
    time.sleep(0.5)
```

`@functools.wraps` preserves the wrapped function's metadata (name, docstring, etc.).

### 6. Context managers

Write a context manager that temporarily changes the working directory.

```python
import os
from contextlib import contextmanager

@contextmanager
def cwd(path):
    old = os.getcwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(old)
```

`try`/`finally` restores the directory even when an exception is raised.

**Note:** Python 3.11+ ships this as `contextlib.chdir`. The working directory is process-wide, so this is not thread-safe.

### 7. `*args` and `**kwargs`

What's the difference?

**Answer:** `*args` collects positional arguments into a tuple and `**kwargs` collects keyword arguments into a dict. Together they let a wrapper forward arguments: `def wrapper(*args, **kwargs): return inner(*args, **kwargs)`.

---

## Section 2: NumPy and pandas (8–14)

### 8. Why is NumPy faster than pure Python for arithmetic?

**Answer:**
1. Vectorised operations run as C loops, not in the Python interpreter loop.
2. Contiguous memory makes good use of the CPU cache.
3. SIMD instructions (AVX, etc.) process several values per instruction.
4. Elements are primitive C types (`int64`, `float64`) with no per-element Python object overhead.

### 9. Broadcasting

`a` has shape `(3, 1)` and `b` has shape `(1, 4)`. What is the shape of `a + b`?

**Answer:** `(3, 4)`. NumPy compares dimensions from the right, and two dimensions are compatible if they are equal or one of them is 1. Size-1 dimensions are stretched virtually, without copying the inputs. The output is a new `(3, 4)` array.

### 10. View vs copy

After `b = a[2:5]`, does modifying `b` modify `a`?

**Answer:** yes for NumPy arrays: basic slicing returns a view. Use `a[2:5].copy()` or `np.array(a[2:5])` to get a copy. Fancy and boolean indexing (`a[[2, 3, 4]]`, `a[a > 0]`) return copies. For pandas the behaviour is more complicated, which is why `SettingWithCopyWarning` exists.

**Note:** pandas 3.0 makes Copy-on-Write the default. Any object derived by indexing behaves like a copy, chained assignment never updates the original, and `SettingWithCopyWarning` is removed. Check `np.shares_memory(a, b)` when unsure.

### 11. Pandas indexing

What is the difference between `.loc`, `.iloc`, and bracket notation?

**Answer:** `.loc[]` is label-based and `.iloc[]` is integer-position-based. Bracket notation depends on what you pass: a string selects a column and a slice selects rows. Use `.loc` and `.iloc` explicitly, and avoid brackets where the meaning is ambiguous.

### 12. Vectorising a calculation

Convert this loop to vectorised NumPy:

```python
result = []
for i in range(len(prices)):
    result.append(prices[i] * volumes[i] / 100)
```

**Answer:** `result = prices * volumes / 100`. The multiply is element-wise and the scalar division broadcasts. For a million elements this is typically 50–100x faster than the loop.

### 13. Memory layout

A DataFrame has 1M rows and 10 columns: 5 `float64` and 5 `object` (strings). What is the memory layout, and what does it mean for performance?

**Answer:** pandas stores data in blocks grouped by dtype. The float columns share one contiguous 2-D block. Object columns hold pointers to separate Python objects, so every access goes through an extra indirection. Operations that span dtypes are slower. Use homogeneous dtypes where possible, such as `category` for strings with few unique values.

**Note:** the source said each object column gets its own block. After consolidation, same-dtype object columns usually share one block. The real cost is the per-element Python objects. Check with `df.memory_usage(deep=True)`. pandas 3.0 also defaults string columns to a dedicated `str` dtype (PyArrow-backed when installed) instead of `object`.

### 14. Group-by performance

`df.groupby('symbol')['price'].mean()` is slow on a 100M-row DataFrame. How do you speed it up?

**Answer:**
1. Pre-sort by `symbol`, because grouping sorted keys is faster.
2. Convert `symbol` to `category`, which reduces hashing cost.
3. Use polars, which is much faster for large group-bys.
4. Compute several aggregations in one pass (`.agg([...])`).
5. Precompute and cache results for repeated queries.

**Note:** passing `sort=False` skips sorting the output keys. With a categorical key, pass `observed=True` so unused categories do not appear in the result.

---

## Section 3: Concurrency and performance (15–20)

### 15. The GIL

What is the Global Interpreter Lock, and why does it matter?

**Answer:** in CPython the GIL lets only one thread execute Python bytecode at a time. CPU-bound code does not speed up with threads. I/O-bound code does, because blocking I/O releases the GIL. For CPU-bound parallelism, use `multiprocessing`, or Cython, Numba, or C extensions that release the GIL. NumPy releases it in many operations.

**Note:** CPython 3.13+ has an optional free-threaded build (PEP 703). The default build still has the GIL.

### 16. asyncio

When should you use asyncio over threading?

**Answer:** asyncio suits I/O-bound work with very high concurrency, such as thousands of connections. Threads are fine for tens of concurrent I/O operations. A coroutine costs about a kilobyte, while each thread reserves its own stack. The catch is that the whole code path must be async-aware. You can push sync code into an executor with `run_in_executor`, but heavy use of it defeats the purpose. Never block the event loop.

### 17. Numba

A numerical loop is the bottleneck. How does Numba help?

**Answer:** Numba JIT-compiles Python functions to machine code via LLVM, and numerical loops often speed up 100x or more. You add `@numba.njit` (equivalent to `@numba.jit(nopython=True)`). Trade-offs: only a subset of Python and NumPy is supported, and the first call pays the compile time (`cache=True` stores the compiled code on disk).

### 18. Cython

When is Cython useful?

**Answer:** when you need C-level speed for code too complex for Numba, and you want to migrate from Python gradually. Cython compiles Python with added type annotations to C. It is common in pricing libraries that need both Python integration and C performance, and for wrapping existing C and C++ libraries.

### 19. Memory profiling

Your script uses 5 GB of RAM when you expected 1 GB. How do you investigate?

**Answer:**
1. `memory_profiler` for per-line memory usage.
2. `pympler` for object size breakdowns.
3. Look for unintended retention: circular references, caches that never evict, large default arguments.
4. In pandas, check whether chained operations keep several copies of the same data alive.

**Note:** `tracemalloc` (standard library) compares snapshots and points to allocation sites. `memray` also tracks native allocations, such as NumPy buffers.

### 20. Why is my pandas operation slow?

An operation that should take seconds takes minutes. How do you investigate?

**Answer:**
1. Check dtypes. A number stored as `object` is a common cause.
2. Check for new DataFrames created in a loop. Concatenating in a loop is O(n²), so collect the parts in a list and call `pd.concat` once.
3. Drop to NumPy where possible to avoid index overhead.
4. Profile with `line_profiler` (`%lprun`) to see where the time goes.
5. Consider polars or dask for very large data.

**Note:** prefer `.to_numpy()` over `.values`. Also look for `.apply(axis=1)` and `iterrows()`, which run Python per row.

---

## How to use these for this prep

- For top-tier quant research tracks, all 20 are fair game. For sell-side and most hedge funds, the source suggests focusing on Sections 1 and 2.
- For this data-platform role, Sections 2 and 3 matter most: dtypes, views and copies, group-by cost, the GIL, and memory profiling.
- Run each code snippet and check the claims yourself, e.g. time question 3 with `timeit` and verify question 10 with `np.shares_memory`.
- Related local material: [pandas/NumPy drills](pandas-numpy-drills.md), [Python craft drills](python-craft-drills.md), [Week 2 Python performance](week-02-python-performance.md), and [rapid-fire fundamentals](rapid-fire-fundamentals.md).
