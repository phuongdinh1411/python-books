# Chapter 9: Web applications

## Core idea
The chapter builds web APIs with asyncio in three ways: a REST API on aiohttp's server, then the ASGI standard (asyncio's counterpart to WSGI) with Starlette, and finally async views in Django. Along the way it benchmarks async against sync servers and adds WebSockets.

## A REST API with aiohttp

aiohttp includes an HTTP server as well as the client. It runs its own event loop and needs no separate application server.

```python
import asyncpg
from aiohttp import web

routes = web.RouteTableDef()
DB = web.AppKey('db', asyncpg.Pool)

@routes.get('/brands')
async def get_brands(request: web.Request) -> web.Response:
    async with request.app[DB].acquire() as conn:
        rows = await conn.fetch('SELECT brand_id, brand_name FROM brand')
    return web.json_response([dict(r) for r in rows])

@routes.post('/product')
async def create_product(request: web.Request) -> web.Response:
    body = await request.json()
    async with request.app[DB].acquire() as conn:
        product_id = await conn.fetchval(
            'INSERT INTO product (product_name, brand_id) VALUES ($1, $2) RETURNING product_id',
            body['product_name'], body['brand_id'],
        )
    return web.json_response({'product_id': product_id}, status=201)

async def db_pool(app: web.Application):
    app[DB] = await asyncpg.create_pool(...)    # startup
    yield
    await app[DB].close()                       # shutdown

app = web.Application()
app.cleanup_ctx.append(db_pool)
app.add_routes(routes)
web.run_app(app)
```

The book stores the pool under a string key (`app['pool']`) and opens it with `on_startup`. Since aiohttp 3.9, a typed `web.AppKey` is recommended (string keys emit `NotAppKeyWarning`), and `cleanup_ctx` keeps startup and shutdown for one resource in a single generator.

## aiohttp vs. Flask

The book loads both servers with `wrk` for 30 seconds, using 1 thread and 200 connections, on an 8-core machine:

| Server | Processes | Requests/s |
|---|---|---|
| Flask + Gunicorn (sync workers) | 8 | about 551 |
| aiohttp | 1 | about 1,558 |

One aiohttp process handled about 3 times the throughput of eight Flask workers. A sync Gunicorn worker serves one request at a time, so eight workers handle eight requests at once and the rest queue. The aiohttp process keeps hundreds of requests in flight while each waits on the database. The gap is that large only because the endpoint mostly waits on I/O. For a CPU-heavy endpoint, both are limited by cores.

## ASGI

WSGI calls the application as a plain function, so it has nowhere to `await` and cannot keep a connection open for WebSockets. ASGI defines the application as a coroutine that receives and sends event dictionaries:

```python
# WSGI (sync only)
def wsgi_app(environ, start_response):
    start_response('200 OK', [])
    return [b'Hello']

# ASGI
async def asgi_app(scope, receive, send):
    await send({'type': 'http.response.start', 'status': 200, 'headers': []})
    await send({'type': 'http.response.body', 'body': b'Hello'})
```

| | WSGI | ASGI |
|---|---|---|
| Specification | PEP 3333 (the Python 3 update of PEP 333) | The ASGI spec from the Django project, not a PEP |
| `await` in handlers | No | Yes |
| WebSockets, long-lived connections | No | Yes |
| Servers | Gunicorn, uWSGI | Uvicorn, Hypercorn, Granian |
| Frameworks | Flask, Django (sync) | Starlette, FastAPI, Django (async), Quart |

```bash
uvicorn myapp:asgi_app
```

## Starlette

Starlette is a small ASGI framework from Encode, the authors of Uvicorn. FastAPI is built on it.

```python
from contextlib import asynccontextmanager

import asyncpg
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Route

async def brands(request: Request) -> JSONResponse:
    async with request.app.state.pool.acquire() as conn:
        rows = await conn.fetch('SELECT brand_id, brand_name FROM brand')
    return JSONResponse([dict(r) for r in rows])

@asynccontextmanager
async def lifespan(app: Starlette):
    app.state.pool = await asyncpg.create_pool(...)   # startup
    yield
    await app.state.pool.close()                      # shutdown

app = Starlette(routes=[Route('/brands', brands)], lifespan=lifespan)
```

The book passes `on_startup=` and `on_shutdown=` lists. Starlette 1.0 removed those parameters, and `lifespan` is now the only startup and shutdown hook. FastAPI deprecated `@app.on_event` for the same reason.

## Django

Django has supported ASGI since 3.0 and async views since 3.1. A common production setup runs Gunicorn with Uvicorn workers:

```bash
gunicorn myproject.asgi:application -w 4 -k uvicorn_worker.UvicornWorker
```

The worker class used to live in `uvicorn.workers`, which is now deprecated; install the `uvicorn-worker` package instead. Running `uvicorn myproject.asgi:application --workers 4` directly also works.

An async view is an `async def` function. Since Django 4.1, the ORM has async query methods and async iteration:

```python
# fragment
from django.http import JsonResponse
from .models import Brand

async def brands(request):
    data = [b async for b in Brand.objects.values('brand_id', 'brand_name')]
    return JsonResponse(data, safe=False)
```

The book also uses the two adapters in `asgiref.sync`. `sync_to_async(fn)` runs blocking code (old ORM calls, a sync library) in a thread from an async view. `async_to_sync(coro_fn)` calls async code, such as an aiohttp request, from a sync view. Mixing them freely costs a thread switch on every call, so convert a whole request path where you can.

## WebSockets

A WebSocket is a long-lived, two-way connection that starts as an HTTP upgrade. ASGI supports it directly.

```python
from starlette.applications import Starlette
from starlette.routing import WebSocketRoute
from starlette.websockets import WebSocket, WebSocketDisconnect

async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_text()
            await websocket.send_text(f'Echo: {data}')
    except WebSocketDisconnect:
        pass                    # the client closed; nothing to send

app = Starlette(routes=[WebSocketRoute('/ws', websocket_endpoint)])
```

The book's example broadcasts the count of connected users to every open socket each time someone joins or leaves. The same shape fits chat, live dashboards, and notifications.

## Takeaways
- aiohttp, Starlette, and FastAPI suit new async APIs. Django with ASGI suits projects that need Django's ORM, admin, and ecosystem.
- An async server's advantage comes from waiting on many requests at once. It is largest for I/O-bound endpoints.
- Use a lifespan hook (`cleanup_ctx` in aiohttp, `lifespan` in Starlette) to open and close pools.
- Never call blocking code (psycopg2, `requests`, `time.sleep`) in an async handler without moving it to a thread.

## Interview questions

1. Why did one aiohttp process outperform eight Flask workers in the book's benchmark, and when would it not?
   <details><summary>Answer</summary>

   Each sync worker handles one request at a time and sits idle while it waits on the database. The async process keeps many requests in flight on one thread. If the endpoint were CPU-bound (rendering, JSON encoding of huge payloads, computation), the async process would use one core while the eight workers used eight, and Flask would win.

   </details>

2. What does ASGI add over WSGI?
   <details><summary>Answer</summary>

   The application is a coroutine that receives and sends events, so handlers can `await` I/O and a connection can stay open indefinitely. That makes WebSockets, server-sent events, long polling, and lifespan (startup and shutdown) events possible, none of which fit WSGI's single call and return.

   </details>

3. An async FastAPI endpoint calls a sync ORM. What happens under load, and how do you fix it?
   <details><summary>Answer</summary>

   Each ORM call blocks the event loop, so all requests on that worker stall behind it and throughput collapses to one request at a time. Use an async driver or ORM, run the call through `asyncio.to_thread` or `sync_to_async`, or declare the endpoint with plain `def`, which FastAPI runs in a thread pool.

   </details>
