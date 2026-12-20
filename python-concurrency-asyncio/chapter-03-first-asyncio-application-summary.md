# Chapter 3: A first asyncio application

## Core idea
The chapter builds an echo server four times. A blocking socket server serves one client at a time. Non-blocking sockets fix that but burn CPU polling. The `selectors` module removes the polling, which amounts to a hand-built event loop. Finally, asyncio's socket coroutines give the same server in a few lines, with graceful shutdown on top.

## Blocking sockets

A standard socket blocks the OS thread until a connection arrives or data is ready.

```python
import socket

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(('127.0.0.1', 8000))
server.listen()

conn, addr = server.accept()   # blocks until a client connects
data = conn.recv(1024)         # blocks until the client sends data
conn.sendall(data)             # echo it back
```

While the thread waits in `recv()` for client 1, it cannot call `accept()` for client 2. One idle client starves everyone else.

## Non-blocking sockets

After `setblocking(False)`, `accept()` and `recv()` raise `BlockingIOError` at once when nothing is ready, so the thread never waits on one socket.

```python
# fragment
server.setblocking(False)

try:
    data = conn.recv(1024)
except BlockingIOError:
    pass   # no data yet; try the other sockets
```

The server now has to loop over every socket and retry, which keeps a core at 100% even when no client sends anything.

## The `selectors` module

`selectors.DefaultSelector` wraps the best OS notification call available (`epoll`, `kqueue`, or `select`). You register sockets and call `select()`, which blocks until at least one of them is ready.

```python
# fragment
import selectors

sel = selectors.DefaultSelector()
sel.register(server_socket, selectors.EVENT_READ, data=None)

while True:
    ready = sel.select(timeout=None)    # sleep until a socket is ready
    for key, events in ready:
        if key.data is None:            # the listening socket: a new connection
            accept_connection(key.fileobj, sel)
        else:                           # a client socket: data to read
            handle_client(key, events, sel)
```

This loop is a small event loop. asyncio's default loop works the same way.

## An asyncio echo server

asyncio wraps non-blocking socket calls in coroutines:

| Coroutine | Blocking equivalent |
|---|---|
| `loop.sock_accept(server)` | `server.accept()` |
| `loop.sock_recv(conn, n)` | `conn.recv(n)` |
| `loop.sock_sendall(conn, data)` | `conn.sendall(data)` |

```python
import asyncio
import socket

async def handle_client(conn: socket.socket):
    loop = asyncio.get_running_loop()
    try:
        while data := await loop.sock_recv(conn, 1024):
            await loop.sock_sendall(conn, data)
    finally:
        conn.close()

async def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.setblocking(False)
    server.bind(('127.0.0.1', 8000))
    server.listen()

    loop = asyncio.get_running_loop()
    tasks = set()
    while True:
        conn, _ = await loop.sock_accept(server)
        task = asyncio.create_task(handle_client(conn))   # one task per client
        tasks.add(task)
        task.add_done_callback(tasks.discard)

asyncio.run(main())
```

Each client runs in its own task, and every `await` lets the loop switch to another client. The `tasks` set holds a strong reference to each task until it finishes, because the event loop keeps only weak references.

Chapter 8 replaces these socket calls with the streams API (`asyncio.start_server`), which is what production code normally uses.

## Errors in tasks

If a task raises and nobody awaits it or reads its result, the exception goes nowhere until the task is garbage-collected. Then asyncio logs "Task exception was never retrieved", often long after the failure.

```python
# fragment
import asyncio
import logging

def log_failure(task: asyncio.Task):
    if not task.cancelled() and (exc := task.exception()):
        logging.error('Task %s failed', task.get_name(), exc_info=exc)

# inside a coroutine
task = asyncio.create_task(handle_client(conn))
task.add_done_callback(log_failure)
```

Await every task, or attach a done callback that reports the failure. Either way, keep a reference to the task.

## Graceful shutdown

On `SIGINT` (Ctrl+C) or `SIGTERM`, a server should stop accepting connections, give in-flight clients time to finish, and then cancel what is left. `asyncio.run()` on its own only cancels the remaining tasks.

1. Register signal handlers with `loop.add_signal_handler`. The handler only sets an `Event`.
2. When the event fires, stop the accept loop and close the listening socket.
3. Wait for the client tasks with a timeout: `await asyncio.wait(tasks, timeout=...)`.
4. Cancel the tasks still pending and await them.

```python
# fragment
import asyncio
import signal

async def main():
    server = ...  # listening socket, set up as above
    loop = asyncio.get_running_loop()
    tasks = set()
    stop = asyncio.Event()

    async def accept_forever():
        while True:
            conn, _ = await loop.sock_accept(server)
            task = asyncio.create_task(handle_client(conn))
            tasks.add(task)
            task.add_done_callback(tasks.discard)

    for sig in (signal.SIGINT, signal.SIGTERM):
        loop.add_signal_handler(sig, stop.set)

    acceptor = asyncio.create_task(accept_forever())
    await stop.wait()
    acceptor.cancel()                                       # 2. stop accepting
    server.close()
    if tasks:
        _, pending = await asyncio.wait(tasks, timeout=5)   # 3. grace period
        for task in pending:                                # 4. cancel stragglers
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
```

`loop.add_signal_handler` exists only on Unix. On Windows, Ctrl+C reaches the program as `KeyboardInterrupt`. Since 3.11, `asyncio.run` handles it by cancelling the main task, so a `try/finally` in `main()` can run the same steps 2 to 4.

## Takeaways
- Blocking sockets, then non-blocking sockets, then selectors, then asyncio: each step removes one problem. Knowing this sequence shows what the event loop does.
- Give each connection its own task and hold the tasks in a set.
- Await tasks or attach a done callback, or their exceptions surface late or not at all.
- To shut down, stop accepting, wait with a timeout, then cancel and await the remaining tasks.

## Interview questions

1. Why does a blocking-socket server serve only one client at a time, and what are the two ways around it?
   <details><summary>Answer</summary>

   `accept()` and `recv()` block the only thread, so while it waits on one client it cannot serve another. The fixes are a thread (or process) per connection, or non-blocking sockets with a readiness API (`select`, `epoll`, `kqueue`) driving an event loop. The second uses far less memory per connection.

   </details>

2. Why keep a set of tasks in a server loop?
   <details><summary>Answer</summary>

   The event loop keeps only weak references to tasks, so a task with no other reference can be garbage-collected mid-run. The set keeps each task alive, the done callback removes it when it finishes, and on shutdown the set lists the in-flight work to wait for or cancel.

   </details>

3. How should an asyncio server react to `SIGTERM` from Kubernetes?
   <details><summary>Answer</summary>

   Stop accepting new connections (and fail readiness checks), let in-flight requests finish within a grace period shorter than `terminationGracePeriodSeconds`, then cancel the rest and close resources such as pools. The signal handler should only set an event; the shutdown itself runs in a coroutine.

   </details>
