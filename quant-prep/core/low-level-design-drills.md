# Low-level design drills: classes, interfaces, and testable seams

[Guide index](guide.md) · [General system design](general-system-design.md) · [Python craft drills](python-craft-drills.md) · [Week 5 references](week-05-coding.md) · [Practice log](interview-practice.md#mistake-and-evidence-log)

A low-level design (object-oriented design) round asks you to turn a fuzzy requirement into a small set of classes with clear responsibilities, then implement the core and defend it against change. For a senior or lead role the interviewer is judging boundaries and trade-offs as much as code: what owns which state, where the extension points are, how it is tested, and what breaks under concurrency. Each reference design below is a tested `# runnable` block in the documentation harness.

## In 60 seconds

- **Run the same steps every time:** requirements and non-goals, entities and their responsibilities, the public interface, invariants, the core implementation, tests, then extensions and concurrency.
- **One owner per invariant:** state that must stay consistent lives behind one class's methods; callers never reach into it.
- **Inject what varies or what you cannot control:** clocks, random sources, I/O, and policies (retry, pricing, validation rules) are parameters, which makes the code testable and open to extension.
- **Prefer composition and small protocols** (`typing.Protocol`, plain callables) over deep inheritance trees.
- **Name the concurrency model:** single-threaded, one lock, actor/queue, or per-key locking. "Not thread-safe; callers serialize" is a valid, explicit contract.
- **Failure is part of the interface:** say what happens when a handler, rule, or job raises: isolate it, record it, and never let it silently look like success.

**Do not confuse**

| Pair | Difference |
|---|---|
| Interface vs implementation | What callers may rely on vs how it works today; keep the first small |
| Composition vs inheritance | Holding a collaborator you can swap vs being a subtype that inherits every behaviour and constraint |
| Strategy vs flag argument | A policy object you can extend without editing the class vs an `if mode == ...` chain that grows forever |
| Module-global registry vs registry instance | Shared hidden state that leaks between tests vs explicit state you construct and pass around |
| Synchronous vs asynchronous dispatch | The publisher waits for handlers and sees their latency vs handlers run later, decoupled, with queueing and back-pressure to design |

**SOLID, briefly, in the terms interviewers probe:**

- **Single responsibility:** one reason to change. The scheduler decides *when*; the retry policy decides *whether again*; the job decides *what*.
- **Open/closed:** add a new rule, retry policy, or handler without editing the core class.
- **Liskov substitution:** any `RetryPolicy` must honour the contract (return a delay or `None`), or callers break.
- **Interface segregation:** small protocols (`next_delay`) instead of a large base class with methods most implementations stub out.
- **Dependency inversion:** the core depends on abstractions it is given (a clock, a rule, an error hook), not on concrete infrastructure it constructs.

**Priority:** Must: Drills 1, 2 · Should: Drill 3 · Later: the unsolved prompts in Section 4

> **Say this in the interview:** "Let me separate what changes from what stays fixed: the core owns the invariant, and the policies are injected so I can test them with a fake clock and extend them without touching the core."

## How to practise

Give each drill 40 minutes, matching a typical round: 8 minutes for requirements and a class sketch, 20 for the core implementation, 7 for tests, 5 for extensions. Sketch the classes on paper first, then code from a blank file, then compare with the reference and its design notes.

## 1. In-process event bus

**Requirements:** components subscribe handlers to named topics and publish events. A failing handler must not prevent other handlers from receiving the event. Unsubscribing is possible at any time, including from inside a handler. Events must be delivered in publication order, even when a handler publishes another event. Non-goals: persistence, cross-process delivery, threads.

**Classes and responsibilities:** `EventBus` owns the subscription table and the delivery order; handlers are plain callables; error reporting is an injected hook so the bus does not decide logging policy.

<details><summary>Reference design and tests</summary>

```python
# runnable
from collections import defaultdict, deque
from collections.abc import Callable
from itertools import count
from typing import Any

Handler = Callable[[Any], None]
ErrorHook = Callable[[str, Handler, Exception], None]


class EventBus:
    """Single-threaded, synchronous publish/subscribe with isolated handlers."""

    def __init__(self, on_error: ErrorHook) -> None:
        self._subscribers: dict[str, dict[int, Handler]] = defaultdict(dict)
        self._tokens = count()
        self._on_error = on_error
        self._pending: deque[tuple[str, Any]] = deque()
        self._draining = False

    def subscribe(self, topic: str, handler: Handler) -> Callable[[], None]:
        token = next(self._tokens)
        self._subscribers[topic][token] = handler

        def unsubscribe() -> None:
            self._subscribers[topic].pop(token, None)

        return unsubscribe

    def publish(self, topic: str, event: Any) -> None:
        self._pending.append((topic, event))
        if self._draining:  # A handler published: deliver after the current event.
            return
        self._draining = True
        try:
            while self._pending:
                current_topic, current = self._pending.popleft()
                # Snapshot: handlers may unsubscribe (or subscribe) during dispatch.
                for handler in list(self._subscribers.get(current_topic, {}).values()):
                    try:
                        handler(current)
                    except Exception as error:  # One bad handler must not starve the rest.
                        self._on_error(current_topic, handler, error)
        finally:
            self._draining = False


errors, log = [], []
bus = EventBus(on_error=lambda topic, handler, error: errors.append((topic, str(error))))

def broken(event):
    raise RuntimeError("handler bug")

bus.subscribe("fill", broken)
bus.subscribe("fill", lambda event: log.append(("risk", event)))
stop_audit = bus.subscribe("fill", lambda event: log.append(("audit", event)))
bus.publish("fill", 1)
assert log == [("risk", 1), ("audit", 1)] and errors == [("fill", "handler bug")]

stop_audit()
stop_audit()  # Idempotent.
bus.publish("fill", 2)
assert log[-1] == ("risk", 2) and ("audit", 2) not in log

# A handler that publishes must not reorder events for later handlers.
order = []
chain = EventBus(on_error=lambda *args: None)
chain.subscribe("a", lambda event: chain.publish("b", event + 1))
chain.subscribe("a", lambda event: order.append(("a", event)))
chain.subscribe("b", lambda event: order.append(("b", event)))
chain.publish("a", 10)
assert order == [("a", 10), ("b", 11)]

# Unsubscribing during dispatch is safe and takes effect for the next event.
once = EventBus(on_error=lambda *args: None)
seen = []
def first_only(event):
    seen.append(event)
    cancel()
cancel = once.subscribe("t", first_only)
once.publish("t", "x")
once.publish("t", "y")
assert seen == ["x"]
assert list(once._subscribers) == ["t"]  # publish to unknown topics creates no entries
once.publish("unknown", 0)
assert "unknown" not in once._subscribers
```

**Design notes:**

- **Snapshot the subscriber list** before dispatch, so a handler that unsubscribes does not mutate the dictionary being iterated.
- **A queue of pending events** keeps delivery breadth-first. Without it, a handler that publishes would deliver the nested event before later handlers see the first one, so "risk" could see a correction before "audit" sees the original.
- **The unsubscribe closure** returned by `subscribe` is simpler and safer than asking callers to pass the handler back (two identical lambdas are different objects).
- **`except Exception`, not `BaseException`:** `KeyboardInterrupt` and `SystemExit` should still stop the program.

</details>

**Follow-ups:** make it thread-safe (a lock around the table and a single dispatcher thread draining a `queue.Queue`); an async variant where slow handlers run as tasks with bounded queues per subscriber; wildcard topics; typed events with a `Protocol` per topic.

## 2. Job scheduler with priorities and retry policies

**Requirements:** submit jobs to run now or after a delay; among jobs that are due, lower priority numbers run first; failed jobs retry according to a pluggable policy, then move to a dead-letter list; jobs can be cancelled, and a cancelled ID can be reused. Time must be injectable for tests. Non-goals: threads, persistence, distribution (see [prompt B](general-system-design.md#b-distributed-job-scheduler) for the distributed version).

**Classes and responsibilities:** `Job` holds what to run and its counters; `RetryPolicy` (a protocol with `NoRetry` and `ExponentialBackoff`) decides whether and when to retry; `Scheduler` owns timing, ordering, cancellation, and outcomes.

<details><summary>Reference design and tests</summary>

```python
# runnable
import heapq
from collections.abc import Callable
from dataclasses import dataclass, field
from itertools import count
from typing import Protocol


class RetryPolicy(Protocol):
    def next_delay(self, failures: int) -> float | None:
        """Seconds to wait before the next attempt, or None to give up."""


@dataclass(frozen=True)
class NoRetry:
    def next_delay(self, failures: int) -> float | None:
        return None


@dataclass(frozen=True)
class ExponentialBackoff:
    base: float
    cap: float
    max_attempts: int

    def __post_init__(self) -> None:
        if not (0 < self.base <= self.cap) or self.max_attempts < 1:
            raise ValueError("need 0 < base <= cap and max_attempts >= 1")

    def next_delay(self, failures: int) -> float | None:
        if failures >= self.max_attempts:
            return None
        return min(self.cap, self.base * 2 ** (failures - 1))


@dataclass
class Job:
    job_id: str
    action: Callable[[], None]
    priority: int = 0  # Lower runs first among jobs that are due.
    retry: RetryPolicy = field(default_factory=NoRetry)
    failures: int = 0


class Scheduler:
    """Single-threaded core: the caller drives it with run_due(); time is injected."""

    def __init__(self, clock: Callable[[], float]) -> None:
        self._clock = clock
        self._timers: list[tuple[float, int, str]] = []  # (run_at, seq, job_id)
        self._live: dict[str, tuple[Job, int]] = {}  # job_id -> (job, current seq)
        self._seq = count()
        self.completed: list[str] = []
        self.dead_letters: list[tuple[str, Exception]] = []

    def submit(self, job: Job, delay: float = 0.0) -> None:
        if job.job_id in self._live:
            raise ValueError(f"duplicate live job: {job.job_id}")
        self._schedule(job, self._clock() + delay)

    def cancel(self, job_id: str) -> bool:
        return self._live.pop(job_id, None) is not None  # Heap entry is skipped later.

    def run_due(self) -> int:
        now = self._clock()
        ready: list[tuple[int, int, str]] = []
        while self._timers and self._timers[0][0] <= now:
            _, seq, job_id = heapq.heappop(self._timers)
            live = self._live.get(job_id)
            if live is not None and live[1] == seq:  # Not cancelled, not superseded.
                heapq.heappush(ready, (live[0].priority, seq, job_id))
        ran = 0
        while ready:  # Only this batch: a retry scheduled now waits for the next call.
            _, seq, job_id = heapq.heappop(ready)
            live = self._live.get(job_id)
            if live is None or live[1] != seq:  # Cancelled by an earlier job's action.
                continue
            job = live[0]
            ran += 1
            try:
                job.action()
            except Exception as error:
                job.failures += 1
                delay = job.retry.next_delay(job.failures)
                if delay is None:
                    del self._live[job_id]
                    self.dead_letters.append((job_id, error))
                else:
                    self._schedule(job, now + delay)
            else:
                del self._live[job_id]
                self.completed.append(job_id)
        return ran

    def _schedule(self, job: Job, run_at: float) -> None:
        seq = next(self._seq)
        self._live[job.job_id] = (job, seq)
        heapq.heappush(self._timers, (run_at, seq, job.job_id))


now = [0.0]
scheduler = Scheduler(clock=lambda: now[0])
calls = []
scheduler.submit(Job("report", lambda: calls.append("report"), priority=5))
scheduler.submit(Job("load", lambda: calls.append("load"), priority=1))
scheduler.submit(Job("later", lambda: calls.append("later")), delay=10)
assert scheduler.run_due() == 2 and calls == ["load", "report"]  # Priority among due jobs.

attempts = []
def flaky():
    attempts.append(now[0])
    if len(attempts) < 3:
        raise ConnectionError("vendor down")
scheduler.submit(Job("fetch", flaky, retry=ExponentialBackoff(base=1, cap=4, max_attempts=5)))
for t in (0, 1, 2, 3):
    now[0] = float(t)
    scheduler.run_due()
assert attempts == [0, 1, 3] and "fetch" in scheduler.completed  # Delays 1 then 2.

def always_fails():
    raise ValueError("bad config")
scheduler.submit(Job("broken", always_fails, retry=ExponentialBackoff(1, 1, max_attempts=2)))
for t in (3, 4):
    now[0] = float(t)
    scheduler.run_due()
assert [job_id for job_id, _ in scheduler.dead_letters] == ["broken"]

assert scheduler.cancel("later") and not scheduler.cancel("later")
scheduler.submit(Job("later", lambda: calls.append("later-v2")), delay=100)  # Reuse the id; due at 104.
now[0] = 50.0
scheduler.run_due()  # The cancelled entry was due at 10 but must not run the new job.
assert "later" not in calls and "later-v2" not in calls
now[0] = 104.0
scheduler.run_due()
assert calls[-1] == "later-v2"

try:
    scheduler.submit(Job("dup", lambda: None))
    scheduler.submit(Job("dup", lambda: None))
except ValueError:
    pass
else:
    raise AssertionError("duplicate live job accepted")

# A job's action may cancel another job that is due in the same batch.
batch = Scheduler(clock=lambda: 0.0)
ran = []
batch.submit(Job("first", lambda: (ran.append("first"), batch.cancel("second")), priority=0))
batch.submit(Job("second", lambda: ran.append("second"), priority=1))
assert batch.run_due() == 1 and ran == ["first"]
```

**Design notes:**

- **Two heaps:** timers ordered by due time, then a ready heap ordered by priority. A single heap keyed by `(run_at, priority)` would run an earlier-due low-priority job before a high-priority job that became due a moment later.
- **Sequence numbers make lazy cancellation safe:** cancelling only removes the live entry; a stale heap entry is skipped because its sequence no longer matches, even when the ID is reused.
- **One batch per `run_due` call:** a retry with zero delay cannot spin forever inside one call.
- **Strategy pattern:** new policies (fixed delay, jittered backoff, retry only on `ConnectionError`) are new classes; the scheduler never changes.

</details>

**Follow-ups:** jitter in the policy (inject the random source); retry only for listed exception types; a worker pool that calls `run_due` from one thread and executes actions on others (what now needs a lock?); persistence, which turns this into the lease-and-fence design of the distributed prompt.

## 3. Pluggable validation rules

**Requirements:** data-quality rules run against every row of a vendor file; each rule has a name and severity; new rules are added without editing the validator; a crashing rule must count as a failure, never as a pass; the file is publishable only with no errors and a bounded warning rate. An empty file is not publishable.

**Classes and responsibilities:** `Rule` is a value object (name, severity, check function); `RuleSet` is the registry and runner; `Report` holds findings and the publication decision. The decorator API makes adding a rule one function.

<details><summary>Reference design and tests</summary>

```python
# runnable
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

Row = Mapping[str, Any]


class Severity(Enum):
    WARNING = "warning"
    ERROR = "error"


@dataclass(frozen=True)
class Rule:
    name: str
    severity: Severity
    check: Callable[[Row], str | None]  # A message when the row violates the rule.


@dataclass(frozen=True)
class Finding:
    rule: str
    severity: Severity
    row: int
    message: str


@dataclass
class Report:
    rows: int
    findings: list[Finding] = field(default_factory=list)

    def count(self, severity: Severity) -> int:
        return sum(finding.severity is severity for finding in self.findings)

    def publishable(self, max_warning_rate: float) -> bool:
        if self.count(Severity.ERROR):
            return False
        return self.rows > 0 and self.count(Severity.WARNING) / self.rows <= max_warning_rate


class RuleSet:
    """An explicit registry instance, not a module global, so tests can build their own."""

    def __init__(self) -> None:
        self._rules: dict[str, Rule] = {}

    def rule(self, name: str, severity: Severity = Severity.ERROR):
        def register(check: Callable[[Row], str | None]) -> Callable[[Row], str | None]:
            if name in self._rules:
                raise ValueError(f"duplicate rule: {name}")
            self._rules[name] = Rule(name, severity, check)
            return check
        return register

    def validate(self, rows: Iterable[Row]) -> Report:
        report = Report(rows=0)
        for index, row in enumerate(rows):
            report.rows += 1
            for rule in self._rules.values():
                try:
                    message = rule.check(row)
                except Exception as error:  # A crashing rule is a failed check, not a pass.
                    report.findings.append(
                        Finding(rule.name, Severity.ERROR, index, f"rule crashed: {error!r}"))
                    continue
                if message is not None:
                    report.findings.append(Finding(rule.name, rule.severity, index, message))
        return report


prices = RuleSet()

@prices.rule("positive_price")
def positive_price(row):
    return None if row["price_units"] > 0 else f"non-positive price {row['price_units']}"

@prices.rule("known_currency")
def known_currency(row):
    return None if row["currency"] in {"USD", "EUR", "GBP"} else f"unknown currency {row['currency']}"

@prices.rule("large_move", Severity.WARNING)
def large_move(row):
    previous = row.get("previous_units")
    if previous and abs(row["price_units"] - previous) * 10 > previous:
        return "moved more than 10%"
    return None

clean = [{"price_units": 100, "currency": "USD", "previous_units": 99},
         {"price_units": 120, "currency": "EUR", "previous_units": 100}]
report = prices.validate(clean)
assert report.count(Severity.ERROR) == 0 and report.count(Severity.WARNING) == 1
assert report.publishable(max_warning_rate=0.5) and not report.publishable(max_warning_rate=0.1)

dirty = [{"price_units": -5, "currency": "JPY"}, {"currency": "USD"}]  # Second row lacks a price.
report = prices.validate(dirty)
assert {(f.rule, f.row) for f in report.findings} == {
    ("positive_price", 0), ("known_currency", 0), ("positive_price", 1)}
assert report.findings[-1].message.startswith("rule crashed: KeyError")
assert all(f.severity is Severity.ERROR for f in report.findings)  # Crashes count as errors.
assert not report.publishable(max_warning_rate=1.0)
assert not prices.validate([]).publishable(max_warning_rate=1.0)  # An empty file is not "clean".

try:
    prices.rule("positive_price")(lambda row: None)
except ValueError:
    pass
else:
    raise AssertionError("duplicate rule name accepted")
```

**Design notes:**

- **Registry instance, not module global:** each test (and each dataset) builds its own `RuleSet`; a global registry leaks rules between tests and import orders.
- **Fail closed on crashes:** a `KeyError` inside a rule becomes an error finding. Catching and ignoring it would publish exactly the malformed rows the rule exists to catch.
- **Policy lives in `Report.publishable`:** the threshold is a parameter, so different datasets can share rules but apply different gates ([Week 3 publication gates](week-03-ingestion-correctness.md#5-data-quality-deterministic-gates-before-statistics)).
- **Rows are mappings, not a class hierarchy:** rules depend only on the fields they read.

</details>

**Follow-ups:** dataset-level rules (row count against the vendor trailer, duplicate keys) as a second protocol; per-rule timing for slow rules; stop early once the error count makes publication impossible; run rules over Arrow batches instead of rows.

## 4. More prompts to practise without a reference

Sketch classes, invariants, and tests for each in 40 minutes, then review them against the [mistake log](interview-practice.md#mistake-and-evidence-log):

- **Order-management system:** order states (new, partially filled, filled, cancelled, rejected), allowed transitions, idempotent handling of duplicate exchange messages, and an audit trail. Extend the [Week 5 order book](week-05-coding.md#9-limit-order-book-price-time-priority) rather than starting over.
- **Rate-limited API client SDK:** retries, token bucket, typed errors, pagination, and a fake transport for tests; reuse the [retry decorator](python-craft-drills.md#1-retry-decorator-with-backoff-and-jitter).
- **Wallet and transfers:** immutable ledger entries, double-entry balance invariant, idempotency keys, and where locking must happen (see the [practice hub](interview-practice.md#low-level-design-drills)).
- **Plugin-based report generator:** data sources, formatters, and destinations as protocols; how a new output format is added without touching the core.
- **In-memory key-value store with snapshots:** get/set/delete, `begin`/`commit`/`rollback` with nesting, and the memory cost of each snapshot strategy.

## Sources

- Python documentation: [`typing.Protocol`](https://docs.python.org/3/library/typing.html#typing.Protocol), [`heapq`](https://docs.python.org/3/library/heapq.html), [`dataclasses`](https://docs.python.org/3/library/dataclasses.html), [`enum`](https://docs.python.org/3/library/enum.html).
- Gamma, Helm, Johnson, and Vlissides, *Design Patterns* (strategy, observer, registry/plugin patterns); Robert C. Martin's SOLID principles as commonly summarized.
