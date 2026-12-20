MODULE = {
    "id": "31-caching-and-services",
    "lede": "Choose a caching strategy and keep it correct, draw service boundaries around data ownership, and connect services with events without losing or doubling work.",
    "diagram": {
        "alt": "A topology: the API service reads from a Redis cache and falls back to PostgreSQL; the reference data service owns PostgreSQL and publishes change events to Kafka, which the cache invalidator and the search indexer consume.",
        "figcaption": "One service owns the data and announces every change. Caches and other copies subscribe, so nobody has to guess when their copy is stale.",
        "spec": {
            "archetype": "topology",
            "title": "One owner, many copies",
            "nodes": [
                {"id": "api", "label": "API service", "col": 0, "row": 0},
                {"id": "cache", "label": "Redis cache", "col": 1, "row": 0},
                {"id": "ref", "label": "Ref data service", "col": 0, "row": 2},
                {"id": "pg", "label": "PostgreSQL", "col": 1, "row": 2},
                {"id": "bus", "label": "Kafka: changes", "col": 2, "row": 1},
                {"id": "idx", "label": "Search index", "col": 2, "row": 2},
            ],
            "edges": [
                {"from": "api", "to": "cache"},
                {"from": "api", "to": "ref"},
                {"from": "ref", "to": "pg"},
                {"from": "ref", "to": "bus"},
                {"from": "bus", "to": "cache"},
                {"from": "bus", "to": "idx"},
            ],
            "caption": "Writes go to the owner only. Every copy learns of a change from its event.",
        },
    },
    "example": (
        "Suppose a reference data API serves instrument details to 300 jobs, and you put a Redis cache in front of it with a one-hour TTL. At 09:00 the "
        "cache is flushed during a Redis upgrade. In the next second, 4,000 requests miss the cache at once, all of them query PostgreSQL for the same "
        "few hundred instruments, the database's connection pool fills, and the API times out for two minutes."
    ),
    "metaphor": (
        "A cache is like the stack of popular forms on the counter at a post office. Most people take one from the stack and never ask the clerk. If the "
        "stack runs out and fifty people ask the clerk at once, the queue stalls. If the form changes and nobody replaces the stack, people fill in the "
        "old one until somebody notices."
    ),
    "test": (
        "Change one condition: when a request misses the cache, it takes a short lock for that key, and only the lock holder queries the database while the "
        "others wait for its result. Predict how many database queries the 4,000 misses at 09:00 now cause."
    ),
    "grid": [
        ("How do you make reads fast without serving data that is wrong or knocking over the database?",
         ["A cache answers repeat reads without the slow store.",
          "Every cached copy can be stale or missing."]),
        ("Keep a copy close to readers, and decide exactly how it learns about changes.",
         ["Time limits bound how stale a copy can get.",
          "Change events let copies update as soon as data changes."]),
        ("Cache-aside, write-through, TTLs, invalidation events, and stampede protection.",
         ["Cache-aside fills the cache on a miss from the store.",
          "A stampede guard lets one request refill each key."]),
        ("A copy may be stale by at most the TTL, or by the event delay if invalidated.",
         ["State that bound to readers as part of the API.",
          "Data that must never be stale should not be cached."]),
        ("A flushed cache sends 4,000 misses to PostgreSQL in one second.",
         ["Without a guard, every miss queries the same rows.",
          "With one refill per key, it is a few hundred queries."]),
        ("Invalidation fails when the event that announces a change is lost.",
         ["A lost event leaves a stale copy until its TTL.",
          "So keep a TTL even when you invalidate on events."]),
    ],
    "teach_back": (
        "A cache keeps a copy of data near the reader, which makes reads fast and takes load off the database, and every copy can be wrong or missing. "
        "I start with cache-aside: read the cache, and on a miss read the database and fill the cache with a TTL. When the data changes, the owner publishes an "
        "event and the cache deletes the key, and the TTL still bounds how stale a copy gets if an event is lost. When many requests miss together, only one "
        "should refill each key. The same thinking draws service lines: each piece of data has one owning service that writes it and announces changes, and "
        "every other service keeps a copy it can rebuild."
    ),
    "core": [
        ("Caching strategies and their failure modes", r"""
Cache-aside is the common default. The reader checks the cache; on a miss it reads the database, writes the value to the cache with a TTL, and
returns it. Only data someone asked for gets cached, and the cache can be flushed at any time without losing anything. The cost is a slower first
read and a window where the cache holds an old value after the database changes.

Write-through updates the cache and the database together on every write, so reads after a write see the new value. It needs every writer to go
through the same code, and a failure between the two writes leaves them different. Write-behind writes to the cache first and to the database later
in batches. It is fast for writes and loses data if the cache dies first, so use it only for data you can afford to lose, such as view counters.

Read-through is cache-aside moved into a library or the cache itself, so callers only ever ask the cache. Whatever the strategy, write down how
stale a reader may see data, and pick the strategy that meets that bound. Prices for a risk check and a list of sectors for a dropdown need very
different answers.
"""),
        ("Invalidation and stampedes", r"""
There are two ways a cached value stops being used: it expires after its TTL, or something deletes it when the source changes. A TTL alone is
simple and bounds staleness, but every value can be wrong for up to the TTL. Deleting on change makes copies fresh within the event delay, but needs
every change to produce an event and every event to arrive. Use both: invalidate on change, and keep a TTL as a safety net for lost events.

Delete the key on change instead of writing the new value into it. Two concurrent updates can arrive at the cache in the wrong order, and a write of
the older value would stick until the TTL. A delete makes the next reader fetch the current value from the database.

A stampede, or thundering herd, happens when many requests miss the same key at once, after a flush, a deploy, or the expiry of a popular key. Three
guards help. Single-flight lets one request per key refill it while the others wait for that result. Jittered TTLs, such as 3,600 seconds plus or minus
10%, stop thousands of keys expiring in the same second. Early refresh recomputes a hot key shortly before it expires, so it never goes missing.
"""),
        ("Service boundaries follow data ownership", r"""
A service boundary is a line across which teams agree to talk only through an API or events. Good lines follow data ownership: each kind of data has
one service that writes it and is the source of truth. The reference data service owns instruments, the pipeline service owns dataset releases, and
the catalog owns dataset metadata. Others read through the owner's API, or keep their own copy fed by the owner's events.

The rule that keeps this working is that two services never write to the same table. A shared database looks convenient and couples every team to
every schema change, which is the same compatibility problem as module 28 with no contract at all.

Do not split too early. Each boundary adds a network call that can fail, a deploy to coordinate, and data that is now eventually consistent. A
small team with one product is usually better served by one well-structured service, a modular monolith, with modules that own their tables. Split a
module out when it needs to scale, deploy, or fail independently, or when a different team will own it.
"""),
    ],
    "small_case": r"""
A cache serves 4,000 requests a second for about 500 distinct instruments, and a database query takes 20 ms. The database connection pool has 50 connections.

Before the flush, the hit rate is about 99.9%, so the database sees about 4 queries a second.

At 09:00 the cache is empty. With plain cache-aside, every request in the first 20 ms misses, about 4,000 × 0.02 = 80 requests, and each opens its own query.
The pool of 50 fills, 30 wait, and new requests keep arriving at 4,000 a second while the first ones are still running. Queue time grows, queries slow down,
fewer refills finish, and the miss storm feeds itself. That is the two-minute outage in the example.

With single-flight per key, at most one query per instrument runs at a time: 500 queries, spread across the pool at 50 at a time, done in about
500 / 50 × 20 ms = 200 ms. The other requests wait up to 200 ms for their key's result instead of failing.
""",
    "campus": (
        "The risk team asks why their dashboard showed an old sector for a company for 50 minutes after a reclassification. You find the cache entry had a one-hour "
        "TTL and no invalidation. You add a change event from the reference data service, a consumer that deletes the instrument's key, a jittered TTL as a "
        "safety net, and an alert on consumer lag. The next reclassification reaches the dashboard in two seconds."
    ),
    "boundary": (
        "Caching helps when reads repeat and the data changes slowly compared with how often it is read. Data that every request needs fresh, such as an "
        "account's available cash before an order, should come from the owner, and data read once, such as a backfill scan, gains nothing from a cache."
    ),
    "trap": r"""
The tempting belief is that a cache only makes things faster, so adding one is safe. It is tempting because the first week after adding a cache looks
like pure gain: lower latency, lower database load, no complaints.

The example shows the debt it creates. The database was sized for the cache's 0.1% miss rate, so the system now depends on the cache being warm.
A flush turned a performance layer into a single point of failure. Meanwhile, the one-hour TTL meant every change could be invisible for an hour, and
nobody had written that down.

The repair is to design the cache's failure as well as its success. State the staleness bound, and invalidate on change if the bound must be short.
Guard against stampedes with single-flight and jittered TTLs. And test the cold path: start with an empty cache under production load in a test
environment, and size the database or the guards so it survives.
""",
    "moves": [
        ("put-numbers-on-it",
         "Put numbers on the cold path. Requests a second, distinct keys, query time, and pool size showed 80 concurrent misses against 50 connections before the "
         "flush happened, and showed that single-flight brings the refill to 200 ms."),
        ("walk-the-crash-windows",
         "Walk every crash window. Dying after the database write and before the invalidation event leaves a stale cache, so the TTL stays as a safety net and the "
         "event goes through an outbox."),
    ],
    "recall": [
        "How do cache-aside and write-through differ, and what can each get wrong?",
        "Why delete a key on change instead of writing the new value into it?",
        "What rule about tables keeps service boundaries working?",
    ],
    "show": (
        "Pick one cache you know. Write its strategy, its TTL, how it learns about changes, and what happens to the database if it is flushed at peak. Then write "
        "the staleness bound you would promise its readers."
    ),
    "practice": {
        "worked": r"""
An instrument's sector changes at 10:00:00. The owner commits the change and writes an outbox row in the same transaction. The relay publishes the event at
10:00:01, and the cache consumer deletes the key at 10:00:02. A reader at 10:00:03 misses, reads the new sector, and fills the cache. If the event were lost,
the jittered TTL of about one hour would end the stale period by about 11:00 at the latest, and a lag alert on the consumer would page within minutes.
""",
        "faded": {
            "prompt": r"""
Two updates to one key happen 5 ms apart: A sets the price to 101, then B sets it to 102. Each writer updates the database, then writes its value into the cache.
Network delays deliver B's cache write first and A's second. Finish: what does the cache hold, and for how long, and what changes if each writer deletes the key
instead?
""",
            "solution": r"""
The cache holds 101 while the database holds 102, until the TTL expires, because A's late write overwrote B's. If each writer deletes the key, both deletes leave
the key empty whatever their order, and the next reader fetches 102 from the database. A small race remains if a reader fetched 101 before B's commit and fills
the cache after B's delete, which a short TTL or a version check on fill closes.
""",
        },
        "independent": {
            "prompt": r"""
A team proposes splitting the dataset catalog into four services: datasets, snapshots, owners, and tags. Two engineers run it today. What questions would you
ask, and what would you recommend?
""",
            "model": r"""
Ask whether the parts need to scale, deploy, or fail separately, whether different teams will own them, and how many calls a typical request would make across
them. With two engineers and one product, four services add network failures, four deploys, and cross-service consistency for no clear gain. Recommend one
service with four modules that each own their tables and talk through interfaces, and split one out when a concrete need appears.
""",
        },
        "transfer": {
            "prompt": r"""
A school prints a weekly timetable and pins copies on every classroom door. A teacher change on Tuesday is not shown until next Monday. Using this module's ideas,
how would you fix it?
""",
            "model": r"""
The door copies are a cache with a one-week TTL and no invalidation. Keep one owner, the office's master timetable, and send a change notice to each room the
change affects, which is the invalidation event. Keep the weekly reprint as the safety net for a lost notice. For changes that must be right, such as exam rooms,
tell people to check the office copy directly.
""",
        },
    },
    "quizzes": [
        {
            "q": "A popular cache key expires and 2,000 requests miss it in the same second. Which guard stops them all querying the database?",
            "options": [
                "Single-flight, so one request refills the key and the others wait for its result.",
                "A longer TTL on every key, so that popular values expire less often than they do.",
                "Write-behind caching, so that database writes are batched instead of sent at once.",
            ],
            "correct": 0,
            "explain": "Single-flight collapses concurrent misses for one key into one query. A longer TTL delays the same stampede and makes data staler. Write-behind is about writes, and the stampede is reads.",
        },
        {
            "q": "Why delete a cache key when the source changes instead of writing the new value into it?",
            "options": [
                "Writes from two updates can arrive out of order, leaving the older value cached.",
                "Deleting a key is faster for the cache server than replacing its stored value.",
                "Writing new values would bypass the TTL, so the key would never expire again.",
            ],
            "correct": 0,
            "explain": "Concurrent writers can deliver their cache writes in either order, so the older value can stick. A delete makes the next reader fetch the current value from the source. Speed and TTL behaviour are not the issue.",
        },
        {
            "q": "You invalidate cache keys from change events. Why keep a TTL as well?",
            "options": [
                "A lost or delayed event would otherwise leave a stale value in the cache forever.",
                "Redis needs every key to have a TTL, or it refuses to store the value at all.",
                "Change events arrive only once an hour, so the TTL covers the time in between.",
            ],
            "correct": 0,
            "explain": "Events can be lost in a crash window or a consumer bug, and the TTL bounds how long that mistake lasts. Redis stores keys without TTLs, and events arrive as changes happen.",
        },
        {
            "q": "Two services both write to the same instruments table. What is the main long-term cost?",
            "options": [
                "Every schema change needs both teams, and neither one owns the meaning of the data.",
                "The database has to hold twice as many connections as one service would need.",
                "Reads get slower because two services compete for locks on every single row.",
            ],
            "correct": 0,
            "explain": "A shared table has no single owner, so rules, schema changes, and fixes need both teams and often break one of them. Connection counts and lock contention are minor next to that coupling.",
        },
        {
            "q": "When is it worth splitting one service into two?",
            "options": [
                "When one part needs to scale, deploy, or fail separately, or a new team will own it.",
                "When the code base passes a set size, such as 50,000 lines in one repository.",
                "When the team wants to try a new language or framework for part of the code.",
            ],
            "correct": 0,
            "explain": "A split pays for its network calls and consistency work only when the parts have different needs or owners. Size and tool preference can be handled inside one service with clear modules.",
        },
    ],
    "build": {
        "goal": "A cache-aside layer in Python over SQLite or PostgreSQL with jittered TTLs, single-flight refills, and invalidation from change events, plus a load test of the cold path.",
        "steps": [
            "Write get_instrument(id) that reads an in-process or Redis cache, falls back to the database on a miss, and stores the value with a TTL of 3,600 seconds plus or minus 10%.",
            "Add single-flight: a per-key lock or future so concurrent misses for one key share one database query.",
            "Write an update function that commits the change and an outbox row in one transaction, and a consumer that reads the outbox and deletes the cache key.",
            "Load test with an empty cache: 200 threads requesting 500 keys, and count database queries with and without single-flight.",
        ],
        "check": "the cold-path test runs one query per key with single-flight and many more without it, and a change is visible to readers within one consumer cycle while a deleted outbox row still ends within the TTL.",
        "stretch": "add early refresh for the 50 hottest keys and show that their misses drop to zero under steady load.",
        "mine": (
            "Choose one service boundary at work. Name the data each side owns, whether any table is written by both, and one change that today needs both teams. "
            "Say whether the boundary is in the right place."
        ),
        "rubric": [
            ("The cold path is safe", "Single-flight brings database queries on a cold start to one per key."),
            ("Staleness is bounded", "The TTL is jittered and stated, and change events delete keys."),
            ("Changes are not lost", "The change and its event are committed together through an outbox."),
            ("Your boundary analysis is concrete", "It names owners, shared tables, and one coupled change."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a cache with a fixed one-hour TTL, no invalidation, and no test with an empty cache.",
        "repair": "if the cold test still floods the database, check that the per-key lock is shared by all threads; if changes do not appear, check that the consumer deletes the same key format the reader uses.",
    },
    "glossary": [
        ("Cache-aside", "Reading the cache first and, on a miss, reading the source and filling the cache."),
        ("Write-through", "Updating the cache and the source together on every write."),
        ("TTL", "Time to live: how long a cached value may be used before it expires."),
        ("Cache stampede", "Many requests missing the same key at once and all hitting the source."),
        ("Single-flight", "Letting one request per key fetch a missing value while others wait for its result."),
        ("Modular monolith", "One deployable service split into modules that own their data and talk through interfaces."),
        ("Saga", "A multi-step business process across services, with a compensating action for each step that may need undoing."),
    ],
}

MODULE["deeper"] = [
    ("Single-flight in Python", r"""
Single-flight is short to write with a lock per key. The first thread to miss a key computes it; the others wait on the same future:

```python
import random, threading, time
from concurrent.futures import Future

class Cache:
    def __init__(self, load, ttl=3600.0):
        self.load, self.ttl = load, ttl
        self.data: dict[str, tuple[float, object]] = {}
        self.inflight: dict[str, Future] = {}
        self.lock = threading.Lock()

    def get(self, key: str):
        now = time.monotonic()
        with self.lock:
            hit = self.data.get(key)
            if hit and hit[0] > now:
                return hit[1]
            fut = self.inflight.get(key)
            leader = fut is None
            if leader:
                fut = self.inflight[key] = Future()
        if not leader:
            return fut.result()
        try:
            value = self.load(key)
            expires = now + self.ttl * random.uniform(0.9, 1.1)
            with self.lock:
                self.data[key] = (expires, value)
            fut.set_result(value)
            return value
        except Exception as exc:
            fut.set_exception(exc)
            raise
        finally:
            with self.lock:
                self.inflight.pop(key, None)

    def invalidate(self, key: str) -> None:
        with self.lock:
            self.data.pop(key, None)
```

With 200 threads asking for 500 cold keys, <code>load</code> runs 500 times instead of once per request. Across several processes or machines, the
same idea needs a shared lock, such as a Redis <code>SET key NX PX 5000</code>, with waiters polling the cache briefly or serving a stale value.
"""),
    ("Caching with Redis in practice", r"""
Redis is the usual shared cache. A few habits prevent most surprises.

Set a memory limit and an eviction policy, such as <code>maxmemory-policy allkeys-lru</code>, so Redis evicts old keys instead of refusing writes when
it fills. Name keys with a version prefix, such as <code>instr:v3:101</code>, so a change to the cached shape is a new prefix and old entries age out
instead of breaking readers. Keep values small; a 5 MB value blocks the single Redis thread while it is sent.

Treat Redis as a cache that can vanish. Code should fall back to the source when Redis is down or slow, with a short timeout of a few milliseconds,
and the source must survive that fallback, which brings back the stampede guard. If something in Redis cannot be rebuilt from elsewhere, it is a
database, and it needs persistence, replication, and backups like one.
"""),
    ("Events, commands, and how services talk", r"""
Services talk in two styles. A synchronous call, REST or gRPC, asks for something and waits: "give me instrument 101". An asynchronous message is sent
and the sender moves on. Messages come in two kinds, and mixing them up causes confusion. A command asks one receiver to do something: "rebuild
eu_prices for 2024". An event announces a fact that already happened, to anyone who cares: "instrument 101's sector changed".

Events decouple the owner from its readers. The reference data service does not know about the cache, the search index, or the risk system; it
publishes changes, and each reader subscribes. Adding a reader needs no change to the owner. The cost is that readers are eventually consistent: for
a short time after a change, a reader's copy is behind, and you must say how far behind it may be.

Use synchronous calls when the caller needs the answer to continue, such as a risk check before an order. Use events to spread changes, and commands
on a queue for work that may take a while and must not be lost.
"""),
    ("Event-carried state and rebuilding a copy", r"""
An event can carry just the key, "instrument 101 changed", and readers call back for the new state. Or it can carry the state: the full new row. Thin
events keep messages small but send every reader back to the owner, which can stampede it. Events that carry state let readers update without a call,
and with a compacted Kafka topic, where only the latest event per key is kept, a new reader can rebuild a full copy by reading the topic from the start.

That gives each service's copy a recovery path. If a search index is corrupted, delete it and replay the compacted topic. Module 18 covers
compaction, and module 22 shows the same idea in a matching engine: state is whatever the ordered log says it is.

Version the event schema like an API. Add fields, never repurpose them, and register schemas so a producer cannot publish an event that existing
consumers cannot read.
"""),
    ("Work across services: sagas", r"""
Some business processes touch data owned by several services: book a trade, reserve the borrow, update the position, notify risk. There is no
transaction across services, so each step commits on its own, and if step 3 fails, steps 1 and 2 have already happened.

A saga handles this with a compensating action for each step: cancel the booking, release the borrow. In orchestration, one coordinator runs the
steps in order, records progress, and runs compensations on failure. In choreography, each service reacts to the previous service's event and
publishes its own. Orchestration is easier to follow and debug, because the whole process is in one place; choreography has no central piece, and
the process is spread across services, which gets hard to reason about past three or four steps.

Each step must be idempotent and each compensation must be safe to retry, since the coordinator will retry after a crash. That is module 17's crash
window walk applied across services.
"""),
    ("Partitioning data as a design tool", r"""
Many scaling problems in a design round end with splitting data across machines, and module 19 covers how. The design question is which key to split on.
Pick the key most requests already include, so each request goes to one shard: account id for positions, dataset name for the catalog, date for
time-series files.

Check the hot spots before you commit. One account that trades a third of the volume makes its shard hot, the same skew as module 30. Split such keys
further, for example by account and instrument, or give them their own shard.

Cross-shard queries, such as "total exposure across all accounts", become scatter-gather calls or a separate analytical copy. If those queries matter,
keep a column store fed by events for them, and let the sharded store serve the per-key requests it is good at.
"""),
]

MODULE["interview"] = [
    ("Design a cache for an instrument reference API read 5,000 times a second, with changes a few times a day.", r"""
Cache-aside in Redis keyed by instrument id with a version prefix, and a jittered TTL of about an hour. The reference service writes changes and an
outbox event in one transaction; a consumer deletes the matching keys, so readers see changes within seconds. Single-flight on misses and a database
sized to survive a cold start. Readers fall back to the service if Redis is slow, with a short timeout. State the staleness bound in the API docs.
"""),
    ("What is a cache stampede and how do you prevent it?", r"""
Many requests miss the same key at once, after a flush, a deploy, or a popular key expiring, and all of them query the source, which can overload it and
make the misses slower, a loop that feeds itself. Prevent it with single-flight per key, jittered TTLs so keys do not expire together, early refresh of hot
keys, and serving a slightly stale value while one request refreshes. Test the cold path under load.
"""),
    ("How do you decide where to draw service boundaries?", r"""
Around data ownership and team ownership: each kind of data has one service that writes it, and no table is written by two services. A boundary is
worth its cost when the parts need to scale, deploy, or fail separately, or when different teams own them. Otherwise I keep a modular monolith with clear
module ownership, and split later along those same lines when a concrete need appears.
"""),
    ("When would you use events between services instead of direct calls?", r"""
Use events to tell many readers that something changed, so the owner does not need to know who they are, and readers can keep their own copies and
work when the owner is down. Use direct calls when the caller needs a fresh answer to continue, such as a check before an order. Events bring eventual
consistency, so I would state the lag readers can expect and monitor it.
"""),
]

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('19-distributed-systems',
     'Replicas copy data from a leader and can lag behind it.',
     'Explain why a cache is a replica, and what consistency a TTL-based cache gives its readers.',
     'A cache holds a copy of data owned elsewhere, updated asynchronously, so it is a replica with no replication protocol. A TTL gives bounded staleness: a value can be at most TTL seconds old after the source changes, even when an invalidation is lost. Readers that need their own write back, such as a user who just renamed a dataset, need to bypass or refresh the cache after writing.'),
    ('12-python-concurrency',
     'Check-then-act code, such as <code>if key not in cache: cache[key] = load(key)</code>, races.',
     'A hot cache key expires, and 2,000 requests across 20 service instances miss it in the same second. Use the race to explain the stampede, and say how many database queries each guard allows.',
     'Each request checks the key, finds it missing, and loads it, and nothing stops the others doing the same in between, so all 2,000 query the database: the check-then-act race at fleet scale. In-process single-flight lets one request per key load while the others wait, which cuts it to one query per instance, 20 in total. To get it down to one, use a short lock in the cache itself, refresh before expiry in the background, or serve the stale value while one caller refreshes it.'),
]
