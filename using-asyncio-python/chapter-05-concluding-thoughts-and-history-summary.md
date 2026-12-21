# Chapter 5: Concluding thoughts and the history of async in Python

These notes cover Chapter 5 and Appendix A, which tells the history of async support in Python.

## Chapter 5: concluding thoughts

### The learning curve

Asyncio is hard to learn, even for experienced Python developers. The API is large because it serves two audiences, application developers and framework authors, and much of the skill lies in telling which parts you need.

### Where the ecosystem is going

The book expects developers to work more and more through framework APIs such as aiohttp, Sanic, and asyncpg, and less with asyncio internals. `asyncio.run()` and `asyncio.create_task()` cover most of what an application needs. Hattingh singles out ZeroMQ with asyncio as especially enjoyable for network programming.

### Advice

The book's closing advice is to experiment: you learn asyncio by building things with it.

## Appendix A: a short history of async support in Python

### Syntax made the difference

What made modern asyncio possible was new syntax in the language rather than a new algorithm or library.

### Timeline

| Year | Python version | Feature |
|---|---|---|
| 1999 | Python 1.5.2 | The `asyncore` module, early async socket support (removed in Python 3.12) |
| 2001 | Python 2.2 | Generators and the `yield` keyword (PEP 255) |
| 2006 | Python 2.5 | `generator.send()` and `.throw()`, which let generators act as coroutines (PEP 342) |
| 2012 | Python 3.3 | `yield from`, for delegating to a nested generator (PEP 380) |
| 2014 | Python 3.4 | The `asyncio` module joins the standard library (PEP 3156) |
| 2015 | Python 3.5 | The `async def` and `await` keywords, giving native coroutines (PEP 492) |

### What `async` and `await` changed

Before them, async code in Python took one of three forms:

- Callbacks, Twisted's original approach, which split the logic across functions and were hard to follow.
- Generators pressed into service as coroutines, with Twisted's `@defer.inlineCallbacks` and `yield`, or asyncio's `@asyncio.coroutine` and `yield from`. These worked but read awkwardly.
- Helpers such as Twisted's `returnValue()`, needed on Python 2 because a generator could not `return` a value.

With `async` and `await`, coroutines are part of the language. The code reads top to bottom, and generators can go back to being plain generators, even inside a coroutine function. C#, JavaScript, Scala, Kotlin, and Dart have similar `async`/`await` syntax.

### asyncore, Twisted, asyncio

- asyncore was the standard library's early async networking module. It has been removed.
- Twisted is an established framework built on callbacks and Deferreds, and it influenced asyncio's design.
- asyncio entered the standard library in 2014 and gained native coroutine syntax in 2015. It gives compatible async frameworks a shared event loop.

### The three parts of async Python

1. Generators (`yield`, `yield from`), the language feature everything else builds on.
2. Native coroutines (`async def`, `await`), the syntax that made async code readable.
3. The asyncio module, the standard library's implementation.

## Takeaways from the whole book

1. Asyncio supports high-concurrency I/O with visible suspension points. It removes some hazards around shared state, but races are still possible.
2. Threads are still useful for blocking I/O and for native CPU work that releases the GIL. Processes usually suit CPU-bound Python on GIL-enabled CPython.
3. `async def` and `await` are the foundation that the rest builds on.
4. Use `asyncio.run()` as the entry point; it manages the event loop's lifecycle.
5. `create_task()` and `gather()` are the main tools for running coroutines concurrently.
6. `run_in_executor()` lets async code call blocking code without freezing the loop.
7. In real applications, third-party libraries (aiohttp, asyncpg, pyzmq) do most of the work.
8. Shutdown is hard to get right. Cancel the pending tasks and wait for them to finish.
9. When the book was written, the async ecosystem was still maturing, and Hattingh expected framework APIs to keep improving.
