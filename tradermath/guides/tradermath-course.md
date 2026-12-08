# Programming for Quantitative Developers — Course Exploration
> Source: https://www.tradermath.org/courses/programming-for-quantitative-developers

## Findings

### Access model
- **33 lesson titles** observed in the public course index.
- **2 lessons marked as free previews** in the index:
  - *The Online Assessment Funnel*
  - *What the Graders Actually Check*
- Other lessons were subscription-gated when explored. Only lesson 1 was established as read in the recorded exploration; lesson 2's availability does not establish that its text was read.
- A limited GitHub search found no relevant mirror; this is not proof that no mirror exists.
- [`../archive/tradermath-reconstructed.md`](../archive/tradermath-reconstructed.md) is an **independent SWE-first learning guide**, not recovered course text. Its exercises and implementation choices are local teaching material.
- Lesson 2 is a free preview but its text has not been read into this repo yet.
- https://www.tradermath.org/coding also links a second course, **Systems Programming for Trading** (27 lessons, advanced C++: object layout and ownership, concurrency from primitives, compile-time programming, reading broken code). It is outside this Python-only path and not covered here.
- Coding-problem statements, including all 34 free Python ones, are in [`../practice/README.md`](../practice/README.md).

---

## Full Course Structure

### Section 1 — How Firms Actually Test Developers
> The dev-track funnel at top trading firms: what the assessment is and what it grades, then the take-home, the project deep dive and the extension round.

| # | Lesson | Free? |
|---|---|---|
| 1 | The Online Assessment Funnel | ✅ Free preview |
| 2 | What the Graders Actually Check | ✅ Free preview |
| 3 | The Take-Home Assignment | 🔒 |
| 4 | Defending a Project You Built | 🔒 |
| 5 | The Extension Round | 🔒 |

### Section 2 — Warm-Up: Code That Gets Read
> Getting to a correct solution fast, in code that survives being read by the person who sets the next round.

| # | Lesson | Free? |
|---|---|---|
| 6 | Writing Code Someone Else Will Read | 🔒 |
| 7 | The Shape of a Good Solution | 🔒 |

### Section 3 — Data Structures You Implement, Not Import
> Buffers, hash maps, heaps and caches built by hand, because that is how they are asked.

| # | Lesson | Free? |
|---|---|---|
| 8 | Arrays, Nodes and the Cost of a Pointer | 🔒 |
| 9 | Hash Maps From the Inside | 🔒 |
| 10 | Heaps and Priority Queues | 🔒 |
| 11 | Caches: LRU, LFU, and What They Are Really Testing | 🔒 |

### Section 4 — Parsing and Data Hygiene
> Message streams, feeds with gaps and duplicates, and logs that have to be replayed in the right order.

| # | Lesson | Free? |
|---|---|---|
| 12 | Parsing a Message Stream | 🔒 |
| 13 | Cleaning a Feed You Did Not Write | 🔒 |
| 14 | Replaying a Log in Order | 🔒 |

### Section 5 — Algorithms Under a Complexity Bound
> Reading the constraints for the intended complexity, then hitting it: windows, sweeps, graphs, trees and dynamic programming.

| # | Lesson | Free? |
|---|---|---|
| 15 | Reading the Constraints | 🔒 |
| 16 | Windows, Prefixes and Monotonic Stacks | 🔒 |
| 17 | Intervals and Sweep Lines | 🔒 |
| 18 | Graphs, Trees and Search | 🔒 |
| 19 | Dynamic Programming: The State You Carry | 🔒 |
| 20 | Talking Through Complexity in a Live Round | 🔒 |

### Section 6 — Quant Python That Survives Review
> Vectorised code, time-series alignment, blotters, Monte Carlo and numerical care, then CPython internals, threads, asyncio and streaming statistics.

| # | Lesson | Free? |
|---|---|---|
| 21 | Vectorising Without Losing the Plot | 🔒 |
| 22 | Time Series Alignment and Lookahead | 🔒 |
| 23 | A Trade Blotter, End to End | 🔒 |
| 24 | Monte Carlo That Converges | 🔒 |
| 25 | Numbers That Do Not Lie | 🔒 |
| 26 | What CPython Does With Your Objects | 🔒 |
| 27 | Threads, Processes and the GIL | 🔒 |
| 28 | asyncio and the Event Loop | 🔒 |
| 29 | Streaming Statistics in Constant Time | 🔒 |

### Section 7 — Order Books and Matching
> The signature domain problem: price-time priority, cancels and amends, and the objects around the book.

| # | Lesson | Free? |
|---|---|---|
| 30 | What an Order Book Really Is | 🔒 |
| 31 | Price-Time Priority in Code | 🔒 |
| 32 | Cancels, Amends and the State Machine | 🔒 |
| 33 | Designing the Objects: an OMS and an Auction | 🔒 |

---

## Free Preview Content Summary

### Lesson 1 — The Online Assessment Funnel

The following is an earlier paraphrase of the first preview, not verbatim text or independently verified hiring statistics. Firm processes vary; check your actual invitation.

**Illustrative interview pipeline:**
1. **Online assessment** — auto-graded, timed, no human, most candidates eliminated here
2. **Recruiter screen** — background, motivation, light technical
3. **Live coding** — shared editor (CoderPad), engineer watching
4. **Onsite** — 3–5 rounds: algorithms, design, systems (memory/cache/concurrency at C++ shops)

**Examples of assessment platforms:** HackerRank, Codility, CodeSignal. No market-share claim is established by the saved evidence.

**Three formats:**
| Format | Shape | What it rewards |
|---|---|---|
| Pure coding | 2–4 problems, 60–120 min | Speed to a correct, in-bound solution |
| Mixed battery | Coding + multiple choice + games | Breadth: language semantics, OS, probability |
| Take-home | 1 problem, evening to a few days | Structure, tests, readable code |

**Language gotchas:**
- Some assessments exclude Python outright
- Some are C++ only
- Always check the assessment invitation for the language list before scheduling

**Key takeaway:** The first filter is a machine, the last is a person who changes requirements while you watch. Preparing for one does not prepare for the other.

---

## GitHub Search Result

**No relevant repository found.** Searches for:
- `tradermath programming quantitative developers`
- `programming-for-quantitative-developers`
- `tradermath course`

...returned no relevant matches in that search. Premium lesson statements were not obtained, and the local guide makes no claim to reproduce them.

---

## What You Can Access for Free

| Resource | URL |
|---|---|
| Course index (all 33 lesson titles + descriptions) | https://www.tradermath.org/courses/programming-for-quantitative-developers |
| Lesson 1 full text | https://www.tradermath.org/courses/programming-for-quantitative-developers/the-online-assessment-funnel |
| Lesson 2 full text | https://www.tradermath.org/courses/programming-for-quantitative-developers/what-the-graders-actually-check |
