# High Performance Python: learner guide

[All books](../README.md)

Notes on *High Performance Python*, 3rd edition, by Micha Gorelick and Ian Ozsvald (O'Reilly, 2025). The authors publish the book's code at [mynameisfiber/high_performance_python_3e](https://github.com/mynameisfiber/high_performance_python_3e), and each chapter note links to its folder there.

## The book in one paragraph

The book asks how to make Python meet a real speed or memory target without guessing. Its answer is a loop: get a correct version with tests, profile it on representative data, find the resource that limits it (CPU, memory, I/O or communication), make one change, check the answers are unchanged, and measure again. The tools follow from the limit. Better data structures and algorithms come first, then NumPy and pandas or Polars for array and table work, then compilers for hot loops, async I/O for waiting, processes for CPU parallelism, and clusters only when one machine is not enough.

## How the numbers in these notes were checked

Each figure in a chapter note is labeled with its source.

- "Book" or "the book reports" means a figure from the book, and it has not been rerun. Your hardware will give different absolute numbers.
- "Measured here" means the code was run for these notes on an Apple M3 Pro (12 cores, 36 GB) with CPython 3.12 unless the note says otherwise. Most runs used the book's repository code, or the snippet shown in the note.
- CPython internals were checked on CPython 3.12. These include list over-allocation, dict and set resize points, object sizes and string storage.

Running the code turned up a few places where current software behaves differently from the book. Chapter 6 covers in-place NumPy that is no longer faster on this machine, and a bug in the repository's PyTorch convolution example. The deprecated APIs are covered in chapters 6, 8 and 11 (`scipy.ndimage.filters`, `cffi.verify`, `nvidia-docker`). Chapter 13 is essays without code, so it could not be checked this way.

## A short route (about an hour)

1. [Chapter 1: Understanding performant Python](chapter-01-understanding-performant-python-summary.md): how CPU, memory and buses decide speed, and why Python struggles with each.
2. [Chapter 2: Profiling](chapter-02-profiling-to-find-bottlenecks-summary.md): which tool answers which question.
3. [Chapter 3: Lists and tuples](chapter-03-lists-and-tuples-summary.md) and [chapter 4: Dictionaries and sets](chapter-04-dictionaries-and-sets-summary.md): what the built-in structures cost.
4. [Chapter 5: Generators](chapter-05-iterators-and-generators-summary.md): processing data without holding it all.
5. [Chapter 12: Using less RAM](chapter-12-using-less-ram-summary.md): compact representations before more machines.

Then follow what your profile shows:

| Your profile shows | Read | First thing to try |
|---|---|---|
| A Python loop over numbers | [6](chapter-06-matrix-and-vector-computation-summary.md), [8](chapter-08-compiling-to-c-summary.md) | NumPy array expressions; Numba `@jit` for loops that cannot be vectorized |
| Row-by-row DataFrame work | [7](chapter-07-pandas-dask-polars-summary.md) | a whole-column expression; then `apply(raw=True, engine="numba")`; then Polars lazy |
| Waiting on the network or a database | [9](chapter-09-async-io-summary.md) | async client with a `Semaphore` limit |
| Independent CPU-bound Python tasks | [10](chapter-10-multiprocessing-summary.md) | `Pool.map` with a sensible chunk size; check pickling cost |
| Memory close to the machine's limit | [12](chapter-12-using-less-ram-summary.md) | smaller dtypes, sparse matrices, tries, or a probabilistic sketch |
| One machine still too small or too slow | [11](chapter-11-clusters-and-job-queues-summary.md) | a bigger machine first; then a job queue with idempotent workers |

## What each chapter teaches

| Chapter | What to remember |
|---|---|
| [1: Understanding performant Python](chapter-01-understanding-performant-python-summary.md) | Speed comes from keeping data close to the CPU and doing more work per instruction; make it work, make it right, make it fast |
| [2: Profiling](chapter-02-profiling-to-find-bottlenecks-summary.md) | `cProfile` for functions, `line_profiler` for lines, Scalene for Python against native time, py-spy for running processes |
| [3: Lists and tuples](chapter-03-lists-and-tuples-summary.md) | O(1) by index, `bisect` for sorted search, about 12.5% over-allocation in lists, tuple literals that are compile-time constants |
| [4: Dictionaries and sets](chapter-04-dictionaries-and-sets-summary.md) | How hashing and probing work, when tables resize, and why a bad `__hash__` can lose to a list |
| [5: Iterators and generators](chapter-05-iterators-and-generators-summary.md) | Lazy pipelines with `itertools`, single-pass limits, and `deque` windows |
| [6: Matrix and vector computation](chapter-06-matrix-and-vector-computation-summary.md) | Contiguous typed arrays, fewer temporaries, `numexpr`, GPU transfer costs and precision |
| [7: Pandas, Dask and Polars](chapter-07-pandas-dask-polars-summary.md) | dtypes and missing values, the fast ways to apply row functions, never `concat` in a loop, Dask partitions, Polars lazy queries |
| [8: Compiling to C](chapter-08-compiling-to-c-summary.md) | Cython types and `prange`, Numba, PyPy, `ctypes`, `cffi`, `f2py` and Rust with PyO3 |
| [9: Asynchronous I/O](chapter-09-async-io-summary.md) | Event loops, `TaskGroup`, limiting concurrency, batching, and keeping CPU work off the loop |
| [10: Multiprocessing](chapter-10-multiprocessing-summary.md) | Start methods, chunk size, queues and poison pills, shared memory, locks, Joblib |
| [11: Clusters and job queues](chapter-11-clusters-and-job-queues-summary.md) | When a cluster is worth it, failure stories, queue guarantees, Docker for reproducibility |
| [12: Using less RAM](chapter-12-using-less-ram-summary.md) | Real object sizes, NumExpr, tries, the hashing trick, Morris, KMV, Bloom and HyperLogLog |
| [13: Lessons from the field](chapter-13-lessons-from-the-field-summary.md) | Solving the right problem can remove the need to optimize at all |

## Pairs that are easy to confuse

- Big-O and measured time: hashing, caches, allocation and input size all change real run time. An O(log n) search can lose to an O(n) scan on a list of ten items.
- Vectorized and allocation-free: a NumPy expression runs in C but can still create several full-size temporary arrays.
- Lower precision and free speed: float32 and float16 change the results. Check accuracy against a float64 run.
- Concurrency and parallelism: async I/O overlaps waiting on one thread, and does not spread Python CPU work across cores.
- `fork` and copying: forked memory is shared until written, task arguments are still pickled, and `spawn` and `forkserver` share nothing implicitly.
- Approximate count and approximate membership: HyperLogLog estimates how many distinct items there are, and a Bloom filter estimates whether one item was seen.

## Practice (15 to 25 minutes)

Compare repeated membership checks, including the cost of building the set:

```python
from timeit import repeat

values = list(range(10_000))
queries = list(range(9_000, 10_000))
lookup = set(values)

def scan_list():
    return sum(q in values for q in queries)

def scan_set():
    return sum(q in lookup for q in queries)

def build_and_scan_set():
    lookup = set(values)
    return sum(q in lookup for q in queries)

assert scan_list() == scan_set() == build_and_scan_set() == 1000
for fn in (scan_list, scan_set, build_and_scan_set):
    print(fn.__name__, min(repeat(fn, number=1, repeat=5)))
```

Then change `queries` to a single value and run it again. Explain why the faster lookup does not justify building a set for one query. Write down the Python version, input size, number of repeats, and whether setup was included. Timing tells you nothing about memory, so measure memory separately with `tracemalloc`.

## Self-check

1. Why should the same tests run before and after an optimization?
2. When can threads speed up CPU-heavy work on standard CPython?
3. Which question needs a Bloom filter, and which needs HyperLogLog?
4. Name four reasons that adding process workers can make a job slower.
5. Why can an in-place NumPy rewrite be faster in the book and not on your machine?

Answers: (1) to prove the faster code gives the same answers; (2) when the work runs in native code that releases the GIL, such as many NumPy operations or Cython `nogil` blocks, or on the free-threaded build; (3) "have I seen this item?" needs a Bloom filter, and "how many distinct items?" needs HyperLogLog; (4) pickling and messaging overhead, too-small tasks, more workers than cores or competing thread pools, and running out of RAM; (5) newer NumPy versions and hardware with large caches and fast memory make temporary arrays cheaper, so measure on the machine you will use.
