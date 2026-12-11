# Rapid-Fire Fundamentals — CS Concepts and Python Internals

[Guide index](guide.md) · [First-round coding](first-round-coding.md) · [Python performance](week-02-python-performance.md) · [Practice log](interview-practice.md#mistake-and-evidence-log)

Online tests are reported to include CS-concept multiple-choice questions (hashing, heaps, sort stability, complexity), and live rounds probe Python internals. A general software-engineering loop also reaches into operating systems, networking, databases, and occasionally probability puzzles. These questions take seconds to ask and are lost by hesitating. Drill them until each answer is one or two confident sentences.

**How to drill:** 10–15 minutes a day. Answer five questions aloud, then open the answers. Mark any miss in the mistake log and ask it again the next day. Cycle through Sections 1–3 every week and Sections 4–7 every other week, then move on to the deeper banks in Section 8.

**Priority for a general senior/lead SWE role:** Must — Sections 1, 2, 3, 4, 5 · Should — 6 · Ask the recruiter, then decide — 7 (probability puzzles appear in some candidate reports, not in others).

## 1. Data structures and complexity

1. **What are the average and worst-case costs of a `dict`/`set` lookup, and why?**
   <details><summary>Answer</summary>

   Average O(1), worst case O(n) when many keys collide. CPython uses open addressing with a perturbed probe sequence and randomizes `str`/`bytes` hashes per process to make deliberate collisions hard. Resizing keeps the table sparse, so insertion is amortized O(1).

   </details>

2. **With `heapq`, what do `heapify`, `heappush`, and `heappop` cost? Is the list sorted?**
   <details><summary>Answer</summary>

   `heapify` is O(n); push and pop are O(log n); `heap[0]` is the minimum. The list satisfies the heap invariant `heap[k] <= heap[2k+1]` and `heap[k] <= heap[2k+2]`, but it is not sorted. For a max-heap, negate the keys. Use `(priority, counter, item)` tuples so ties never compare the items themselves.

   </details>

3. **What is a stable sort, and which classic sorts are stable?**
   <details><summary>Answer</summary>

   A stable sort keeps equal keys in their original relative order. Python's `sorted`/`list.sort` (Timsort) is stable, O(n log n) in the worst case and close to O(n) on already-ordered runs. Merge sort and insertion sort are stable; quicksort and heapsort usually are not, and naive quicksort degrades to O(n²). Stability lets you sort by the secondary key first and then by the primary key.

   </details>

4. **What do common `list` and `deque` operations cost?**
   <details><summary>Answer</summary>

   `list`: index O(1), `append` amortized O(1), `pop()` O(1), `insert(0, x)` and `pop(0)` O(n), `x in lst` O(n), a slice of length k O(k). `deque`: append and pop at either end O(1), but indexing into the middle O(n). Membership in a `set`/`dict` is O(1) on average.

   </details>

5. **What is the difference between amortized and average-case complexity?**
   <details><summary>Answer</summary>

   Amortized cost bounds the total over any sequence of operations divided by their number: `list.append` is O(1) amortized because geometric growth makes the occasional O(n) resize rare. Average case is an expectation over inputs or hash behaviour; a specific bad input can exceed it.

   </details>

6. **When do you use BFS, Dijkstra, or Bellman–Ford?**
   <details><summary>Answer</summary>

   BFS finds fewest-edge paths in an unweighted graph in O(V + E). Dijkstra handles nonnegative weights in O((V + E) log V) with a binary heap; skip stale heap entries when popped. Bellman–Ford allows negative edges, runs in O(V·E), and detects negative cycles. With 0/1 weights, a deque-based 0-1 BFS is enough.

   </details>

7. **What does union-find cost, and what is it for?**
   <details><summary>Answer</summary>

   With path compression and union by rank or size, each operation costs amortized O(α(n)), effectively constant. Use it for dynamic connectivity, merging identities, Kruskal's minimum spanning tree, and cycle detection in undirected graphs. It cannot split a set once merged.

   </details>

8. **Why can building a string with `+=` in a loop be quadratic?**
   <details><summary>Answer</summary>

   `str` is immutable, so each concatenation can copy everything built so far: O(n²) in total. CPython sometimes resizes in place, but that is an implementation detail. Collect the pieces in a list and call `"".join(pieces)`, which is linear in the total length.

   </details>

9. **When does "binary search on the answer" apply?**
   <details><summary>Answer</summary>

   When feasibility is monotone in the candidate answer: if capacity c works, every larger capacity works too. Binary-search the smallest feasible value in O(log(range) × cost of one check).

   </details>

10. **The standard library has no balanced BST. What do you use for an ordered multiset?**
    <details><summary>Answer</summary>

    A heap with lazy deletion if you only need the minimum or maximum; `bisect` on a sorted list (O(log n) search but O(n) insert and delete); a Fenwick or segment tree over coordinate-compressed values; or `sortedcontainers.SortedList` when third-party packages are allowed.

    </details>

11. **What contract links `__eq__` and `__hash__`?**
    <details><summary>Answer</summary>

    If `a == b`, then `hash(a) == hash(b)`. Defining `__eq__` without `__hash__` makes instances unhashable (`__hash__` becomes `None`). Never mutate the fields used for hashing while an object is a dict key or set member. `@dataclass(frozen=True)` with the default `eq=True` generates a field-based `__hash__`.

    </details>

## 2. Python language

1. **What goes wrong with `def f(items=[])`?**
   <details><summary>Answer</summary>

   Default values are evaluated once, when the function is defined, so every call that omits `items` shares the same list. Use `items=None` and create a new list inside the function.

   </details>

2. **Why does `[lambda: i for i in range(3)]` produce functions that all return 2?**
   <details><summary>Answer</summary>

   Closures capture the variable, not its value at creation time, and every lambda reads `i` after the loop ends. Bind the current value with a default argument (`lambda i=i: i`) or `functools.partial`.

   </details>

3. **When is `is` correct instead of `==`?**
   <details><summary>Answer</summary>

   `is` compares identity; `==` compares equality. Use `is` for singletons such as `None`. Caching of small integers and interned strings is an implementation detail, so `is` on numbers or strings is a bug.

   </details>

4. **What is the difference between `copy.copy` and `copy.deepcopy`?**
   <details><summary>Answer</summary>

   A shallow copy creates a new outer container that shares the nested objects. A deep copy recursively copies nested objects and uses a memo dictionary so shared references and cycles are copied once.

   </details>

5. **What is the difference between an iterable and an iterator?**
   <details><summary>Answer</summary>

   An iterable's `__iter__` returns a fresh iterator; an iterator implements `__next__` and returns itself from `__iter__`. A list is iterable but not an iterator, so it can be looped over many times. An iterator, including a generator, is exhausted after one pass.

   </details>

6. **What does a generator give you?**
   <details><summary>Answer</summary>

   Lazy, single-pass production: the function's local state is suspended at each `yield` and resumed by `next()`. A generator expression holds O(1) items in memory where a list comprehension builds the whole list. `yield from` delegates to a subgenerator, including its `send`/`throw` and return value.

   </details>

7. **How do you write a decorator correctly, including one that takes arguments?**
   <details><summary>Answer</summary>

   A decorator takes a function and returns a replacement, usually a wrapper that accepts `*args, **kwargs`. Apply `functools.wraps` to keep the original name, docstring, and `__wrapped__`. A decorator with arguments is a factory: a function that takes the arguments and returns the actual decorator.

   </details>

8. **How does a context manager handle exceptions?**
   <details><summary>Answer</summary>

   `__exit__(exc_type, exc, tb)` runs on every exit path and receives the exception, if any; returning a true value suppresses it. With `contextlib.contextmanager`, wrap the `yield` in `try/finally`, or cleanup is skipped when the block raises.

   </details>

9. **What do the MRO and `super()` do in multiple inheritance?**
   <details><summary>Answer</summary>

   The method resolution order is a C3 linearization of the class hierarchy (`Class.__mro__`). `super()` calls the next class in the *instance's* MRO, which may not be the written parent. Cooperative multiple inheritance works only if every class in the chain calls `super()` with compatible arguments.

   </details>

10. **What is a descriptor, and why do data descriptors win over instance attributes?**
    <details><summary>Answer</summary>

    A descriptor is a class attribute with `__get__` and optionally `__set__`/`__delete__`. A data descriptor (one that defines `__set__` or `__delete__`, such as `property`) takes precedence over the instance `__dict__`; a non-data descriptor (only `__get__`, such as a plain function that becomes a bound method) is shadowed by an instance attribute of the same name.

    </details>

11. **What do `__slots__` change?**
    <details><summary>Answer</summary>

    Instances get fixed attribute storage instead of a per-instance `__dict__`, which saves memory and rejects undeclared attributes. Add `"__weakref__"` to the slots if instances need weak references. A subclass that does not declare `__slots__` gets a `__dict__` again.

    </details>

## 3. Concurrency and memory

1. **What does the GIL prevent, and what does it not?**
   <details><summary>Answer</summary>

   In the default CPython build, only one thread executes Python bytecode at a time. The GIL is released during blocking I/O and by many C extensions, so threads still help I/O-bound and native-kernel work; CPU-bound pure Python needs processes. Free-threaded builds (3.13+, officially supported in 3.14) are separate builds.

   </details>

2. **Is `counter += 1` thread-safe?**
   <details><summary>Answer</summary>

   No. Loading, adding, and storing are separate steps, and another thread can run between them even with the GIL. Protect the update with a `threading.Lock`, or give one thread ownership of the state and send it messages through a queue.

   </details>

3. **What happens when you call an `async def` function?**
   <details><summary>Answer</summary>

   It returns a coroutine object and runs nothing until the coroutine is awaited or wrapped in a task; a coroutine that is never awaited triggers a "never awaited" warning. The event loop is single-threaded, so a blocking call inside a coroutine stalls every task; move it to `asyncio.to_thread` or an executor.

   </details>

4. **How does CPython free memory?**
   <details><summary>Answer</summary>

   Reference counting frees most objects as soon as their count reaches zero, and a generational garbage collector reclaims unreachable reference cycles. `del x` only removes a name binding. Freed memory can stay inside the process's allocator, so RSS need not drop.

   </details>

5. **How do you choose between threads, processes, and `asyncio`?**
   <details><summary>Answer</summary>

   `asyncio` for many concurrent I/O waits with async-native clients; a small thread pool for blocking libraries and GIL-releasing native code; processes for CPU-bound pure Python, at the cost of serialization and startup. See the [Week 2 table](week-02-python-performance.md#4-concurrency-match-the-primitive-to-the-bottleneck).

   </details>

## 4. Operating systems

1. **What is the difference between a process and a thread?**
   <details><summary>Answer</summary>

   A process has its own virtual address space, file-descriptor table, and credentials; threads inside one process share the address space and descriptors but each has its own stack, registers, and thread-local storage. Isolation costs more to create and to communicate across (IPC, serialization); sharing is cheap but needs synchronization.

   </details>

2. **What happens on a context switch, and why is it expensive?**
   <details><summary>Answer</summary>

   The kernel saves the running thread's registers and loads another's; switching *processes* also changes the page-table root, which can flush TLB entries. The direct cost is microseconds; the larger cost is cold caches and TLB misses afterwards. Too many runnable threads turn CPU time into switching overhead.

   </details>

3. **What is virtual memory, and what is a page fault?**
   <details><summary>Answer</summary>

   Each process sees its own address space; the MMU translates virtual pages (usually 4 KiB) to physical frames through page tables, cached in the TLB. A page fault happens when a page is not mapped yet: a *minor* fault maps a page already in memory (first touch, shared library, page cache); a *major* fault must read from disk or swap and is far slower. This is why `mmap` and lazily allocated memory look free until touched.

   </details>

4. **What are the four conditions for deadlock, and how do you prevent it?**
   <details><summary>Answer</summary>

   Mutual exclusion, hold-and-wait, no preemption, and circular wait (Coffman conditions). Break one: the practical choice is a global lock-acquisition order (breaks circular wait), or `acquire(timeout=...)` with back-off (breaks hold-and-wait). Livelock is different: threads keep reacting to each other without progress.

   </details>

5. **Mutex, semaphore, condition variable: what is each for?**
   <details><summary>Answer</summary>

   A mutex gives one owner exclusive access to a critical section. A counting semaphore admits up to N holders, for example N concurrent connections. A condition variable lets a thread sleep until a predicate on shared state becomes true; always wait in a `while not predicate:` loop because wake-ups can be spurious or stolen.

   </details>

6. **What happens when a Linux process runs out of memory?**
   <details><summary>Answer</summary>

   Allocation usually succeeds because Linux overcommits; failure arrives when pages are touched. Under pressure the kernel reclaims page cache and swaps, then the OOM killer terminates a process chosen by `oom_score`. In a container, exceeding the cgroup memory limit kills a process in that cgroup even if the host has free memory. A killed process runs no `finally` blocks.

   </details>

7. **What is a file descriptor, and what does "too many open files" mean?**
   <details><summary>Answer</summary>

   An integer index into the process's table of open files, sockets, and pipes. The per-process limit (`ulimit -n`) is finite; leaking sockets or files, or opening thousands of connections at once, exhausts it. Fix the leak with context managers and bound concurrency; raising the limit only delays the failure.

   </details>

8. **What does `fork` copy, and what is copy-on-write?**
   <details><summary>Answer</summary>

   The child gets a copy of the parent's address space, but pages are shared read-only and copied only when either side writes. In CPython, reference-count updates write to object headers, so "read-only" access gradually copies pages. Forking a process that holds threads or locks is unsafe because only the calling thread survives; that is why `spawn` is the default start method on macOS, and why Python 3.14 changed the Linux default from `fork` to `forkserver`.

   </details>

9. **What is the difference between SIGTERM and SIGKILL?**
   <details><summary>Answer</summary>

   SIGTERM asks a process to exit; it can be caught to drain work and clean up. SIGKILL cannot be caught or ignored, so no cleanup runs. Container platforms send SIGTERM, wait for a grace period, then SIGKILL, so graceful shutdown must finish inside that window.

   </details>

## 5. Networking

1. **TCP versus UDP?**
   <details><summary>Answer</summary>

   TCP is connection-oriented: reliable, ordered byte stream with flow and congestion control, at the cost of handshake latency and head-of-line blocking. UDP sends independent datagrams with no delivery or ordering guarantee and minimal overhead; it suits market-data multicast, DNS, and protocols that do their own reliability (QUIC).

   </details>

2. **Walk through the TCP handshake and connection close.**
   <details><summary>Answer</summary>

   Open: SYN, SYN-ACK, ACK (one round trip before data). Close: each side sends FIN and receives ACK. The side that closes first waits in TIME_WAIT (2 × maximum segment lifetime) so stray packets from the old connection cannot be mistaken for a new one. Many short-lived outbound connections can exhaust ephemeral ports; reuse connections with pooling and keep-alive.

   </details>

3. **What happens when you type a URL and press Enter?**
   <details><summary>Answer</summary>

   DNS resolution (browser/OS cache, recursive resolver, authoritative server); a TCP connection (or QUIC over UDP for HTTP/3); a TLS handshake that verifies the server certificate and agrees keys; the HTTP request, possibly through a CDN and load balancer to an application server; the response, then parsing and further requests for sub-resources. Name where caching and failures happen at each step.

   </details>

4. **HTTP/1.1, HTTP/2, HTTP/3: what changed?**
   <details><summary>Answer</summary>

   HTTP/1.1 sends one outstanding request per connection at a time, so clients open several connections. HTTP/2 multiplexes many streams over one TCP connection with binary framing and header compression, but a lost TCP packet stalls every stream. HTTP/3 runs over QUIC (UDP), so streams are independent and connection setup combines transport and TLS.

   </details>

5. **What does TLS guarantee, and what does it not?**
   <details><summary>Answer</summary>

   Confidentiality and integrity of the channel, and authentication of the server (both peers with mTLS) through certificates chained to a trusted authority. It does not authorize the caller to read particular data, protect data at rest, or stop a compromised endpoint. TLS 1.3 needs one round trip for a full handshake.

   </details>

6. **What is the difference between L4 and L7 load balancing?**
   <details><summary>Answer</summary>

   An L4 balancer routes TCP/UDP connections by address and port without reading the payload: fast, protocol-agnostic, but one long-lived connection always goes to one backend. An L7 balancer terminates HTTP and routes each request by path, header, or cookie, and can retry, rate-limit, and observe status codes, at higher cost per request.

   </details>

7. **Which HTTP methods are idempotent, and why does it matter?**
   <details><summary>Answer</summary>

   GET, HEAD, PUT, DELETE, and OPTIONS are idempotent by definition: repeating them has the same effect as doing them once. POST and PATCH are not, so a client retrying after a timeout can duplicate the effect unless the server deduplicates with an idempotency key. 429 and 503 responses may carry `Retry-After`.

   </details>

8. **What are unicast, broadcast, and multicast, and why do exchanges use multicast?**
   <details><summary>Answer</summary>

   Unicast goes to one receiver, broadcast to every host on a segment, multicast to subscribers of a group address. Exchanges publish market data by UDP multicast so every subscriber gets the same packets at the same time without per-client sends; receivers detect gaps by sequence number and recover from a separate retransmission or snapshot channel.

   </details>

## 6. Databases and distributed systems

1. **What does ACID mean?**
   <details><summary>Answer</summary>

   Atomicity: all of a transaction or none. Consistency: declared constraints hold after commit. Isolation: concurrent transactions behave according to the chosen isolation level. Durability: committed data survives a crash, usually through a write-ahead log flushed before commit returns.

   </details>

2. **Name the read anomalies and which isolation levels prevent them.**
   <details><summary>Answer</summary>

   Dirty read (seeing uncommitted data), non-repeatable read (a row changes between two reads), phantom (a re-run range query returns new rows), and write skew (two transactions each check an invariant and break it together). Read Committed prevents dirty reads; Repeatable Read/snapshot isolation also prevents non-repeatable reads (and phantoms in PostgreSQL); only Serializable prevents write skew. See the [backend chapter](backend-data-foundations.md#3-postgresql-correctness-before-index-slogans).

   </details>

3. **B-tree versus LSM-tree storage?**
   <details><summary>Answer</summary>

   A B-tree updates pages in place: predictable reads and range scans, with random-write cost (PostgreSQL, MySQL InnoDB). An LSM tree appends writes to a memtable, flushes sorted immutable files, and compacts them in the background: very high write throughput, with read and space amplification (RocksDB, Cassandra). Choose from the read/write mix.

   </details>

4. **Normalization versus denormalization?**
   <details><summary>Answer</summary>

   Normalizing stores each fact once, which prevents update anomalies and keeps writes simple. Denormalizing duplicates data to avoid joins on hot read paths, at the cost of keeping copies consistent. OLTP schemas usually start normalized; analytical and serving stores often denormalize.

   </details>

5. **What does the CAP theorem actually say?**
   <details><summary>Answer</summary>

   During a network partition, a replicated system must choose for each operation between consistency (linearizable answers) and availability (every node answers). Without a partition there is no forced choice, but there is still a latency/consistency trade-off (PACELC). It is a per-operation decision, not a label for a whole database.

   </details>

6. **How does leader-based replication fail, and what is a quorum?**
   <details><summary>Answer</summary>

   Asynchronous followers lag, so reads from them can be stale and a failover can lose recently acknowledged writes. With N replicas, writing to W and reading from R with W + R > N guarantees a read overlaps the latest write. Consensus protocols such as Raft elect one leader per term with a majority vote and commit an entry once a majority stores it, so a cluster of 2f + 1 nodes tolerates f failures.

   </details>

7. **What are consistent hashing and virtual nodes for?**
   <details><summary>Answer</summary>

   Placing keys on a hash ring means adding or removing one of N nodes moves only about 1/N of the keys, unlike `hash(key) % N`, which moves almost all of them. Each physical node owns many virtual points on the ring, which evens out load and lets stronger nodes take more. See the [tested ring](general-system-design.md#3-building-blocks).

   </details>

8. **Cache-aside, write-through, write-back: what are the trade-offs?**
   <details><summary>Answer</summary>

   Cache-aside: the application reads the cache, loads from the database on a miss, and invalidates on write; simple, but stale reads are possible between write and invalidation. Write-through: writes go to cache and database together; fresher, slower writes. Write-back: writes go to the cache and reach the database later; fast, but a cache failure loses data. Every choice needs a stampede and eviction policy.

   </details>

## 7. Probability and estimation

Ask the recruiter whether a quantitative or puzzle round exists for the software track. If it does, also practise a dozen classic problems on paper.

1. **What is the expected number of fair-die rolls until the first 6?**
   <details><summary>Answer</summary>

   Geometric distribution with p = 1/6, so the expectation is 1/p = 6. Derive it: E = 1 + (5/6)E, so E = 6.

   </details>

2. **A test is 99% accurate for a condition that affects 1% of people. You test positive. What is the probability you have it?**
   <details><summary>Answer</summary>

   Bayes: P(sick | +) = 0.99 × 0.01 / (0.99 × 0.01 + 0.01 × 0.99) = 0.5. The low base rate matters as much as the accuracy, which is exactly why a data-quality alert with a 1% false-positive rate pages people constantly.

   </details>

3. **How many people do you need for a better-than-even chance that two share a birthday? How does this relate to hashing?**
   <details><summary>Answer</summary>

   23. In general, collisions become likely after about √(2N ln 2) ≈ 1.18√N draws from N values. With 32-bit hashes, collisions are likely after about 77,000 items, which is why random IDs use 128 bits.

   </details>

4. **Sample k items uniformly from a stream of unknown length in O(k) memory.**
   <details><summary>Answer</summary>

   Reservoir sampling: keep the first k; for item i (1-based, i > k), draw j uniformly from [1, i] and replace slot j if j ≤ k. Each item ends up in the sample with probability k/n.

   </details>

5. **What is linearity of expectation, and why is it so useful?**
   <details><summary>Answer</summary>

   E[X + Y] = E[X] + E[Y] even when X and Y are dependent. Example: the expected number of fixed points of a random permutation is n × (1/n) = 1, without computing the distribution.

   </details>

6. **Estimate: how much memory do one million Python ints in a list use?**
   <details><summary>Answer</summary>

   About 8 MB of pointers in the list plus 28 bytes per small `int` object, so roughly 36 MB (small cached ints are shared). A NumPy `int64` array uses 8 MB. Say the assumption, compute, then name what would change the answer.

   </details>

## 8. Deeper banks in this repository

After the deck above feels easy, rotate through the hidden-answer Q&A sections of the pillar guides, in this order:

| Foundation week | Question bank |
|---|---|
| 1 | [Python internals](../../python-mastery/01-python-internals/README.md#-interview-qa), [concurrency](../../python-mastery/02-concurrency/README.md#-interview-qa) |
| 2 | [FastAPI](../../python-mastery/05-fastapi-flask/README.md#-interview-qa), [SQLAlchemy](../../python-mastery/06-sqlalchemy/README.md#-interview-qa), [pytest](../../python-mastery/07-pytest/README.md#-interview-qa) |
| 3 | [SQL](../../data-engineering/01-sql-fundamentals/README.md#-interview-qa), [PostgreSQL](../../data-engineering/02-postgresql-deep-dive/README.md#-interview-qa), [query optimization](../../data-engineering/03-query-optimization/README.md#-interview-qa) |
| 4 onward | [Profiling](../../python-mastery/03-performance-profiling/README.md#-interview-qa), [typing](../../python-mastery/08-mypy-type-annotations/README.md#-interview-qa), then repeat your logged misses |
