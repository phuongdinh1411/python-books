# Chapter 8: Streams

## Core idea
Streams are asyncio's high-level API for TCP: `asyncio.start_server` and `asyncio.open_connection` hand you a `StreamReader` and a `StreamWriter` instead of raw sockets. The chapter first shows the lower-level transports and protocols that streams are built on, then reads command-line input without blocking, and ends with a multi-user chat server and client.

## Transports and protocols

The lowest public layer is callback-based. A transport moves bytes, and a protocol object you write receives callbacks:

```python
import asyncio

class EchoProtocol(asyncio.Protocol):
    def connection_made(self, transport):
        self.transport = transport

    def data_received(self, data: bytes):
        self.transport.write(data)      # echo back

    def connection_lost(self, exc):
        print('Connection closed', exc or '')

async def main():
    loop = asyncio.get_running_loop()
    server = await loop.create_server(EchoProtocol, '127.0.0.1', 8000)
    async with server:
        await server.serve_forever()
```

| Callback | Called when |
|---|---|
| `connection_made(transport)` | A connection is established |
| `data_received(data)` | Bytes arrive, in chunks of any size |
| `eof_received()` | The peer closes its write side |
| `connection_lost(exc)` | The connection closes (`exc` is `None` for a normal close) |

The book uses protocols to write an HTTP client by hand, with a future that the protocol completes when the response has arrived. Callbacks cannot `await`, so code at this layer is harder to write. Streams wrap it so you can use coroutines instead.

## Stream readers and writers

```python
import asyncio

async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    addr = writer.get_extra_info('peername')
    print(f'Connected: {addr}')
    try:
        while data := await reader.read(1024):
            writer.write(data)          # buffers the bytes
            await writer.drain()        # waits if the buffer is full
    finally:
        writer.close()
        await writer.wait_closed()

async def main():
    server = await asyncio.start_server(handle_client, '127.0.0.1', 8000)
    async with server:
        await server.serve_forever()

asyncio.run(main())
```

`write()` is not a coroutine; it only appends to a buffer. `drain()` waits until the buffer drops below its high-water mark, so a slow client slows down its writer instead of growing memory without limit. Call it after each write.

A client:

```python
async def tcp_client():
    reader, writer = await asyncio.open_connection('127.0.0.1', 8000)
    writer.write(b'Hello\n')
    await writer.drain()
    data = await reader.readline()
    print(f'Received: {data.decode()}')
    writer.close()
    await writer.wait_closed()
```

| `StreamReader` method | Behaviour |
|---|---|
| `read(n)` | Up to `n` bytes; `b''` at end of stream |
| `readline()` | Up to and including `\n` (limit 64 KiB by default) |
| `readexactly(n)` | Exactly `n` bytes, or `IncompleteReadError` |
| `readuntil(sep)` | Up to and including the separator |

TCP is a byte stream, not a message stream: one `write()` can arrive as several `read()` chunks, and several writes can arrive as one. Frame messages yourself, with newlines and `readline()` or with a length prefix and `readexactly()`.

## Non-blocking command-line input

`input()` blocks the loop. On Unix, `loop.connect_read_pipe` connects stdin to a `StreamReader`:

```python
import asyncio
import sys

async def read_stdin():
    loop = asyncio.get_running_loop()
    reader = asyncio.StreamReader()
    protocol = asyncio.StreamReaderProtocol(reader)
    await loop.connect_read_pipe(lambda: protocol, sys.stdin)
    while line := await reader.readline():
        print(f'Input: {line.decode().strip()}')
```

The book uses this for a chat client whose terminal keeps printing incoming messages while you type. It puts the terminal in cbreak mode (`tty.setcbreak`) and uses ANSI escape sequences to keep the input line at the bottom of the screen. `connect_read_pipe` does not work with the Windows console; there, read stdin in a thread with `asyncio.to_thread(sys.stdin.readline)`.

## A multi-user chat server

The server tracks connected users and sends each message to every other user:

```python
import asyncio

users: dict[str, asyncio.StreamWriter] = {}
background: set[asyncio.Task] = set()

async def send(writer: asyncio.StreamWriter, text: str):
    writer.write(text.encode())
    await writer.drain()

async def broadcast(sender: str, message: str):
    recipients = [w for name, w in users.items() if name != sender]   # snapshot first
    await asyncio.gather(*(send(w, f'{sender}: {message}\n') for w in recipients),
                         return_exceptions=True)

async def handle_client(reader: asyncio.StreamReader, writer: asyncio.StreamWriter):
    username = (await reader.readline()).decode().strip()
    if not username or username in users:      # disconnected at once, or name taken
        writer.close()
        await writer.wait_closed()
        return
    users[username] = writer
    print(f'{username} joined')
    try:
        while line := await reader.readline():
            task = asyncio.create_task(broadcast(username, line.decode().strip()))
            background.add(task)
            task.add_done_callback(background.discard)
    finally:
        del users[username]
        writer.close()
        await writer.wait_closed()
        print(f'{username} left')

async def main():
    server = await asyncio.start_server(handle_client, '127.0.0.1', 8000)
    async with server:
        await server.serve_forever()

asyncio.run(main())
```

- Each message starts a broadcast task, so the sender's read loop never waits for slow recipients. The `background` set keeps the tasks referenced.
- Each recipient gets its own `send`, so one slow client does not delay the others. `return_exceptions=True` keeps one broken connection from hiding the rest.
- An empty or duplicate username is rejected. Otherwise a second client would overwrite the first one's writer, and the first client's `del` would later remove the second one's entry.
- The list of recipients is copied before the first `await`. If a user disconnects while a broadcast is suspended, iterating the live dict would raise `RuntimeError: dictionary changed size during iteration`.

A real server would also time out idle clients and cap each user's backlog, because a client that never reads can make `drain()` wait forever.

## Takeaways
- Use streams (`start_server`, `open_connection`) for most TCP code. Drop down to protocols for custom high-performance framing or when writing a library.
- Call `await writer.drain()` after `write()`, or a slow peer makes your buffers grow.
- TCP has no message boundaries, so frame your messages.
- For broadcasts, copy the recipient list and send to each recipient concurrently.

## Interview questions

1. What does `await writer.drain()` do, and what happens if you never call it?
   <details><summary>Answer</summary>

   `write()` only appends to the transport's buffer. `drain()` suspends the coroutine while that buffer is above its high-water mark, which applies backpressure from a slow reader. Without it, writing to a slow or stalled client grows the buffer until memory runs out.

   </details>

2. A client sends two 100-byte messages and the server's `read(1024)` returns 200 bytes once. Is that a bug?
   <details><summary>Answer</summary>

   No. TCP delivers a stream of bytes and keeps no message boundaries, so reads can merge or split writes. The protocol needs framing, such as newline-delimited messages read with `readline()`, or a fixed-size length header followed by `readexactly(length)`.

   </details>

3. When would you use the Protocol API instead of streams?
   <details><summary>Answer</summary>

   When writing a library or a protocol implementation where per-message coroutine overhead matters, or when you need direct control of the transport (flow control callbacks, custom buffering, UDP via `create_datagram_endpoint`). For application code, streams are simpler and fast enough.

   </details>
