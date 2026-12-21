# Chapter 3: Asyncio walk-through

## Core idea

This chapter carries most of the book's technical content. It builds up the asyncio API from coroutines through the event loop, tasks, futures, `async with`, `async for`, async generators, and async comprehensions, and ends with how to start and stop a program cleanly.

## Quickstart

```python
import asyncio, time

async def main():
    print(f'{time.ctime()} Hello!')
    await asyncio.sleep(1.0)
    print(f'{time.ctime()} Goodbye!')

asyncio.run(main())
```

Most application code needs only five operations:

1. Start the event loop with `asyncio.run()`.
2. Define `async def` functions and call them.
3. Create tasks with `asyncio.create_task()`.
4. Wait for several tasks with `asyncio.gather()`.
5. Run blocking code in a thread with `loop.run_in_executor()`.

## The tower of asyncio

The book arranges the API in tiers, from the language features at the bottom to the high-level networking API at the top.

| Tier | Concept | What you use | Who needs it |
|---|---|---|---|
| 9 | Streams | `StreamReader`, `StreamWriter`, `open_connection()`, `start_server()` | Application developers |
| 8 | Protocols | `Protocol` class | Framework authors |
| 7 | Transports | `BaseTransport` | Framework authors |
| 6 | Tools | `asyncio.Queue` | Application developers |
| 5 | Executors | `run_in_executor()` | Application developers |
| 4 | Tasks | `asyncio.Task`, `create_task()` | Application developers |
| 3 | Futures | `asyncio.Future` | Framework authors |
| 2 | Event loop | `asyncio.run()`, `BaseEventLoop` | Application developers |
| 1 | Coroutines | `async def`, `await`, `async with`, `async for` | Application developers |

## Coroutines

- An `async def` function is a coroutine function, not a coroutine. Calling it returns a coroutine object: `coro = f()`.
- The event loop drives a coroutine by calling `.send(None)` on it.
- A coroutine finishes by raising `StopIteration`, which carries the return value.
- Cancellation works by throwing `CancelledError` into the coroutine with `.throw()`.
- Handle `CancelledError` by cleaning up and letting it propagate. Do not swallow it and carry on.

```python
async def main():
    try:
        while True:
            await asyncio.sleep(0)
    except asyncio.CancelledError:
        # do cleanup, then let it propagate (or just let it exit)
        print("Cancelled, cleaning up...")
        raise  # re-raise is idiomatic
```

## The event loop

- Use `asyncio.get_running_loop()`. It works inside a coroutine or a callback running on the event-loop thread.
- Avoid `asyncio.get_event_loop()` in new code. Its behavior outside a running loop has changed between Python versions, and it can raise `RuntimeError`.
- Since Python 3.7, write `asyncio.create_task(coro)` rather than `loop.create_task(coro)`.

## Tasks and futures

| | `Future` | `Task` |
|---|---|---|
| Represents | Any result that will be available later | A running coroutine |
| Created by | `asyncio.Future()` | `asyncio.create_task(coro)` |
| Result comes from | `.set_result(val)` | The coroutine's `return` value |
| Can be cancelled | Yes | Yes |

`Task` is a subclass of `Future`. Use `create_task()` in application code; `ensure_future()` is a utility for framework authors.

`asyncio.gather(*tasks)` returns results in the order of its arguments when every task succeeds. By default the first exception propagates to the caller at once, and the other tasks keep running; they are not cancelled. Pass `return_exceptions=True` to get failures back as results.

Python 3.11 added `asyncio.TaskGroup`, which scopes task lifetime: it waits for its children and cancels the rest when one fails with an exception other than cancellation. It also added `asyncio.timeout()` for bounded waits. In both cases, do not swallow cancellation.

## Async context managers: `async with`

```python
from contextlib import asynccontextmanager

@asynccontextmanager
async def web_page(url):
    data = await download_webpage(url)  # can await here
    try:
        yield data
    finally:
        await update_stats(url)  # attempted even if the body raises

async def main():
    async with web_page('google.com') as data:
        process(data)
```

`@asynccontextmanager` from `contextlib` covers the simple cases. If the setup or teardown calls blocking code you cannot change, run that code with `run_in_executor()` inside the context manager.

## Async iterators: `async for`

An async iterator implements two methods:

- `def __aiter__(self)`, which returns `self`
- `async def __anext__(self)`, which returns the next value or raises `StopAsyncIteration`

```python
async for value in OneAtATime(redis, keys):
    await do_something_with(value)
```

## Async generators

An `async def` function that contains `yield` is an async generator. It is much shorter than a class with `__aiter__` and `__anext__`:

```python
async def one_at_a_time(redis, keys):
    for k in keys:
        value = await redis.get(k)
        yield value

async for value in one_at_a_time(redis, keys):
    await process(value)
```

## Async comprehensions

```python
result = [x async for x in async_generator()]           # list
result = {x: y async for x, y in async_generator()}     # dict
result = {x async for x in async_generator()}           # set
result = [await f(x) async for f, x in async_generator()]  # with await
```

## Startup and shutdown

The standard entry point:

```python
async def main():
    pass  # replace with your app logic

try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("Bye!")
```

When `main()` returns, `asyncio.run()` collects the tasks that are still pending, cancels them (raising `CancelledError` inside each), gathers them with `return_exceptions=True`, and closes the loop.

Rules for shutdown:

- Do not create new tasks inside a `CancelledError` handler. `asyncio.run()` has already collected the pending tasks and will not await the new ones.
- During shutdown, gather with `return_exceptions=True` so that one failure does not stop the others from finishing.
- A production service should handle `SIGTERM` as well as `KeyboardInterrupt`.
- After the first shutdown signal, ignore further signals so the shutdown does not start twice.

## Blocking code in async programs

A blocking call freezes the event loop and every task on it. Run code that you cannot convert to async in an executor:

```python
import asyncio
import time

def blocking_io():
    time.sleep(1)  # this would freeze the event loop!
    return "done"

async def main():
    loop = asyncio.get_running_loop()
    result = await loop.run_in_executor(None, blocking_io)
```

## Takeaways

- An `async def` function returns a coroutine object, which does not run until it is awaited or scheduled.
- `await` marks where the event loop may switch to another coroutine.
- Use `asyncio.run()` as the entry point; it manages the loop's lifecycle.
- Use `create_task()` to run coroutines concurrently and `gather()` to wait for several of them.
- For blocking I/O, use `asyncio.to_thread(blocking_fn)` (Python 3.9 and later) or the default thread executor. For CPU-bound Python on GIL-enabled CPython, pass a process pool to `run_in_executor()`.
- A clean shutdown cancels every task and waits for it to finish, and `asyncio.run()` does this for you.
- `async with`, `async for`, and async generators are the async forms of patterns you already know.
