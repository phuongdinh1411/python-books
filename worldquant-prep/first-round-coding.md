# First-Round Coding — Assessment and Live-Coding Track

[Guide index](README.md) · [Tested reference solutions](week-05-coding.md) · [Deep exercises](coding-exercises.md) · [Rapid-fire fundamentals](rapid-fire-fundamentals.md) · [Practice log](interview-practice.md#progress-tracker)

Candidate reports put coding first: an online assessment, a 45-minute live round, or both. If that round fails, nobody evaluates your architecture or leadership. This track adds the breadth and timed practice that the fourteen deep exercises alone cannot give.

## In 60 seconds

- **Coding is the first filter.** Plan for a timed online test with hidden test cases and a 45-minute live round in a shared editor, then confirm the actual format with the recruiter.
- **Breadth and depth are separate jobs:** about 10 timed *pattern reps* a week (75 core problems over eight weeks) plus about 2 *deep exercises* a week with a contract, an oracle, and a write-up.
- **Read the constraints first.** The input size tells you the target complexity before you choose an algorithm.
- **Hard problems from the start, a hard target from Week 3:** the core rows already include a few hards in Weeks 1–2 (42, 76, 23); from Week 3 add stretch-column hards each week, because the reported online test uses hard problems and mediums alone are not enough.
- **Every failure becomes a re-solve:** a problem you needed help with is solved again from scratch after 3 and 10 days.
- **Expect domain-flavoured live prompts:** order books, VWAP over out-of-order trades, rate limiters, and caches all have tested reference solutions in [Week 5](week-05-coding.md).

**Do not confuse**

| Pair | Difference |
|---|---|
| Solving a problem vs passing a round | Correct code eventually vs correct, tested, and explained within the time limit |
| Recognizing a pattern vs remembering a solution | A signal you can turn into a technique vs code that breaks under the first variation |
| Pattern reps vs deep exercises | Timed breadth, about 10 a week vs contract + oracle + write-up, about 2 a week |
| Average vs worst-case complexity | Typical behaviour vs what hidden worst-case tests will measure |

**Priority:** Must — Sections 1–5 · Should — 6, 7 · Later — the stretch column once the core is fluent

> **Say this in the interview:** "Let me confirm the input size and edge cases first: with n up to 10⁵ I am aiming for O(n log n), and I will test the empty and duplicate cases before I optimize."

## 1. What the first round is reported to look like

These are public candidate reports, not an official rubric; formats change by office, team, and hiring cycle. Ask the recruiter for the platform, duration, language, and whether external libraries are allowed.

| Format | What has been reported | What it rewards | How to simulate it |
|---|---|---|---|
| Self-paced assessment | WorldQuant's [careers page](https://www.worldquant.com/careers/) lists a role-dependent "quantitative, technical or coding assessment" after the application | Correctness on hidden tests and performance | Section 7: two unseen problems in 90–120 minutes |
| Online algorithm test | One [aggregated guide](https://quantvault.org/worldquant-interview-guide.html) reports two hard algorithm problems plus CS-concept multiple-choice questions for software tracks | Hard-problem fluency, efficient Python, CS basics | Stretch-column hards plus the [rapid-fire deck](rapid-fire-fundamentals.md) |
| Live coding, 45 minutes | [Candidate reports](https://www.glassdoor.com/Interview/WorldQuant-Software-Engineer-Interview-Questions-EI_IE309841.0,10_KO11,28.htm) describe a first technical round on CoderPad; one [report](https://www.jointaro.com/interviews/companies/worldquant/experiences/ai-software-developer-budapest-hungary-september-15-2026-no-offer-positive-00233d89/), for an AI Software Developer role rather than a software-engineer role, describes building a limit order book in Python | Clear contract, working code, tests, communication | The [Week 5 routine](week-05-coding.md#1-the-35-minute-coding-routine) with the [order book](week-05-coding.md#9-limit-order-book-price-time-priority) and other domain prompts |

## 2. Weekly cadence at 20 hours

Coding takes 8 of the 20 weekly hours in the [schedule](README.md#make-the-schedule-realistic): 6 for pattern reps (about 10 problems) and 2 for deep exercises (about 2). The [rapid-fire fundamentals](rapid-fire-fundamentals.md) are a separate 1.5 hours, done as 10–15 minutes a day. In weeks with simulations, the simulations replace pattern reps rather than adding to them, and they also use the 1-hour simulation slot.

Budget about 25 minutes per medium on average (the 25-minute timer is a cap, and the log entry is included) and 45 minutes per hard. On that estimate each week below fits its 6 hours, or 7 with the simulation slot. If a week runs over, move its last core problem into the next week's re-solve time rather than cutting a simulation.

For every pattern rep:

1. Set a timer: 25 minutes for a medium, 40 for a hard.
2. Spend 3–5 minutes restating the problem, working one example by hand, and reading the constraints (Section 3).
3. If you have no invariant at the halfway mark, take one hint, not the solution. At the time limit, read the solution, close it, and re-implement it from memory.
4. Test empty/singleton input, duplicates, negatives, extremes, and the worst-case size before you submit.
5. Log the pattern signal, the mistake, and the complexity. Anything not solved cleanly is re-solved from scratch after 3 days and again after 10; a re-solve counts as a rep.

## 3. Read the constraints before choosing an algorithm

CPython runs very roughly 10⁷ simple operations per second, so treat this as a starting heuristic, not a guarantee.

| Largest input size | Usually feasible in Python | Typical technique |
|---|---|---|
| n ≤ 10 | O(n!·n) | Permutations, brute force |
| n ≤ 20 | O(2ⁿ·n) | Subsets, bitmask DP, backtracking |
| n ≤ 200 | O(n³) | Interval DP, Floyd–Warshall (about 500 only with vectorized or very tight inner loops) |
| n ≤ 5,000 | O(n²) | Pairwise DP, two nested loops |
| n ≤ 10⁶ | O(n log n) or O(n) | Sorting, heaps, two pointers, prefix sums, hashing |
| Values up to 10¹⁸ | O(log n) or O(1) per query | Binary search on the answer, math, fast exponentiation |

## 4. The core 75 and the stretch set

Numbers are LeetCode problem IDs; search by number. **(H)** marks a hard problem. Finish each row's core problems in order; take stretch problems once the row feels fluent, and use them for the weekly hard target.

| # | Pattern | Core | Stretch | Recognize it when |
|---|---|---|---|---|
| 1 | Hashing and counting | 1, 49, 128, 347, 560 | 41 (H) | You need "have I seen this?" or counts in O(1); prefix-sum differences find subarrays |
| 2 | Two pointers | 15, 11, 42 (H) | 167 | Sorted input, pair/triple constraints, or shrinking from both ends |
| 3 | Sliding window | 3, 424, 76 (H) | 567, 239 (H), 480 (H) | Longest/shortest contiguous range whose validity changes monotonically |
| 4 | Stack and monotonic stack | 20, 155, 739 | 901, 84 (H), 150 | Plain stack: matching (20), extra state per entry (155), expression evaluation (150). Monotonic stack: next greater/smaller element, spans, histogram areas (739, 901, 84) |
| 5 | Binary search and search on the answer | 33, 153, 875, 1011, 981 | 410 (H), 4 (H) | Sorted or rotated data, or "minimize the maximum" with a monotone feasibility check; 981 is an as-of lookup by timestamp |
| 6 | Linked lists | 206, 141, 146, 23 (H) | 21, 138 | Pointer rewiring; an O(1) LRU needs a hash map plus a doubly linked list |
| 7 | Trees | 102, 98, 236, 105 | 104, 230, 124 (H), 297 (H) | Recursion that returns height, bounds, or a found node |
| 8 | Tries | 208, 211 | 212 (H) | Many prefix queries over one word set |
| 9 | Heaps | 215, 295 (H), 621 | 973, 355, 502 (H) | Top-k, streaming order statistics, earliest-deadline scheduling |
| 10 | Intervals and sweep line | 56, 57, 435, 1094, 986 | 2402 (H), 218 (H) | Start/end events, overlaps, capacity over time |
| 11 | Graph traversal | 200, 994 | 133, 417, 127 (H) | Reachability on grids or graphs; BFS for fewest steps; multi-source BFS |
| 12 | Topological sort and DAG DP | 207, 210, 329 (H) | — | Prerequisites, cycle detection, longest path in a DAG |
| 13 | Union-find and MST | 547, 684, 721, 399 | 1584 | Merging identities or dynamic connectivity; 721 is entity resolution; 399 is exchange-rate conversion, solved with weighted union-find or a DFS/BFS that multiplies edge ratios (any path gives the same answer, so it is not a shortest-path problem) |
| 14 | Shortest paths | 743, 787 | 1631, 778 (H) | Weighted edges where the path choice changes the cost |
| 15 | Backtracking | 78, 46, 79 | 39, 51 (H), 131 | Enumerating subsets or permutations with pruning, n ≤ ~20 |
| 16 | 1-D dynamic programming | 70, 198, 322, 300, 139, 53 | 152 | The best answer over a prefix depends on a small state |
| 17 | 2-D DP and knapsack | 1143, 72, 416 | 62, 518, 312 (H), 10 (H) | Two sequences, or a capacity dimension; 312 is interval DP (choose the last balloon burst in each range) |
| 18 | State-machine DP (trading) | 121, 309, 714 | 122, 123 (H), 188 (H) | Explicit hold / not-hold / cooldown states |
| 19 | Greedy | 55, 134, 763 | 45 | An exchange argument proves the local choice |
| 20 | Prefix sums and Fenwick trees | 238, 307 | 303, 315 (H) | Prefix/suffix products (238); immutable range sums from one prefix array (303); range sums with point updates need a Fenwick tree (307, 315) |
| 21 | Bits and math | 136, 50 | 191, 338, 371, 43 | XOR tricks, bit counts, fast exponentiation |
| 22 | Strings | 5, 28 | — | Expand around centre; prefix function (KMP) for pattern search |
| 23 | Trading-system design | 1801, 2034 | 1396, 460 (H), 715 (H), 352 (H) | Order matching (1801) and price corrections by timestamp (2034); also build the [Week 5 order book](week-05-coding.md#9-limit-order-book-price-time-priority) |
| 24 | Concurrency primitives | 1114 | 1115 | Thread ordering with `Event`, `Lock`, `Semaphore`, or `Condition` |

Core problems total 75. Problem 329 is a sibling of the deep [grid-path exercise](coding-exercises.md#9-longest-consecutive-increasing-grid-path), and 295 is the [running median](week-05-coding.md#2-running-median-two-heaps); compare your solutions with those references.

## 5. Eight-week order

The rows follow the foundation route, so each week's reps match its [deep-exercise checklist](interview-practice.md#eight-week-foundation-route).

| Week | Pattern rows | Core problems | Hard target |
|---|---|---:|---|
| 1 | 1, 2, and row 5's first three (33, 153, 875) | 11 | — (core hard: 42) |
| 2 | 3, 4, 6, and the rest of row 5 (1011, 981) | 12 | — (core hards: 76, 23) |
| 3 | 7, 8, 9 | 9 | 1 hard |
| 4 | 11, 12, 13, 14 | 11 | 1 hard |
| 5 | 10, 15, 19 | 11 | 1 hard plus one assessment simulation (which adds a second hard) |
| 6 | 16, 17 | 9 | 1 hard plus one assessment simulation |
| 7 | 18, 20, 21, 22 | 9 | 2 hards plus one live-coding simulation |
| 8 | 23, 24 | 3 | Two assessment and two live-coding simulations; re-solve every logged failure |

### Six-week sprint order

The sprint assumes the fundamentals are already comfortable, so budget about 20 minutes per medium and 40 per hard. It covers the same 75 core problems in the same row order:

| Sprint week | Pattern rows | Core problems | Hard target and simulations |
|---|---|---:|---|
| 1 | 1, 2, 5 | 13 | — (core hard: 42) |
| 2 | 3, 4, 6, 7 | 14 | — (core hards: 76, 23) |
| 3 | 8, 9, 11, 12, 13 | 14 | 1 hard |
| 4 | 14, 10, 15, 19 | 13 | 1 hard plus one assessment simulation |
| 5 | 16, 17, 18 | 12 | 1 hard plus one assessment simulation and one live-coding simulation |
| 6 | 20, 21, 22, 23, 24 | 9 | One assessment and one live-coding simulation; re-solve every logged failure |

Weeks 4 and 5 use the simulation hour and still run slightly over 7 hours; that is where the rule below applies.

If you fall behind, take only the first two core problems of rows 16–18 and return to the rest after the sprint. Apply at about sprint Week 4; see the [application kit](application-kit.md#1-choose-the-role-and-the-timing).

## 6. Python toolkit for timed rounds

- **Input/output:** for large stdin inputs, read once with `data = sys.stdin.buffer.read().split()` and walk an index; write output once with `"\n".join(...)`.
- **Recursion:** the default limit is 1,000 frames, and `functools.cache` recursion hits the same limit. Prefer iterative DFS/BFS for deep inputs.
- **Standard library first:** `collections` (`Counter`, `defaultdict`, `deque`), `heapq` (min-heap; negate for max; add a counter to tuples so ties never compare payloads), `bisect`, `itertools` (`accumulate`, `combinations`, `pairwise`), `math` (`gcd`, `isqrt`, `comb`), `functools.cache`.
- **Do not assume third-party packages:** `sortedcontainers` and NumPy may not be installed. Check the environment before relying on them.
- **Speed:** avoid repeated string `+=` in loops, prefer lists to dicts for dense integer keys, precompute instead of recomputing inside loops, and bind hot functions to local names in tight loops.
- **Partial credit:** many online tests score each hidden test case. If the optimal approach is not working at about two-thirds of the time, submit a correct brute force first, then optimize. Check the scoring rules in the instructions.
- **Numbers:** Python integers do not overflow, but huge integers get slow; prefer integer units or `Fraction` over floats when exact answers matter.

## 7. Simulations

**Assessment simulation (90–120 minutes):** two unseen problems, one medium-hard and one hard from the stretch column. Use only the documentation the real test would allow, write your own tests, and record which hidden-case risks (size, duplicates, empty input) you checked.

**Live-coding simulation (45 minutes):** use the [Week 5 routine](week-05-coding.md#1-the-35-minute-coding-routine) with autocomplete disabled, and talk through the contract before typing. Rotate these prompts:

- [Limit order book](week-05-coding.md#9-limit-order-book-price-time-priority) with add, cancel, and best bid/ask.
- [VWAP over out-of-order trades](week-05-coding.md#3-time-window-vwap-and-out-of-order-events).
- [Token-bucket rate limiter](week-05-coding.md#6-token-bucket-monotonic-time-and-short-critical-sections).
- [LRU cache with TTL](week-05-coding.md#7-lru-with-per-entry-ttl).
- [Running median](week-05-coding.md#2-running-median-two-heaps), then the sliding-window follow-up.

Score each simulation on contract clarity, working code, tests, complexity, and explanation, and write one concrete next exercise in the [mistake log](interview-practice.md#mistake-and-evidence-log).
