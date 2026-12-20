# Chapter 4: Concurrent web requests

## Core idea
The chapter introduces `aiohttp` for asynchronous HTTP and then the three asyncio functions for running many awaitables at once: `gather`, `as_completed`, and `wait`. They differ in result order, in how they report exceptions, and in what happens to the other tasks when one fails or a timeout passes.

## aiohttp basics

`aiohttp` is an asynchronous HTTP client and server. In asyncio code it takes the place of `requests`.

```python
import asyncio
import aiohttp

async def fetch_status(session: aiohttp.ClientSession, url: str) -> int:
    async with session.get(url) as response:
        return response.status

async def main():
    async with aiohttp.ClientSession() as session:
        status = await fetch_status(session, 'https://www.example.com')
        print(status)   # 200

asyncio.run(main())
```

A `ClientSession` owns a connection pool. Create one per application (or per long-lived component) and reuse it. A new session per request opens new TCP and TLS connections every time.

`async with` is the asynchronous form of `with`: it calls the coroutines `__aenter__` and `__aexit__`, so setup and teardown can await network I/O.

Set timeouts on the session, or override them per request:

```python
# fragment
timeout = aiohttp.ClientTimeout(total=1.0)        # whole request, including the body
async with aiohttp.ClientSession(timeout=timeout) as session:
    async with session.get(url, timeout=aiohttp.ClientTimeout(total=5)) as r:
        ...
```

`httpx` is a common alternative with both a sync and an async client and an API close to `requests`.

## `asyncio.gather`: run all, collect all

`gather` runs awaitables concurrently and returns their results as a list in input order, whatever order they finish in.

```python
# fragment
results = await asyncio.gather(
    fetch_status(session, 'https://example.com'),
    fetch_status(session, 'https://python.org'),
    fetch_status(session, 'https://docs.aiohttp.org'),
)
# [200, 200, 200], in input order
```

By default the first exception propagates to the caller at once. The other awaitables keep running and are not cancelled, and their results are lost. With `return_exceptions=True`, exceptions are returned in the list in place of results:

```python
# fragment
results = await asyncio.gather(*coroutines, return_exceptions=True)
for result in results:
    if isinstance(result, Exception):
        print('Error:', result)
    else:
        print('Status:', result)
```

Use `gather` when you need every result in a known order.

Since the book, Python 3.11 added `asyncio.TaskGroup`. When one task fails, the group cancels the others and raises an `ExceptionGroup` with every failure, which you handle with `except*`:

```python
# fragment
try:
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(fetch_status(session, url)) for url in urls]
    statuses = [t.result() for t in tasks]
except* aiohttp.ClientError as eg:
    print(f'{len(eg.exceptions)} request(s) failed')
```

Use `TaskGroup` when the results only make sense together and a failure should stop the rest.

## `asyncio.as_completed`: results as they arrive

`as_completed` yields awaitables in completion order, fastest first.

```python
# fragment
async def main():
    async with aiohttp.ClientSession() as session:
        pending = [fetch_status(session, url) for url in urls]
        for next_done in asyncio.as_completed(pending):
            status = await next_done
            print(f'Got status: {status}')   # printed as each response arrives
```

Since 3.13, `as_completed` also supports `async for`, and it then yields the original tasks, so you can tell which request finished:

```python
# fragment
tasks = {asyncio.create_task(fetch_status(session, u)): u for u in urls}
async for task in asyncio.as_completed(tasks):
    print(tasks[task], task.result())
```

`timeout=` sets one deadline for the whole iteration, not one per request. When it passes, each remaining `await` raises `TimeoutError`, and the slow tasks keep running until you cancel them:

```python
# fragment
tasks = [asyncio.create_task(fetch_status(session, url)) for url in urls]
for next_done in asyncio.as_completed(tasks, timeout=2.0):
    try:
        status = await next_done
    except TimeoutError:
        print('Deadline passed')
for task in tasks:
    task.cancel()                     # no effect on tasks that already finished
```

For a limit per request, put the timeout inside the coroutine:

```python
# fragment
async def fetch_status_within(session, url: str, seconds: float = 2.0) -> int:
    async with asyncio.timeout(seconds):    # 3.11+
        return await fetch_status(session, url)
```

Use `as_completed` when you can act on each result alone, for example to update a progress bar or pass items to the next stage.

## `asyncio.wait`: sets of done and pending tasks

`wait` takes tasks and returns two sets, `done` and `pending`. It gives the most control and does the least for you.

```python
# fragment
done, pending = await asyncio.wait(tasks, timeout=1.0)

for task in done:
    print(task.result())

for task in pending:
    task.cancel()
```

`return_when` controls when it returns:

| Constant | Returns when |
|---|---|
| `ALL_COMPLETED` (default) | Every task has finished |
| `FIRST_COMPLETED` | At least one task has finished |
| `FIRST_EXCEPTION` | A task raises, or all finish |

```python
# fragment
done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
```

`wait` never raises a task's exception. Check each finished task:

```python
# fragment
done, _ = await asyncio.wait(tasks)
for task in done:
    if task.exception():
        print('Error:', task.exception())
    else:
        print('Result:', task.result())
```

Since 3.11, `wait` accepts only tasks and futures. Passing coroutines raises `TypeError`, so wrap them first:

```python
# fragment
tasks = [asyncio.create_task(coro) for coro in coroutines]
done, pending = await asyncio.wait(tasks)
```

`wait` never cancels the tasks in `pending`. Cancel them yourself, or they keep running.

## Comparison

| API | Result order | When a task fails | Best for |
|---|---|---|---|
| `gather` | Input order | Raises the first exception; the others keep running. Or returns exceptions with `return_exceptions=True` | Fan out, collect everything |
| `TaskGroup` | Input order (read `task.result()`) | Cancels the others; raises `ExceptionGroup` | All-or-nothing work |
| `as_completed` | Completion order | Raises when you await that item; `timeout` is one overall deadline | Processing results one by one |
| `wait` | Unordered sets | Never raises; you inspect each task | Racing tasks, partial results, custom timeouts |

## Takeaways
- Reuse one `ClientSession`, and set timeouts on it.
- `gather` returns results in input order. Its first exception does not cancel the other awaitables.
- `TaskGroup` cancels the others on failure and reports every error in an `ExceptionGroup`.
- `as_completed` hands you results as they finish. Its `timeout` covers the whole loop, so use `asyncio.timeout()` inside each coroutine for per-request limits.
- `wait` takes tasks, not coroutines, never raises, and never cancels `pending`.

## Interview questions

1. You fan out 20 requests with `gather` and one raises. What happens to the other 19?
   <details><summary>Answer</summary>

   They keep running, because `gather` does not cancel anything by default. The caller gets the first exception, and the other results are discarded when they arrive. Use `return_exceptions=True` to collect everything, or `TaskGroup` to cancel the rest when one fails.

   </details>

2. How do you call three replicas and use whichever answers first?
   <details><summary>Answer</summary>

   Create three tasks, `await asyncio.wait(tasks, return_when=FIRST_COMPLETED)`, take the result from `done` (checking it did not fail), and cancel everything in `pending`. Without the cancel, the slower requests keep using connections and server capacity.

   </details>

3. What is wrong with `for f in asyncio.as_completed(tasks, timeout=2)` when you want each request to have 2 seconds?
   <details><summary>Answer</summary>

   The timeout is one deadline for the whole iteration, measured from the call. After 2 seconds every remaining item raises `TimeoutError`, however long each one has actually run, and the tasks are not cancelled. Put `asyncio.timeout(2)` (or `ClientTimeout`) inside each request instead.

   </details>
