MODULE = {
    "id": "24-low-level-design",
    "lede": "Turn a loose requirement into a few classes with one owner per rule, interfaces you can swap, and seams that let you test time, failure, and load.",
    "diagram": {
        "alt": "Classes for a rate limiter: a Gateway depends on a RateLimiter interface; TokenBucket implements it and takes a Clock; tests pass a FakeClock.",
        "figcaption": "The gateway knows only the interface. The token bucket owns the rate rule, and the clock is passed in, so a test can move time forward by exactly 0.05 seconds.",
        "spec": {
            "archetype": "topology",
            "title": "A rate limiter with testable seams",
            "nodes": [
                {"id": "gw", "label": "Gateway", "col": 0},
                {"id": "rl", "label": "RateLimiter interface", "col": 1, "row": 0},
                {"id": "tb", "label": "TokenBucket", "col": 2, "row": 0},
                {"id": "clk", "label": "Clock", "col": 2, "row": 1},
                {"id": "fake", "label": "FakeClock in tests", "col": 1, "row": 1},
            ],
            "edges": [
                {"from": "gw", "to": "rl", "label": "allow?"},
                {"from": "rl", "to": "tb"},
                {"from": "tb", "to": "clk", "label": "now()"},
                {"from": "fake", "to": "clk"},
            ],
            "caption": "Inject what varies or what you cannot control: policies, clocks, and I/O.",
        },
    },
    "example": (
        "Suppose an interviewer says: design a rate limiter for an order gateway so a broken strategy cannot flood the exchange. You could write one function "
        "that reads <code>time.time()</code> and a global counter in 15 lines. Then the interviewer asks for a different limit per strategy, a test of the "
        "refill at exactly 50 milliseconds, and a mode that rejects instead of waiting. Each request now touches every line, because nothing was separated."
    ),
    "metaphor": (
        "Good class design works like a kitchen with stations. The grill cook owns the grill and nobody else touches it, the order ticket has a fixed shape "
        "every station can read, and a new dessert station plugs in without rebuilding the grill. A kitchen where every cook reaches into every pan works for "
        "two people and falls apart at dinner rush."
    ),
    "test": (
        "Change one condition: the limiter must be shared by eight gateway processes on two machines, with one global limit per strategy. Predict which class "
        "changes, which stay the same, and what new failure the design must handle."
    ),
    "grid": [
        ("Why does a 15-line solution collapse when the interviewer adds a requirement?",
         ["Rules, time, and storage were tangled in one place.",
          "Every new request then has to edit every line."]),
        ("Give each rule one owner, and pass in whatever varies or is outside your control.",
         ["One class owns each invariant and hides how it keeps it.",
          "Clocks, policies, and I/O arrive as constructor arguments."]),
        ("Requirements, entities, interfaces, invariants, policies, and tests.",
         ["An interface is the small set of calls other code may rely on.",
          "A policy object holds a rule you might swap later."]),
        ("Tokens = min(capacity, tokens + elapsed × rate), then spend one if available.",
         ["Refill uses elapsed time from an injected <code>clock.now()</code>.",
          "Reject when fewer than one token is left."]),
        ("A bucket of 50 tokens refilled at 20 a second, flooded for 3 seconds.",
         ["50 orders pass at once, then 20 a second.",
          "So 50 + 20 × 3 = 110 orders get through."]),
        ("Abstractions cost reading time, so add them where change is likely.",
         ["An interface with one implementation forever is overhead.",
          "Deep inheritance trees hide which class owns a rule."]),
    ],
    "teach_back": (
        "In a design round I first pin down the requirements and what is out of scope, then name the objects and what each one owns. The rule that must "
        "always hold, such as no more than the allowed rate, lives in one class, and everything that varies or is outside my control comes in from outside: "
        "the clock, the limit policy, the storage. That is what lets a test move time forward by exactly 50 ms. A token bucket of 50 refilled at 20 a second "
        "lets 110 orders through a 3-second flood, and I can prove it with a fake clock. The cost is extra pieces, so I add an interface only where a "
        "second implementation is likely."
    ),
    "core": [
        ("A routine for the design round", """
Spend the first few minutes on requirements and non-goals: per-strategy or global limits, reject or wait, one process or many, what happens on restart.
Then list the entities and what each one owns, write the public interface, and state the invariants. Only then implement the core, write tests, and talk
about extensions and concurrency.

For the rate limiter: <code>RateLimiter.allow(key) -&gt; bool</code> is the interface. <code>TokenBucket</code> owns the rule for one key. A
<code>LimiterRegistry</code> maps strategy ids to buckets with their configured rates. The gateway calls <code>allow</code> and never sees tokens. Saying
this in two minutes gives the interviewer a map they can steer, which is what the round scores.
"""),
        ("Composition, policies, and injected dependencies", """
Prefer holding a collaborator over inheriting from a base class. A <code>Scheduler</code> that holds a <code>RetryPolicy</code> object can swap exponential
backoff for a fixed delay without a new subclass; this is the strategy pattern. Small protocols, such as a <code>Clock</code> with one method
<code>now()</code>, keep each dependency easy to fake.

Pass in what you cannot control: the clock, random generators, network clients, and storage. A <code>TokenBucket(capacity, rate, clock)</code> can be tested
with a fake clock that a test advances by exactly 0.05 seconds, so the refill boundary is checked to the token. The same bucket in production gets
<code>time.monotonic</code>, which never jumps backwards the way the wall clock can.
"""),
        ("Concurrency and failure belong in the design", """
Say which concurrency model the class supports. "Not thread-safe; callers serialize" is a valid contract. "One lock around refill and spend" is another,
and it must cover both steps, because reading the token count and then spending it from two threads can let both through on the last token. For several
processes on several machines, the bucket's state moves to a shared store, and refill-and-spend must happen as one atomic operation there, for example a
Redis script.

Say what happens when parts fail. If the shared store is unreachable, does the gateway allow everything, which is called failing open, or reject everything,
failing closed? For an order gateway, failing closed is usually right, because sending unlimited orders is worse than sending none. Write the choice in the
interface's docstring so nobody discovers it during an outage.
"""),
    ],
    "small_case": """
A token bucket has capacity 50 and refills 20 tokens a second. Each order spends one token. A bug makes a strategy send orders as fast as it can for 3
seconds.

At t = 0 the bucket is full, so the first 50 orders pass at once. After that, tokens arrive at 20 a second and each is spent at once, so 20 orders pass per
second. Over 3 seconds, 50 + 20 × 3 = 110 orders pass and the rest are rejected.

Test the refill with a fake clock: start full, spend 50, and assert the next call is rejected. Advance the clock by 0.05 s, which adds 0.05 × 20 = 1 token,
and assert exactly one call passes and the next is rejected. With <code>time.time()</code> inside the bucket, this test could not be written; with a fake
clock it runs in microseconds and gives the same answer every time.
""",
    "campus": (
        "Your team's order gateway has a rate limit hard-coded in the request handler, and the head of trading wants separate limits for each strategy before "
        "tomorrow's open. Because the limit logic, the clock, and the counters are mixed into the handler, the change touches 200 lines. You pull the logic into a "
        "TokenBucket with an injected clock and a registry of per-strategy configs, and the handler shrinks to one call."
    ),
    "boundary": (
        "This kind of design pays off in code that will change and be tested often. A one-off script or a hot loop measured in nanoseconds can be better as one "
        "plain function, where extra objects and calls cost more than they return."
    ),
    "trap": """
The tempting approach in a design round is to start typing the core logic at once, in one class or function, because it shows progress and the first
version works on the example.

The small case shows what that costs later. A bucket that reads <code>time.time()</code> itself cannot be tested at the 50 ms boundary without sleeping,
and tests that sleep are slow and flaky. When the interviewer asks for per-strategy limits, the global counter must be rewritten, and when they ask for
multiple processes, there is no seam where shared storage could plug in.

The repair is the routine: requirements, entities, interface, invariants, then code. Inject the clock and the storage from the first version, even if the
first implementations are trivial, so each later request changes one class.
""",
    "moves": [
        ("bound-every-queue",
         "Bound every queue and buffer, including the stream of orders a strategy can send. The token bucket is exactly that bound, with a burst size and a "
         "steady rate, and its design question is what happens at the limit: reject, as an order gateway should, or wait."),
        ("make-it-deterministic",
         "Make time an input. Passing a clock into the bucket turns the refill rule into something a test can check to the token, and the same seam later "
         "accepts a sequenced timestamp when the limiter runs inside a replayed engine."),
    ],
    "recall": [
        "What are the steps of the design-round routine, in order?",
        "Why does the token bucket take a clock instead of calling time.time()?",
        "When should a shared rate limiter fail closed rather than open?",
    ],
    "show": (
        "Design and implement an in-process event bus in 40 minutes: subscribe, unsubscribe, and publish, where one failing handler must not stop others and "
        "delivery stays in publication order even when a handler publishes. Write the invariants first and three tests that prove them."
    ),
    "practice": {
        "worked": """
Requirement: retry failed jobs with a pluggable policy. Interface: <code>RetryPolicy.next_delay(attempt: int) -&gt; float | None</code>, where None means stop.
Implementations: <code>NoRetry</code> returns None; <code>ExponentialBackoff(base, cap, max_attempts, rng)</code> returns a random value up to
<code>min(cap, base * 2 ** attempt)</code> until max_attempts. The scheduler holds a policy and never changes when a new policy arrives. Tests pass a seeded
rng and check exact delays.
""",
        "faded": {
            "prompt": """
Design a TTL cache: <code>get(key)</code> and <code>put(key, value, ttl)</code>, where entries expire ttl seconds after put. The interface and an injected clock
are given. Finish the invariants and the test for the exact expiry boundary.
""",
            "solution": """
Invariants: a get never returns an entry whose put time plus ttl is at or before now, and an expired entry never refreshes on get. Boundary test: put with ttl 10
at fake time 0; at 9.999 get returns the value; at 10.000 get returns nothing. Both assertions depend on a clock the test controls.
""",
        },
        "independent": {
            "prompt": """
Design the classes for validating rows of a vendor file before publishing: rules can be added without editing the validator, each rule has a severity, a rule
that crashes must count as a failure, and the file publishes only with no errors and under 1% warnings. Name the classes and their interfaces.
""",
            "model": """
<code>Rule(name, severity, check)</code> where check takes a row and returns a finding or None; <code>RuleSet</code> holds rules, runs each inside a try that
turns an exception into an error finding, and returns a <code>Report</code>. <code>Report.publishable(max_warning_ratio)</code> applies the threshold. New rules are
new Rule objects. A good answer makes crash-means-failure explicit and keeps the threshold outside the rules.
""",
        },
        "transfer": {
            "prompt": """
A smart-home system turns lights on and off by schedules, sensors, and phone commands, and the vendor wants to add new device types each year. Apply this
module's routine to its core classes.
""",
            "model": """
Requirements and non-goals first, then entities: Device behind an interface with on() and off(), Trigger policies for schedules and sensors, a Clock injected
for schedule tests, and a Hub that owns the rule "the last command wins". New device types implement Device without editing the Hub. The domain changed; the
owners, interfaces, and injected clock carried over.
""",
        },
    },
    "labs": ["token-bucket"],
    "quizzes": [
        {
            "q": "Why should a token bucket take its clock as a constructor argument?",
            "options": [
                "So a test can move time by exact amounts and check the refill boundary.",
                "So the bucket can switch time zones, since each strategy trades elsewhere.",
                "So the bucket runs faster, since reading the system clock is very slow.",
            ],
            "correct": 0,
            "explain": "An injected clock makes time an input, so tests are exact and fast, and production can use a monotonic clock. Rate limiting uses elapsed time, not time zones, and reading the clock is cheap.",
        },
        {
            "q": "A bucket holds 50 tokens and refills 20 a second. How many orders pass during a 3-second flood that starts with a full bucket?",
            "options": [
                "110, since 50 pass at once and then 20 a second for 3 seconds.",
                "60, since 20 orders pass per second for each of the 3 seconds.",
                "50, since the bucket empties at once and stays empty afterwards.",
            ],
            "correct": 0,
            "explain": "The burst passes immediately, then refills arrive at the steady rate: 50 + 20 × 3 = 110. Ignoring the burst gives 60, and ignoring the refill gives 50.",
        },
        {
            "q": "Two threads call allow() on one bucket with exactly one token left, and both get True. What went wrong?",
            "options": [
                "The read and the spend of the token were not under one lock.",
                "The bucket refilled between the two calls, so a second token appeared in that moment.",
                "Python's GIL let both threads run at once, so the bucket counted each call twice.",
            ],
            "correct": 0,
            "explain": "Check-then-act across threads races unless one lock covers the read and the write. A refill in that instant is possible but would make the second True correct. The GIL serializes bytecodes; it does not double-count anything.",
        },
        {
            "q": "A shared limiter's store is unreachable during trading. What should an order gateway's limiter do?",
            "options": [
                "Fail closed and reject orders, since unlimited orders are worse than a pause.",
                "Fail open and allow orders, since blocking trading costs the firm real money.",
                "Wait for the store to return, since rate limits must never be bypassed at all.",
            ],
            "correct": 0,
            "explain": "For order flow, the risk of a runaway strategy outweighs a short stop, so failing closed is the usual choice, documented in the interface. Failing open suits low-risk reads. Waiting indefinitely blocks the gateway thread and turns a store outage into a gateway outage.",
        },
        {
            "q": "When is adding an interface in front of a class not worth it?",
            "options": [
                "When only one implementation will ever exist, so it only adds reading time.",
                "When the class has more than three methods, since interfaces work only for small classes.",
                "When the class is tested, since tests replace the need for any separate interfaces.",
            ],
            "correct": 0,
            "explain": "An abstraction earns its cost when it hides a likely change or enables a test double. Method count does not decide it. Tests often depend on interfaces to inject fakes, so testing is a reason to add one, not to skip it.",
        },
    ],
    "build": {
        "goal": "A rate limiter package with an interface, a token bucket, a per-key registry, and exact tests using a fake clock.",
        "steps": [
            "Define a Clock protocol with now(), a FakeClock with advance(seconds), and a RateLimiter protocol with allow(key) -> bool.",
            "Implement TokenBucket(capacity, rate, clock) with refill from elapsed time, and a Registry that creates buckets per key from a config dict.",
            "Write tests: burst then reject, refill of exactly one token after 0.05 s at 20 a second, separate keys do not share tokens, and the 110-order flood.",
            "Add a lock around refill-and-spend and a test where 16 threads race for the last token and exactly one wins.",
        ],
        "check": "every test passes deterministically, including the 16-thread race run 100 times in a row.",
        "stretch": "add a fail-closed wrapper around a fake remote store that raises on demand, and test that allow() returns False while the store is down.",
        "mine": (
            "Pick one class in your own code that reads the clock, a random generator, or the network directly. Refactor it to take that dependency as an "
            "argument, and write one test that was impossible before."
        ),
        "rubric": [
            ("Dependencies are injected", "The bucket never calls the system clock itself."),
            ("Boundaries are tested exactly", "The 0.05-second refill test passes without sleeping."),
            ("Concurrency is safe", "Exactly one of 16 racing threads gets the last token, every run."),
            ("Your refactor enables a new test", "The new test controls the dependency you injected."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a limiter whose tests call time.sleep(0.05) and pass most of the time, which hides the boundary and makes the suite slow.",
        "repair": "if the race test sometimes lets two threads through, check that the lock covers both the refill calculation and the decrement.",
    },
    "glossary": [
        ("Interface", "The small set of methods other code may call, independent of how a class implements them."),
        ("Composition", "Building behaviour by holding other objects, instead of inheriting from a base class."),
        ("Strategy pattern", "Passing a policy object, such as a retry rule, so the behaviour can change without editing the class."),
        ("Dependency injection", "Passing a class the things it depends on, such as a clock or a client, instead of creating them inside."),
        ("Token bucket", "A rate limit that allows bursts up to a capacity and refills at a steady rate."),
        ("Fail closed", "Rejecting requests when a safety check cannot run, instead of allowing them."),
    ],
}

MODULE["deeper"] = [
    ("The token bucket, finished", r"""
Here is the rate limiter from the small case with its clock injected and its one lock covering both refill and spend:

```python
import threading, time
from typing import Protocol

class Clock(Protocol):
    def now(self) -> float: ...

class MonotonicClock:
    def now(self) -> float:
        return time.monotonic()

class TokenBucket:
    # Thread-safe. Fails closed: callers treat False as reject.

    def __init__(self, capacity: float, rate: float, clock: Clock):
        self.capacity, self.rate, self.clock = capacity, rate, clock
        self.tokens, self.last = capacity, clock.now()
        self.lock = threading.Lock()

    def allow(self, cost: float = 1.0) -> bool:
        with self.lock:
            now = self.clock.now()
            self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
            self.last = now
            if self.tokens >= cost:
                self.tokens -= cost
                return True
            return False
```

With a fake clock whose <code>now</code> returns a number the test controls, 60 calls at time 0 let exactly 50 through, and moving the
clock forward 0.05 seconds lets exactly one more through. Compare it with the other common designs. A fixed window counts calls per
calendar second and allows a burst of twice the limit across a boundary. A sliding log stores every timestamp and is exact but uses
memory per call. The token bucket allows a configured burst, uses two numbers per key, and is what most gateways use.
"""),
    ("A small order management system", r"""
A design round often asks for something like an order manager. Start with the entities and who owns what. The <code>Order</code> owns
its state and the rules for moving between states. The <code>OrderManager</code> owns the set of live orders and the flow: validate,
check risk, send, apply reports. A <code>Gateway</code> protocol hides the venue. A list of <code>RiskCheck</code> objects each owns one
rule.

```python
from enum import Enum, auto
from typing import Protocol

class State(Enum):
    NEW = auto(); SENT = auto(); ACKED = auto(); PARTIAL = auto()
    FILLED = auto(); CANCELLED = auto(); REJECTED = auto()

ALLOWED = {
    State.NEW: {State.SENT, State.REJECTED},
    State.SENT: {State.ACKED, State.REJECTED},
    State.ACKED: {State.PARTIAL, State.FILLED, State.CANCELLED},
    State.PARTIAL: {State.PARTIAL, State.FILLED, State.CANCELLED},
}

class RiskCheck(Protocol):
    def check(self, order: "Order", book: "Positions") -> str | None: ...   # reason, or None if fine

class OrderManager:
    def __init__(self, gateway: "Gateway", checks: list[RiskCheck], positions: "Positions"):
        self.gateway, self.checks, self.positions = gateway, checks, positions
        self.orders: dict[str, "Order"] = {}

    def submit(self, order: "Order") -> str | None:
        for c in self.checks:
            if (reason := c.check(order, self.positions)) is not None:
                order.move(State.REJECTED)
                return reason
        self.orders[order.client_id] = order
        order.move(State.SENT)
        self.gateway.send(order)
        return None
```

The <code>ALLOWED</code> table is the state machine in one place, and <code>Order.move</code> raises on any transition not in it. Risk
checks form a chain you can extend without touching <code>OrderManager</code>, such as a max-notional check and a fat-finger price band.
Tests use a fake gateway and fake positions, so every path is a few lines.
"""),
    ("Patterns that come up, in plain terms", r"""
A handful of design patterns cover most of these rounds, and naming them briefly helps the interviewer follow you. A strategy is an
object you pass in to choose behavior, such as a retry policy or a cost model. A chain runs a request through a list of handlers in
order, such as risk checks, stopping at the first rejection. An observer registers callbacks to hear about events, such as strategies
subscribing to book updates for a symbol. A state machine, as above, lists allowed transitions in a table. An adapter wraps a vendor's
client so the rest of your code sees your own interface, which keeps the vendor's quirks in one file.

A registry maps names to implementations, which is how a research platform can let users write <code>ts_delta</code> or
<code>rank</code> by name and look each one up. A command turns a request into an object you can log, queue, and replay, which is the
idea behind the sequenced log in Module 22.

Use the pattern when it solves a problem you have stated, and say which problem. An interviewer marks down a design that has a factory
for every class more than one that has none.
"""),
    ("Designing an expression evaluator", r"""
Research platforms evaluate expressions such as <code>rank(-ts_delta(close, 1))</code>, and "design the evaluator" is a natural
low-level design question for that kind of firm. Parse the text into a tree, then evaluate the tree bottom up on wide matrices of dates
by stocks. Each node type is a small class with one method:

```python
from dataclasses import dataclass
import numpy as np

@dataclass(frozen=True)
class Field:
    name: str
    def eval(self, data): return data[self.name]          # shape (dates, stocks)

@dataclass(frozen=True)
class Neg:
    arg: object
    def eval(self, data): return -self.arg.eval(data)

@dataclass(frozen=True)
class TsDelta:
    arg: object
    days: int
    def eval(self, data):
        x = self.arg.eval(data)
        out = np.full_like(x, np.nan)
        out[self.days:] = x[self.days:] - x[:-self.days]  # only looks backwards
        return out

@dataclass(frozen=True)
class Rank:
    arg: object
    def eval(self, data):
        x = self.arg.eval(data)
        return x.argsort(axis=1).argsort(axis=1) / (x.shape[1] - 1)

expr = Rank(Neg(TsDelta(Field("close"), 1)))
close = np.array([[50.0, 20.0, 10.0], [49.0, 21.0, 10.5]])
print(expr.eval({"close": close})[1])   # [1.  0.  0.5], the Module 01 small case
```

This toy rank does not handle NaN: the first row is all NaN and still gets ranks. A real version leaves NaN as NaN and ranks only the
valid values. Then talk about the parts that make it a platform. Frozen nodes can be hashed, so identical subtrees across thousands of
alphas are computed once and cached. Each operator declares how many past days it reads, so the evaluator can check that no operator
looks forward and can load only the history the tree needs. And the registry of operators makes the language extensible without
changing the evaluator.
"""),
    ("An LRU cache, and what makes it production ready", r"""
"Design an LRU cache" is a classic. The core is a hash map plus an order of use. In Python, <code>OrderedDict</code> gives both:

```python
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity: int):
        self.capacity, self.data = capacity, OrderedDict()

    def get(self, key):
        if key not in self.data:
            return None
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value) -> None:
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)
```

Both operations are O(1). In other languages the same structure is a hash map pointing into a doubly linked list. Then extend it the
way a senior engineer would. Add a lock, or say the cache is per thread. Add a time to live per entry, checked on read, for data that
goes stale. Bound it by bytes instead of entries when values vary in size. Count hits, misses, and evictions so you can tell whether the
capacity is right. And handle many callers missing the same key at once, which would send them all to the slow source: let the first
caller load the value and make the others wait for its result.
"""),
    ("Interfaces that age well", r"""
An interface is easier to grow than to change. Keep it small, with the fewest methods and arguments that do the job, because every
public method is a promise. Take and return value objects, such as a frozen <code>OrderRequest</code>, rather than long argument lists
or dicts, so adding a field does not break callers. Make operations that may be retried idempotent, with a client-chosen id.

Say what each method does on failure in its docstring and its types. <code>allow(key) -&gt; bool</code> that raises when the shared
store is down is a different contract from one that returns False, and callers need to know which they have. Do not leak the
implementation: a limiter whose interface exposes <code>tokens</code> cannot later switch to a sliding window.

When a change is unavoidable, add the new method next to the old one, move callers over, and then delete the old one, instead of
changing it in place. In a design round, a sentence such as "I would version this by adding <code>allow_n</code> rather than changing
<code>allow</code>" shows the interviewer you have maintained code that other teams depend on.
"""),
]

MODULE["interview"] = [
    ("Design a rate limiter that each strategy calls before sending an order.", r"""
Clarify limits per strategy or global, reject or wait, one process or many, and behavior on restart. Interface: <code>allow(key,
cost=1) -&gt; bool</code>. A token bucket per key in a registry, with capacity and rate from configuration, an injected clock, and one
lock around refill and spend. Test with a fake clock at exact boundaries. For several processes, move the state to a shared store with
an atomic script, decide to fail closed if it is unreachable, and keep a local emergency limit so an outage of the store does not stop
all trading or allow unlimited orders.
"""),
    ("Design the classes for an order management system.", r"""
An <code>Order</code> value with an id and a state, a transition table, and a <code>move</code> method that enforces it. An
<code>OrderManager</code> that owns live orders and the submit, cancel, and report flow. A <code>Gateway</code> protocol per venue,
<code>RiskCheck</code> objects in a chain, and a <code>Positions</code> object updated from fills, keyed by execution id to ignore
duplicates. Explain how a cancel that crosses a fill is handled, how you test with fakes, and which parts need locks if reports arrive on
another thread.
"""),
    ("How would you design the evaluator for alpha expressions like rank(-ts_delta(close, 5))?", r"""
Parse into a tree of operator nodes from a registry. Evaluate bottom up on date by stock matrices, so each operator is one vectorized
call. Make nodes immutable and hashable to cache shared subtrees across alphas. Have each operator declare its lookback so the evaluator
loads only the needed history and can reject any operator that reads forward. Handle NaN explicitly in every operator, and test each
operator against a slow loop on random data.
"""),
    ("Inheritance or composition for adding a new retry behavior to a scheduler?", r"""
Composition. Give the scheduler a <code>RetryPolicy</code> with one method, such as <code>next_delay(attempt, error) -&gt; float |
None</code>, and pass in the policy you want. New behavior is a new small class, tested alone, and the scheduler does not change.
Subclassing the scheduler for each policy multiplies classes when a second axis of variation appears, such as a different placement
rule.
"""),
]

MODULE["deeper"].append(("A task scheduler with a heap and an injected clock", r"""
"Design a scheduler that runs jobs at given times and supports cancel" is a common low-level design prompt, and it tests whether you
pick the right structure and keep time out of the logic. A min-heap ordered by run time gives the next job in O(1) and inserts in
O(log n). Cancel by removing the job from a dict and leaving its heap entry to be skipped later, the same lazy deletion used for order
books.

```python
import heapq, itertools
from typing import Callable

class Scheduler:
    def __init__(self, clock: Callable[[], float]):
        self.clock = clock
        self.heap: list[tuple[float, int]] = []
        self.jobs: dict[int, Callable[[], None]] = {}
        self.ids = itertools.count()

    def schedule(self, at: float, fn: Callable[[], None]) -> int:
        job_id = next(self.ids)            # also breaks ties: first in, first run
        self.jobs[job_id] = fn
        heapq.heappush(self.heap, (at, job_id))
        return job_id

    def cancel(self, job_id: int) -> bool:
        return self.jobs.pop(job_id, None) is not None

    def run_due(self) -> int:
        now, ran = self.clock(), 0
        while self.heap and self.heap[0][0] <= now:
            _, job_id = heapq.heappop(self.heap)
            fn = self.jobs.pop(job_id, None)
            if fn is None:
                continue                   # cancelled earlier
            fn()
            ran += 1
        return ran
```

Because the clock is a parameter, a test passes a function that returns a number it controls, sets it to 10, calls
<code>run_due</code>, and checks which jobs ran, with no sleeping. The job id doubles as a tie-breaker, so two jobs at the same time run
in the order they were scheduled, and the heap never compares functions.

Then extend it the way an interviewer will push. A thread that runs the loop waits on a <code>threading.Condition</code> until the next
job's time, and <code>schedule</code> notifies it when a new job is earlier than the current head. A job that raises must not kill the
loop, so catch, log, and continue. A slow job delays every job behind it, so hand jobs to a worker pool and keep the loop for timing
only. Recurring jobs schedule their next run from the planned time, not from when they finished, so they do not drift. And many
cancelled entries can bloat the heap, so rebuild it when dead entries outnumber live ones.
"""))

MODULE["interview"].append(("Design a scheduler that runs jobs at given times and supports cancel. What structures and what tests?", r"""
A min-heap of (run_time, job_id) and a dict from job_id to job. Schedule pushes in O(log n); run_due pops while the head is due; cancel
removes from the dict and the stale heap entry is skipped when popped. Inject the clock so tests set the time instead of sleeping, and
test ordering, ties, cancel before and after due time, and a job that raises. Then cover the threaded version: a condition variable woken
when an earlier job arrives, a worker pool so slow jobs do not delay others, and recurring jobs scheduled from planned time.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('22-sequenced-log-replay',
     'An engine that reads time from its input log replays exactly; one that reads the clock does not.',
     'How does that idea shape the interface of a token bucket rate limiter?',
     'The bucket takes a clock as a constructor argument, or takes <code>now</code> as a parameter to <code>allow</code>, instead of calling <code>time.monotonic()</code> inside. A test can then move time by exact amounts and check the refill boundary, and a replay can feed recorded times and get the same decisions. Use a monotonic clock in production, because wall-clock jumps would refill or starve the bucket.'),
    ('12-python-concurrency',
     'Check-then-act code, such as "if missing, load and store", races between threads.',
     'Where can a check-then-act race hide in an LRU cache class, and how do you close it?',
     "In <code>get</code> followed by <code>put</code> from the caller, and inside <code>put</code>, which checks the size, evicts, and inserts in several steps. Two threads can both miss, both load, and both insert, or evict the same entry twice. Hold one lock around each method's whole update, and for loads use single-flight per key so only one thread computes a missing value."),
]
