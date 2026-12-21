# Chapter 4: Asyncio libraries and case studies

## Core idea

This chapter applies asyncio to real problems through a series of case studies that grow in complexity. It starts with the standard library's Streams API and then covers third-party libraries: Twisted, Janus, aiohttp, ZeroMQ, asyncpg, and Sanic.

## Streams: the standard library's networking API

Streams are the easiest way to write network programs with asyncio:

- `asyncio.open_connection(host, port)` returns a `(StreamReader, StreamWriter)` pair for a client.
- `asyncio.start_server(handler, host, port)` starts a TCP server that calls `handler(reader, writer)` for each connection.

```python
import asyncio

async def echo(reader, writer):
    try:
        while data := await reader.readline():
            writer.write(data.upper())
            await writer.drain()
    finally:
        writer.close()
        await writer.wait_closed()

async def main():
    server = await asyncio.start_server(echo, '127.0.0.1', 8888)
    async with server:
        await server.serve_forever()

asyncio.run(main())
```

### Case study: a message queue, first version

The book builds a toy publish-subscribe broker in about 40 lines. A client first sends the name of the channel it subscribes to, then sends `(channel, data)` pairs. Channels whose names start with `/queue` deliver each message to one subscriber in turn (point-to-point); channels starting with `/topic` broadcast to every subscriber.

The flaw is in the send step. `await gather(*[send_msg(c, data) for c in conns])` holds up the whole receive loop until the slowest subscriber has its message.

### Case study: a message queue, second version

The fix decouples receiving from sending with queues. Each client gets its own `asyncio.Queue` and a `send_client()` coroutine that drains it, and each channel gets its own queue and a `chan_sender()` coroutine. A slow subscriber now delays only itself.

The general pattern is to put bounded queues, `asyncio.Queue(maxsize=...)`, between producers and consumers and to decide what happens when a queue is full: wait, drop the message, or disconnect the client. An unbounded queue turns a slow consumer into growing memory use.

## Twisted

Twisted dates from 2002, about 12 years before asyncio joined the standard library, and its design influenced asyncio. It has mature implementations of HTTP, XMPP, NNTP, IMAP, SSH, IRC, FTP, DNS, SMTP and other protocols.

Twisted can run on the asyncio event loop, and Twisted code can use `async def` and `await`. Install the asyncio reactor before anything imports the default reactor:

```python
from twisted.internet import asyncioreactor
asyncioreactor.install()  # must come before importing reactor!
```

Asyncio does not replace Twisted, whose protocol libraries are still worth using.

## Janus: one queue for threads and coroutines

The standard library has `queue.Queue`, which blocks and is meant for threads, and `asyncio.Queue`, which is awaited by coroutines. Neither works across the boundary between the two.

A `janus.Queue` offers both interfaces on one object:

```python
queue = janus.Queue()

# In a thread:
queue.sync_q.put(data)       # blocking

# In a coroutine:
data = await queue.async_q.get()  # async
```

Create the queue from a coroutine, where an event loop is running. Use Janus when long-running blocking code in a thread has to stream data to coroutines.

## aiohttp: HTTP client and server

aiohttp is the usual library for async HTTP.

A server:

```python
from aiohttp import web

async def hello(request):
    return web.Response(text="Hello, world")

app = web.Application()
app.router.add_get('/', hello)
web.run_app(app, port=8080)
```

A client:

```python
async with ClientSession() as session:
    async with session.get(url) as resp:
        data = await resp.read()
```

### Case study: a news scraper

An aiohttp server answers requests to `/news`. For each request it fetches the CNN and Al Jazeera front pages at the same time through Splash, a JavaScript rendering service running in Docker, using `asyncio.create_task()` and `asyncio.gather()`. It pulls the headlines out with BeautifulSoup and returns them merged into one HTML page. The application code never touches the event loop directly; aiohttp handles it.

## ØMQ (ZeroMQ): smart sockets

ZeroMQ sockets frame messages for you, so you do not count bytes or design a wire protocol. If a server restarts, clients reconnect by themselves, and messages sent while the connection was down are buffered and delivered after it comes back.

The socket types include `PUSH`/`PULL` (one direction), `PUB`/`SUB` (broadcast), and `REQ`/`REP` (request and reply).

### Case study: several sockets at once

Without asyncio, reading from several sockets means multiplexing them with `zmq.Poller`, which makes awkward code. With asyncio, each socket gets its own coroutine with its own simple loop. The sockets come from a `zmq.asyncio.Context`, whose `recv` methods can be awaited:

```python
import zmq
import zmq.asyncio

context = zmq.asyncio.Context()

async def do_receiver():
    sock = context.socket(zmq.PULL)
    sock.connect("tcp://localhost:5557")
    while True:
        message = await sock.recv_json()
        print(f'Via PULL: {message}')
```

### Case study: application performance monitoring

Each microservice publishes its CPU and memory use once a second on a ØMQ `PUB` socket. A central `metric-server.py` collects the metrics on a `SUB` socket and serves an aiohttp web app, and the browser receives live chart updates over Server-Sent Events. When a service restarts, ØMQ reconnects it, so the services contain no reconnection code.

## asyncpg: a PostgreSQL client

asyncpg was written by Yury Selivanov, a core developer of asyncio. It speaks the PostgreSQL binary protocol directly; if speed matters, benchmark it against other clients on your own workload. It supports prepared statements, cursors, and connection pools.

```python
async with asyncpg.create_pool(dsn) as pool:
    async with pool.acquire() as conn:
        row = await conn.fetchrow('SELECT * FROM users WHERE name=$1', 'Bob')
        await conn.execute('INSERT INTO users(name) VALUES($1)', 'Alice')
```

### Case study: cache invalidation with LISTEN/NOTIFY

PostgreSQL can act as an event bus: `NOTIFY channel, 'data'` sends an event to every session that ran `LISTEN channel`. In the case study, a write to the database triggers a notification to every application instance, and each instance updates its cache. asyncpg receives the notifications through `conn.add_listener(channel, callback)`.

LISTEN/NOTIFY is a lightweight notification mechanism and not a durable queue. A listener that is disconnected misses the events sent in the meantime, so give the cache an expiry or resynchronize it after a reconnect.

## Sanic: an async web framework

Sanic is a web framework built on asyncio with an API similar to Flask's. Its lifecycle hooks, such as `@app.listener('before_server_start')` and `@app.listener('after_server_stop')`, open and close resources like database pools. The book uses it with asyncpg to build a small REST API.

## Takeaways

- The Streams API is the simplest starting point for socket programming with asyncio.
- Put an `asyncio.Queue` between receiving and sending so that slow consumers do not hold up producers.
- A Janus queue passes data between threads and coroutines when you have to mix them.
- aiohttp is the standard choice for an async HTTP client or server.
- With ØMQ, code that uses several sockets becomes one coroutine per socket with no polling.
- asyncpg gives async access to PostgreSQL. `LISTEN`/`NOTIFY` can drive cache invalidation if you handle missed notifications.
- Third-party async libraries hide the event loop, so application code deals with the application.
