# Debugging Labs: Broken Code, Failing Checks, Real Symptoms

[Guide index](../README.md) · [Senior plan](../senior-plan.md) · [Incident drill](../senior-loop-drills.md#3-incident-root-cause-from-evidence) · [Practice log](../interview-practice.md#mistake-and-evidence-log)

The job description asks for engineers who "diagnose and resolve complex production issues" methodically. [Drill 3](../senior-loop-drills.md#3-incident-root-cause-from-evidence) practises that on paper. These four labs practise it on running code: each folder holds a small program with a production-style ticket and a check script that fails until you fix the root cause. They need only the Python 3.12 standard library.

| Lab | Ticket | Skill | Time box |
|---|---|---|---|
| [1. Slow query](01-slow-query/lab.py) | A per-instrument chart query got 50× slower as history grew | Reading a query plan; sargable predicates; composite index order | 30 min |
| [2. Blocked event loop](02-blocked-event-loop/lab.py) | Health checks time out; the vendor returns "too many connections" | Blocking calls in `async def`; bounded concurrency shared across requests | 30 min |
| [3. Memory growth](03-memory-growth/lab.py) | Worker OOM-killed (exit 137) every few hours | `tracemalloc` snapshot diffs; cache keys and bounds | 30 min |
| [4. Duplicate rows](04-duplicate-rows/lab.py) | Fills double-counted on days with network errors | Transaction boundaries, idempotent writes, conflicting redeliveries | 40 min |

## How to work a lab

1. **Read the ticket** in `lab.py`'s docstring. Before running anything, write down two or three hypotheses.
2. **Reproduce:** `cd 01-slow-query && python lab_check.py`. The failure messages give evidence (a query plan, a loop-stall time, top allocation sites), not the answer.
3. **Measure before changing:** confirm one hypothesis with a measurement of your own. For example, `EXPLAIN QUERY PLAN`, timing with `time.perf_counter`, `tracemalloc` snapshots, or counting rows after a forced failure.
4. **Fix the cause, not the check.** Edit only `lab.py`, within the rules in its docstring. Never edit `lab_check.py`.
5. **Explain it aloud in two minutes:** symptom → evidence → root cause → fix → what would prevent recurrence (a test, a gate, a metric, a review rule).
6. **Compare with the reference** in [`solutions/`](solutions/) only after your fix passes. Each reference starts with the diagnosis in its docstring. If your fix differs, decide whether it is equally valid; several labs accept more than one correct fix.

Do it as an interviewer would run it: talk while you work, and say what you expect each measurement to show before you take it. Log what you missed in the [mistake log](../interview-practice.md#mistake-and-evidence-log). Repeat a lab from a fresh copy (`git checkout -- <lab>/lab.py`) a week later.

## What the checks guard against

Each check also rejects the most common half-fix, so passing means you found the real cause:

- **Lab 1:** a composite index that leaves the `date(event_time)` predicate in place still scans the instrument's whole history, and an inclusive upper bound such as `<= 'T23:59:59'` loses the last fraction of a second.
- **Lab 2:** `asyncio.to_thread` on its own unblocks the loop but floods the vendor; a semaphore created per batch fails when two requests run at once.
- **Lab 3:** fixing only the cache key still grows without limit in a long-running worker; bounding the cache without fixing the key keeps the bound but never hits the cache.
- **Lab 4:** a unique key with "insert or ignore" stops duplicates but leaves partial batches after exhausted retries, and silently drops a redelivered fill whose content changed.

## Interview follow-ups to rehearse

1. Lab 1 in PostgreSQL: what would `EXPLAIN (ANALYZE, BUFFERS)` show before and after, and what does the new index cost on the write path?
2. Lab 2: why is a bounded executor a reasonable alternative to a semaphore? What changes if the SDK is CPU-bound rather than I/O-bound?
3. Lab 3: RSS stays high after you clear the cache. Is that a leak? (Allocator arenas, fragmentation, and what `tracemalloc` cannot see.)
4. Lab 4 with Kafka: where does the consumer commit its offset relative to the database transaction, and what happens if it crashes between the two?

## Check that the labs themselves work

From the repository root, the harness confirms that every broken lab fails its checks and every reference solution passes:

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_debugging_labs.py' -v
```
