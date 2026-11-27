# Chapter 4 – Concurrent Web Requests

## Core Idea
Chapter 4 introduces `aiohttp` for async HTTP and then teaches the three main asyncio APIs for running multiple coroutines concurrently: `gather`, `as_completed`, and `wait`. Each has different trade-offs around exception handling, ordering, and cancellation.

---

## aiohttp Basics

`aiohttp` is an async-native HTTP client/server library. It replaces `requests` for asyncio programs.

```python
import aiohttp, asyncio

async def fetch_status(session, url: str) -> int:
    async with session.get(url) as response:
        return response.status

async def main():
    async with aiohttp.ClientSession() as session:
        status = await fetch_status(session, 'https://www.example.com')
        print(status)   # 200

asyncio.run(main())
```

### Asynchronous context managers
`async with` works like `with` but supports `__aenter__` / `__aexit__` coroutines, allowing setup and teardown to be non-blocking.

### Setting timeouts
```python
from aiohttp import ClientTimeout

timeout = ClientTimeout(total=1.0)   # 1-second total timeout
async with aiohttp.ClientSession(timeout=timeout) as session:
    ...
```

---

## `asyncio.gather` — Run All, Return All

`gather` takes an iterable of awaitables and runs them concurrently. It returns a list of results in the **same order** as the input.

```python
results = await asyncio.gather(
    fetch_status(session, 'https://example.com'),
    fetch_status(session, 'https://python.org'),
    fetch_status(session, 'https://aiohttp.readthedocs.io'),
)
# [200, 200, 200]  — always in input order
```

### Exception handling with gather
By default, `gather` propagates the first exception immediately, but the other awaitables keep running and are **not** cancelled; their results are simply lost. Use `asyncio.TaskGroup` (3.11+) when one failure should cancel the rest.

```python
# Suppress exceptions — get results OR exceptions per item
results = await asyncio.gather(*coroutines, return_exceptions=True)
for result in results:
    if isinstance(result, Exception):
        print('Error:', result)
    else:
        print('Status:', result)
```

**When to use:** you need *all* results and their order matters, or you want a simple fan-out/fan-in.

---

## `asyncio.as_completed` — Process Results As They Arrive

`as_completed` wraps each awaitable in a task and yields futures in **completion order** (fastest first).

```python
import asyncio
from aiohttp import ClientSession

async def main():
    async with ClientSession() as session:
        requests = [fetch_status(session, url) for url in urls]
        for future in asyncio.as_completed(requests):
            status = await future
            print(f'Got status: {status}')   # printed as each response arrives
```

### With timeout
`timeout=` is **one deadline for the whole loop**, not per request. Once it passes, every remaining `await` raises `TimeoutError`, and the slow tasks keep running until you cancel them:
```python
tasks = [asyncio.create_task(fetch_status(session, url)) for url in urls]
for future in asyncio.as_completed(tasks, timeout=2.0):
    try:
        status = await future
    except asyncio.TimeoutError:
        print('Deadline passed')
for task in tasks:
    task.cancel()                     # no-op for tasks that already finished
```

For a per-request limit, put the timeout inside the coroutine:
```python
async def fetch_status_within(session, url: str, seconds: float = 2.0) -> int:
    async with asyncio.timeout(seconds):    # 3.11+
        return await fetch_status(session, url)
```

**When to use:** you want to process results incrementally (e.g., update a progress bar, pipeline outputs).

---

## `asyncio.wait` — Fine-Grained Control

`wait` gives the most control. It takes a set of awaitables and returns two sets: `done` and `pending`.

```python
done, pending = await asyncio.wait(tasks, timeout=1.0)

for task in done:
    print(task.result())

for task in pending:
    task.cancel()
```

### Return conditions (`return_when` parameter)

| Constant | Returns when… |
|---|---|
| `ALL_COMPLETED` (default) | All tasks finish |
| `FIRST_COMPLETED` | Any one task finishes |
| `FIRST_EXCEPTION` | Any one task raises an exception |

```python
# Stop as soon as the first task finishes
done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
```

### Watching for exceptions
`wait` does **not** raise exceptions automatically. You must inspect each done task:
```python
done, _ = await asyncio.wait(tasks)
for task in done:
    if task.exception():
        print('Error:', task.exception())
    else:
        print('Result:', task.result())
```

### Always wrap coroutines in tasks first
Since 3.11, passing raw coroutines to `wait` raises `TypeError`:
```python
tasks = [asyncio.create_task(coro) for coro in coroutines]
done, pending = await asyncio.wait(tasks)
```

---

## Comparison Table

| API | Order of results | Exception behaviour | Best for |
|---|---|---|---|
| `gather` | Input order | Raises first exception; others keep running (or `return_exceptions=True`) | Fan-out + collect all |
| `as_completed` | Completion order | Raises per item as you iterate; `timeout` is one overall deadline | Streaming / pipelines |
| `wait` | Unordered sets | Never raises; you inspect tasks | Fine-grained control, timeouts, partial completion |

---

## Key Takeaways
- `gather` is the everyday workhorse: results come back in input order, and the first exception is raised **without cancelling** the siblings.
- `TaskGroup` is the cancel-on-failure alternative: siblings are cancelled and errors arrive as an `ExceptionGroup`, caught with `except*`.
- `as_completed` streams results as they finish; its `timeout` is one global deadline, so use `asyncio.timeout()` inside each coroutine for per-request limits.
- `wait` gives `FIRST_COMPLETED`/`FIRST_EXCEPTION` and per-task inspection. It takes tasks, not coroutines, and never cancels `pending`; cancel them yourself or they leak.
