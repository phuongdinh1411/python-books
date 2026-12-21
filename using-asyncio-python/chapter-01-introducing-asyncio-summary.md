# Chapter 1: Introducing asyncio

## Core idea

Asyncio is Python's framework for cooperative multitasking: one thread runs many concurrent tasks and switches to another task whenever the current one waits on I/O. The book presents it as an answer to two problems with threads, race conditions and the cost of holding thousands of simultaneous connections.

## The restaurant of ThreadBots

The book's mental model is a restaurant staffed by robots.

| Restaurant | Program |
|---|---|
| A ThreadBot | A thread |
| GreetBot, WaitBot, ChefBot | Separate threads for separate jobs |
| ThreadBots waiting for orders or food | Threads blocked on I/O |
| Bots colliding with each other | Race conditions |
| LoopBot, one bot doing every job | A single-threaded event loop |

Even in a full restaurant, each ThreadBot is idle about 98% of the time because it is waiting. A single LoopBot can do the same work by switching jobs whenever it would otherwise wait.

That only works if every job is short or can pause quickly. A chatty guest who holds on to LoopBot is a blocking call, and it freezes the whole event loop.

## What asyncio tries to solve

1. More predictable concurrency. Tasks on one event-loop thread do not interleave between suspension points. An operation on shared state that spans an `await` can still race and may need `asyncio.Lock`.
2. Many simultaneous connections. One process can hold many open sockets (WebSockets, MQTT and so on) without a thread per connection. The real limit depends on OS settings, memory, and the workload.

## Common myths

| Myth | What is true |
|---|---|
| "Asyncio makes my code faster" | Overlapping waits can raise throughput compared with sequential I/O. It does not speed up CPU work and does not always beat threads |
| "Asyncio replaces threading" | Threads are still useful for blocking I/O and for native code that releases the GIL. CPU parallelism in pure Python usually needs processes on GIL-enabled CPython |
| "Asyncio removes the GIL problem" | Asyncio runs on one thread, so the GIL does not get in its way, but it also cannot use more than one core |
| "Asyncio prevents all race conditions" | Operations on shared state can race across an `await`, and races on external or distributed resources remain |
| "Asyncio makes concurrency easy" | It makes some kinds of bugs easier to avoid, and that is all |

## The main advantage

Context switches in asyncio code are visible. Each `await` marks a place where control can pass to another coroutine, so you can see where shared state might change under you. In threaded code a switch can happen between any two bytecode instructions.

## Takeaway

Choose asyncio for I/O-bound work that needs high concurrency and has async libraries available. Visible suspension points make shared state easier to reason about; they do not make it safe automatically. Asyncio is no general replacement for threads or processes.
