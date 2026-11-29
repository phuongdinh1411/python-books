# Chapter 21 – Asynchronous Programming

## Core Idea
`asyncio` uses a **single-threaded event loop** to handle thousands of concurrent I/O operations. Native coroutines (`async def` / `await`) are cooperative: they explicitly yield control when waiting for I/O, allowing other tasks to run. This makes async code efficient but requires that **blocking calls never appear in the event loop**.

## Core Concepts

| Term | Meaning |
|---|---|
| **Coroutine function/object** | Calling `async def` creates a coroutine object; awaiting it or scheduling it in a task drives execution |
| **Task** | A coroutine scheduled to run concurrently via `asyncio.create_task()` |
| **Awaitable** | Object that can be `await`ed: coroutines, tasks, futures |
| **Event loop** | Scheduler that runs tasks, handles I/O, and timers |

## Reading Async Code (Guido's Trick)
Read `await` as a potential suspension point: if the awaitable is not ready, return control until it can resume. An already-completed awaitable may not suspend at all:
```python
async def probe(domain: str) -> tuple[str, bool]:
    loop = asyncio.get_running_loop()
    try:
        await loop.getaddrinfo(domain, None)  # suspend; other tasks run here
    except socket.gaierror:
        return domain, False
    return domain, True
```

## Task-Based Concurrency
```python
async def main():
    async with asyncio.TaskGroup() as tg:        # Python 3.11+
        t1 = tg.create_task(coro1())
        t2 = tg.create_task(coro2())
    # both tasks complete before here; exceptions propagate

# Older style:
tasks = [asyncio.create_task(coro(x)) for x in data]
results = await asyncio.gather(*tasks)
```

## Downloading with asyncio + HTTPX
```python
import asyncio, httpx

async def download_one(client: httpx.AsyncClient, cc: str, base_url: str):
    url = f'{base_url}/{cc.lower()}.gif'
    resp = await client.get(url, timeout=6.1, follow_redirects=True)
    resp.raise_for_status()
    return resp.content

async def download_all(ccs, base_url):
    async with httpx.AsyncClient() as client:
        tasks = [asyncio.create_task(download_one(client, cc, base_url)) for cc in ccs]
        return await asyncio.gather(*tasks)

asyncio.run(download_all(CC_LIST, BASE_URL))
```

## Throttling with Semaphores
```python
semaphore = asyncio.Semaphore(MAX_CONCURRENT)

async def download_one(client, cc, semaphore):
    async with semaphore:   # limits concurrency
        return await client.get(url)
```

## `asyncio.as_completed`
Process results as each completes, not waiting for all:
```python
async def main():
    async with httpx.AsyncClient() as client:
        coros = [download_one(client, cc) for cc in ccs]
        for coro in asyncio.as_completed(coros):
            result = await coro
            process(result)
```

## Delegating to Executors (Blocking Code)
Never call blocking functions in the event loop. Offload to a thread executor:
```python
async def get_flag(client, cc):
    loop = asyncio.get_running_loop()
    img = await loop.run_in_executor(None, blocking_io_call, args)
    return img
```

## Asynchronous Context Managers and Iterators
```python
async with aiofiles.open('data.txt') as f:   # __aenter__ / __aexit__
    content = await f.read()

async for record in async_db_cursor:          # __aiter__ / __anext__
    process(record)

async def gen():
    for item in data:
        await asyncio.sleep(0)
        yield item   # async generator function
```

## Writing Async Servers
```python
# FastAPI
from fastapi import FastAPI
app = FastAPI()

@app.get('/flags/{cc}')
async def get_flag(cc: str):
    return await fetch_flag(cc)
```

## The All-or-Nothing Problem
You cannot use `await` inside a regular function. Callers that directly await async results generally become async too, but pure synchronous helpers can still be called normally. A synchronous entry point can use `asyncio.run(main())`; it cannot do so inside an already-running loop in the same thread. Bridges such as `asyncio.to_thread` handle blocking synchronous APIs.

## How asyncio Does NOT Work
- It is NOT magically concurrent for CPU-bound tasks
- Any **blocking call** (file I/O without asyncio, `time.sleep`, heavy computation) will **stall the event loop** and all other tasks
- asyncio only helps when the bottleneck is genuinely I/O waiting

## Task lifetime, cancellation, and backpressure

Modern supplement (Python 3.11+): `TaskGroup` scopes child tasks. On a non-cancellation child failure, it cancels siblings, waits for cleanup, and raises failures as an exception group. `gather` normally propagates the first exception without automatically canceling all siblings. Choose the failure policy deliberately.

Cancellation is cooperative: `task.cancel()` requests a `CancelledError` at a suspension point. Put cleanup in `finally` and normally re-raise cancellation if you catch it. `CancelledError` inherits from `BaseException`, not `Exception`. Python 3.11+ provides `asyncio.timeout(seconds)` to scope a time budget; catch its `TimeoutError` outside the context manager. A timeout cancels async waiting; it does not necessarily stop a thread, remote request, or external side effect.

A semaphore limits active work but not the number of tasks created. For very large streams, use a fixed worker group with a bounded `asyncio.Queue` so producers wait when consumers fall behind. Async code can still race across read-await-write sequences.

## Multi-request workflows, TCP streams, and asynchronous types

The enhanced flags downloader separates expected not-found results from failures and limits concurrent requests with a semaphore. The next variant awaits both the image and `metadata.json`, preserving both results in ordinary local variables so the country name can be used in the filename. Sequential awaits within one download do not prevent other downloads from progressing; they avoid nested callback closures rather than automatically parallelizing the two requests.

In the plain-iteration form of `asyncio.as_completed`, each yielded object is a coroutine to await, not necessarily the original submitted task. Do not use it as a key into a mapping of original tasks. The book carries country-code context in a custom download exception instead. Version supplement: Python 3.13+ also supports async iteration of `as_completed`, which can yield the original task/future objects when supplied.

The Unicode search examples reuse Chapter 4's character-name metadata through an inverted index. The FastAPI service presents HTTP/HTML results; `tcp_mojifinder.py` instead uses `asyncio.start_server` directly. Its connection callback receives a `StreamReader` and `StreamWriter`; `partial(finder, index)` binds the shared index while preserving the required two-argument callback shape.

The handler awaits `reader.readline()`, decodes incoming bytes, queries the index, and encodes outgoing lines. `writer.write`/`writelines` are synchronous buffer operations; `await writer.drain()` applies flow control when needed, not a guarantee that the remote peer has consumed the data. Close with `writer.close()` followed by `await writer.wait_closed()`, ideally in `finally` to cover failure paths. The supervisor awaits `server.serve_forever()` inside the server's async context so it does not return and end `asyncio.run` immediately.

The domain-probing examples await `loop.getaddrinfo`; `multi_probe` yields completed results from an async generator. Consume it with `async for`, or collect with an async comprehension. `contextlib.asynccontextmanager` wraps an async generator yielding exactly once; async cleanup needs the same exceptional-exit discipline as synchronous cleanup.

An `async def` coroutine's return annotation is its awaited result type. An object storing that call can have type `Coroutine[YieldType, SendType, ReturnType]` or the simpler `Awaitable[ReturnType]`. An async generator is instead `AsyncIterator[T]` or `AsyncGenerator[YieldType, SendType]`; it cannot `return` a value. Produced parameters are covariant and send parameters are contravariant.

`async`/`await` protocols are language features, not owned by asyncio. The book compares Curio to show another runtime driving native coroutines. Scheduling, cancellation, and task ownership APIs vary by runtime.

### Focused example: a low-level asynchronous TCP service

This minimal loopback service demonstrates the book's reader/writer callback, `partial` binding, byte/text boundary, flow control, and cleanup. It substitutes uppercase conversion for the character-name index and needs no external service.

```python
import asyncio
from functools import partial

async def handle(prefix, finished, reader, writer):
    try:
        line = await reader.readline()
        query = line.decode('utf-8').strip()
        writer.write((prefix + query.upper() + '\n').encode('utf-8'))
        await writer.drain()
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        finally:
            finished.set()

async def exercise():
    finished = asyncio.Event()
    callback = partial(handle, 'result:', finished)
    server = await asyncio.start_server(callback, '127.0.0.1', 0)
    async with server:
        port = server.sockets[0].getsockname()[1]
        reader, writer = await asyncio.open_connection('127.0.0.1', port)
        try:
            writer.write('café\n'.encode('utf-8'))
            await writer.drain()
            response = await reader.readline()
            assert response.decode('utf-8') == 'result:CAFÉ\n'
        finally:
            writer.close()
            await writer.wait_closed()
        await finished.wait()

asyncio.run(asyncio.wait_for(exercise(), timeout=5))
```

The test keeps the loop alive by awaiting its client and handler. A continuously serving application instead awaits `server.serve_forever()`. The server's context manages listening sockets; individual handlers still need their own cleanup and error policy. The port is selected by the OS, avoiding a hard-coded-port collision. Real services additionally need request-size limits, idle timeouts, and task supervision.

Source: pp. 778–782, 787–797, 799–810, 811–825, and 825–827. `TaskGroup` and `asyncio.timeout` below are Python 3.11+ supplements, not the book's 2022 API baseline.

## Worked example (standalone)

Python 3.11+; no network or third-party dependencies:

```python
import asyncio

async def main():
    semaphore = asyncio.Semaphore(2)
    active = 0
    peak = 0
    results = {}

    async def work(value):
        nonlocal active, peak
        async with semaphore:
            active += 1
            peak = max(peak, active)
            try:
                await asyncio.sleep(0)  # yield to other tasks
                results[value] = value * value
            finally:
                active -= 1

    async with asyncio.TaskGroup() as group:
        for value in range(5):
            group.create_task(work(value))

    assert results == {value: value * value for value in range(5)}
    assert 1 <= peak <= 2
    assert active == 0

    started = asyncio.Event()
    cleaned = asyncio.Event()

    async def service():
        try:
            started.set()
            await asyncio.Event().wait()
        finally:
            cleaned.set()

    task = asyncio.create_task(service())
    await started.wait()
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass
    assert cleaned.is_set()

    try:
        async with asyncio.timeout(0):  # expires at the next loop iteration
            await asyncio.Event().wait()
    except TimeoutError:
        pass
    else:
        raise AssertionError('uncompleted wait must time out')

asyncio.run(main())
```

## Practice and self-check

1. Predict: is `await work(1); await work(2)` concurrent?
2. Implement: make one TaskGroup child fail while a sibling waits; verify sibling cleanup and handle the resulting `ExceptionGroup` with `except*`.
3. Decide: semaphore alone or a bounded queue for a million incoming jobs?

<details>
<summary>Answer cues</summary>

1. Those two calls run sequentially. Schedule both tasks first to overlap their waiting.
2. Signal that the sibling has started before triggering failure, then assert its `finally` runs.
3. A bounded queue with a fixed number of consumers bounds pending work as well as active work.

</details>

Related: [concurrency trade-offs](chapter-19-concurrency-models-summary.md), [executor limits](chapter-20-concurrent-executors-summary.md). Reference: [asyncio task lifecycle](https://docs.python.org/3/library/asyncio-task.html).

## Closing Thoughts
`asyncio` shines for high-concurrency I/O: thousands of simultaneous network connections with minimal overhead compared to threads. The mental model is: all tasks share one thread; they take turns; you explicitly mark suspension points with `await`. The critical discipline is: **never block the event loop**. Use `run_in_executor` to offload blocking calls, and `asyncio.Semaphore` to throttle concurrency.
