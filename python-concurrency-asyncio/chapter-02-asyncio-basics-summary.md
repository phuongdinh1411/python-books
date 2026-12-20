# Chapter 2: asyncio basics

## Core idea
This chapter covers the core asyncio API: coroutines, tasks, futures, and awaitables. It shows how to run tasks concurrently, cancel them, and set timeouts, how to time coroutines, and the two most common mistakes, CPU-bound work and blocking library calls inside a coroutine.

## Coroutines

`async def` defines a coroutine function. Calling it returns a coroutine object and runs none of its body. The body runs when the object is awaited or wrapped in a task.

```python
import asyncio

async def my_coroutine() -> int:
    return 42

async def main():
    coro = my_coroutine()   # <coroutine object my_coroutine at 0x...>; nothing has run
    result = await coro     # runs now; result == 42
    print(result)

asyncio.run(main())
```

`await expr` suspends the current coroutine until `expr` completes, and the event loop runs other tasks in the meantime. `await` is valid only inside `async def` (and at the top level of the `python -m asyncio` REPL).

`asyncio.sleep(n)` suspends the coroutine for `n` seconds without blocking the thread. The book uses it to stand in for I/O.

```python
async def countdown():
    for i in range(3, 0, -1):
        print(i)
        await asyncio.sleep(1)    # other tasks run during this second
```

Awaiting coroutines one after another does not make them concurrent. `await delay(1); await delay(2)` takes 3 seconds, because the second call does not start until the first returns.

## Tasks

A task wraps a coroutine and schedules it on the event loop at once. The task runs concurrently with the code that created it, and you await it later when you need the result.

```python
import asyncio

async def delay(seconds: float) -> float:
    await asyncio.sleep(seconds)
    return seconds

async def main():
    task1 = asyncio.create_task(delay(1))
    task2 = asyncio.create_task(delay(2))
    await task1
    await task2       # total time ≈ 2 s, not 3 s

asyncio.run(main())
```

Both tasks are scheduled before either is awaited, so their sleeps overlap. Keep a reference to every task you create: the event loop holds tasks only weakly, and a task with no other reference can be garbage-collected before it finishes.

Since the book, Python 3.11 added `asyncio.TaskGroup`. It awaits every task when the `async with` block exits and cancels the rest if one fails:

```python
async def main():
    async with asyncio.TaskGroup() as tg:
        t1 = tg.create_task(delay(1))
        t2 = tg.create_task(delay(2))
    print(t1.result(), t2.result())    # both done here
```

## Cancellation and timeouts

`task.cancel()` asks the task to stop. The next time the task is suspended at an `await`, `CancelledError` is raised inside it. Awaiting the cancelled task re-raises `CancelledError` in the caller.

```python
async def main():
    task = asyncio.create_task(delay(10))
    await asyncio.sleep(1)
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        print('Task was cancelled')
```

A coroutine can catch `CancelledError` to clean up, but it should re-raise it. Swallowing it breaks `TaskGroup`, `timeout()`, and shutdown code that relies on cancellation.

`asyncio.wait_for` runs an awaitable with a deadline and cancels it when the deadline passes:

```python
async def main():
    try:
        result = await asyncio.wait_for(delay(5), timeout=1.0)
    except TimeoutError:      # asyncio.TimeoutError is the same class since 3.11
        print('Timed out')
```

Python 3.11 also added `asyncio.timeout()`, a context manager that puts one deadline on a whole block:

```python
async def main():
    async with asyncio.timeout(1.0):
        await delay(0.5)
        await delay(0.4)      # the 1-second limit covers both awaits
```

`asyncio.shield(aw)` protects an awaitable from the caller's cancellation: the caller stops waiting, but the inner work continues.

## Coroutines, futures, tasks, and awaitables

| Type | What it is |
|---|---|
| Coroutine object | What calling an `async def` function returns |
| Future | A placeholder for a result that arrives later |
| Task | A `Future` subclass that drives a coroutine on the loop |
| Awaitable | Anything usable with `await`: coroutines, futures, tasks, objects with `__await__` |

```
Awaitable
├── Coroutine object  (from calling an async def function)
└── Future
    └── Task          (wraps a coroutine and schedules it)
```

A future holds a result that some other code sets later:

```python
import asyncio

async def main():
    loop = asyncio.get_running_loop()
    future = loop.create_future()
    loop.call_later(0.1, future.set_result, 42)   # set the result in 0.1 s
    print(await future)                            # 42

asyncio.run(main())
```

Create futures with `loop.create_future()` inside a coroutine. A bare `asyncio.Future()` with no running loop warns on 3.12 and 3.13 and raises `RuntimeError` from 3.14. Application code rarely needs futures, since tasks cover most uses. Libraries use them to connect callback-based code to `await`.

## Timing coroutines with a decorator

```python
import asyncio
import functools
import time

def async_timed():
    def wrapper(func):
        @functools.wraps(func)
        async def inner(*args, **kwargs):
            start = time.perf_counter()
            try:
                return await func(*args, **kwargs)
            finally:
                elapsed = time.perf_counter() - start
                print(f'{func.__name__} took {elapsed:.4f} s')
        return inner
    return wrapper

@async_timed()
async def main():
    await asyncio.sleep(1)

asyncio.run(main())
```

The book uses `time.time()`. `time.perf_counter()` is the better clock for intervals because it is monotonic and has higher resolution.

## Pitfalls

### CPU-bound code
A coroutine that computes without awaiting holds the thread, and every other task waits.

```python
# sketch
async def main():
    task1 = asyncio.create_task(cpu_heavy_work())   # once it starts, it never yields
    task2 = asyncio.create_task(delay(1))           # cannot run until task1 finishes
    await asyncio.gather(task1, task2)
```

Move the work to a process pool (Chapter 6).

### Blocking library calls
`requests.get()` blocks the OS thread, so the event loop stops for the whole request.

```python
# sketch
async def bad():
    response = requests.get('https://example.com')   # blocks the loop
```

Use an async library such as `aiohttp` or `httpx`, or run the call in a thread with `asyncio.to_thread` (Chapter 7).

## Accessing the event loop

```python
# sketch
asyncio.run(main())          # creates a loop, runs main, cancels leftovers, closes the loop

loop = asyncio.get_running_loop()   # inside a coroutine: the loop running it

# Manual control, for frameworks and tests
loop = asyncio.new_event_loop()
loop.run_until_complete(main())
loop.close()
```

Since 3.11, `asyncio.Runner` runs several coroutines on one loop that you manage with a `with` block. It is the supported replacement for the manual pattern above.

## Debug mode

Debug mode logs coroutines that were never awaited, callbacks that run longer than 100 ms (`loop.slow_callback_duration`), and non-thread-safe calls made from other threads.

```python
# fragment
asyncio.run(main(), debug=True)
```

```bash
PYTHONASYNCIODEBUG=1 python app.py
python -X dev app.py          # development mode, which includes asyncio debug
```

## Takeaways
- Calling a coroutine function only creates an object. Await it, or wrap it in a task to run it concurrently.
- `create_task` (or `TaskGroup`) overlaps I/O. Sequential `await`s do not.
- Use `asyncio.timeout()` or `wait_for` for deadlines. Both cancel the work when time runs out.
- CPU-bound code and blocking calls freeze every task on the loop. Offload them to a process or a thread.

## Interview questions

1. What is the difference between `await coro()` and `asyncio.create_task(coro())`?
   <details><summary>Answer</summary>

   `await coro()` runs the coroutine to completion before the next line, so nothing else in this coroutine proceeds. `create_task` schedules it at once and returns a task, so the caller keeps running and the coroutine runs concurrently at the next `await`. You must keep a reference to the task and eventually await it, or its exception is lost.

   </details>

2. How does cancellation work, and why should you re-raise `CancelledError`?
   <details><summary>Answer</summary>

   `task.cancel()` marks the task, and `CancelledError` is raised at its next suspension point. The coroutine can run cleanup in `try/finally` or `except CancelledError`. If it swallows the error, the task looks completed, and timeouts, `TaskGroup`, and shutdown logic that rely on cancellation stop working.

   </details>

3. A log shows "Executing <Task ...> took 0.8 seconds" in debug mode. What does it mean?
   <details><summary>Answer</summary>

   A single step of that task (the code between two `await`s) held the thread for 0.8 s, longer than `slow_callback_duration`. During that time no other task ran. Look for CPU work or a blocking call in that coroutine and move it to an executor.

   </details>
