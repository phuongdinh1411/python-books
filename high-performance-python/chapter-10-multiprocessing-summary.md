# Chapter 10: The multiprocessing module

*High Performance Python, 3rd edition. Code: [10_multiprocessing](https://github.com/mynameisfiber/high_performance_python_3e/tree/main/10_multiprocessing)*

`multiprocessing` runs Python code in several processes, each with its own interpreter and its own GIL, so CPU-bound Python work can use every core. The chapter works through three problems: estimating pi, finding primes, and checking whether a large number is prime. Along the way it covers pools, queues, shared memory, locks, and the costs that can make parallel code slower than serial code.

## Processes, not threads

On standard CPython, threads take turns holding the GIL, so pure Python threads do not run CPU work in parallel. They are still useful for I/O and for calling native code that releases the GIL. Processes do not share a GIL, so they do run in parallel, at the cost of startup time, separate memory, and pickling every argument and result that passes between them.

The module offers:

- `Process` to start one process by hand.
- `Pool` (and `concurrent.futures.ProcessPoolExecutor`) to farm out function calls to a fixed set of workers.
- `Queue` and `Pipe` to pass messages between processes.
- `Manager` to share Python objects through a proxy server process.
- `Value`, `Array` and `shared_memory` for raw shared memory.
- `Lock`, `Event` and `Semaphore` to coordinate.
- `multiprocessing.dummy`, the same API backed by threads.

### How processes start

| Start method | What it does | Default on |
|---|---|---|
| `fork` | copies the parent process; memory is shared copy-on-write until either side writes | Linux before Python 3.14 |
| `spawn` | starts a fresh interpreter and re-imports your module | Windows; macOS since Python 3.8 |
| `forkserver` | forks workers from a small, clean server process | Linux and other POSIX systems (except macOS) since Python 3.14 |

With `spawn` and `forkserver`, workers do not inherit your global variables, the worker function must be importable (defined at module top level), and the main script must be guarded with `if __name__ == "__main__":`. Code that worked because `fork` copied a large global will fail or slow down under these methods. Pass data explicitly or use shared memory.

## Estimating pi

Throw random darts at a unit square and count how many land inside the quarter circle. That fraction times 4 approaches pi. Every dart is independent, so the work splits cleanly.

```python
import random

def estimate_nbr_points_in_quarter_circle(nbr_estimates):
    nbr_trials_in_quarter_unit_circle = 0
    for _ in range(int(nbr_estimates)):
        x = random.uniform(0, 1)
        y = random.uniform(0, 1)
        nbr_trials_in_quarter_unit_circle += x * x + y * y <= 1.0
    return nbr_trials_in_quarter_unit_circle
```

The book's results for 400 million darts:

| Setup | Book's time |
|---|---|
| 1 process | about 182 s |
| 8 threads | about 182 s, no gain because of the GIL |
| 2 processes | about 92 s |
| 4 processes | about 46 s |
| 8 processes | about 24 s |
| 16 processes on 8 physical cores (hyperthreading) | about 23 s |

Hyperthreads share one physical core's execution units and caches, so they add little to CPU-bound Python work. Measured here with 10 million darts on 12 cores: serial 0.62 s, 8 threads 0.59 s, 8 processes 0.22 s. Each process had only about 0.08 seconds of work, so startup and communication took a large share of the time. Parallelism pays off when each task is big compared with that overhead.

### NumPy and random numbers

The book's NumPy version generates the darts in arrays and is about 16 times faster per process. NumPy releases the GIL inside many operations, which is why even threads can make some progress with it.

Random number generators need care in parallel:

- Python's `random` module reseeds itself in each forked child (it registers an `os.register_at_fork` handler), so forked workers do not repeat each other.
- NumPy's generator state is copied by `fork`, so every worker can draw the same "random" numbers. Give each worker its own stream derived from one seed:

```python
import numpy as np
from multiprocessing import Pool

def count_inside(args):
    seed, n = args
    rng = np.random.default_rng(seed)
    x = rng.random(n)
    y = rng.random(n)
    return int(np.count_nonzero(x * x + y * y <= 1.0))

if __name__ == "__main__":
    seeds = np.random.SeedSequence(12345).spawn(8)     # independent, reproducible
    with Pool(8) as pool:
        inside = sum(pool.map(count_inside, [(s, 12_500_000) for s in seeds]))
    print(4 * inside / 100_000_000)                    # 3.14164 here
```

Record the root seed. The same seed and worker count reproduce the same result.

## Finding primes: uneven work

Checking whether a number is prime takes very different times for different numbers. Even numbers fail at once, and primes need the full loop:

```python
import math

def check_prime(n):
    if n % 2 == 0:
        return False
    for i in range(3, int(math.sqrt(n)) + 1, 2):
        if n % i == 0:
            return False
    return True
```

### Pool and chunk size

`pool.map(check_prime, numbers, chunksize=k)` sends the work in chunks of `k` items. Every chunk costs a round trip of pickling and messaging, while chunks that are too large leave workers idle at the end as the last few finish. Measured here, checking 300,000 numbers starting at 100,000,000 on 8 workers:

| Chunk size | Time | Notes |
|---|---|---|
| serial, no pool | 2.18 s | |
| 1 | 4.32 s | one message per number, slower than serial |
| 10 | 0.56 s | |
| default (`None`) | 0.39 s | Pool picks about len / (4 × workers) |
| 10,000 | 0.38 s | |
| 75,000 | 0.55 s | only 4 chunks for 8 workers |

The book plots the same effect and recommends trying chunk sizes that give a few chunks per worker, and dividing the work so the number of chunks is a multiple of the number of workers. `imap` and `imap_unordered` return results as they finish, which uses less memory than `map` for long inputs.

### Queues and poison pills

When you want workers to pull work as they become free, or the inputs arrive over time, use queues:

```python
from multiprocessing import Process, Queue

FLAG_ALL_DONE = b"WORK_FINISHED"
FLAG_WORKER_FINISHED_PROCESSING = b"WORKER_FINISHED_PROCESSING"

def check_prime(possible_primes_queue, definite_primes_queue):
    while True:
        n = possible_primes_queue.get()
        if n == FLAG_ALL_DONE:
            definite_primes_queue.put(FLAG_WORKER_FINISHED_PROCESSING)
            break
        if n % 2 == 0:
            continue
        for i in range(3, int(math.sqrt(n)) + 1, 2):
            if n % i == 0:
                break
        else:
            definite_primes_queue.put(n)
```

The parent puts every number on the input queue, followed by one "poison pill" (`FLAG_ALL_DONE`) per worker so each one knows to stop. It then reads results until it has seen one `FLAG_WORKER_FINISHED_PROCESSING` from every worker. The book also feeds the queue from a separate thread, so the parent can start collecting results while it is still adding work.

Every item on a queue is pickled and sent through a pipe. For tiny tasks such as one prime check, that cost exceeds the work. The book's queue version was slower than the serial one until it reduced the traffic, for example by skipping even numbers in the parent so they never go on the queue.

## Checking one large number: workers that talk to each other

To test whether one very large number is prime, the book splits the range of possible factors among workers. As soon as any worker finds a factor, the others should stop. That needs a shared flag the workers check from time to time. The book compares ways to share it:

| Shared flag | Speed | Notes |
|---|---|---|
| `Manager().Value` | slowest | every read is a round trip to the manager process |
| Redis | slow | a network call per check, but works across machines |
| `multiprocessing.RawValue` | fast | raw shared memory; no lock needed for a single flag set once |
| `mmap` of a shared memory region | fastest in the book | a byte read straight from memory |

How often workers check the flag matters as much as how they check it. Checking on every step costs more than it saves, so the book checks once per block of factors. The book's conclusion is that for many numbers, a simple version with no communication, where workers finish their range even after a factor is found, is close in speed and much easier to get right.

## Sharing NumPy arrays

Passing a large array as an argument pickles and copies it for every task. With `fork`, a global array is shared copy-on-write, but only until someone writes to it. To share an array that workers read or write, put it in shared memory.

The book uses `multiprocessing.Array` with `numpy.frombuffer`:

```python
import ctypes
import multiprocessing
import numpy as np

shared_array_base = multiprocessing.Array(ctypes.c_double, SIZE_A * SIZE_B, lock=False)
main_nparray = np.frombuffer(shared_array_base, dtype=ctypes.c_double).reshape(SIZE_A, SIZE_B)
```

With `fork`, workers inherit `shared_array_base` and see the same memory. `lock=False` gives raw memory without a lock, which is safe when each worker writes only its own rows.

`multiprocessing.shared_memory` (Python 3.8 and later) works with every start method, because workers attach by name. Checked here with `spawn`:

```python
import numpy as np
from multiprocessing import Process, shared_memory

def add_one(shm_name, shape, row):
    shm = shared_memory.SharedMemory(name=shm_name)
    arr = np.ndarray(shape, dtype=np.float64, buffer=shm.buf)
    arr[row] += 1.0                  # each worker writes only its own row
    shm.close()

if __name__ == "__main__":
    shape = (8, 1000)
    shm = shared_memory.SharedMemory(create=True, size=8 * 1000 * 8)
    arr = np.ndarray(shape, dtype=np.float64, buffer=shm.buf)
    arr[:] = 0
    workers = [Process(target=add_one, args=(shm.name, shape, r)) for r in range(8)]
    for p in workers: p.start()
    for p in workers: p.join()
    print(arr.sum())                 # 8000.0
    shm.close()
    shm.unlink()                     # free the block when everyone is done
```

Printing `id(array)` in each process proves nothing, because every process has its own address space and the numbers can match by coincidence. Check that a write in one process is visible in another, as above.

## Locks

`counter.value += 1` is three steps: read, add and write. Two processes can read the same value, and then one increment is lost. Measured here, 4 processes each adding 50,000 to an unlocked shared counter produced 59,113 instead of 200,000. With a lock around the increment, the result was 200,000:

```python
import multiprocessing as mp

def increment(counter, lock, n):
    for _ in range(n):
        with lock:
            counter.value += 1

if __name__ == "__main__":
    counter = mp.Value("i", 0, lock=False)   # or RawValue
    lock = mp.Lock()
    ps = [mp.Process(target=increment, args=(counter, lock, 50_000)) for _ in range(4)]
    for p in ps: p.start()
    for p in ps: p.join()
    print(counter.value)   # 200000
```

`mp.Value("i", 0)` with its default lock does not fix this. Its lock protects each single read or write, not the read-add-write sequence. You still need `with counter.get_lock():` or a separate `Lock` around the whole update. `RawValue` with your own lock is slightly faster.

For files shared between processes, the book uses the `fasteners` package: `@fasteners.interprocess_locked("/tmp/tmp_lock")` makes a function hold a file lock while it runs. Without it, four processes appending to one file corrupted the count.

## Joblib

Joblib wraps process pools in a simpler API and is what scikit-learn uses internally:

```python
from joblib import Parallel, delayed

results = Parallel(n_jobs=8, verbose=1)(delayed(estimate_pi)(n) for n in work)
```

- `n_jobs=1` runs serially, which makes debugging easy.
- It uses the `loky` backend, which reuses worker processes and pickles with `cloudpickle`, so functions defined in a notebook work.
- Large NumPy arrays passed as arguments are memory-mapped instead of copied.

`joblib.Memory` caches function results on disk, keyed on the arguments and the function's code:

```python
from joblib import Memory

memory = Memory("./joblib_cache", verbose=0)

@memory.cache
def estimate_pi(nbr_samples, idx):
    ...
```

In the book, a run that took 24 seconds took 0.5 seconds on the second call. Hashing large arguments such as DataFrames for the cache key takes time, so cache functions with small inputs and expensive outputs.

## What makes parallel code slower

- Tasks that are too small for the pickling and messaging they cost.
- Too many processes for the cores you have, or several libraries each starting their own thread pool (NumPy's BLAS, Numba, your pool) and competing for the same cores. Setting `OMP_NUM_THREADS=1` in each worker often helps.
- Running out of RAM. Every process holds its own copy of whatever it loaded, and once the machine swaps, all the gains are gone.
- Uneven work split into a few large chunks, so most workers finish early and wait.

## Try it

Run the chunk size experiment above on your machine with 4, 8 and all of your cores. Then rewrite it with `imap_unordered` and compare peak memory using `/usr/bin/time` (`-l` on macOS, `--verbose` on Linux).

## Self-check

1. Why do 8 threads give no speedup on the pure Python pi estimate?
2. Why is `chunksize=1` slower than serial in the prime test?
3. Two workers increment a `multiprocessing.Value` with its default lock and still lose counts. Why?
4. Under `spawn`, why might a worker fail to see a large global array the parent loaded?

Answers: (1) only one thread can run Python bytecode at a time; (2) each number costs a pickle and a message round trip, which takes longer than checking it; (3) the built-in lock covers each read and each write separately, not the read-add-write sequence; (4) `spawn` starts a new interpreter that re-imports the module, so anything the parent built at run time is not there.
