# Chapter 8 – Streams and Network Protocols

## Core Idea
Chapter 8 moves beyond raw sockets to asyncio's higher-level **Streams API** — `asyncio.start_server` / `open_connection`, `StreamReader`, and `StreamWriter`. It also introduces the lower-level **Protocol API** for full control. The running example is a multi-user chat server that fans messages out to all connected clients concurrently.

---

## asyncio Streams

The Streams API hides raw socket management behind two objects:

| Object | Role |
|---|---|
| `StreamReader` | Read bytes from a connection (non-blocking) |
| `StreamWriter` | Write bytes to a connection |

### Server
```python
import asyncio

async def handle_client(reader: asyncio.StreamReader,
                        writer: asyncio.StreamWriter):
    addr = writer.get_extra_info('peername')
    print(f'Connected: {addr}')
    try:
        while data := await reader.read(1024):
            writer.write(data)          # echo back
            await writer.drain()        # flush the buffer
    except asyncio.IncompleteReadError:
        pass
    finally:
        writer.close()
        await writer.wait_closed()

async def main():
    server = await asyncio.start_server(handle_client, '127.0.0.1', 8000)
    async with server:
        await server.serve_forever()

asyncio.run(main())
```

### Client
```python
async def tcp_client():
    reader, writer = await asyncio.open_connection('127.0.0.1', 8000)
    writer.write(b'Hello\n')
    await writer.drain()
    data = await reader.read(1024)
    print(f'Received: {data.decode()}')
    writer.close()
    await writer.wait_closed()
```

### Key `StreamReader` methods

| Method | Description |
|---|---|
| `read(n)` | Read up to `n` bytes |
| `readline()` | Read until `\n` |
| `readexactly(n)` | Read exactly `n` bytes or raise `IncompleteReadError` |
| `readuntil(separator)` | Read until separator byte sequence |

---

## Multi-User Chat Server

A chat server needs to:
1. Accept connections and track all active users.
2. On each message from a user, fan it out to every *other* user concurrently.

```python
import asyncio

users: dict[str, asyncio.StreamWriter] = {}
background: set[asyncio.Task] = set()

async def send(writer: asyncio.StreamWriter, text: str):
    writer.write(text.encode())
    await writer.drain()

async def broadcast(sender: str, message: str):
    recipients = [w for name, w in users.items() if name != sender]   # snapshot, no await inside
    await asyncio.gather(*(send(w, f'{sender}: {message}\n') for w in recipients),
                         return_exceptions=True)

async def handle_client(reader: asyncio.StreamReader,
                        writer: asyncio.StreamWriter):
    username = (await reader.readline()).decode().strip()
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
        print(f'{username} left')

async def main():
    server = await asyncio.start_server(handle_client, '127.0.0.1', 8000)
    async with server:
        await server.serve_forever()

asyncio.run(main())
```

Each incoming message spawns a broadcast task so the client coroutine doesn't wait for slow recipients; the `background` set keeps a reference, because the loop holds tasks only weakly. Inside `broadcast`, every recipient gets its own concurrent `send`, so one slow client doesn't delay the rest, and `return_exceptions=True` stops one broken connection from hiding the others. The snapshot of `users` matters: a client can leave, and be deleted from the dict, while a broadcast is suspended at an `await`; iterating the live dict then raises `RuntimeError: dictionary changed size during iteration`.

---

## asyncio Protocol API (Lower Level)

For maximum control (custom framing, performance-critical code), use the Protocol API:

```python
import asyncio

class EchoProtocol(asyncio.Protocol):
    def connection_made(self, transport):
        self.transport = transport
        print('Connection made')

    def data_received(self, data: bytes):
        self.transport.write(data)   # echo back

    def connection_lost(self, exc):
        print('Connection lost')

async def main():
    loop = asyncio.get_running_loop()
    server = await loop.create_server(EchoProtocol, '127.0.0.1', 8000)
    async with server:
        await server.serve_forever()
```

| Callback | Called when… |
|---|---|
| `connection_made(transport)` | A new connection is established |
| `data_received(data)` | Data arrives |
| `eof_received()` | Client closes write side |
| `connection_lost(exc)` | Connection closed (exc is None if normal) |

Streams are built on top of the Protocol API — prefer Streams unless you need low-level framing.

---

## Reading Command-Line Input Asynchronously (Unix only)

`loop.connect_read_pipe` wraps stdin as a stream so you can read from it without blocking:

```python
async def read_stdin():
    loop = asyncio.get_running_loop()
    reader = asyncio.StreamReader()
    protocol = asyncio.StreamReaderProtocol(reader)
    await loop.connect_read_pipe(lambda: protocol, sys.stdin)
    while line := await reader.readline():
        print(f'Input: {line.decode().strip()}')
```

> **Note:** `connect_read_pipe` is Unix-only. Windows requires a thread-based workaround.

---

## Key Takeaway
The Streams API is the right abstraction for most TCP server/client code. `start_server` + `StreamReader`/`StreamWriter` eliminates raw socket boilerplate. Broadcast patterns (fan-out) should send to each recipient concurrently, over a snapshot of the user list, so a slow or disconnecting client does not block others. Drop down to the Protocol API only for advanced framing or performance requirements.
