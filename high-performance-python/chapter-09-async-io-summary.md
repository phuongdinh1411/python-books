# Chapter 9: Asynchronous I/O

*High Performance Python, 3rd edition. Code: [09_concurrency](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/09_concurrency)*

Many programs are slow because they wait: for a web server, a database, or a disk. This chapter shows how asynchronous I/O lets one thread keep many requests in flight, so the waits overlap. It then mixes CPU work with I/O and compares serial, batched and fully asynchronous designs.

## I/O-bound programs

A program is I/O-bound when it spends most of its time waiting for data from outside the CPU. The book's illustration: in the time a 1 ms network write takes, the CPU could have run about 2.4 million instructions. A serial program sits idle in that time, which the operating system reports as I/O wait.

Concurrency and parallelism are different things:

- With concurrency, several tasks are in progress over the same period. With async I/O they take turns on one thread, and a task gives up control whenever it has to wait.
- With parallelism, several tasks run at the same instant, on several cores. That is chapter 10.

Async I/O helps when you are waiting. It does nothing for a CPU-bound loop, because there is still only one thread doing the computing.

## How it works: the event loop

An event loop keeps a queue of tasks that are ready to run. A task runs until it reaches an `await` on something that is not ready, such as a socket with no data yet. The loop then puts it aside and runs another ready task. When the data arrives, the operating system tells the loop (through `epoll`, `kqueue` or similar) and the waiting task becomes ready again.

There are two ways to write code for an event loop:

1. Callbacks: you pass a function to call when the result arrives. Nested callbacks become hard to read and to handle errors in.
2. Coroutines: `async def` functions that use `await`. This is the style the book uses.

Some details that trip people up:

- Calling an `async def` function does not run it. It returns a coroutine object, which runs only when you `await` it or wrap it in a task with `asyncio.create_task` or `TaskGroup.create_task`.
- A task is scheduled to run on the loop. A future is a placeholder for a result that will arrive later, and tasks are a kind of future.
- `await` is built on the same suspend-and-resume mechanism as generators (chapter 5).
- Anything that blocks without `await`, such as `time.sleep`, `requests.get` or a long calculation, stops every task on the loop until it finishes.

## Example: a web crawler

The book's test server waits 100 ms before answering each request. The crawler makes 1,000 requests.

### Serial

```python
import requests

def run_experiment(base_url, num_iter=1000):
    response_size = 0
    for url in generate_urls(base_url, num_iter):
        response = requests.get(url)
        response_size += len(response.text)
    return response_size
```

It takes about 1,000 × 100 ms, around 102 seconds in the book.

### Asynchronous with `aiohttp`

```python
import asyncio
import aiohttp

async def process(session, url):
    async with session.get(url) as response:
        return len(await response.text())

async def run_experiment(base_url, num_iter=1000):
    tasks = []
    async with aiohttp.ClientSession() as session:
        async with asyncio.TaskGroup() as tg:
            for url in generate_urls(base_url, num_iter):
                tasks.append(tg.create_task(process(session, url)))
    return sum(task.result() for task in tasks)

result = asyncio.run(run_experiment(base_url))
```

The book reports about 1.33 seconds, roughly 76 times faster. `aiohttp`'s connection pool allows 100 open connections by default, so the 1,000 requests go through in about ten waves of 100 ms each. The book also varies the limit. Throughput rises with more concurrent requests up to a few hundred, and then flattens as the CPU work of handling each response and the server's own limits take over.

`asyncio.TaskGroup` (Python 3.11 and later) waits for every task in the block. If one task fails, it cancels the rest and raises the errors together as an `ExceptionGroup`. `asyncio.gather(*coros, return_exceptions=True)` is the alternative when you want every result, including failures, without cancelling the others.

### Limiting concurrency yourself

Never rely on a library default as your only limit. Servers have rate limits, and every open request holds memory and a socket. An `asyncio.Semaphore` caps how many requests run at once. Simulated here, with `asyncio.sleep(0.1)` standing in for a 100 ms request:

```python
import asyncio

async def fetch(i, sem):
    async with sem:                    # at most `limit` requests in flight
        await asyncio.sleep(0.1)       # stands in for a 100 ms network call
        return i

async def crawl(n, limit):
    sem = asyncio.Semaphore(limit)
    async with asyncio.TaskGroup() as tg:
        tasks = [tg.create_task(fetch(i, sem)) for i in range(n)]
    return [t.result() for t in tasks]

asyncio.run(crawl(1000, 100))
```

| Limit | Time for 1,000 requests |
|---|---|
| 10 | 10.1 s |
| 100 | 1.03 s |
| 1,000 | 0.11 s |

The time is about (number of requests / limit) × 100 ms. A real server will not answer 1,000 requests at once as quickly as `sleep` does. Pick the limit from the server's quotas and your own measurements.

## Mixing CPU work and I/O

The book's second example hashes passwords with `bcrypt`, which is deliberately slow CPU work. It saves each hash to a database server that takes 100 ms per request. It compares four designs.

### Serial

Hash, save, wait, repeat. In the book, 600 hashes at difficulty 8 took 70.6 seconds, and about 85% of that was waiting on the database.

### Batched

Hash as usual, but collect the results and send each batch of 100 concurrently:

```python
class AsyncBatcher:
    def __init__(self, batch_size):
        self.batch_size = batch_size
        self.batch = []

    def save(self, result):
        self.batch.append(result)
        if len(self.batch) == self.batch_size:
            self.flush()

    def flush(self):
        asyncio.run(self._flush())     # the book's code drives the loop directly; same effect

    async def _flush(self):
        async with aiohttp.ClientSession() as session:
            async with asyncio.TaskGroup() as tg:
                for result in self.batch:
                    tg.create_task(self.post(session, result))
        self.batch.clear()

    async def post(self, session, result):
        async with session.post("http://127.0.0.1:8081/add", data=result) as response:
            return await response.json()
```

The rest of the program stays serial. In the book, this took 10.2 seconds, about seven times faster, for a small change to existing code. The CPU sits idle while each batch is being sent.

### Fully asynchronous

Start a save task for each hash and go straight on to the next hash:

```python
async def calculate_task_aiohttp(num_iter, task_difficulty):
    async with asyncio.TaskGroup() as tg:
        async with aiohttp.ClientSession() as client_session:
            saver = save_result_aiohttp(client_session)   # POSTs with a Semaphore(100)
            for i in range(num_iter):
                result = do_task(i, task_difficulty)      # CPU work
                tg.create_task(saver(result))
                await asyncio.sleep(0)                    # let the loop send queued requests
```

`await asyncio.sleep(0)` yields to the event loop for a moment, so it can start the queued requests and handle replies before the next hash. Without it, no request would start until the whole loop finished. The book finds this design hides almost all of the I/O time behind the CPU time: it is about 7.3 times faster than serial and spends about half as long on I/O as the batched version. The book also runs the same code on `uvloop`, a faster drop-in event loop written on top of libuv.

### Do not block the loop

Yielding between hashes only helps if each piece of CPU work is short. While one long calculation runs, no other task can run. Measured here: four CPU-heavy calls run directly on the loop stalled it for 981 ms. Sending the same calls to a process pool kept the longest stall at 19 ms and finished sooner, because the four calls ran on separate cores:

```python
import asyncio
from concurrent.futures import ProcessPoolExecutor

async def main():
    loop = asyncio.get_running_loop()
    with ProcessPoolExecutor(4) as pool:
        results = await asyncio.gather(*(loop.run_in_executor(pool, cpu_work, i) for i in range(4)))
```

`asyncio.to_thread(func, ...)` is the lighter option for blocking calls that release the GIL, such as file I/O or a C library call. CPU-bound Python code needs processes.

## Takeaways

- Use async I/O when the program mostly waits on networks, databases or files, and the libraries you use have async versions (`aiohttp` or `httpx` for HTTP, `asyncpg` for PostgreSQL, and so on).
- Always bound concurrency, with a semaphore or a fixed pool of worker tasks.
- `TaskGroup` gives structured error handling. Use `gather(..., return_exceptions=True)` when you need every result.
- Batching gets most of the gain with the least change to serial code.
- Keep CPU work off the event loop. Yield between small pieces, or use a process pool for large ones.

## Try it

Run the semaphore crawler above with limits of 1, 10, 100 and 1,000 and check the times against (n / limit) × 100 ms. Then add `await asyncio.sleep(0.001)` of simulated CPU work inside `fetch` and see how the 1,000-limit case changes.

## Self-check

1. You call `fetch(url)` without `await`. What happens?
2. Why does `time.sleep(1)` inside a coroutine slow every other task, while `await asyncio.sleep(1)` does not?
3. In the fully asynchronous bcrypt example, what does `await asyncio.sleep(0)` achieve?
4. Will async I/O speed up a program that spends 95% of its time in a Python numerical loop?

Answers: (1) you get a coroutine object that never runs, and Python warns that it was never awaited; (2) `time.sleep` blocks the thread that runs the loop, while `asyncio.sleep` hands control back to the loop; (3) it gives the loop a chance to start the queued save requests between hashes; (4) no, it needs parallelism (processes) or faster code (chapters 6 to 8 and 10).
