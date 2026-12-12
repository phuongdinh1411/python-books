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
