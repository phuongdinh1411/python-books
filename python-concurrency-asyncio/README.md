# Python Concurrency with asyncio: learner guide

[All books](../README.md)

## The book in one minute

The book asks how a Python program can handle thousands of concurrent I/O operations efficiently without the pitfalls of threads. Its answer is asyncio's cooperative multitasking: one event loop, many coroutines, and explicit `await` points where a coroutine gives up control, all on a single thread. When the work is CPU-bound, process pools supply parallelism. When a library blocks, thread pools keep it off the loop.

The mental model: the event loop is a `while True` loop that asks the OS which sockets are ready, then runs the coroutine waiting on each one until it reaches its next `await`. Code between two `await`s in one coroutine is never interrupted, but state read before an `await` can be stale after it.

These summaries follow Matthew Fowler's Manning book (14 chapters, 2022). The book's benchmarks ran on a 2019 MacBook Pro (i9, 32 GB) and a 32-core AWS c5ad.8xlarge, so your numbers will differ. The book targets Python 3.9 and 3.10. Each chapter here notes what has changed since, up to Python 3.14. The runnable examples were checked on Python 3.15.

## What changed since the book

| Change | Version | Chapters |
|---|---|---|
| `asyncio.TaskGroup` and `except*`: cancel the other tasks when one fails | 3.11 | 2, 4 |
| `asyncio.timeout()`; `asyncio.TimeoutError` is the built-in `TimeoutError` | 3.11 | 2, 4, 13 |
| `asyncio.wait` rejects bare coroutines | 3.11 | 4 |
| `asyncio.Runner`, and `loop_factory` on `asyncio.run` | 3.11, 3.12 | 2, 14 |
| `as_completed` supports `async for` and yields the original tasks | 3.13 | 4 |
| `Queue.shutdown()` and `QueueShutDown` | 3.13 | 12 |
| Free-threaded CPython build without the GIL | 3.13 experimental, 3.14 supported | 1, 6, 7 |
| Linux multiprocessing defaults to forkserver | 3.14 | 6 |
| `InterpreterPoolExecutor`: CPU parallelism with subinterpreters, each with its own GIL | 3.14 | 6 |
| `Future()` and `get_event_loop()` without a running loop raise `RuntimeError`; event-loop policies deprecated | 3.14 | 2, 14 |
| `python -m asyncio ps` and `pstree` inspect a running process's tasks | 3.14 | 14 |
| aiohttp `web.AppKey`; Starlette 1.0 keeps only `lifespan`; `uvicorn.workers` moved to `uvicorn-worker` | libraries | 9, 12 |

## Quick route (45 to 60 minutes)

1. [Ch. 1: Getting to know asyncio](chapter-01-getting-to-know-asyncio-summary.md): I/O-bound vs. CPU-bound work, the GIL, and how an event loop works.
2. [Ch. 2: asyncio basics](chapter-02-asyncio-basics-summary.md): coroutines, tasks, futures, cancellation, and timeouts.
3. [Ch. 3: A first application](chapter-03-first-asyncio-application-summary.md): from blocking sockets to selectors to an asyncio echo server with graceful shutdown.
4. [Ch. 4: Concurrent web requests](chapter-04-concurrent-web-requests-summary.md): aiohttp, `gather`, `TaskGroup`, `as_completed`, and `wait`.
5. [Ch. 11: Synchronization](chapter-11-synchronization-summary.md): races without threads, and `Lock`, `Semaphore`, `Event`, `Condition`.

Read chapters 1 to 4 in order, since the rest build on them. Pick from chapters 5 to 14 according to your next project.

## Chapter map

| Chapter | What to remember |
|---|---|
| [1. Getting to know asyncio](chapter-01-getting-to-know-asyncio-summary.md) | I/O-bound vs. CPU-bound; the GIL stops threads from speeding up Python code; non-blocking sockets plus a selector make an event loop |
| [2. asyncio basics](chapter-02-asyncio-basics-summary.md) | `create_task` or `TaskGroup` for concurrency; `timeout()` and `wait_for` for deadlines; no blocking code in a coroutine |
| [3. A first asyncio application](chapter-03-first-asyncio-application-summary.md) | One task per connection, held in a set; done callbacks surface errors; stop, wait, then cancel on shutdown |
| [4. Concurrent web requests](chapter-04-concurrent-web-requests-summary.md) | `gather` (input order, no cancellation); `TaskGroup` (cancel on failure); `as_completed` (as they finish); `wait` (done and pending sets) |
| [5. Non-blocking database drivers](chapter-05-non-blocking-database-drivers-summary.md) | asyncpg, pools sized for the database, cursors for large results, savepoints |
| [6. Handling CPU-bound work](chapter-06-handling-cpu-bound-work-summary.md) | `ProcessPoolExecutor` with `run_in_executor`; MapReduce and chunk size; sharing a `Value` through `initializer` |
| [7. Handling blocking work with threads](chapter-07-handling-blocking-io-threads-summary.md) | `to_thread` for blocking libraries; locks and deadlocks; an event loop in its own thread; GIL-releasing C code |
| [8. Streams](chapter-08-streams-and-network-protocols-summary.md) | Protocols and transports; `start_server`, `StreamReader`, `StreamWriter`, `drain()`; a chat server |
| [9. Web applications](chapter-09-web-applications-summary.md) | aiohttp server; ASGI vs. WSGI; Starlette `lifespan`; Django async views; WebSockets |
| [10. Microservices](chapter-10-microservices-resilience-summary.md) | A backend-for-frontend with timeouts and partial results; retries with back-off and jitter; a circuit breaker |
| [11. Synchronization](chapter-11-synchronization-summary.md) | Races happen only across `await`; `Lock`, `BoundedSemaphore`, `Event`, `Condition` |
| [12. Asynchronous queues](chapter-12-asynchronous-queues-summary.md) | Bounded queues for backpressure; `task_done` in `finally`; background work in web apps; crawler; priority ties |
| [13. Managing subprocesses](chapter-13-managing-subprocesses-summary.md) | `create_subprocess_exec`; `communicate()` vs. streaming; the pipe deadlock; killing on timeout |
| [14. Advanced asyncio](chapter-14-advanced-asyncio-summary.md) | `ContextVar` for per-task state; `sleep(0)`; uvloop via `loop_factory`; a toy event loop |

## Do not confuse

- A coroutine function and a coroutine object. Calling an `async def` function returns a coroutine object, which does nothing until it is awaited or wrapped in a task.
- Concurrency and parallelism. asyncio gives concurrent I/O on one thread. CPU-bound Python needs a `ProcessPoolExecutor` (or the free-threaded build) to run in parallel.
- `gather`, `TaskGroup`, and `wait`. `gather` raises the first exception but does not cancel the other awaitables. `TaskGroup` cancels them and raises an `ExceptionGroup`. `wait` never raises, and you inspect each task's `.exception()`. `gather` keeps input order; `wait` returns unordered sets.
- `run_in_executor(None, fn)` and a process pool. `None` means the default thread pool, which suits blocking I/O but not CPU-bound Python. Pass a `ProcessPoolExecutor` explicitly for that.
- `asyncio.Lock` and `threading.Lock`. `asyncio.Lock` is awaited and coordinates coroutines on one loop. `threading.Lock` blocks a thread. Neither works in the other's place. Creating an `asyncio.Lock` at module level is fine on 3.10+, but never share one across event loops (several `asyncio.run` calls, a new loop per test).
- ASGI and WSGI. A WSGI app is a plain function call, so it cannot `await` or hold WebSockets. ASGI apps are coroutines served by Uvicorn, Hypercorn, or Granian.
- Bounded and unbounded queues. An unbounded `asyncio.Queue` grows without limit when producers outrun consumers. Set `maxsize` in production, except where workers also produce work.

## Practice (15 to 25 minutes)

Build a URL fetcher that limits concurrency with a semaphore and reports each result as it arrives:

```python
import asyncio
import aiohttp

URLS = [f'https://httpbin.org/delay/{i % 3}' for i in range(12)]

async def fetch(session: aiohttp.ClientSession, sem: asyncio.Semaphore, url: str) -> tuple[str, int]:
    async with sem:                               # at most 3 requests at once
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as r:
                return (url, r.status)
        except (aiohttp.ClientError, TimeoutError):
            return (url, -1)

async def main():
    sem = asyncio.Semaphore(3)
    async with aiohttp.ClientSession() as session:
        tasks = [asyncio.create_task(fetch(session, sem, url)) for url in URLS]
        for next_done in asyncio.as_completed(tasks):
            url, status = await next_done
            print(f'{status}  {url}')

asyncio.run(main())
```

The same code is in [`main.py`](main.py); run it with `uv run main.py`. Then extend it. Add retries with exponential back-off and jitter (Chapter 10). Add a circuit breaker that opens after 3 consecutive failures. Watch how `as_completed` prints results in the order they finish, not the order of `URLS`.

## Self-check

1. Why does `asyncio.run(main())` not give you CPU parallelism, even on a multi-core machine?
2. If a coroutine calls `requests.get()`, what happens to all the other running tasks?
3. What is the difference between `asyncio.gather(*tasks, return_exceptions=True)` and a bare `gather`?
4. When is it safe to change shared state in asyncio without a lock?
5. Why should you set `maxsize` on a production `asyncio.Queue`?
6. Why does `await asyncio.sleep(0)` let other tasks run when a loop with no `await` does not?

Answer cues:

1. asyncio runs on one thread. Use a `ProcessPoolExecutor` for CPU parallelism.
2. The event loop's thread is blocked, so no other task runs until `requests.get()` returns.
3. With `return_exceptions=True`, exceptions are returned in the results list. A bare `gather` raises the first exception at once, and the other tasks keep running without being cancelled. Use `TaskGroup` to cancel them on failure.
4. When there is no `await` between reading that state and writing it.
5. Without a bound, a slow consumer lets the queue, and memory, grow without limit.
6. `sleep(0)` suspends the coroutine for one loop iteration so other tasks can run. Without an `await`, the coroutine never gives up control.

Next: [Using Asyncio in Python](../using-asyncio-python/README.md) is a shorter book on the same topic from a different angle. [High Performance Python, Ch. 10](../high-performance-python/chapter-10-multiprocessing-summary.md) covers CPU-bound multiprocessing in depth.

## About this book

- Title: [Python Concurrency with asyncio](https://www.manning.com/books/python-concurrency-with-asyncio)
- Author: Matthew Fowler
- Publisher: Manning Publications, 2022
- ISBN: 9781617298660
- Source code: https://github.com/concurrency-in-python-with-asyncio
