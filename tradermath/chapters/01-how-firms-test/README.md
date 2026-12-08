# Chapter 1 — How Firms Actually Test Developers

Original teaching material for the topics in Section 1 of the course outline (lessons 1–5). It isn't the course's text. Firms change their processes often, so always trust your invitation email and your recruiter over any guide, this one included.

---

## 1. The online assessment funnel (lesson 1)

> **Senior/lead track: don't skip the coding screen.** Some firms waive the online assessment for experienced hires; others, including WorldQuant per its careers page and candidate reports, put a timed coding round first. Ask the recruiter. Until they confirm there's no screen, read §1–2 in full and keep a daily timed problem in your plan. The senior loop is described in [Chapter 9 §1](../09-production-and-leadership/README.md#1-what-a-seniorlead-loop-looks-like).

### The typical pipeline

```
Application ─► Online assessment ─► Recruiter call ─► Technical phone/video ─► Onsite / superday ─► Offer
  (CV filter)   (auto-graded,         (motivation,      (live coding,           (3–6 rounds:
                 most people cut)      logistics)        1–2 problems)           algos, design,
                                                                                 domain, behavioral)
```

Rough shape at the top of the funnel: of 100 applicants who get an OA, maybe 10–25 reach a human. Treat these numbers as illustrative. The point is that **the OA is the narrowest gate, and nobody reads your code there**. Only the tests do.

### OA formats you'll meet

| Format | What it looks like | What it rewards | How to prepare |
|---|---|---|---|
| Pure coding | 2–4 problems in 60–120 min on HackerRank/CodeSignal/Codility | Correct solutions that meet the complexity bound, fast | Timed LeetCode-medium practice; stdlib fluency |
| Mixed battery | Coding + MCQ on language semantics, OS, networking, probability; sometimes mental-math or "games" | Breadth | Revise CPython semantics, processes vs threads, TCP basics, expected value |
| Domain-flavored coding | "Maintain best bid/ask", "compute VWAP over a window", "parse this message log" | Turning a spec into exact code | Chapters 4 and 7 of this guide |
| Take-home | A small system over days | Engineering quality | Lesson 3 below |

### Tactics during an OA

1. **Read every problem first** (2 min). Do the one you're surest about first. Partial credit is usually per test case.
2. **Read the constraints before you design anything** (Chapter 5, §1). n = 10⁵ means O(n²) will time out.
3. **Write the brute force first when the clock allows.** It often passes the small tests, and it's an oracle you can compare your fast version against.
4. **Know your environment:** Python version, whether numpy is available, how input arrives (function signature vs stdin). For stdin, use `sys.stdin.buffer.read().split()`, because reading line by line with `input()` is slow at 10⁵+ lines.
5. **Don't gold-plate.** No classes or docstrings unless they help you think. Correctness and speed come first.

### Python quirks that cost points

- Recursion limit is ~1000. Deep DFS on 10⁵ nodes needs an iterative version or `sys.setrecursionlimit` (and even then there's a risk of a C-stack crash).
- `list.pop(0)` and `list.insert(0, x)` are O(n). Use `collections.deque`.
- `heapq` is a min-heap only. For a max-heap, push negated keys or tuples.
- String `+=` in a loop can be O(n²). Build a list and `"".join` it.
- `round(2.5) == 2` (banker's rounding). Integer `//` floors toward −∞: `-7 // 2 == -4`.
- Mutable default arguments persist between calls.

---

## 2. What the graders actually check (lesson 2)

An auto-grader is a list of hidden inputs with expected outputs. Some are the examples you saw, most are not. Write down what hidden test writers love to include:

| Category | Examples |
|---|---|
| Empty / minimal | `[]`, one element, a capacity of 1, a window equal to n |
| Boundaries | inclusive vs exclusive endpoints, exactly-at-limit values, `k = 0` |
| Duplicates and ties | equal prices, equal timestamps, "if tied return the smaller id" |
| Signs | negatives, zero, mixed signs (breaks two-pointer tricks) |
| Scale | max n, max values (in Python, think about time rather than overflow) |
| Invalid input | unknown ids, cancelling twice, malformed strings, if the spec defines behavior |
| Output format | list vs tuple, rounding to 2 dp, `None` vs `-1`, sorted order |

**Exercise: translate the spec into tests.** Before coding, list 6–10 cases straight from the statement's wording. Each "if", "unless", "strictly", "at most" and "ties" usually maps to a hidden test.

**Example of a spec trap:** "Parse `PUSH <int>` commands." Is `PUSH +5` valid? Python's `int("+5")` accepts it, and so does `int(" 5 ")`. If the spec's grammar is "optional `-` followed by digits", you have to check that yourself with `re.fullmatch(r"-?[0-9]+", s)`. Note `[0-9]`, not `\d`: on `str` patterns `\d` matches any Unicode digit, so `"٣"` (Arabic-Indic three) passes, and `int("٣")` happily returns 3. And `fullmatch`, not `match` with `$`, because `$` also matches before a trailing newline. **Implement the spec's grammar, not your language's.**

---

## 3. The take-home assignment (lesson 3)

The graders are engineers asking themselves: *would I want this person's code in my codebase?*

### Typical prompts

- Build an order book / matching engine from a message file and print trades and the final book.
- Parse a market data capture, reconstruct top of book, compute per-symbol statistics.
- Compute P&L and positions from a trade file, with corporate actions or FX.
- A small backtester for a given signal.

### A structure that reads well

```
project/
├── README.md            # run it, design, assumptions, trade-offs, what's next
├── pyproject.toml       # pinned deps; one command to run tests
├── src/project/
│   ├── models.py        # dataclasses: Order, Fill, Quote...
│   ├── parser.py        # input -> models, with validation and error reporting
│   ├── engine.py        # the core logic, pure and deterministic
│   └── cli.py           # I/O only
└── tests/
    ├── test_parser.py
    ├── test_engine.py   # unit + randomized vs a naive oracle
    └── data/            # tiny fixture files
```

### README checklist

- **How to run** (one command) and **how to test** (one command).
- **Assumptions**, stated explicitly ("prices are integers in ticks", "an unknown cancel id is logged and skipped").
- **Design**: the core data structures and their complexity, and the main invariant.
- **Trade-offs**: what you chose not to do and why (e.g. single-threaded for determinism).
- **What you'd do next**: performance work, persistence, more order types.

### Common ways to lose points

No tests · tests that only replay the given example · `print` debugging left in · one 400-line function · silently ignoring bad input · floats for prices without comment · over-engineering (plugins, abstract factories) in a 2-day task · not running on a clean machine. Clone your own repo into a temp dir and follow your README literally.

---

## 4. Defending a project you built (lesson 4)

Expect 30–60 minutes of an engineer poking at your take-home or a CV project. Prepare answers to these:

1. **The 2-minute walkthrough:** the problem, the architecture (draw boxes), the core invariant, and what you're proud of.
2. **"Why this data structure?"** Give the alternatives and their complexity. Example: "a heap for the best price with lazy deletion; a sorted map would also give O(log L), and a tick-indexed array would be O(1) if prices are bounded."
3. **"What breaks at 100×?"** Memory (`__slots__`, columnar storage), CPU (profile first: `cProfile`, `py-spy`), I/O (batching), and where you'd parallelize (shard by symbol).
4. **"How do you know it's correct?"** Invariant checks, a naive oracle, randomized comparison, a regression test for each bug you found.
5. **"What would you change?"** Have one honest weakness ready, along with the fix.

Before the call, re-read your own code. The interviewer may have read it more recently than you have.

---

## 5. The extension round (lesson 5)

The interviewer takes your working solution and adds a requirement, live. It tests whether your design separates concerns, and whether you change code safely.

### Typical extensions by base problem

| Base | Extensions |
|---|---|
| LRU cache | TTL expiry; peek at the next victim; capacity in bytes not entries; thread safety |
| Order book | Market/IOC orders; amend; multiple symbols; self-trade prevention; L2 snapshots |
| Rolling statistic | Variable window by time not count; multiple windows; out-of-order data |
| Parser | New message type; checksum; streaming input instead of a file |
| P&L | Fees; FX conversion; FIFO lots instead of average cost; corporate actions |

### Protocol

1. **Clarify** the new semantics with 2–3 questions. (For TTL: "Is the clock passed in or real time? Is an entry expired at exactly `t + ttl`? Does reading an entry refresh its TTL?")
2. **Pin the old behavior:** say "the existing tests still have to pass", and run them.
3. **Find the one place** that should change. If you need to edit five places, say so and refactor first.
4. **Add tests** for the new behavior's boundaries.
5. **State the new complexity.**

The reference for a worked example is `TTLLRUCache` in [`../03-data-structures/ch03_structures.py`](../03-data-structures/ch03_structures.py). The explicit `now` argument is the design choice that makes it testable.

---

## Practice

1. Take three LeetCode mediums. For each, write the hidden test list *before* solving, then compare it with the official tests you fail.
2. Do a 2-hour mini take-home: "read `orders.csv` (add/cancel), output trades and final L2" using Chapter 7's design, with a README following §3. Clone it fresh and run it.
3. Pair with a friend: each of you extends the other's solution with an unseen requirement from the table in §5.
