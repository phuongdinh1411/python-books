MODULE = {
    "id": "09-clean-code-and-review",
    "lede": "Write code a teammate can trust at 3 a.m., and review someone else's pull request by finding the bugs that cost money first.",
    "diagram": {
        "alt": "A severity scale for review findings: silent wrong results highest, then security, concurrency, performance, and style lowest.",
        "figcaption": "Rank review comments by what they can break. A silent wrong number outranks a crash, and a crash outranks a slow loop or a naming nit.",
        "spec": {
            "archetype": "scorecard",
            "title": "How much a review finding can hurt",
            "rows": [
                {"label": "Silent wrong result", "score": 5, "max": 5},
                {"label": "Security hole", "score": 4, "max": 5},
                {"label": "Race or crash", "score": 4, "max": 5},
                {"label": "Slow path", "score": 2, "max": 5},
                {"label": "Naming, style", "score": 1, "max": 5},
            ],
            "caption": "Lead a review with the top rows. Mark style comments as optional so they do not bury the blockers.",
        },
    },
    "example": (
        "Suppose a pull request adds a VWAP helper with <code>def vwap(fills, out={})</code> and a <code>try</code> block that ends in "
        "<code>except Exception: pass</code>. Every test passes, because each test calls the function once with clean data. In production the "
        "shared dict collects fills from every call, and malformed rows vanish without a count, so the VWAP on the dashboard drifts further "
        "from the truth each hour."
    ),
    "metaphor": (
        "A good code review works like a building inspection. The inspector checks the wiring and the gas line before the paint colour, and writes "
        "each problem as what is wrong, what could happen, and what to change. A report that opens with twenty notes about door handles and mentions "
        "the gas leak on page three has failed even if every note is true."
    ),
    "test": (
        "Change one condition: the same VWAP helper runs inside a web service that handles requests on several threads. Predict which finding moves up "
        "in severity, and what new failure the shared default dict causes there."
    ),
    "grid": [
        ("What makes code trustworthy to the next person who reads it?",
         ["They can tell what it promises without running it.",
          "It fails loudly when its inputs break the promise."]),
        ("State the contract in names, types, and checks at the boundary.",
         ["Names carry units, such as <code>price_ticks</code> or <code>latency_us</code>.",
          "Inputs are validated once, where data enters the program."]),
        ("Names, types, small functions, explicit errors, and ranked review comments.",
         ["A dataclass gives data a shape instead of tuple positions.",
          "Each review comment names a failure, a test, and a fix."]),
        ("Rank review findings: wrong results, security, concurrency, speed, style.",
         ["Lead with anything that can corrupt money or positions silently.",
          "Mark style comments as optional so blockers stand out."]),
        ("Review a six-line VWAP helper with four planted bugs.",
         ["The mutable default dict is the blocker.",
          "The silent except is second, the float prices are fourth."]),
        ("Rules about style break when they fight the team's conventions.",
         ["Consistency with the codebase beats a personal preference.",
          "A clean refactor in a hotfix adds risk at the worst time."]),
    ],
    "teach_back": (
        "Clean code tells the reader what it promises. Names carry units, data has a shape through a dataclass, inputs get checked once at the edge, "
        "and errors are raised with a message instead of swallowed. Reviewing someone else's code, I read the whole change, say what it is supposed "
        "to guarantee, and rank what I find by damage: silent wrong numbers first, then security, then races and crashes, then speed, then style. "
        "Each comment says what fails, shows the input that breaks it, and suggests the fix. A shared default dict in a VWAP helper is a blocker; a "
        "variable named <code>s</code> is a footnote. Style rules stop helping when they fight the codebase's own conventions."
    ),
    "core": [
        ("Code that states its contract", """
A reader should know what a function promises before reading its body. Names do much of that work: <code>notional_usd</code>,
<code>latency_us</code>, and <code>qty_lots</code> carry units, and <code>orders_by_id</code> says what maps to what. Type hints and a frozen
dataclass give data a shape, so <code>fill.price_ticks</code> replaces <code>row[2]</code> and a typo fails at once.

Put the checks at the boundary. Validate a vendor row when you parse it, and raise an error that names the bad value: "price -5 in row 812 of
eu_prices.csv". Inside the core, trust the types. A docstring then says the rest in one or two lines, including the edge cases, for example
"returns None for a symbol with zero filled volume".
"""),
        ("Errors that fail loudly", """
A bare <code>except:</code> or <code>except Exception: pass</code> turns every failure into silence, including a renamed column, a network timeout,
and a bug in your own code. The program keeps running with missing data, and the first person to notice is often a trader looking at a wrong number.

Catch only the errors you expect and know how to handle, such as <code>ValueError</code> from parsing one field. Count and log what you skip, with the
row number, and let the caller decide whether too many skips should stop the job. A rule many teams adopt: a load that rejects more than 1% of rows
refuses to publish. So a bad file becomes a page to the on-call engineer instead of a quiet hole in tomorrow's research data.
"""),
        ("Reviewing a pull request by impact", """
Read the whole change once before commenting, and write one sentence on what it should guarantee. Then hunt for the places where it does not, in
order of damage: silent wrong results or lost data, security holes, races and crashes, performance on a hot path, and last, naming and style.

Write every serious comment in four parts: what is wrong, an input that shows it, a test that would catch it, and the fix. "<code>out={}</code> is
shared across calls; calling vwap twice with one fill each returns the average of both; a test that calls it twice catches it; use
<code>out=None</code>." That comment can be acted on in five minutes. Label nits as nits, and ask a question when the intent is unclear instead of
assuming the author meant what you would have done.
"""),
    ],
    "small_case": """
Review this helper and rank what you find.

<pre><code>def vwap(fills, out={}):
    for f in fills:
        try:
            s = f["sym"]
            out.setdefault(s, [0, 0])
            out[s][0] += f["px"] * f["qty"]
            out[s][1] += f["qty"]
        except Exception:
            pass
    return {s: a / b for s, (a, b) in out.items()}</code></pre>

1. Blocker: <code>out={}</code> is created once and shared, so the second call starts with the first call's totals. Call it with one ACME fill
of 100 shares at $100, then with one ACME fill of 100 shares at $110, and the second call returns (10,000 + 11,000) / 200 = $105 instead of $110.
2. Blocker: <code>except Exception: pass</code> drops any malformed fill with no count, so a feed with a renamed field returns an empty result that looks valid.
3. Major: a symbol whose quantities sum to zero, such as a buy and an equal sell, raises <code>ZeroDivisionError</code> in the last line.
4. Major: <code>px</code> as a float makes sums drift; use integer ticks or <code>Decimal</code>.
5. Minor: <code>s</code>, <code>px</code>, and <code>f</code> carry no units or meaning, and there are no type hints.
""",
    "campus": (
        "A teammate opens a pull request that refactors how the order gateway parses execution reports, with 40 files changed. You read the diff once, "
        "note that the new parser treats a missing quantity field as zero instead of rejecting the message, and lead your review with that one comment, "
        "a two-line test that sends a report without a quantity, and the expected error. The style notes go below, marked optional."
    ),
    "boundary": (
        "Ranking by impact assumes the review has time to be thorough. In an incident, a reviewer checks only that a hotfix does what it says and can be "
        "rolled back, and defers everything else to a follow-up change."
    ),
    "trap": """
The tempting habit is to review line by line from the top and comment on whatever you see first. It is tempting because diffs are shown top to
bottom, and style issues are the easiest to spot.

The VWAP helper shows the cost. Reading from the top, the first things you notice are the one-letter names and the missing types, so the first three
comments are about naming, and the shared default dict appears as comment six. The author fixes the names, skims the rest, and merges.

The repair is to read the whole change first, write the one-sentence guarantee, and only then write comments, ordered by the severity scale in the
diagram. Put blockers at the top of the review summary, so nobody can miss them.
""",
    "moves": [
        ("name-the-invariant",
         "Before reviewing, name the invariant the change must keep. For the VWAP helper it is \"each call's result depends only on that call's fills\". "
         "The shared default dict breaks that sentence, and you find it by asking which state survives between calls instead of reading lines in order."),
    ],
    "recall": [
        "Give the five severity levels for review findings, from most to least serious.",
        "What are the four parts of a review comment that can be acted on quickly?",
        "Why is <code>except Exception: pass</code> worse than letting the program crash?",
    ],
    "show": (
        "Take a pull request you reviewed or wrote recently. Rewrite its review as a ranked list, with the one-sentence guarantee at the top and each "
        "serious comment in four parts. Note any finding that the original review missed or buried."
    ),
    "practice": {
        "worked": """
Snippet: <code>def last_price(symbol): return requests.get(URL + symbol).json()["price"]</code>. Guarantee: return a recent price or fail clearly.
Findings: (1) no timeout, so one slow server hangs the caller forever, a reliability blocker; (2) the symbol goes straight into the URL, so a symbol
like "../admin" reaches a different path, a security issue; (3) the price comes back as a float; (4) no check that the response has a recent timestamp,
so a cached old price looks current. Order: 1, 4, 2, 3, because silent stale prices and hangs hurt sooner than the others.
""",
        "faded": {
            "prompt": """
Snippet: a cache with <code>if key not in self.data: self.data[key] = load(key)</code>, called from 16 threads. Two findings are already known: no size
limit, and a mutable value returned to callers. Find the more serious third one and rank all three.
""",
            "solution": """
The check-then-act is a race: two threads can both miss and both call load, which wastes work and, if load has side effects, does them twice. Worse,
callers that mutate the returned value change it for everyone, a silent wrong result. Ranking: shared mutable value first, the race second, the missing
size limit third.
""",
        },
        "independent": {
            "prompt": """
Write a ranked review, in at most five comments, for: <code>def total(rows): return sum(r[1] * r[2] for r in rows if r[3] != "C")</code>, which sums
notional over non-cancelled fills.
""",
            "model": """
(1) Positional fields <code>r[1]</code>, <code>r[2]</code>, <code>r[3]</code> break silently if a column is added; use a dataclass or named fields.
(2) Status "C" is a magic value; a lowercase "c" or a new status slips through as filled. (3) Float arithmetic on money. (4) No docstring saying which
statuses count. A good answer puts the silent field-order break first.
""",
        },
        "transfer": {
            "prompt": """
You review a design document instead of code: a proposal to let researchers write directly to the production feature table "to save time". Apply the
same ranking to your review.
""",
            "model": """
Lead with the silent-wrong-result risk: any researcher's bug or test write lands in the table every backtest reads, and nothing marks it. Next, access
control: who may write and how writes are audited. Then operational load and performance. Style of the document comes last. The artifact changed from
code to a design, and the ranking still holds.
""",
        },
    },
    "quizzes": [
        {
            "q": "In the VWAP helper, why is <code>out={}</code> a blocker and not a style issue?",
            "options": [
                "The dict is shared across calls, so later results silently include earlier fills.",
                "Mutable defaults are slower to create, so every call pays an extra allocation cost.",
                "Python forbids dicts as defaults, so the function fails on its very first call.",
            ],
            "correct": 0,
            "explain": "Defaults are created once, so the second call starts from the first call's totals and returns a wrong VWAP with no error. Creating a default costs nothing per call, since it happens once, and Python allows any object as a default, which is why the bug is easy to write.",
        },
        {
            "q": "What should replace <code>except Exception: pass</code> in a loader?",
            "options": [
                "Catch only expected parse errors, count and log skipped rows, and let the caller enforce a limit.",
                "Catch BaseException instead, so that keyboard interrupts are also silently ignored by the loop.",
                "Remove the try block, so any single bad row stops the whole load and nothing gets published.",
            ],
            "correct": 0,
            "explain": "Narrow handling keeps real bugs visible while letting the job skip known bad rows on record, and a skip limit decides when to stop. Catching BaseException makes shutdown impossible. Failing on one bad row is safer than silence but often too strict for vendor files with known junk rows.",
        },
        {
            "q": "A reviewer's first three comments are about variable names, and comment six is a race condition. What went wrong?",
            "options": [
                "The comments follow the diff's order instead of severity, so the blocker gets buried.",
                "The names were more important, since unclear names are the main cause of race bugs.",
                "The reviewer was right to start small, since authors ignore reviews that open harshly.",
            ],
            "correct": 0,
            "explain": "Comments should be ordered by what they can break, with blockers at the top. Clear names help readers but do not cause races. Tone matters, and a polite review can still open with the most serious finding.",
        },
        {
            "q": "Which review comment can the author act on fastest?",
            "options": [
                "\"Calling vwap twice returns mixed totals; a two-call test shows it; default out to None.\"",
                "\"This function feels fragile and could probably be written in a cleaner, safer way.\"",
                "\"Please add more tests here, because I am not fully sure this logic is correct yet.\"",
            ],
            "correct": 0,
            "explain": "The first comment names the failure, the input that shows it, a test, and the fix. The other two state a worry without evidence, so the author must guess what you mean and may fix the wrong thing.",
        },
        {
            "q": "Why validate vendor data once at the parser instead of checking it in every function that uses it?",
            "options": [
                "One check at the edge means the core can trust its types and errors point at the bad row.",
                "Checks inside the core run too slowly, so they must be removed before code goes to production.",
                "Vendors require checks at the parser, so the firm's contract forbids validating anywhere else.",
            ],
            "correct": 0,
            "explain": "Validating at the boundary gives one clear error with the row and value, and keeps the core simple. Repeated checks are not banned for speed; they just spread error handling everywhere. Vendor contracts do not dictate where you validate.",
        },
    ],
    "build": {
        "goal": "A fixed VWAP helper with tests, plus a written review of the original that ranks every finding.",
        "steps": [
            "Write the review of the original helper: one-sentence guarantee, then findings ranked by severity, each in four parts.",
            "Rewrite the helper with a Fill dataclass, integer price ticks, a fresh dict per call, and narrow error handling that counts skipped rows.",
            "Write a test for each finding that fails on the original and passes on your version, including the two-call test.",
            "Decide and document what the helper returns for a symbol whose quantities sum to zero.",
        ],
        "check": "each finding has a test that fails on the original and passes on the fix, and your review lists blockers before anything else.",
        "stretch": "add a parameter max_skip_ratio and make the helper raise when more than that share of fills was malformed.",
        "mine": (
            "Ask a colleague for a pull request of theirs to review, or pick a public open-source one. Write a ranked review in the four-part format and "
            "note how long it took. Ask whether the top comment was the one they most needed."
        ),
        "rubric": [
            ("Blockers come first", "The shared default and the silent except lead the review."),
            ("Every serious comment has four parts", "Each states the problem, an input, a test, and a fix."),
            ("Each fix has a failing test", "Every finding is backed by a test that fails on the original."),
            ("The zero-volume case is decided", "The docstring states the behaviour and a test checks it."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a review that lists ten issues in the order they appear, with no ranking and no tests, so the author fixes names and merges the bug.",
        "repair": "if a finding lacks a failing test, write the smallest input that triggers it by hand, run it on the original, and keep it as the test.",
    },
    "glossary": [
        ("Contract", "What a function promises about its inputs, outputs, and errors."),
        ("Boundary validation", "Checking data once where it enters a program, so the rest of the code can trust it."),
        ("Mutable default argument", "A default value such as [] or {} that is created once and shared by every call."),
        ("Blocker", "A review finding serious enough that the change must not merge until it is fixed."),
        ("Nit", "A small, optional review comment, usually about style or naming."),
        ("Dataclass", "A Python class generated from field declarations, giving data a named shape."),
    ],
}

MODULE["deeper"] = [
    ("Types that carry units", r"""
Many money bugs mix two integers that mean different things: ticks and shares, cents and basis points, microseconds and nanoseconds.
Python sees them all as <code>int</code>. <code>typing.NewType</code> gives each one a name that a type checker such as mypy or
pyright tracks, at no cost when the code runs:

```python
from typing import NewType
from enum import Enum

Ticks = NewType("Ticks", int)
Shares = NewType("Shares", int)

class Side(Enum):
    BUY = 1
    SELL = -1

def notional(px: Ticks, qty: Shares) -> int:
    return px * qty

notional(Shares(100), Ticks(18_744))   # mypy: argument 1 has type "Shares", expected "Ticks"
```

An <code>Enum</code> for the side replaces strings such as <code>"B"</code>, <code>"buy"</code>, and <code>"BUY"</code>, each of which
some vendor will send one day. Run the type checker in CI on the packages that handle money, and treat its errors like test failures.
The checker catches swapped units before any test runs, and you still need tests for the logic itself.
"""),
    ("Make wrong states impossible to build", r"""
A record that can exist in a broken state will, sooner or later. Check the rules once, when the object is created, and freeze it so it
cannot drift afterwards:

```python
from dataclasses import dataclass

@dataclass(frozen=True, slots=True)
class Fill:
    exec_id: str
    qty: Shares
    px: Ticks

    def __post_init__(self):
        if self.qty == 0:
            raise ValueError(f"fill {self.exec_id} has zero quantity")
        if self.px <= 0:
            raise ValueError(f"fill {self.exec_id} has price {self.px}")
```

Every function that receives a <code>Fill</code> can now skip those checks. The same idea applies to state machines. An order moves
from new to acknowledged to partly filled to filled or cancelled. Write the allowed transitions as a table and make the only way to
change state a method that checks the table. A cancel that arrives after a fill then becomes a handled case with a clear error,
instead of an order that shows as both filled and cancelled.
"""),
    ("Shapes of functions that stay readable", r"""
Keep the calculation separate from the input and output. A function that reads a file, computes positions, and writes to a database
can only be tested with a file and a database. Split it into a pure core, <code>positions(fills) -> dict</code>, and a thin shell that
reads, calls the core, and writes. The core gets fast tests with plain values, and the shell gets a few integration tests.

Avoid boolean flags that switch behavior, such as <code>load(path, True, False)</code>. The reader cannot tell what the flags mean,
and each one doubles the paths to test. Use two functions, or keyword-only arguments that force the caller to write the name:

```python
def load(path: str, *, validate: bool = True, allow_partial: bool = False):
    ...

load("fills.csv", allow_partial=True)   # the call says what it does
```

Function length matters less than how many ideas a reader must keep in mind at once. A 40-line function that reads top to bottom is
easier than eight 5-line functions that call each other in a loop.
"""),
    ("Designing errors for callers", r"""
A library should raise exceptions its callers can tell apart. Give it a small hierarchy with one base class, so a caller can catch
everything from the library or one specific case:

```python
class FeedError(Exception): ...
class FeedGap(FeedError): ...          # missing sequence numbers
class FeedStale(FeedError): ...        # no data for too long

try:
    msg = feed.next()
except FeedGap as e:
    request_replay(e.first_missing, e.last_missing)
except FeedError:
    raise                              # anything else: let it fail loudly
```

When you catch one error and raise another, chain them with <code>raise NewError(...) from e</code>, so the traceback shows both. Put
context into the message and the log record: the file, the row, the symbol, the value. "invalid price" costs the on-call engineer
twenty minutes; "price -5 for ACME in row 812 of eu_prices_2024-06-03.csv" costs one.

Retries belong in the code that knows whether a retry is safe, which is usually the caller. A low-level function that retries on its own
hides failures and can multiply load during an outage, which Module 17 covers in detail.
"""),
    ("Writing a pull request people can review", r"""
Reviewers find most problems in small changes and skim large ones. Many teams aim for a few hundred changed lines at most. Split a big
change into a stack: first a refactor that changes no behavior, then the new feature, then the cleanup. Each step can be reviewed and
reverted on its own.

The description does half the reviewer's work. Say what changed and why, how you tested it, what could go wrong, and how to roll it
back. For a change to a money path, include one before-and-after number, such as "VWAP for ACME on 2024-06-03 is unchanged at
$187.4412". Point the reviewer at the one file that holds the real logic, so they spend their attention there.

As a reviewer, read the tests first. They tell you what the author thinks the code does. Then read the code and look for the cases the
tests do not cover. Reply within a working day, because a review that waits a week costs more in context switching than it saves.
"""),
    ("Changing old code safely", r"""
Before you change code nobody understands, pin down what it does now. A characterization test runs the old code on a range of inputs
and records the outputs, bugs included. You then refactor until the code is clear, with the tests proving nothing moved. Only after
that do you fix the bug, in a separate commit whose test diff shows exactly which output changed.

For a large replacement, such as a new P&L engine, run the old and new versions side by side on live inputs and compare their outputs
without letting the new one affect anything. This is often called shadow mode. Switch traffic over gradually behind a flag once the
comparison has been clean for long enough to cover month end, holidays, and corporate actions. Keep the flag for a while after the
switch, so a rollback is a configuration change and not a deploy at 3 a.m.
"""),
]

MODULE["interview"] = [
    ("How do you rank comments when you review a large pull request?", r"""
By damage. First anything that gives a wrong answer silently or loses data. Then security issues, then crashes and races, then
performance on a hot path, then readability and naming. Write the serious ones with the failing input, a test that would catch it,
and a suggested fix. Mark nits as optional. If the pull request is too big to review well, say so and ask for it to be split,
because a rushed approval is worse than a delay.
"""),
    ("A senior colleague pushes back hard on your review comment. What do you do?", r"""
Restate their point to check you understood it, then bring evidence: a failing input, a benchmark, or a precedent in the codebase.
If it is a taste question, let it go and say so. If it is a correctness or safety question, keep it blocking and suggest a quick call,
since written threads escalate. If you still disagree, agree on a test or a small experiment that would settle it, or ask the code owner
to decide, and record the decision in the pull request.
"""),
    ("When do you raise an exception and when do you return an error value?", r"""
Raise when the caller cannot reasonably continue without handling the case, or when the error is rare and should not be ignored, such
as a malformed file. Return a value, such as <code>None</code> or a result object, when the outcome is an expected part of normal flow,
such as "no quote yet for this symbol", and make the type say so with <code>Optional</code>. Never swallow an exception without
counting and logging it, and let batch jobs refuse to publish when the error count passes a threshold.
"""),
    ("How would you refactor a 2,000-line function that computes daily P&L?", r"""
Start with characterization tests on a set of recorded days, including edge cases such as splits and month ends, so you can prove the
output does not change. Then extract pure pieces one at a time behind the same interface, running the tests after each step. Keep
behavior changes in separate commits. Before switching production, run old and new side by side on live inputs and compare. Plan for
it to take several small pull requests rather than one large one.
"""),
]

MODULE["deeper"].append(("Log lines that answer the next question", r"""
Someone reads your log at 3 a.m. with one question: what happened to this order, this file, or this job? A log line helps if it can be
found by the id they have and if it says what was tried and what came back. Write one event per line, with fields a tool can filter:

```python
import json, logging

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        event = {"ts": self.formatTime(record), "level": record.levelname,
                 "logger": record.name, "msg": record.getMessage()}
        event.update(getattr(record, "fields", {}))
        if record.exc_info:
            event["error"] = self.formatException(record.exc_info)
        return json.dumps(event)

log = logging.getLogger("oms")
log.warning("order rejected", extra={"fields": {
    "client_order_id": "S7-20240301-0042", "strategy": "S7", "symbol": "AAPL",
    "reason": "price_band", "limit_cents": 19500, "band_high_cents": 19210, "attempt": 1}})
```

That line names the order by the id the trader has, gives the reason as a stable code you can count, and includes both numbers that
made the check fail, so nobody has to rerun the job to see them. The message stays the same for every rejection, which lets you
search and graph it.

Log an error once, where it is handled. Code that logs and re-raises at every layer prints the same failure five times, and the reader
cannot tell whether five things broke. Use levels for what someone must do: ERROR when a person must act, WARNING for something handled
but worth counting, INFO for normal milestones such as "loaded 4,812 rows from vendor file X". Never log secrets, full account numbers,
or whole payloads by default. And put the run id or request id on every line, so one search finds the whole story.
"""))

MODULE["interview"].append(("What would you put in the log line for a failed order submission?", r"""
A stable event name, the ids someone will search by (client order id, strategy, symbol, and the request or run id), the attempt number,
the stage that failed, a reason code from a fixed list, and the values that caused it, such as the limit price and the band. Write it as
structured fields, such as JSON, so it can be filtered and counted, and log it once where the error is handled. Leave out credentials and
full payloads, and set the level by whether a person must act now.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('03-numbers-you-can-trust',
     'Floats store most decimals inexactly, so sums of 0.1 drift and equality checks fail.',
     'You review a pull request that stores quantities as floats and checks <code>position == 0</code> to close positions. How do you rank the comment, and how do you word it?',
     'It is a blocker, because it gives wrong answers on real data, so it goes first. A strong comment states the failure, shows the evidence, and offers the fix: "Three fills of 0.1 and a sell of 0.3 leave 5.55e-17, so this position never closes; a two-line test shows it. Store quantities as integer units with a stated scale." Style comments wait until after the blockers.'),
    ('08-testing-money-code',
     'A test is only useful if it can fail; tests written with the code can share its mistake.',
     'Beyond "do the tests pass", what should you check in the tests of a pull request?',
     'Whether each test can fail: does it assert a specific value that came from outside the code, such as a hand calculation or an oracle, or does it compare the code with itself? Check the edge cases the spec names, such as an empty input or a tie, and whether time and randomness are injected. A reviewer can mutate one line mentally and ask which test would catch it.'),
]
