# 🔄 Python Queue Patterns — Guide

> Three queue implementations built from scratch to teach the internals, from simplest to most powerful.
> Read this first to choose the right pattern. In production, prefer a maintained library (see the end).

## In 60 seconds

- **Durable queues give at-least-once delivery, not exactly-once.** A worker can finish the work and crash before acking, so every task must be idempotent.
- **Redis:** claim with `BLMOVE` into a per-worker processing list (the job is never "in flight" only in memory), ack with `LREM`, and let a reaper move jobs back when a worker's heartbeat expires.
- **PostgreSQL:** claim with `SELECT … FOR UPDATE SKIP LOCKED`, and fence every later write with a `lease_token` so a stale worker cannot overwrite the job after it was reclaimed.
- **asyncio.Queue** is in-process only: a crash loses everything in it.

---

## 🗺️ The Three Patterns

| File | Backend | Best for | Persistence | Distributed |
|------|---------|----------|-------------|-------------|
| [`01-asyncio-queue.md`](01-asyncio-queue.md) | In-memory | Single-process background tasks | ❌ Lost on crash | ❌ One process |
| [`02-arq-queue.md`](02-arq-queue.md) | Redis | Multi-process, high-throughput | ✅ AOF/RDB | ✅ Any machine |
| [`03-postgresql-queue.md`](03-postgresql-queue.md) | PostgreSQL | Audit trail, transactional, OLTP co-located | ✅ ACID | ✅ Any machine |

---

## 🎯 Decision Flowchart

```
Do you need jobs to survive a process restart?
│
├── NO  ──────────────────────────────────────────────────────────────────────
│         Use: asyncio.Queue (01-asyncio-queue.md)
│         When: FastAPI background processing, pipeline stages, in-process fans
│
└── YES ─────────────────────────────────────────────────────────────────────
          │
          Do you already have PostgreSQL and want SQL-queryable job history?
          │
          ├── YES ────────────────────────────────────────────────────────────
          │         Use: PostgreSQL Queue (03-postgresql-queue.md)
          │         When: Audit trails, low-latency delivery not needed,
          │               transactional enqueue ("enqueue only if DB row exists")
          │
          └── NO ─────────────────────────────────────────────────────────────
                    │
                    Do you need > 1,000 jobs/sec throughput?
                    │
                    ├── YES ─────────────────────────────────────────────────
                    │         Use: Redis Queue (02-arq-queue.md)
                    │         When: Email sending, image processing, webhooks,
                    │               high-volume event processing
                    │
                    └── NO ──────────────────────────────────────────────────
                              Either works — prefer Redis for simpler ops,
                              PostgreSQL to avoid adding a new service.
```

---

## 📊 Feature Comparison

| Feature | asyncio.Queue | Redis Queue | PostgreSQL Queue |
|---------|--------------|-------------|-----------------|
| **Setup complexity** | None | Redis instance | PostgreSQL (may already exist) |
| **Job durability** | ❌ | ✅ (AOF) | ✅ (ACID) |
| **Distributed workers** | ❌ | ✅ | ✅ |
| **Delayed jobs** | Custom | ✅ ZADD | ✅ `run_at` column |
| **Cron/recurring** | Custom | Custom | ✅ Advisory lock |
| **Priority queues** | ✅ PriorityQueue | Custom (sort set) | ✅ `ORDER BY priority` |
| **Job history/query** | In-memory dict | Redis HASH (TTL) | ✅ SQL forever |
| **Throughput (order of magnitude, hardware-dependent)** | 100k+/s | 10k+/s | 1k–5k/s |
| **Delivery guarantee** | At-most-once (lost on crash) | At-least-once (processing list + reaper) | At-least-once (lease + reaper) |
| **Admin UI** | Health endpoint | RQ Dashboard / Flower | psql, Grafana, Metabase |
| **Transactional enqueue** | ❌ | ❌ | ✅ Same DB transaction |
| **Dead-letter queue** | In-memory deque | Redis LIST | PostgreSQL table |
| **Scheduled tasks (cron)** | ❌ | ❌ built-in | ✅ Advisory lock leader |
| **LISTEN/NOTIFY zero-latency** | N/A | N/A | ✅ |

---

## 🏗️ Architecture Patterns Covered

Each guide walks through:

### Common to all three:
- Job data model with status lifecycle (`pending → running → done/failed`)
- Worker pool with configurable concurrency
- Exponential backoff retry with full jitter (AWS-style)
- Dead-letter queue for permanently failed jobs
- Structured JSON logging
- Prometheus-compatible metrics
- Graceful shutdown with configurable drain timeout
- Full pytest test suite (unit + integration)
- Environment-variable driven configuration

### asyncio.Queue specific:
- Priority queue support (`asyncio.PriorityQueue`)
- In-memory result store
- HTTP health + metrics server (stdlib only, no extra deps)
- `contextvars` for per-job log tracing
- `asyncio.TaskGroup` worker pattern (Python 3.11+)

### Redis Queue specific:
- `BLMOVE` reliable claim into a per-worker processing list (blocking, zero CPU when idle)
- Delayed jobs via sorted set (`ZADD` with Unix timestamp score)
- Heartbeat + reaper that moves orphaned jobs back to the queue
- Lua scripts for atomic multi-key moves (scheduler, DLQ requeue)
- Result backend with configurable TTL
- FastAPI admin API (DLQ management, job inspection)
- msgpack serialization (3–5× smaller than JSON)
- Rate limiting per function (Redis INCR + EXPIRE)

### PostgreSQL Queue specific:
- `SELECT FOR UPDATE SKIP LOCKED` atomic dequeue
- `lease_token` fencing so stale workers cannot overwrite a reclaimed job
- Schema with partial indexes optimized for dequeue patterns
- LISTEN/NOTIFY for zero-latency job pickup (no polling needed)
- Cron scheduler with advisory lock leader election
- Full operational SQL runbook (inspect, retry, purge)
- Idempotent schema migrations
- `asyncpg` connection pool with health check
- Transactional enqueue (enqueue + DB write in same transaction)

---

## 🚀 Quick Start (All Three)

```bash
# asyncio.Queue (no dependencies)
python -m asyncio_queue.main

# Redis Queue
docker run -d -p 6379:6379 redis:7
pip install redis[asyncio] msgpack
python -m arq_queue.main

# PostgreSQL Queue
docker run -d -e POSTGRES_PASSWORD=secret -p 5432:5432 postgres:16
pip install asyncpg fastapi uvicorn
DATABASE_URL=postgresql://postgres:secret@localhost/queuedb \
    python -m pgqueue.main
```

---

## ✅ Interview Q&A

Answer aloud first, then open the answer.

1. Why can't a durable queue promise exactly-once processing?
   <details><summary>Answer</summary>

   A worker can finish the side effect (write a row, charge a card) and crash before it acks. The queue cannot tell that from "crashed before doing anything", so it must redeliver. You get at-least-once delivery; make the effect idempotent with a unique job or business key, or record the result and the ack in the same transaction.

   </details>

2. What goes wrong with `BRPOP` + "mark as running", and how does `BLMOVE` fix it?
   <details><summary>Answer</summary>

   `BRPOP` removes the job from Redis and hands it to the worker. If the worker dies before it records ownership, the job exists nowhere. `BLMOVE` atomically moves the job into a per-worker processing list, so it is always stored somewhere; the worker removes it (`LREM`) only when it finishes, and a reaper moves it back if the worker's heartbeat expires.

   </details>

3. How does `SELECT … FOR UPDATE SKIP LOCKED` let many workers share one table?
   <details><summary>Answer</summary>

   Each worker locks the next pending rows it can get and skips rows already locked by others instead of waiting, so workers claim disjoint jobs without blocking each other. The claim (`status = 'running'`, lease expiry, lease token) is written in the same transaction as the lock.

   </details>

4. What is a lease token for, if the reaper already resets stuck jobs?
   <details><summary>Answer</summary>

   The reaper cannot know whether a "stuck" worker is dead or just slow. If a slow worker later finishes, it must not overwrite the result of the worker that reclaimed the job. Every claim gets a fresh token, and every completion `UPDATE` requires `lease_token = $token`, so stale workers update zero rows. This is a fencing token.

   </details>

5. Why use Lua scripts in the Redis queue?
   <details><summary>Answer</summary>

   Moving a due job from the delayed sorted set to the ready list is a read-then-write across two keys. Run as two commands, two schedulers can both move the same job, or a crash between them can lose it. A Lua script runs atomically on the Redis server, so the whole move happens once or not at all.

   </details>

6. When would you choose the PostgreSQL queue over Redis?
   <details><summary>Answer</summary>

   When you already run PostgreSQL and need transactional enqueue (enqueue only if the business row commits), SQL-queryable job history, and moderate throughput (roughly thousands of jobs per second). Choose Redis for higher throughput and lower latency, accepting a separate service to operate and weaker durability (AOF `everysec` can lose about a second of writes).

   </details>

7. What Redis settings matter for a queue?
   <details><summary>Answer</summary>

   `maxmemory-policy noeviction`, so Redis rejects writes instead of silently evicting queued jobs. AOF persistence (`appendfsync everysec` loses at most about one second on a crash; `always` is safer and slower). Plus replication with failover; note that asynchronous replication can lose recent writes during a failover.

   </details>

8. How do retries avoid a retry storm?
   <details><summary>Answer</summary>

   Exponential backoff with full jitter (a random delay between 0 and the exponential cap) spreads retries out. A maximum attempt count sends the job to a dead-letter queue, and only transient errors (timeouts, 5xx) are retried, not validation errors.

   </details>

---

## 📚 External Queue Libraries to Know

| Library | Backend | When to use |
|---------|---------|-------------|
| [**arq**](https://arq-docs.helpmanual.io/) | Redis | Drop-in production Redis queue; built by Pydantic author |
| [**celery**](https://docs.celeryq.dev/) | Redis/RabbitMQ | Battle-tested, large ecosystem, complex config |
| [**dramatiq**](https://dramatiq.io/) | Redis/RabbitMQ | Simpler than Celery, better defaults |
| [**rq**](https://python-rq.org/) | Redis | Simple Redis queue, great dashboard (RQ Dashboard) |
| [**SAQ**](https://github.com/tobymao/saq) | Redis | Async-native, similar to arq |
| [**procrastinate**](https://procrastinate.readthedocs.io/) | PostgreSQL | Mature PostgreSQL queue library |
| [**apscheduler**](https://apscheduler.readthedocs.io/) | Various | Cron + interval scheduling |

> **Recommendation:** Use the custom implementations here to understand internals.
> In production: use `arq` for Redis, `procrastinate` for PostgreSQL.
> Roll your own only when you need maximum control.
