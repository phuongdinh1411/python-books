# Chapter 7: Concurrency and parallelism

## Core idea
Concurrency means several tasks make progress over the same period, possibly by taking turns on one core. Parallelism means they run at the same instant on several cores. In standard CPython the GIL allows only one thread to run Python bytecode at a time, so threads and asyncio help with waiting on I/O, and processes or native code help with CPU-bound work. Choose by finding the bottleneck first.

## The Python GIL
This advice assumes GIL-enabled CPython. Optional free-threaded builds exist from Python 3.13; native libraries can also release the GIL. Check your interpreter and dependencies before choosing a model.

- CPython's Global Interpreter Lock (GIL) allows only one thread to execute Python bytecode at a time
- Threads are excellent for I/O-bound work (blocking I/O commonly releases the GIL)
- Threads generally provide no CPU parallel speedup for Python bytecode on these builds, use processes or GIL-releasing native code

## Items summary

### Item 52: Use `subprocess` to manage child processes
- `subprocess.run()` and `subprocess.Popen` launch external processes
- Child processes run truly in parallel (separate OS processes, no GIL)
- Use for CPU-heavy work implemented in other tools (ffmpeg, openssl, etc.)
  ```python
  import subprocess
  result = subprocess.run(["echo", "Hello"], capture_output=True, text=True)
  print(result.stdout)
  ```
- `Popen` for async control (poll, communicate, kill)
- Set `timeout=` to avoid hanging indefinitely

### Item 53: Use threads for blocking I/O, avoid for parallelism
- Threads are useful when your program blocks on I/O (network, disk, db)
- Multiple threads can wait on I/O simultaneously: the GIL is released during waits
- Use `threading.Thread` for spawning; avoid for CPU-bound tasks
  ```python
  threads = [threading.Thread(target=fetch_url, args=(url,)) for url in urls]
  for t in threads: t.start()
  for t in threads: t.join()
  ```
- Do not expect CPU speedup for pure Python on GIL-enabled CPython; native GIL-releasing work and free-threaded builds are exceptions

### Item 54: Use `Lock` to prevent data races in threads
- Shared mutable state across threads causes data races even in Python
  (read-modify-write is not atomic)
- Use `threading.Lock` to serialize access:
  ```python
  lock = threading.Lock()
  with lock:
      counter += 1
  ```
- Use `with lock:` (context manager): ensures unlock even on exceptions
- Minimize the scope inside the lock to reduce contention

### Item 55: Use `Queue` to coordinate work between threads
- `queue.Queue` is the preferred way to pass work between producer and consumer threads:
  ```python
  from queue import Queue
  q = Queue(maxsize=100)  # backpressure

  # Producer
  q.put(item)

  # Consumer
  item = q.get()
  q.task_done()
  ```
- `Queue` handles all locking internally: no manual locks needed
- `q.join()` blocks until all items have been processed (`task_done()` called for each)
- Use `maxsize` to implement backpressure: prevents the producer from overwhelming the consumer

### Item 56: Know how to recognize when concurrency is necessary
- Concurrency is needed when tasks are independent and blocking (I/O fan-out)
- Signs you need concurrency: program spends most of its time waiting for external resources
- A sequential loop over I/O calls is often the bottleneck: fan them out with threads or coroutines

### Item 57: Avoid creating new thread instances for on-demand fan-out
- Spawning a `Thread` per request is expensive and doesn't scale
  - Threads have high startup cost and memory overhead
  - Hard to limit parallelism and apply backpressure
- Use `ThreadPoolExecutor` or `asyncio` instead

### Item 58: Understand how using `Queue` for concurrency requires refactoring
- Refactoring sequential code to use `Queue` pipeline requires restructuring into producers/consumers
- The refactoring adds complexity: weigh against gains
- Consider whether `asyncio` coroutines would be simpler for the same I/O workload

### Item 59: Consider `ThreadPoolExecutor` when threads are necessary for concurrency
- `concurrent.futures.ThreadPoolExecutor` manages a pool of reusable threads:
  ```python
  from concurrent.futures import ThreadPoolExecutor

  with ThreadPoolExecutor(max_workers=10) as executor:
      futures = [executor.submit(fetch_url, url) for url in urls]
      results = [f.result() for f in futures]
  ```
- Reuses threads (no spawn overhead per task)
- `Future.result()` propagates exceptions cleanly
- Good balance of simplicity and control for I/O-bound fan-out

### Item 60: Achieve highly concurrent I/O with coroutines
- `async`/`await` (Python 3.5+): coroutines run on one thread, and an event loop switches between them whenever one awaits I/O
- A coroutine costs about a kilobyte, against megabytes of stack per thread, so tens of thousands of concurrent connections are practical. Everything still runs on one thread: CPU-bound work blocks all of them
  ```python
  import asyncio
  import aiohttp

  async def fetch(session: aiohttp.ClientSession, url: str) -> str:
      async with session.get(url) as resp:
          resp.raise_for_status()
          return await resp.text()

  async def main(urls: list[str]) -> list[str]:
      async with aiohttp.ClientSession() as session:   # one session: connections are pooled and reused
          return await asyncio.gather(*(fetch(session, u) for u in urls))
  ```
- Use `asyncio` for high-concurrency I/O (web scraping, API calls, chat servers)

### Item 61: Know how to port threaded I/O to `asyncio`
- Strategy: replace blocking calls with `async`/`await` equivalents
- Replace `threading.Thread` → `asyncio.Task` / `asyncio.gather`
- Replace `queue.Queue` → `asyncio.Queue`
- Replace `threading.Lock` → `asyncio.Lock`
- Most popular I/O libraries have async equivalents: `aiohttp`, `aiofiles`, `asyncpg`

### Item 62: Mix threads and coroutines to ease the transition to `asyncio`
- Gradual migration: run `asyncio` coroutines in threads or threads in the event loop
- `asyncio.run_coroutine_threadsafe(coro, loop)`: call async code from a thread
- `loop.run_in_executor(None, blocking_fn)`: run blocking code in a thread pool from async code
- Use this bridge pattern to migrate large codebases incrementally

### Item 63: Avoid blocking the `asyncio` event loop to maximize responsiveness
- The event loop is single-threaded: any blocking call blocks all coroutines
- Never call blocking I/O, CPU-heavy code, or `time.sleep()` in `async` functions
- Use `await asyncio.sleep(n)` instead of `time.sleep(n)`
- Offload CPU-bound Python work with an explicitly supplied `ProcessPoolExecutor`: `await loop.run_in_executor(process_pool, cpu_heavy_function)`. Passing `None` chooses a thread pool, useful for blocking I/O, not generally for Python CPU parallelism.

### Item 64: Consider `concurrent.futures` for true parallelism
- `ProcessPoolExecutor` bypasses the GIL by running tasks in separate processes:
  ```python
  from concurrent.futures import ProcessPoolExecutor

  with ProcessPoolExecutor() as executor:
      results = list(executor.map(cpu_heavy, items))
  ```
- Use for CPU-bound work (image processing, number crunching, ML inference)
- Overhead: process startup + pickling data: benchmark task size, batching, and data transfer rather than using a fixed time threshold
- Define workers at module scope and launch the pool under `if __name__ == "__main__":` in scripts so spawn/forkserver-based execution can import safely
- `ThreadPoolExecutor` for I/O-bound; `ProcessPoolExecutor` for CPU-bound

## Concurrency decision guide
| Bottleneck | Best Tool |
|---|---|
| I/O, low concurrency | `threading.Thread` / `ThreadPoolExecutor` |
| I/O, high concurrency | `asyncio` coroutines |
| CPU-bound work | `ProcessPoolExecutor` / `subprocess` |
| External program | `subprocess` |

## Key takeaways
- Threads don't help CPU-bound code: use `ProcessPoolExecutor` or `subprocess`
- Use `Queue` and `Lock` correctly to avoid data races
- Prefer `ThreadPoolExecutor` over raw `Thread` spawning
- Use `asyncio` for high-concurrency I/O workloads
- Never block the event loop; offload blocking work to an executor

## Since the book

The second edition predates several changes that matter for interviews and for production code.

### Structured concurrency with `TaskGroup` (3.11)

`asyncio.gather` keeps the other tasks running when one fails. `TaskGroup` cancels the rest and raises all errors together as an `ExceptionGroup`:

```python
import asyncio

async def fetch_all(session, urls: list[str], limit: int = 20) -> list[bytes]:
    sem = asyncio.Semaphore(limit)                  # bound concurrency: be polite to the vendor API

    async def one(url: str) -> bytes:
        async with sem:
            async with asyncio.timeout(10):         # 3.11+: per-request deadline
                async with session.get(url) as resp:
                    resp.raise_for_status()
                    return await resp.read()

    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(one(u)) for u in urls]
    return [t.result() for t in tasks]
```

Handle the errors with `except*` (3.11), which matches exception types inside a group: `except* TimeoutError as eg: ...`.

### Other changes

- `asyncio.to_thread(fn, *args)` (3.9) runs a blocking call in the default thread pool; it is the short form of `loop.run_in_executor(None, ...)`.
- Cancellation is delivered as `CancelledError` at the next `await`. Do not swallow it: if you catch it for cleanup, re-raise it.
- Free-threaded CPython: 3.13 shipped an experimental build without the GIL (`python3.13t`), and 3.14 made it officially supported (still optional). Threads can then run Python code in parallel, but C extensions must declare support, and single-threaded code runs somewhat slower. The default build still has the GIL.
- Multiprocessing start methods: `fork` copies the parent process and is fast but unsafe if the parent has threads; `spawn` starts a fresh interpreter and requires picklable arguments and an `if __name__ == "__main__":` guard. macOS and Windows default to `spawn`, and Linux changed its default from `fork` to `forkserver` in 3.14.
- `multiprocessing.shared_memory` (3.8) shares a buffer (for example a NumPy array) between processes without pickling it.

### How the GIL behaves

A thread holds the GIL while it runs Python bytecode. It releases it when it blocks on I/O, when a C extension releases it (NumPy, many compression and hashing routines), and when it is asked to after the switch interval (5 ms by default, `sys.getswitchinterval()`). So threads overlap well for I/O and for GIL-releasing native code, and not at all for pure-Python CPU work. The GIL also does not make your code thread-safe: `counter += 1` is several bytecodes, and a switch can happen between them.

## Interview questions

1. Threads, processes, or asyncio: how do you choose?
   <details><summary>Answer</summary>

   Find the bottleneck first. For I/O with modest concurrency or blocking libraries, a `ThreadPoolExecutor`. For I/O with thousands of concurrent connections and async-capable libraries, asyncio. For CPU-bound pure-Python work, processes (`ProcessPoolExecutor`), or move the hot loop into vectorized or native code that releases the GIL. In each case bound the concurrency and set timeouts.

   </details>

2. Does the GIL make Python code thread-safe?
   <details><summary>Answer</summary>

   No. It guarantees that only one thread runs bytecode at a time, but a thread can be switched out between bytecodes, so read-modify-write sequences such as `x += 1` or check-then-act on a dict can interleave. Use a `Lock`, a `queue.Queue`, or avoid shared mutable state.

   </details>

3. What happens if you call `time.sleep(5)` or `requests.get()` inside a coroutine?
   <details><summary>Answer</summary>

   The whole event loop blocks for that time: no other coroutine runs, timeouts do not fire, and health checks fail. Use `await asyncio.sleep`, an async client library, or `await asyncio.to_thread(requests.get, url)`. Running with `PYTHONASYNCIODEBUG=1` reports callbacks that block the loop for more than 100 ms.

   </details>

4. What is the difference between `asyncio.gather` and `TaskGroup` when one task fails?
   <details><summary>Answer</summary>

   With `gather`, the first exception propagates to the awaiting code but the other tasks keep running in the background unless you cancel them; with `return_exceptions=True` it returns exceptions as results instead. `TaskGroup` cancels the remaining tasks and raises an `ExceptionGroup` with every failure, so no task outlives the block.

   </details>

5. Why might a `ProcessPoolExecutor` be slower than a plain loop?
   <details><summary>Answer</summary>

   Every task's arguments and results are pickled and sent between processes, and starting workers takes time. If each task is small or the data is large, that overhead exceeds the gain. Send larger chunks (`chunksize=` in `map`), pass file paths instead of data, or use shared memory.

   </details>
