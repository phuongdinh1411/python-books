# Chapter 20 – Concurrent Executors

## Core Idea
`concurrent.futures` provides a high-level, uniform API for running I/O-bound or CPU-bound tasks concurrently via **thread pools** or **process pools**, hiding most of the complexity of threads and processes behind a `Future` abstraction.

## The `Future` Object
A `Future` represents the eventual result of an asynchronous computation:
```python
from concurrent.futures import Future
f = Future()
f.done()      # False if not yet complete
f.result()    # blocks until result is available
f.cancel()    # attempt to cancel (if not started)
```
Futures are created by the framework (executors), not by user code directly.

## `Executor.submit` and `as_completed`
```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def download(url):
    return httpx.get(url).content

urls = ['http://...', ...]

with ThreadPoolExecutor(max_workers=20) as executor:
    future_to_url = {executor.submit(download, url): url for url in urls}
    for future in as_completed(future_to_url):  # yields futures as they complete
        url = future_to_url[future]
        try:
            data = future.result()
        except Exception as exc:
            print(f'{url}: {exc}')
        else:
            process(data)
```
`as_completed` yields futures in **completion order** (not submission order).

## `Executor.map`
Simpler when order matters and you want results in submission order:
```python
with ThreadPoolExecutor() as executor:
    results = list(executor.map(download, urls))  # blocks; returns in order
```

## `ProcessPoolExecutor` for CPU-Bound Work
```python
from concurrent.futures import ProcessPoolExecutor

def is_prime(n):
    ...

if __name__ == '__main__':       # run as an importable script
    with ProcessPoolExecutor() as executor:
        results = list(executor.map(is_prime, large_numbers))
```
`ProcessPoolExecutor` spawns worker processes; each has its own Python interpreter and GIL — enabling true parallelism for CPU-bound code.

## Downloading with Progress and Error Handling
Pattern for robust concurrent downloads:
```python
from concurrent.futures import ThreadPoolExecutor, as_completed
from collections import Counter
import tqdm

def download_many(cc_list, base_url, verbose, concur_req):
    counter = Counter()
    with ThreadPoolExecutor(max_workers=concur_req) as executor:
        to_do_map = {executor.submit(download_one, cc, base_url, verbose): cc
                     for cc in sorted(cc_list)}
        done_iter = as_completed(to_do_map)
        if not verbose:
            done_iter = tqdm.tqdm(done_iter, total=len(cc_list))
        for future in done_iter:
            try:
                status = future.result()
            except httpx.HTTPStatusError as exc:
                error_msg = f'HTTP {exc.response.status_code}'
                status = DownloadStatus.ERROR
            except KeyboardInterrupt:
                break
            else:
                error_msg = ''
            counter[status] += 1
    return counter
```

## `ThreadPoolExecutor` vs `ProcessPoolExecutor`

| | `ThreadPoolExecutor` | `ProcessPoolExecutor` |
|---|---|---|
| Best for | I/O-bound (network, disk) | CPU-bound |
| GIL | Not bypassed | Bypassed |
| Memory | Shared | Isolated |
| Overhead | Low | Higher |
| Communication | Trivial | Must be picklable |
| Default workers | Version-dependent; set explicitly for reproducible limits | Version-dependent; consider usable CPUs and memory |

## Where Are the Futures?
When using `executor.map`, futures are created internally and hidden. `executor.submit` exposes them, enabling `as_completed` patterns and per-result error handling. Use `submit` when you need fine-grained control; `map` when simplicity suffices.

## Futures do not stop running work

`Future.cancel()` succeeds only before a job starts. `future.result(timeout=...)` limits how long the caller waits; it does not terminate the job. An executor context manager normally waits for running jobs on exit, even after an exception or a break from the result loop. `shutdown(cancel_futures=True)` cancels queued work, not work already running.

`map` yields results in input order, which can hide later completed jobs behind a slow first job. `submit` plus `as_completed` gives individual exception handling and completion-order processing. Avoid submitting millions of jobs at once: worker count bounds execution, not necessarily the pending queue. Use a bounded submission window; Python 3.14 adds `map(..., buffersize=...)` for this purpose.

Process workers need serializable arguments/results and importable top-level functions. Use a main guard. Lambdas, nested functions, open connections, and REPL-defined workers are poor portable inputs. Process start-method defaults vary by platform and Python version. A worker that waits for another future in the same saturated pool can deadlock.

## Download outcomes, completion order, and process-pool refactoring

The flags examples progress from sequential downloads to a thread executor, then add a progress bar, status counters, and error handling. A missing flag (`404`) is an expected not-found outcome; other HTTP failures and transport errors need separate handling. `future_to_cc` associates each completion with the original country code so exceptions can be reported with input context.

`executor.map` yields in input order, which can hide completed fast jobs behind a slow earlier one. `as_completed` exposes completion order and lets the main thread update counters and progress safely. Limiting worker count limits simultaneous execution, not necessarily the number of submitted/queued jobs. For huge or unbounded input, use a bounded submission window; Python 3.14's `map(buffersize=...)` is a later supplement.

The executor-based prime checker simplifies Chapter 19's manual process management. Function arguments/results must still be picklable, process entry points must be importable, and the script needs its main guard. The book's HTTP benchmark timings are observations for its environment, not universal promises about speedup.

### Focused example: associate failures with the submitted input

The same collector structure used for downloads can be tested without network requests. Workers return values or raise; the main thread owns the outcome counters.

```python
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

def fetch(code):
    if code == 'missing':
        return 'not_found', b''
    if code == 'broken':
        raise OSError('transport failure')
    return 'ok', code.encode('ascii')

counts = Counter()
errors = {}
contents = {}
with ThreadPoolExecutor(max_workers=2) as executor:
    future_to_code = {executor.submit(fetch, code): code
                      for code in ('br', 'missing', 'broken')}
    for future in as_completed(future_to_code):
        code = future_to_code[future]
        try:
            status, data = future.result()
        except OSError as exc:
            counts['error'] += 1
            errors[code] = str(exc)
        else:
            counts[status] += 1
            if status == 'ok':
                contents[code] = data

assert counts == Counter(ok=1, not_found=1, error=1)
assert errors == {'broken': 'transport failure'}
assert contents == {'br': b'br'}
```

An expected missing resource is not counted as a transport failure. `future.result()` raises a worker exception in the collecting thread, where the future-to-input mapping supplies context. This mapping is valid for `concurrent.futures.as_completed`; do not assume the plain-iteration asyncio variant yields the same original objects. Progress should advance for every terminal outcome, including failures.

Source: pp. 744–754, 754–762, and 762–772.

## Worked example (standalone)

```python
from concurrent.futures import ThreadPoolExecutor, as_completed

def square(value):
    if value < 0:
        raise ValueError('negative input')
    return value * value

results = {}
errors = {}
with ThreadPoolExecutor(max_workers=2) as pool:
    jobs = {pool.submit(square, value): value for value in [2, -1, 3]}
    for future in as_completed(jobs):
        value = jobs[future]
        try:
            results[value] = future.result()
        except ValueError as exc:
            errors[value] = str(exc)

assert results == {2: 4, 3: 9}
assert errors == {-1: 'negative input'}
assert all(future.done() for future in jobs)
```

Completion order is intentionally not asserted. The mapping retains the identity of each input even when one worker fails.

## Practice and self-check

1. Predict: does a timeout from `future.result(timeout=...)` stop its worker?
2. Implement: limit pending jobs to a small window for a long input stream; replenish the window as futures complete.
3. Decide: `map` or `as_completed` when the user needs progress as soon as any download finishes?

<details>
<summary>Answer cues</summary>

1. No. It only stops that wait.
2. Maintain a fixed-size set of outstanding futures; use `wait(..., return_when=FIRST_COMPLETED)` and submit replacements.
3. `as_completed`, with a future-to-input mapping and per-result error policy.

</details>

Related: [model selection](chapter-19-concurrency-models-summary.md), [cooperative cancellation](chapter-21-asynchronous-programming-summary.md). Reference: [concurrent.futures](https://docs.python.org/3/library/concurrent.futures.html).

## Closing Thoughts
`concurrent.futures` is the right starting point for concurrency in Python. It provides thread pools and process pools behind the same interface, making it easy to switch. The `Future` object, `submit`, and `as_completed` are the core API. For I/O-heavy workloads where concurrency needs to scale to thousands of connections, `asyncio` (Chapter 21) offers less overhead; but for dozens to hundreds of concurrent tasks, `ThreadPoolExecutor` is simpler and sufficient.
