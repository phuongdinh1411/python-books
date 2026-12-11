# Python Synchronization Primitives

## Quick Reference Table

| Primitive | Module | Core Question | Blocking Call | Notify Call |
|---|---|---|---|---|
| `Lock` | `threading` | Is it free? | `acquire()` | `release()` |
| `RLock` | `threading` | Is it free? (same thread ok) | `acquire()` | `release()` |
| `Semaphore` | `threading` | Are there slots left? | `acquire()` | `release()` |
| `BoundedSemaphore` | `threading` | Are there slots left? (capped) | `acquire()` | `release()` |
| `Event` | `threading` | Has the flag been set? | `wait()` | `set()` |
| `Condition` | `threading` | Is my predicate true? | `wait()` / `wait_for()` | `notify()` / `notify_all()` |
| `Barrier` | `threading` | Have all N threads arrived? | `wait()` | *(automatic)* |
| `Queue` | `queue` | Is there an item ready? | `get()` | `put()` |

---

## Category 1 — Mutual Exclusion (protect a shared resource)

> **Mental model**: a **toilet door lock** — only one person inside at a time.

### `Lock`
```python
lock = Lock()
with lock:
    # only one thread here at a time
    shared_state += 1
```
- Simplest primitive — binary (locked / unlocked)
- A thread that already holds it **cannot** re-acquire it (deadlock)

### `RLock` (Reentrant Lock)
```python
rlock = RLock()
with rlock:
    with rlock:   # same thread can acquire again — safe
        ...
```
- Same as `Lock` but the **same thread** can acquire it multiple times
- Useful when a locked method calls another locked method on the same object
- Must `release()` as many times as `acquire()`

**Memory tip**: R = **R**e-entrant = **R**epeat acquire by same thread is ok.

---

## Category 2 — Signaling (one thread tells another something happened)

> **Mental model**: a **doorbell** — one person rings, another opens.

### `Event`
```python
event = Event()   # flag starts False

# waiter thread
event.wait()      # blocks until flag is True
print("Go!")

# signaller thread
event.set()       # sets flag to True, wakes all waiters
```
- Simplest signal — just a boolean flag
- `set()` → flag = True, `clear()` → flag = False
- All waiting threads are woken at once (broadcast)
- CPython's `Event` uses a `Condition` internally, but exposes no lock for protecting your arbitrary application data. Use a separate lock for multi-field invariants.
- `set()` is persistent until `clear()`; a late waiter still observes the flag. Clearing it is not a reliable acknowledgement protocol.

### `Condition`
```python
cond = Condition()

# waiter thread
with cond:
    cond.wait_for(lambda: data is not None)  # sleep + release lock atomically
    process(data)

# signaller thread
with cond:
    data = produce()
    cond.notify()   # wake one waiter
```
- A lock plus a wait/notification mechanism; the predicate lives in your shared state. It is **not literally Event + Lock**.
- Temporarily releases the lock while sleeping → allows other threads to modify shared state
- Hold the condition lock when inspecting/changing the predicate or notifying. `wait()` releases it while sleeping and reacquires it before returning.
- `notify()` wakes a waiter, not a named producer/consumer; `notify_all()` wakes all. Neither releases the lock or stores a persistent signal.
- Always recheck the predicate: another waiter may consume the resource first, or a wakeup may not establish the condition.
- For a bidirectional one-slot handshake, `slot is None` means empty and `slot is not None` means full. Consumers acknowledge by clearing the slot under the same lock. Add a shutdown predicate to **both** waits.

**Memory tip**:
```
Event     = persistent boolean flag (no application payload)
Condition = shared-state predicate + lock + nonpersistent notification
```

**When to pick which:**

| Scenario | Use |
|---|---|
| "Tell thread B to start" (no data) | `Event` |
| "Hand data from thread A to thread B" (one-shot) | `Condition` or `Queue` |
| "Hand data continuously, with backpressure" | `Condition` or `Queue` |

---

## Category 3 — Resource Counting (limit concurrent access)

> **Mental model**: a **parking lot** with N spaces — if full, wait outside.

### `Semaphore`
```python
sem = Semaphore(3)   # allow 3 threads concurrently

with sem:            # acquire() decrements counter; blocks when counter == 0
    access_db()      # release() increments counter
```
- Internal counter starts at N; Python's implementation uses synchronization internally. It is not a native lock-free atomic counter.
- `acquire()` → counter - 1 (blocks at 0)
- `release()` → counter + 1
- Counter can exceed initial value if `release()` is called more than `acquire()`

### `BoundedSemaphore`
```python
bsem = BoundedSemaphore(3)
bsem.release()  # raises ValueError if counter would exceed initial value
```
- Same as `Semaphore` but **caps** the counter at the initial value
- Safer: catches bugs where `release()` is called too many times

**Memory tip**: Bounded = **guardrails** on the parking lot counter.

---

## Category 4 — Rendezvous (wait for everyone)

> **Mental model**: a **race start line** — nobody moves until all runners are ready.

### `Barrier`
```python
barrier = Barrier(3)   # wait for 3 threads

def worker():
    do_phase_1()
    barrier.wait()     # all 3 threads block here until all arrive
    do_phase_2()       # all start phase 2 together
```
- Each participant waits until all N have arrived.
- They then become eligible to run; the scheduler does not guarantee simultaneous execution.
- Reusable across multiple phases
- Raises `BrokenBarrierError` if a thread times out or aborts

---

## Category 5 — Value Passing (hand off data between threads)

> **Mental model**: a **conveyor belt** — producer loads items, consumer picks them up.

### `Queue`
```python
from queue import Queue

q = Queue(maxsize=5)

# producer thread
q.put(item)       # blocks if queue is full

# consumer thread
item = q.get()    # blocks until an item is available
```
- Thread-safe by design — no external lock needed
- `maxsize=0` means unlimited
- Variants: `LifoQueue` (stack), `PriorityQueue`
- Best choice when threads need to **pass values**, not just signals.
- `get()` transfers an item, not ownership of every mutable object reachable from it. Agree on whether producers may mutate it after `put()`.
- Call `task_done()` once per successfully retrieved task if using `join()`; queue `join()` waits for task acknowledgements, not worker termination.
- With Python 3.12, define a sentinel/stop protocol and unblock both full-buffer producers and empty-buffer consumers. Python 3.13+ also provides `Queue.shutdown()`.

**Memory tip**: Use `Queue` to avoid managing `Condition` + sentinel variable manually.

---

## Decision Tree

```
Need to protect shared data from concurrent writes?
├── Yes → Lock (or RLock if same thread re-enters)
│
Need to signal between threads?
├── Simple flag, no data → Event
├── Flag + shared data + predicate → Condition
│
Need to limit concurrent access to N?
├── Semaphore (or BoundedSemaphore for safety)
│
Need all threads to reach a checkpoint together?
├── Barrier
│
Need to pass values between threads?
└── Queue
```

---

## Comparison: `Condition` vs `Event` vs `Queue`

| | `Event` | `Condition` | `Queue` |
|---|---|---|---|
| Carries a value | ❌ | ✅ (via shared variable) | ✅ (item is the value) |
| Internal synchronization | yes; no user-data lock exposed | exposed associated lock | yes; encapsulated |
| Notification | persistent flag, broadcast | nonpersistent, one or all waiters | item/space availability |
| Backpressure (block producer) | ❌ | manual | ✅ (`maxsize`) |
| Multi-item buffer | ❌ | manual | ✅ |
| Complexity | low | high | low |

---

## Memory Cheat Sheet

```
Lock          → 1 thread at a time            (toilet lock)
RLock         → 1 thread, re-entrant          (toilet lock you can enter twice)
Semaphore     → N threads at a time           (parking lot)
Event         → boolean flag signal           (doorbell)
Condition     → lock + predicate + notification (shared mailbox protocol)
Barrier       → wait for all N threads        (race start line)
Queue         → pass values safely            (conveyor belt)
```

## Shutdown is part of the protocol

See [`../chapters/06-quant-python/printer.py`](../chapters/06-quant-python/printer.py) for a complete single-slot example. Each `main()` call creates fresh state. `stop()` changes the flag under the condition lock and wakes every waiter. The producer rechecks stop **after** searching and before publishing; the consumer drains a previously published value, then terminates. In-flight search checks cancellation between divisor tests. Sink errors stop the peer and are reported by `join()`.

The three-second sleep controls when stop is requested, not a maximum join duration. A blocking output callback can still delay shutdown. Tests in [`../chapters/06-quant-python/test_printer.py`](../chapters/06-quant-python/test_printer.py) coordinate the stop/search race with Events instead of hoping a sleep triggers it.

The GIL is not a substitute for this protocol. GIL-enabled CPython generally preserves container integrity for ordinary built-in operations, but compound application invariants still race. Free-threaded builds and native extensions have different implementation details; use explicit synchronization for shared invariants.
