MODULE = {
    "id": "08-testing-money-code",
    "lede": "Catch wrong answers before they reach a trader or a researcher, using slow reference versions, invariants, random inputs, and fixed clocks.",
    "diagram": {
        "alt": "Pipeline: generate random inputs, run the fast and slow versions, compare the outputs, and shrink any failing input to a small case.",
        "figcaption": "Example tests check the cases you thought of. Random inputs compared against a slow, obvious version find the ones you did not.",
        "spec": {
            "archetype": "pipeline",
            "title": "Differential testing in four steps",
            "boxes": [
                {"label": "Random inputs", "sub": "ties, blanks"},
                {"label": "Fast + slow", "sub": "same input to both"},
                {"label": "Compare", "sub": "stop at first mismatch"},
                {"label": "Shrink", "sub": "[3, 3, 1] with k = 2"},
            ],
            "caption": "The failing case becomes a permanent example test once you have fixed the bug.",
        },
    },
    "example": (
        "Suppose your sliding-window maximum passes the three examples from the ticket, so you merge it. A week later a dashboard shows a rolling "
        "high of 1 for a stock that traded at 3 inside the window. A test that compares your function with <code>max(values[i - k + 1 : i + 1])</code> "
        "on 2,000 random lists would have failed in a second on the input [3, 3, 1] with a window of 2."
    ),
    "metaphor": (
        "Testing against a slow version is like checking a fast mental-arithmetic trick with a calculator. You trust the trick only after it agrees "
        "with the calculator on many random sums, including awkward ones with carries and zeros. Once it disagrees once, you have found exactly the "
        "case where the trick breaks."
    ),
    "test": (
        "Change one condition: the function now also reads <code>time.time()</code> to drop ticks older than five seconds. Predict what happens to "
        "your random test when you run it twice, and what you must change in the function so the test gives the same result every run."
    ),
    "grid": [
        ("Why do bugs ship when every test passes?",
         ["Example tests cover only the cases the author imagined.",
          "Bugs live in ties, empties, boundaries, and odd orderings."]),
        ("Compare fast code with an obvious version on many random inputs.",
         ["The slow version is easy to read and so easy to trust.",
          "Any disagreement points at a bug in one of the two."]),
        ("Oracles, invariants, random generators, fixtures, and injected clocks.",
         ["An invariant is a fact that must hold after every step.",
          "An injected clock makes time an input the test controls."]),
        ("For every input x, fast(x) must equal slow(x).",
         ["Write <code>assert fast(x) == slow(x)</code> inside a loop over random x.",
          "Fix the random seed so a failure replays the same way."]),
        ("Rolling max of [3, 3, 1] with a window of 2.",
         ["The right answer is [3, 3] for the two full windows.",
          "Evicting by value instead of index gives [3, 1]."]),
        ("Differential tests fail when both versions share one misunderstanding.",
         ["If both read the spec wrongly, they agree and both are wrong.",
          "So also keep a few hand-written cases taken from the spec."]),
    ],
    "teach_back": (
        "When I write a fast function, I also write the slowest, most obvious version I can, like calling max on every window. Then I throw "
        "thousands of random inputs at both, with ties, empty lists, and negative numbers, and stop at the first one where they disagree. That "
        "input is usually tiny, such as [3, 3, 1] with a window of 2, and it shows the bug at once. I pass clocks and random generators in as "
        "arguments so every run is repeatable. The method misses bugs where the slow version got the spec wrong too, which is why I still keep "
        "a few cases taken straight from the spec."
    ),
    "core": [
        ("Oracles: a slow version you can trust", """
A test oracle is anything that tells you the right answer. For most data code the best oracle is a short, slow implementation written for clarity:
a nested loop, a call to <code>sorted</code>, or <code>fractions.Fraction</code> for money. It does not need to be fast, because it only runs
in tests on small inputs.

The comparison does the work. Generate inputs of size 0 to 50 with a seeded random generator, deliberately include duplicates and extreme values,
run both versions, and stop at the first mismatch. Then shrink: delete elements from the failing input while it still fails, until it is as
small as possible. A three-element failure such as [3, 3, 1] usually shows the cause on sight.
"""),
        ("Invariants and property tests", """
Sometimes there is no slow version, but there is a fact that must always hold. A position must equal the sum of its fills. An order book's best bid
must be below its best ask. Total P&L from your accounting code must equal the cash-flow formula. Write the fact as a function and call it after
every step of a random sequence of operations.

Property-based testing tools such as <code>hypothesis</code> automate this. You state the property, for example "for any list of fills, realized plus
unrealized equals cash flow", and the tool generates inputs and, when one fails, shrinks it for you. So a failure report arrives as the smallest
fill list that breaks the property, often two or three fills long.
"""),
        ("Determinism: make time and randomness inputs", """
A test that reads the wall clock or an unseeded random generator gives different results on different runs, so a failure may never reproduce.
Pass the clock in: <code>def is_stale(quote_ts, now)</code> instead of calling <code>time.time()</code> inside, and pass a
<code>random.Random(seed)</code> instead of using the module-level functions.

This is how you test the boundaries that matter. A quote that is stale "after 5 seconds" needs a test at exactly 5.000 seconds and at 4.999, and you
can only write those if the test chooses <code>now</code>. The same habit lets a trading system replay yesterday's events and get identical output,
which Track 3 builds on.
"""),
    ],
    "small_case": """
Here is a buggy rolling maximum that keeps values, not positions, in its deque:

<pre><code>def window_max_buggy(values, k):
    dq, out = deque(), []
    for i, v in enumerate(values):
        if i >= k and values[i - k] == dq[0]:
            dq.popleft()            # evict by value: wrong when values repeat
        while dq and dq[-1] &lt;= v:
            dq.pop()
        dq.append(v)
        if i >= k - 1:
            out.append(dq[0])
    return out</code></pre>

Run it on [3, 3, 1] with k = 2. At i = 1 the second 3 replaces the first, so the deque is [3]. At i = 2 the code sees that the value leaving the
window, values[0] = 3, equals the front, and evicts it, even though that 3 is the copy from i = 1, still inside the window. The deque becomes
[1], so the output is [3, 1]. The slow version gives [max(3, 3), max(3, 1)] = [3, 3]. Storing indices and evicting when
<code>dq[0] &lt;= i - k</code> fixes it.
""",
    "campus": (
        "A pull request changes how the risk service rounds notional values, and every existing test passes. You add a property test that generates "
        "random fills and checks that the sum of per-fill notional equals the notional of the total position. It fails on two fills of 1 share at "
        "$0.005, because each one now rounds up a cent. The author fixes the rounding before it reaches a portfolio manager's screen."
    ),
    "boundary": (
        "Random comparison works when inputs are cheap to generate and a slow version exists. Concurrency bugs and timing bugs need other tools as well, "
        "such as stress tests with many threads or deterministic simulation, because a random input alone does not control thread scheduling."
    ),
    "trap": """
The tempting belief is that high line coverage means well-tested code. It is tempting because coverage is a number, it goes in dashboards, and 95%
looks reassuring.

The buggy rolling maximum shows why it misleads. A single test with [1, 2, 3] and k = 2 executes every line of that function, so coverage is 100%,
and the test passes. The bug needs a repeated value at the moment it leaves the window, which no line-coverage tool asks about.

The repair is to measure tests by the inputs they explore, not the lines they touch. Add random inputs with repeats, empties, and extremes, compare
against an oracle, and keep every shrunk failure as a named example test.
""",
    "moves": [
        ("write-the-slow-version",
         "Write the slow version first and compare. The oracle for the rolling maximum is one line long, and comparing it with the fast version on 2,000 "
         "random lists finds [3, 3, 1] without anyone having to think of repeated values."),
        ("make-it-deterministic",
         "Make time and randomness inputs. Seed the input generator so a failure replays exactly, and pass <code>now</code> into anything time-based so you "
         "can test the stale boundary at exactly five seconds."),
    ],
    "recall": [
        "What is a test oracle, and what makes a slow version a good one?",
        "Why can a function have 100% line coverage and still be wrong?",
        "Why should <code>is_stale</code> take <code>now</code> as an argument?",
    ],
    "show": (
        "Take a function you wrote that has only example tests. Write a slow version of it, a random input generator that includes edge cases, and a "
        "comparison loop. Run it, and if it finds nothing, try harder inputs until you are convinced it would have found a bug if one existed."
    ),
    "practice": {
        "worked": """
Function under test: <code>merge_intervals</code>, which merges overlapping [start, end) intervals. Oracle: mark every integer point covered by
any interval in a set, then rebuild runs of consecutive points. Generator: 0 to 8 intervals with starts and ends between 0 and 20, including empty
ones like [5, 5). Comparing on 3,000 inputs finds that the fast version returns [5, 5) as an interval of its own, while the oracle drops it,
because an empty interval covers no points. You then decide which rule the spec wants and fix one of them.
""",
        "faded": {
            "prompt": """
Property to test: for any list of fills, a Blotter's total P&L equals <code>-sum(qty * price) + position * mark - fees</code>. Write the generator:
each fill has a signed quantity between -100 and 100 and an integer price between 90 and 110. What edge cases should it include on purpose?
""",
            "solution": """
Include a quantity of 0 if the spec allows it, a fill that exactly closes the position, a fill that flips from long to short, repeated execution ids
to test deduplication, and an empty list of fills. Each of these exercises a different branch of the average-cost logic.
""",
        },
        "independent": {
            "prompt": """
A function returns the top 3 stocks by volume each day, with ties broken by symbol. Write the oracle in one sentence and list three inputs a random
generator must include.
""",
            "model": """
Oracle: sort each day's rows by (-volume, symbol) and take the first three. Inputs: a day with fewer than three stocks, a day where several stocks tie
on volume across the cut, and an empty day. A good answer makes the tie rule part of the oracle so both versions are judged on the same spec.
""",
        },
        "transfer": {
            "prompt": """
You maintain a library that converts timestamps between time zones for a trading calendar. Describe how you would test it without hand-writing
hundreds of cases.
""",
            "model": """
Use Python's <code>zoneinfo</code> as the oracle and generate random UTC instants across many years, including the hours around daylight-saving changes.
Add a property that converting to a zone and back returns the original instant. Keep any failure as an example test. The subject changed from money to
time; the oracle and property ideas did not.
""",
        },
    },
    "quizzes": [
        {
            "q": "A rolling-maximum function passes [1, 2, 3] with k = 2 at 100% line coverage. Why can it still be wrong?",
            "options": [
                "Coverage counts lines run, not inputs tried, so a repeat leaving the window is untested.",
                "Coverage tools skip deque operations, so the eviction line was never measured at all.",
                "Coverage only counts code in the main module, so the helper functions were never run.",
            ],
            "correct": 0,
            "explain": "Line coverage says each line executed at least once. It says nothing about which values went through those lines, and the bug needs a repeated value leaving the window. Coverage tools measure every line, including deque calls and helpers.",
        },
        {
            "q": "Your fast and slow versions agree on 10,000 random inputs. When can both still be wrong?",
            "options": [
                "When both came from one misreading of the spec, so they agree on a wrong answer.",
                "When the random seed was fixed, because a fixed seed makes the inputs too easy to pass.",
                "When the inputs were small, because bugs only appear on lists longer than a thousand items.",
            ],
            "correct": 0,
            "explain": "A differential test checks the two versions against each other, not against the spec. A shared misunderstanding passes. A fixed seed only makes runs repeatable, and most bugs show up on small inputs, which is why shrinking works.",
        },
        {
            "q": "Why pass <code>now</code> into <code>is_stale(quote_ts, now)</code> instead of calling <code>time.time()</code> inside it?",
            "options": [
                "So a test can pick the time and check 5.000 and 4.999 seconds exactly.",
                "So the function runs faster, because a system call to read the clock is expensive.",
                "So the function works in other time zones, because time.time() returns local time.",
            ],
            "correct": 0,
            "explain": "With time as an argument, tests control it and every run is repeatable, so boundary tests become possible. Reading the clock is cheap. time.time() returns seconds since the epoch in UTC, independent of the local zone.",
        },
        {
            "q": "A property test finds that a random list of 37 fills breaks the cash-flow check. What should happen next?",
            "options": [
                "Shrink the list to the smallest failing case and keep it as a named example test.",
                "Rerun with a new seed to see whether the failure was a one-off random fluke.",
                "Widen the tolerance on the check until the 37-fill case passes like the others.",
            ],
            "correct": 0,
            "explain": "A deterministic program fails the same way on the same input, so the failure is real, and a small version shows its cause. Rerunning with a new seed throws the evidence away, and widening the tolerance hides a bug in money code.",
        },
        {
            "q": "There is no slow version of your order book, but you need random testing. What do you check after each random operation?",
            "options": [
                "Invariants such as best bid below best ask, and each order in one level.",
                "That the operation returned without raising, since an exception is the only visible failure.",
                "That the book's size changed by one, since every operation adds or removes a single order.",
            ],
            "correct": 0,
            "explain": "When no oracle exists, invariants act as one: they catch corrupted state after any operation. Many bugs leave the book wrong without an exception. A fill can remove several orders at once, so a size change of one is not a rule.",
        },
    ],
    "build": {
        "goal": "A reusable test harness that compares a fast function with an oracle on seeded random inputs and shrinks the first failure.",
        "steps": [
            "Write compare(fast, slow, generate, n, seed) that runs both on n generated inputs and returns the first input where they disagree.",
            "Write shrink(fails, x) that keeps removing one element of a failing list while it still fails, and returns the smallest version.",
            "Use it on the buggy rolling maximum from this page and print the shrunk input.",
            "Fix the function to store indices, rerun the harness, and add the shrunk input as a permanent example test.",
        ],
        "check": "the harness reports [3, 3, 1] or another three-element repeat for the buggy version, and passes 5,000 inputs for the fixed one with the same seed.",
        "stretch": "rewrite one comparison as a hypothesis property test and compare its shrunk output with your own shrinker's.",
        "mine": (
            "Apply the harness to one function from your own work that has only example tests. Report how many random inputs you ran, whether it found a "
            "bug, and the smallest failing input if it did."
        ),
        "rubric": [
            ("The oracle is obviously correct", "The slow version is a few lines anyone can check by reading."),
            ("Inputs include edge cases", "The generator makes empty, single, repeated, and extreme inputs."),
            ("Failures replay", "The same seed gives the same first failure on every run."),
            ("Failures shrink", "The reported failing input is at most a few elements long."),
        ],
        "threshold": "all four rows pass, and the harness ran on your own function.",
        "weak": "a test file with five hand-picked examples and no generator, which only checks the cases the author already expected.",
        "repair": "if the harness never fails on the buggy version, add repeated values to the generator and check that it can produce lists of length 3.",
    },
    "glossary": [
        ("Test oracle", "Anything that gives the right answer for a test input, often a slow and simple version of the code."),
        ("Differential testing", "Running two implementations on the same inputs and treating any disagreement as a bug."),
        ("Property-based testing", "Stating a rule that must hold for all inputs and letting a tool search for an input that breaks it."),
        ("Shrinking", "Reducing a failing input step by step to the smallest input that still fails."),
        ("Invariant", "A fact about a program's state that must be true after every operation."),
        ("Line coverage", "The share of code lines a test suite runs at least once. It says nothing about which inputs were tried."),
    ],
}

MODULE["deeper"] = [
    ("A property test, line by line", r"""
With <code>hypothesis</code> you describe the inputs and the property, and the library does the generating and the shrinking. Here
is the P&L property from Module 02, written for a blotter that stores prices as integer ticks so the comparison can be exact:

```python
from hypothesis import given, strategies as st

fill = st.tuples(
    st.integers(-1_000, 1_000).filter(lambda q: q != 0),   # signed quantity
    st.integers(1, 100_000),                                # price in ticks
)

@given(st.lists(fill, max_size=50), st.integers(1, 100_000))
def test_total_matches_cash_flow(fills, mark):
    b = Blotter()
    for qty, px in fills:
        b.apply(qty, px)
    cash = -sum(q * p for q, p in fills)
    assert b.total_pnl(mark) == cash + b.position * mark
```

When the test fails, hypothesis reports the smallest input it could find, such as <code>fills=[(1, 1), (-2, 1)]</code>, which points
straight at the flip through zero. It also saves failing inputs in a local database and tries them first on the next run, so a bug you
fixed stays fixed. Pin a case you care about with <code>@example(fills=[(100, 50), (-150, 55)], mark=54)</code>. Keep property tests
fast, well under a second each, so people do not turn them off.
"""),
    ("Tests when nobody knows the answer", r"""
For a new research feature there is often no slow version and no known answer. You can still test how the output must change when
the input changes. This is called metamorphic testing, and it catches many bugs that example tests miss.

Pick changes whose effect you know. Multiply every price by 2, and returns must not change. Reorder the stocks in the input, and each
stock's rank must not change. Add a stock that is missing on every day, and no other stock's demeaned value may move. Shift the last
day's data, and no feature value for an earlier day may change, which is a direct lookahead test.

```python
def test_feature_ignores_future_rows(prices):
    base = feature(prices)
    changed = prices.copy()
    changed.loc[changed.date == changed.date.max(), "close"] *= 1.5
    after = feature(changed)
    earlier = base.date < base.date.max()
    pd.testing.assert_frame_equal(base[earlier], after[earlier])
```

That last test is worth adding to every feature in a research library. It takes a few lines and catches a <code>shift(-1)</code> or a
whole-history normalization the day someone writes it.
"""),
    ("Golden files and regression tests", r"""
A golden file test runs a job on a small fixed input and compares the output with a file checked into the repository. It answers "did
anything change?" for a whole pipeline at once. It suits code with many steps, such as a daily risk report, where writing an assertion
per number is not practical.

Golden files have one failure mode: someone sees a failing comparison, regenerates the file, and commits it without reading the diff.
The test then blesses whatever the code does. Make the diff easy to read so that does not happen. Write sorted CSV or JSON rather than a
binary format, round floats to a stated number of places, and print the first rows that differ. In review, treat a changed golden file
like a changed number in a report: the pull request must say why each value moved.

When you fix a bug found in production, add the input that caused it as a regression test, named after the incident or ticket. Over a
year these tests become a record of every way the system has failed, and they are often the most useful tests you have.
"""),
    ("Fakes, mocks, and where to put the seams", r"""
A mock records calls and checks that your code made them: "assert <code>send_order</code> was called once with qty 100". A fake is a
small working version of a dependency, such as an in-memory order gateway that stores orders in a list and fills them by a simple rule.
Prefer fakes. A test written with a fake checks what happened, for example "the book now holds 100 shares", so it survives a refactor
that changes how the code calls the gateway. Mock-heavy tests break on every refactor and still pass when the behavior is wrong.

```python
class FakeGateway:
    def __init__(self):
        self.orders = []

    def send(self, order) -> str:
        self.orders.append(order)
        return f"ack-{len(self.orders)}"

def test_rebalance_sends_only_the_difference():
    gw = FakeGateway()
    rebalance(current={"AAPL": 100}, target={"AAPL": 150}, gateway=gw)
    assert [(o.symbol, o.qty) for o in gw.orders] == [("AAPL", 50)]
```

That test is only possible because <code>rebalance</code> takes the gateway as a parameter. Code that builds its own network client
inside a function can be tested only by patching, so design the seam first. Module 24 returns to this as dependency injection.
"""),
    ("Flaky tests and how to kill them", r"""
A flaky test passes and fails on the same code. Each flaky test teaches the team to rerun failures, so after a few months nobody
believes a red build. Most flakiness has a short list of causes. One test depends on state left by another, which shows up when the
order changes. A test sleeps for a fixed time and hopes a thread has finished. A test reads the real clock, the real network, or a
shared temporary directory. A test iterates a set of strings, whose order changes between runs because string hashes are randomized.

Find order dependence by running the suite in a random order, for example with the <code>pytest-randomly</code> plugin, and rerun
with the printed seed to reproduce. Replace sleeps with waiting on an event or a condition, with a timeout. Give each test its own
temporary directory through the <code>tmp_path</code> fixture.

When you cannot fix a flaky test today, move it to a quarantine group that runs but does not block merges, and open a ticket with an
owner. A flaky test that stays in the main suite costs every engineer time on every failure.
"""),
    ("Checking that your tests can fail", r"""
A test suite with 95% line coverage can still miss a flipped sign, because coverage says a line ran, not that a test checked its
result. Mutation testing answers the second question. A tool such as <code>mutmut</code> makes small changes to your code, such as
turning <code>&lt;</code> into <code>&lt;=</code> or <code>+</code> into <code>-</code>, runs the tests, and reports each change that
no test caught.

Run it on the code where a wrong answer costs the most: accounting, risk limits, order validation. A surviving mutant in
<code>if qty &lt;= max_qty</code> means no test sends an order at exactly the limit. Write that boundary test and the mutant dies.

Mutation runs are slow, because they run the suite once per change, so run them on a schedule or on a small module rather than on
every commit.
"""),
]

MODULE["interview"] = [
    ("How would you test a function when you do not know the correct output?", r"""
Look for three things. A slow reference version, even a brute force, that you can compare against on small random inputs. Invariants
that must always hold, such as a sum that must be preserved or an output that must be sorted. Metamorphic relations, where you change
the input in a known way and check the predicted change in output, such as scaling prices and seeing returns unchanged. Run them with
seeded random inputs and shrink any failure to the smallest case.
"""),
    ("How would you test a matching engine?", r"""
Write a slow reference engine that keeps orders in plain lists and scans for matches, and compare it with the real engine on random
sequences of add, cancel, and modify with a fixed seed. After every step, check invariants: best bid below best ask, total resting
quantity equals adds minus fills minus cancels, no order filled more than its size, and price-time priority on each level. Add
hand-written cases for partial fills, a cancel of an already filled order, and a market order against an empty side. Because the
engine is deterministic, replaying a recorded day must give identical output.
"""),
    ("A test fails about once in fifty CI runs. How do you approach it?", r"""
Reproduce it first: run it alone in a loop, then with the full suite in random order, recording seeds. Check the usual causes: shared
state between tests, sleeps standing in for synchronization, real clocks or networks, and unordered iteration. Fix the root cause, for
example by injecting the clock or waiting on an event. If it cannot be fixed at once, quarantine it with a named owner so the main
build stays trustworthy.
"""),
    ("When would you choose a mock over a fake?", r"""
When the interaction itself is the behavior you care about and there is no state to inspect, for example checking that an alert is
sent exactly once when a limit is breached, or that a retry stops after three attempts. Otherwise use a fake, because it tests the
outcome and survives refactors. Either way, inject the dependency so the test does not need to patch module internals.
"""),
]

MODULE["deeper"].append(("Testing code that threads share", r"""
A race only shows up when a thread switch lands at the wrong moment. CPython switches threads at a few points, so a stress test can run
for a long time without one landing there. This class loses updates in principle:

```python
import threading

class Position:
    def __init__(self, pause=lambda: None):
        self.qty = 0
        self.lock = threading.Lock()
        self._pause = pause                  # a seam for tests, a no-op in production

    def add_unsafe(self, n: int) -> None:
        current = self.qty
        self._pause()
        self.qty = current + n

    def add(self, n: int) -> None:
        with self.lock:
            self.qty += n
```

Eight threads that each call <code>add_unsafe(1)</code> 20,000 times, started together with a <code>threading.Barrier</code>, still gave the
right total of 160,000 on CPython 3.12 to 3.15 when tested, even with <code>sys.setswitchinterval(1e-6)</code>. With
<code>pause=lambda: time.sleep(0)</code>, which gives up the GIL between the read and the write, 8 threads of 2,000 calls ended at about
2,100 instead of 16,000. The locked <code>add</code> was exact either way.

So a good concurrency test widens the race window on purpose, through a seam like <code>pause</code> or by
patching a call inside the critical section. It starts all threads at the same moment with a barrier, so they overlap, and it checks an
invariant at the end, such as the total, instead of a sequence of events. For logic you can separate from threads, test the logic on
one thread and keep the threaded part thin. Then remove the lock and run the test again: if it still passes, it cannot catch the bug.
"""))

MODULE["interview"].append(("How would you test that a class is thread-safe?", r"""
First find the invariant, such as "the position equals the sum of all fills". Then start many threads together with a barrier, have each
call the methods many times, and check the invariant at the end. Because CPython rarely switches threads inside a short critical section,
widen the window on purpose with a test seam that sleeps or yields between the read and the write, and check that the test fails without
the lock. Run the test under free-threaded Python too if you ship on it, and keep the shared surface small so most logic can be tested
on one thread.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('05-algorithms-under-time',
     'In a 45-minute round you often write a brute-force version before the fast one.',
     'How can you turn that brute-force version into a test inside the round, and what does it cost in time?',
     'Write the brute-force version first, since you need it to understand the problem anyway, and keep it. After the fast version works on the examples, run both on a few hundred small random inputs in a loop and assert they agree. Small values make ties and edge cases common. It takes about three minutes and catches the off-by-one errors that hand-picked examples miss.'),
    ('03-numbers-you-can-trust',
     'Prices and money stored as integers with a stated scale add up exactly.',
     'Design one property test for accounting code that uses exact integer arithmetic, and say why it needs no tolerance.',
     'For any random list of buys and sells in integer ticks, the realized plus unrealized P&L from the accounting code must equal the cash-flow formula exactly, with no tolerance. Because the values are integers, any difference is a bug, not rounding. Another: the sum of per-account positions equals the firm position. Exact arithmetic turns a vague tolerance check into an equality.'),
]
