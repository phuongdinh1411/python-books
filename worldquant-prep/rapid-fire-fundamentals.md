# Rapid-Fire Fundamentals — CS Concepts and Python Internals

[Guide index](README.md) · [First-round coding](first-round-coding.md) · [Python performance](week-02-python-performance.md) · [Practice log](interview-practice.md#mistake-and-evidence-log)

Online tests are reported to include CS-concept multiple-choice questions (hashing, heaps, sort stability, complexity), and live rounds probe Python internals. These questions take seconds to ask and are lost by hesitating. Drill them until each answer is one or two confident sentences.

**How to drill:** 10–15 minutes a day. Answer five questions aloud, then open the answers. Mark any miss in the mistake log and ask it again the next day. Cycle through the whole deck every week, then move on to the deeper banks in Section 4.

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

## 4. Deeper banks in this repository

After the deck above feels easy, rotate through the hidden-answer Q&A sections of the pillar guides, in this order:

| Foundation week | Question bank |
|---|---|
| 1 | [Python internals](../python-mastery/01-python-internals/README.md#-interview-qa), [concurrency](../python-mastery/02-concurrency/README.md#-interview-qa) |
| 2 | [FastAPI](../python-mastery/05-fastapi-flask/README.md#-interview-qa), [SQLAlchemy](../python-mastery/06-sqlalchemy/README.md#-interview-qa), [pytest](../python-mastery/07-pytest/README.md#-interview-qa) |
| 3 | [SQL](../data-engineering/01-sql-fundamentals/README.md#-interview-qa), [PostgreSQL](../data-engineering/02-postgresql-deep-dive/README.md#-interview-qa), [query optimization](../data-engineering/03-query-optimization/README.md#-interview-qa) |
| 4 onward | [Profiling](../python-mastery/03-performance-profiling/README.md#-interview-qa), [typing](../python-mastery/08-mypy-type-annotations/README.md#-interview-qa), then repeat your logged misses |
