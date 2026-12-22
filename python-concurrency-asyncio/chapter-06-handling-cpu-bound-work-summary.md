# Chapter 6: Handling CPU-bound work

## Core idea
asyncio runs on one thread, so a coroutine that computes for a second freezes every other task for that second. The chapter moves CPU-bound work into other processes with `multiprocessing` and `concurrent.futures`, and awaits the results from the event loop. It then builds a MapReduce word count, shares a counter between processes, and runs an event loop inside each worker process.

## CPU-bound code blocks the loop

```python
# sketch
async def main():
    task1 = asyncio.create_task(cpu_heavy())   # never awaits while computing
    task2 = asyncio.create_task(delay(1))      # cannot start until task1 finishes
    await asyncio.gather(task1, task2)
```

`cpu_heavy()` never reaches an `await`, so the loop cannot switch to `task2`.

## Process pools

The book starts with `multiprocessing.Pool` (`apply_async`, `map`) and then moves to `concurrent.futures.ProcessPoolExecutor`, which works with asyncio. `loop.run_in_executor(pool, fn, *args)` runs an ordinary function in the pool and returns an awaitable.

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor

def cpu_bound(n: int) -> int:
    return sum(i * i for i in range(n))

async def main():
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor() as pool:
        result = await loop.run_in_executor(pool, cpu_bound, 1_000_000)
    print(result)

if __name__ == '__main__':
    asyncio.run(main())
```

The `__main__` guard is required. A spawned child process re-imports the main module, and without the guard it would try to start its own pool, which fails with `BrokenProcessPool` or a `RuntimeError`. macOS and Windows use the spawn start method. Linux used fork until 3.14 and uses forkserver from 3.14, which also needs the guard.

`run_in_executor(None, fn)` uses the loop's default thread pool, not processes. For CPU-bound work, pass a `ProcessPoolExecutor` explicitly.

The function and its arguments are pickled to the child and the result is pickled back. Lambdas, nested functions, and open connections cannot be sent. Large arguments cost time on every call.

### Several CPU tasks at once
```python
# fragment
with ProcessPoolExecutor() as pool:
    tasks = [
        loop.run_in_executor(pool, cpu_bound, n)
        for n in [500_000, 600_000, 700_000]
    ]
    results = await asyncio.gather(*tasks)
```

The pool starts `os.cpu_count()` workers by default (from 3.13, `os.process_cpu_count()`, which respects CPU affinity). In a container with a CPU quota, set `max_workers` yourself.

## MapReduce with asyncio and processes

1. Partition the data into chunks.
2. Map: run `map_fn(chunk)` on each chunk in parallel processes.
3. Reduce: merge the partial results in the parent.

```python
def partition(data: list, chunk_size: int):
    for i in range(0, len(data), chunk_size):
        yield data[i:i + chunk_size]
```

```python
# fragment
import asyncio
import functools
from concurrent.futures import ProcessPoolExecutor

async def main(partition_size: int):
    with open('ngram_data.tsv') as f:
        contents = f.readlines()

    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor() as pool:
        tasks = [
            loop.run_in_executor(pool, functools.partial(map_frequencies, chunk))
            for chunk in partition(contents, partition_size)
        ]
        intermediate = await asyncio.gather(*tasks)     # the maps run in parallel
        final = functools.reduce(merge_dictionaries, intermediate)

if __name__ == '__main__':
    asyncio.run(main(partition_size=60_000))
```

The book counts word frequencies in a Google Books Ngram data file. On a 32-core c5ad.8xlarge, the serial version took about 76 seconds and the parallel one about 18, roughly 4 times faster. The speedup is far below 32 because every chunk is pickled to a worker, every partial dictionary is pickled back, and the reduce step runs serially in the parent.

Partition size is a trade-off:
- Too small, and pickling and scheduling overhead dominate.
- Too large, and there are fewer chunks than cores, so some cores sit idle at the end.
- Aim for a few chunks per core, then measure.

## Sharing state between processes

Worker processes have separate memory. To share a counter (for progress reporting, say), use `multiprocessing.Value` for one number or `multiprocessing.Array` for a fixed-size array. `counter.value += 1` reads, adds, and writes as separate steps, so two processes can both read 5 and both write 6. Hold the lock while you update.

A `Value` or `Lock` can reach a child only when the process is created. Passing it as a task argument, for example through `functools.partial`, raises `RuntimeError: Synchronized objects should only be shared between processes through inheritance`. Hand it to each worker once with `initializer` and `initargs`, and use the lock that the `Value` already carries:

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import Value

counter = None

def init(shared):
    global counter
    counter = shared

def map_with_progress(chunk):
    # do the work, then report progress
    with counter.get_lock():
        counter.value += 1

async def main():
    shared = Value('i', 0)   # a shared C int, starting at 0
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor(initializer=init, initargs=(shared,)) as pool:
        chunks = [range(i, i + 25) for i in range(0, 100, 25)]
        await asyncio.gather(*(loop.run_in_executor(pool, map_with_progress, c) for c in chunks))
    print(f'Completed {shared.value} chunks')   # Completed 4 chunks

if __name__ == '__main__':
    asyncio.run(main())
```

Avoid shared state when you can. Returning results and reducing them in the parent is simpler and usually faster. When you do share, keep the locked section short.

For large arrays, `multiprocessing.shared_memory` lets processes attach to one buffer by name (for example as a NumPy array) without pickling the data.

## Several processes, each with an event loop

A process pool can run async code too. The book runs `asyncio.run()` inside each worker to spread many asyncpg queries over several processes, each with its own event loop and its own connection pool:

```python
# fragment
def run_in_new_loop(num_queries: int) -> list:
    async def run():
        async with asyncpg.create_pool(...) as pool:
            return await asyncio.gather(*(query_product(pool) for _ in range(num_queries)))
    return asyncio.run(run())       # a fresh loop in this worker process

async def main():
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor() as pool:
        results = await asyncio.gather(
            *(loop.run_in_executor(pool, run_in_new_loop, 10_000) for _ in range(5))
        )
```

This helps when one loop's thread is the bottleneck, for example from decoding many result rows. Connections and pools cannot cross processes, so each worker opens its own.

## Threads vs. processes for CPU work

| | Threads | Processes |
|---|---|---|
| GIL (default build) | One GIL shared by all threads: no parallel Python bytecode | One GIL per process: real parallelism |
| Memory | Shared, so passing data is cheap | Separate, so data is pickled across |
| Start-up and per-call cost | Low | Higher (process start, pickling) |
| Best for | Blocking I/O, C code that releases the GIL | CPU-bound Python code |

Since the book, the free-threaded CPython build (3.13 experimental, 3.14 supported) runs Python threads in parallel. On that build a `ThreadPoolExecutor` can speed up CPU-bound Python without pickling, provided the libraries you use support it.

Python 3.14 also added `concurrent.futures.InterpreterPoolExecutor`, which runs each worker in a subinterpreter with its own GIL inside one process. It works with `run_in_executor` like the other executors and gives parallelism on the default build. Workers share no Python objects, so arguments and results are still pickled across, and C extensions must support subinterpreters. Treat it as a middle ground between threads and processes, and measure before relying on it.

## Takeaways
- Run CPU-bound work in a `ProcessPoolExecutor` with `loop.run_in_executor`. Passing `None` gives you threads.
- Always add the `__main__` guard: macOS and Windows use spawn, and Linux uses forkserver from 3.14.
- Partition large jobs MapReduce-style and measure the chunk size. Pickling caps the speedup.
- Prefer returning results to sharing counters. If you must share, pass a `Value` through `initializer` and `initargs`, never as a task argument.

## Interview questions

1. An async API endpoint resizes images and latency for every endpoint spikes under load. Why, and what is the fix?
   <details><summary>Answer</summary>

   Resizing runs on the event loop thread, so while one image is being processed no other request makes progress. Move it to a `ProcessPoolExecutor` (or a thread pool, if the imaging library releases the GIL) with `run_in_executor`. Under sustained load, move it to a separate worker service behind a queue.

   </details>

2. A MapReduce job on 32 cores runs only 4 times faster than the serial version. Where would you look?
   <details><summary>Answer</summary>

   At serialization and the serial parts. Each chunk is pickled to a worker and each result pickled back, and the reduce step runs in one process. Measure the time spent in each phase. Fixes include larger chunks, returning smaller partial results, reading the input inside the workers instead of sending it, and shared memory for large arrays.

   </details>

3. Why does passing a `multiprocessing.Value` through `functools.partial` to `run_in_executor` fail?
   <details><summary>Answer</summary>

   Executor arguments are pickled for each task, and synchronized objects refuse to be pickled outside process creation, raising "should only be shared between processes through inheritance". Pass them once per worker through the pool's `initializer`/`initargs`, which happens at process start.

   </details>
