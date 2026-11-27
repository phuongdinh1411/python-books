# Chapter 6 – Handling CPU-Bound Work

## Core Idea
asyncio is single-threaded — a CPU-intensive coroutine freezes every other task. Chapter 6 solves this with Python's `multiprocessing` module: distribute work across multiple OS processes to get true parallelism. It shows how to bridge the async world with process pools, build a MapReduce pipeline, and safely share state between processes with locks.

---

## The Problem: CPU-Bound Code Blocks the Loop

```python
async def main():
    task1 = asyncio.create_task(cpu_heavy())   # blocks the loop
    task2 = asyncio.create_task(delay(1))      # never runs while task1 is executing
    await asyncio.gather(task1, task2)
```

When `cpu_heavy()` runs it never yields, so `task2` is completely starved.

---

## `ProcessPoolExecutor` + `run_in_executor`

`loop.run_in_executor(pool, fn, *args)` offloads a regular (non-async) function to a pool and returns an awaitable. Use `concurrent.futures.ProcessPoolExecutor` for CPU-bound work.

```python
import asyncio
import concurrent.futures

def cpu_bound(n: int) -> int:
    return sum(i * i for i in range(n))

async def main():
    loop = asyncio.get_running_loop()
    with concurrent.futures.ProcessPoolExecutor() as pool:
        # runs in a separate process; awaitable in the event loop
        result = await loop.run_in_executor(pool, cpu_bound, 1_000_000)
    print(result)

if __name__ == '__main__':
    asyncio.run(main())
```

The `__main__` guard is mandatory: a **spawned** child re-imports your main module, and without the guard the pool dies with `BrokenProcessPool`. macOS and Windows use spawn; Linux used fork until 3.14 and defaults to **forkserver** from 3.14, which needs the guard too.

`run_in_executor(None, fn)` uses the default **thread** pool. Pass an explicit `ProcessPoolExecutor` for CPU work.

### Running multiple CPU tasks concurrently
```python
# fragment
with concurrent.futures.ProcessPoolExecutor() as pool:
    tasks = [
        loop.run_in_executor(pool, cpu_bound, n)
        for n in [500_000, 600_000, 700_000]
    ]
    results = await asyncio.gather(*tasks)
```

---

## MapReduce with asyncio and Multiprocessing

### The pattern
1. **Partition** the data into chunks.
2. **Map:** run `map_fn(chunk)` in parallel across processes.
3. **Reduce:** merge intermediate results into a final answer.

### Partitioning
```python
def partition(data: list, chunk_size: int):
    for i in range(0, len(data), chunk_size):
        yield data[i:i + chunk_size]
```

### Full parallel MapReduce
```python
# fragment
import functools

async def main(partition_size: int):
    with open('large_data_file') as f:
        contents = f.readlines()

    loop = asyncio.get_running_loop()
    with concurrent.futures.ProcessPoolExecutor() as pool:
        tasks = [
            loop.run_in_executor(pool, functools.partial(map_frequencies, chunk))
            for chunk in partition(contents, partition_size)
        ]
        intermediate = await asyncio.gather(*tasks)  # all maps run in parallel
        final = functools.reduce(merge_dicts, intermediate)

if __name__ == '__main__':
    asyncio.run(main(partition_size=60_000))
```

**Performance (32-core AWS c5ad.8xlarge):**
- Serial version: ~76 seconds
- Parallel MapReduce: ~18 seconds  (~4× speedup)

### Choosing partition size
- **Too small:** pickling/unpickling overhead dominates.
- **Too large:** fewer chunks than CPU cores; cores sit idle.
- Rule of thumb: aim for `num_chunks ≈ num_cpu_cores × 2–4`. Benchmark to confirm.

---

## Shared State and Locks

By default, child processes have **separate memory**. To share a counter (e.g., for progress reporting), use `multiprocessing.Value` (a single shared value) or `multiprocessing.Array`.

### Race condition without a lock
```python
# sketch
# Two processes both do: counter.value += 1
# Result is non-deterministic — read-modify-write is not atomic
```

### Handing a `Value` to workers
A `Value` (or `Lock`) can reach a child only when the process is created. Passing it as a task argument, e.g. through `functools.partial`, raises `RuntimeError: Synchronized objects should only be shared between processes through inheritance`. Hand it over once with `initializer`/`initargs`, and use the lock the `Value` already carries:
```python
import asyncio
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Value

counter = None

def init(shared):
    global counter
    counter = shared

def map_with_progress(chunk):
    # do work...
    with counter.get_lock():
        counter.value += 1

async def main():
    shared = Value('i', 0)   # shared integer, init to 0
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor(initializer=init, initargs=(shared,)) as pool:
        chunks = [range(i, i + 25) for i in range(0, 100, 25)]
        await asyncio.gather(*(loop.run_in_executor(pool, map_with_progress, c) for c in chunks))
    print(f'Completed {shared.value} chunks')   # Completed 4 chunks

if __name__ == '__main__':
    asyncio.run(main())
```

**Design principle:** avoid shared state between processes whenever possible; returning results and reducing them in the parent is simpler and faster. If you need it, minimise the critical section and always hold the lock.

---

## `multiprocessing` vs. `threading` for CPU Work

| | Threading | Multiprocessing |
|---|---|---|
| GIL | Held per thread; no true parallelism for Python CPU code (default build) | One GIL per process; true parallelism |
| Memory | Shared (cheap) | Separate (copies via pickling) |
| Overhead | Low | Higher (process spawn + pickle) |
| Best for | I/O-bound blocking APIs | CPU-bound Python code |

---

## Key Takeaways
- Offload CPU-bound work to a `ProcessPoolExecutor` via `loop.run_in_executor`; `None` gives you threads, not processes.
- Always add the `__main__` guard. macOS and Windows use spawn, and Linux defaults to forkserver from 3.14.
- Partition large datasets MapReduce-style and benchmark the chunk size: it balances pickle overhead against idle cores.
- Prefer returning results over sharing counters. If you must share, hand a `Value` over through `initializer`/`initargs` (or attach to `shared_memory` by name), never as a task argument.
