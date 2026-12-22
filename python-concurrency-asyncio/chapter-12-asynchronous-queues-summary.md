# Chapter 12: Asynchronous queues

## Core idea
`asyncio.Queue` decouples producers, which create work, from consumers, which do it. A bounded queue also applies backpressure: when consumers fall behind, producers wait. The chapter uses queues for a supermarket checkout simulation, background work in a web application, and a web crawler, then covers priority and LIFO queues. A pub/sub example shows one queue per subscriber.

## Queue basics

```python
# fragment
queue = asyncio.Queue(maxsize=10)   # bounded: put() waits when 10 items are queued

await queue.put(item)       # waits while the queue is full
queue.put_nowait(item)      # raises QueueFull instead of waiting
item = await queue.get()    # waits while the queue is empty
queue.task_done()           # one call per item taken: "this item is finished"
await queue.join()          # waits until every item put has been marked done
```

`join()` counts unfinished items: `put()` adds one and `task_done()` removes one. A consumer that crashes before `task_done()` makes `join()` wait forever, so call it in a `finally`.

The usual worker loop:

```python
# fragment
async def worker(queue: asyncio.Queue):
    while True:
        item = await queue.get()
        try:
            await process(item)
        finally:
            queue.task_done()
```

To stop workers, either cancel them once `join()` returns, or send one sentinel (`None`) per worker. Since 3.13, `queue.shutdown()` does this for you: further `put()` calls raise `QueueShutDown`, and `get()` raises it once the queue is empty, so workers can end their loop with `except asyncio.QueueShutDown`. `shutdown(immediate=True)` also drops the items still queued.

## Producer and consumer: a supermarket checkout

Customers arrive at random, and three cashiers serve them. The queue holds at most five waiting customers.

```python
import asyncio
from dataclasses import dataclass, field
from random import randrange

@dataclass
class Product:
    name: str
    checkout_time: float

@dataclass
class Customer:
    customer_id: int
    products: list[Product] = field(default_factory=list)

async def cashier(queue: asyncio.Queue, cashier_id: int):
    while True:
        customer = await queue.get()
        try:
            for product in customer.products:
                await asyncio.sleep(product.checkout_time)
            print(f'Cashier {cashier_id} served customer {customer.customer_id}')
        finally:
            queue.task_done()

async def customer_arrivals(queue: asyncio.Queue):
    next_id = 0
    while True:
        for _ in range(randrange(5)):
            products = [Product('beer', 0.5), Product('bananas', 0.3)]
            await queue.put(Customer(next_id, products))   # waits while the queue is full
            next_id += 1
        await asyncio.sleep(1)

async def main():
    queue = asyncio.Queue(maxsize=5)
    producer = asyncio.create_task(customer_arrivals(queue))
    cashiers = [asyncio.create_task(cashier(queue, i)) for i in range(3)]
    await asyncio.sleep(10)                 # run the simulation for 10 seconds
    producer.cancel()
    await queue.join()                      # serve everyone already waiting
    for c in cashiers:
        c.cancel()

asyncio.run(main())
```

When the cashiers fall behind, `put()` blocks and new arrivals wait outside the queue, so memory stays bounded.

## Queues in a web application

An order endpoint calls a slow order-management system. The user should not wait for that call. The handler puts the order on a queue and returns at once, and background workers process the queue.

```python
import asyncio
from random import randrange

from aiohttp import web

routes = web.RouteTableDef()
ORDERS = web.AppKey('orders', asyncio.Queue)
WORKERS = web.AppKey('workers', list)

async def order_worker(worker_id: int, queue: asyncio.Queue):
    while True:
        order = await queue.get()
        try:
            await asyncio.sleep(order)       # stands in for the slow call
            print(f'Worker {worker_id}: processed order {order}')
        finally:
            queue.task_done()

@routes.post('/order')
async def place_order(request: web.Request) -> web.Response:
    queue = request.app[ORDERS]
    try:
        queue.put_nowait(randrange(5))
    except asyncio.QueueFull:
        raise web.HTTPServiceUnavailable(text='Too many pending orders, retry later')
    return web.Response(status=202, text='Order accepted')

async def order_workers(app: web.Application):
    queue = asyncio.Queue(maxsize=10)
    app[ORDERS] = queue
    app[WORKERS] = [asyncio.create_task(order_worker(i, queue)) for i in range(3)]
    yield
    await queue.join()                       # finish the orders already accepted
    for worker in app[WORKERS]:
        worker.cancel()

app = web.Application()
app.cleanup_ctx.append(order_workers)
app.add_routes(routes)
web.run_app(app)
```

The handler answers immediately, so users never wait for the slow system. The bounded queue caps how much work can pile up, and three workers cap the concurrent calls to the slow system. Using `put_nowait` means a full queue turns into a fast 503 instead of a request that hangs until a slot frees. Shutdown waits for orders already accepted.

The book's version uses `await queue.put(...)`. That works, but when the queue is full the request hangs until a worker frees a slot, which can be worse than an error.

An in-memory queue loses its contents if the process dies. For work that must not be lost, such as payments or emails, use a durable broker (Redis streams, RabbitMQ, SQS, Kafka) or a database table as the queue.

## A web crawler with a queue

The book crawls links to a fixed depth with a queue of URLs and a fixed number of workers. Each worker takes a URL, downloads the page with aiohttp, extracts the links, and puts the new ones back on the queue with depth + 1. A set of seen URLs prevents revisiting, and `join()` returns when no worker has anything left to do. The worker count limits concurrent requests, and the depth limit ends the crawl.

```python
# fragment
async def crawl_worker(queue: asyncio.Queue, session, seen: set[str], max_depth: int):
    while True:
        url, depth = await queue.get()
        try:
            html = await fetch(session, url)
            if depth < max_depth:
                for link in extract_links(html, url):
                    if link not in seen:        # check and add with no await between
                        seen.add(link)
                        queue.put_nowait((link, depth + 1))   # unbounded queue here
        except Exception as exc:
            print(f'{url}: {exc!r}')
        finally:
            queue.task_done()
```

The queue here has no `maxsize`, because workers are also producers. If every worker blocked on `put()` into a full queue, nobody would be left to call `get()`, and the crawler would deadlock.

## Publish and subscribe

To send one stream of messages to several independent consumers, give each subscriber its own queue:

```python
import asyncio

class PubSub:
    def __init__(self, maxsize: int = 100):
        self._subscribers: set[asyncio.Queue] = set()
        self._maxsize = maxsize

    def subscribe(self) -> asyncio.Queue:
        q = asyncio.Queue(self._maxsize)
        self._subscribers.add(q)
        return q

    def unsubscribe(self, q: asyncio.Queue) -> None:
        self._subscribers.discard(q)
        q.shutdown()                       # 3.13+: wakes the subscriber's get() with QueueShutDown

    def publish(self, message) -> None:
        for q in list(self._subscribers):
            try:
                q.put_nowait(message)
            except asyncio.QueueFull:
                self.unsubscribe(q)        # drop a subscriber that stopped reading

async def subscriber(name: str, q: asyncio.Queue):
    try:
        while True:
            print(f'{name} received: {await q.get()}')
    except asyncio.QueueShutDown:
        print(f'{name} was unsubscribed')   # dropped: end instead of waiting forever

async def main():
    pubsub = PubSub()
    consumers = [asyncio.create_task(subscriber(n, pubsub.subscribe())) for n in ('Alice', 'Bob')]
    for i in range(3):
        pubsub.publish(f'message-{i}')
        await asyncio.sleep(0.1)
    for c in consumers:
        c.cancel()

asyncio.run(main())
```

If `publish` awaited `put()` on each queue instead, one slow subscriber would hold up delivery to all the others. A bounded queue per subscriber, with a policy for when it fills (drop the subscriber, drop the oldest message, or count lost messages), keeps one consumer from slowing the rest. Whatever the policy, tell a dropped subscriber: without the `shutdown()` call, its task would wait in `get()` on a queue nobody writes to any more. Before 3.13, put a sentinel on the queue instead (after making room for it if the queue is full).

## Priority and LIFO queues

| Class | Order of `get()` |
|---|---|
| `asyncio.Queue` | First in, first out |
| `asyncio.LifoQueue` | Last in, first out |
| `asyncio.PriorityQueue` | Smallest item first |

```python
# fragment
pq = asyncio.PriorityQueue()
await pq.put((1, 'normal'))
await pq.put((0, 'urgent'))           # lower number, higher priority
print(await pq.get())                 # (0, 'urgent')
```

`PriorityQueue` compares whole items. When two priorities are equal it compares the next element, which fails with `TypeError` for types that cannot be ordered, such as dicts. The book uses a dataclass with `order=True` and `compare=False` on the payload. Add a counter to keep equal priorities in arrival order:

```python
from dataclasses import dataclass, field
from itertools import count

_seq = count()

@dataclass(order=True)
class WorkItem:
    priority: int
    seq: int = field(default_factory=lambda: next(_seq))
    data: dict = field(compare=False, default_factory=dict)
```

## Takeaways
- Use a queue when producers and consumers run at different speeds, and bound it so a slow consumer cannot exhaust memory.
- Call `task_done()` in a `finally`, or `join()` can wait forever.
- In a web app, fail fast with `put_nowait` when the queue is full, and drain it in a shutdown hook. In-memory queues do not survive a crash.
- When workers also produce work, as in a crawler, a bounded queue can deadlock.
- For pub/sub, give each subscriber its own bounded queue so a slow one cannot stall the publisher.
- Priority items need a tie-breaker, such as a sequence number.

## Interview questions

1. What does a bounded queue give you that an unbounded one does not?
   <details><summary>Answer</summary>

   Backpressure. When consumers fall behind, `put()` waits (or `put_nowait` fails), so the producer slows down or rejects work instead of the queue growing until the process runs out of memory. The bound also caps latency: an item never waits behind more than `maxsize` others.

   </details>

2. Your service accepts jobs into an `asyncio.Queue` and processes them in the background. What happens on deploy, and how would you change the design?
   <details><summary>Answer</summary>

   On shutdown, queued and in-flight jobs are lost unless a shutdown hook drains them within the grace period, and a crash loses them regardless. For jobs that matter, put them in a durable store (a database table, Redis streams, SQS) and acknowledge each one only after it has been processed. Keep the in-memory queue for work that is cheap to lose, or only as a buffer in front of the durable store.

   </details>

3. How do you stop a set of queue workers cleanly?
   <details><summary>Answer</summary>

   Stop the producers, `await queue.join()` so every queued item is processed, then cancel the workers (or send one sentinel per worker). On 3.13+, `queue.shutdown()` makes `get()` raise `QueueShutDown` once the queue is empty, so workers can leave their loop without sentinels. Wrap the wait in a timeout so a stuck item cannot block shutdown forever.

   </details>
