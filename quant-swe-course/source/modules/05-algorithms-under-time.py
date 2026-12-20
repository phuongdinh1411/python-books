MODULE = {
    "id": "05-algorithms-under-time",
    "lede": "Read a coding problem's constraints, pick a technique that fits them, and finish a correct, tested solution inside 45 minutes.",
    "diagram": {
        "alt": "A table mapping input size to the complexity that fits in Python and a typical technique for each size.",
        "figcaption": "The largest input size tells you the complexity the interviewer expects. Python does roughly ten million simple steps a second, so n = 100,000 rules out anything quadratic.",
        "spec": {
            "archetype": "matrix",
            "title": "Read the constraint, pick the technique",
            "rows": ["n up to 20", "n up to 5,000", "n up to 10^6", "values to 10^18"],
            "cols": ["Fits in time", "Typical technique"],
            "cells": [["O(2^n · n)", "subsets, backtracking"], ["O(n^2)", "pairwise DP"], ["O(n log n)", "sort, heap, prefix sums"], ["O(log n)", "search the answer"]],
            "rowTitle": "Largest input",
            "colTitle": "About 10^7 Python steps per second",
            "caption": "Check the bound before you design: 10^6 squared is 10^12 steps, which takes hours.",
        },
    },
    "example": (
        "Suppose an online test asks for the number of contiguous runs of daily P&L that sum to exactly a target, with up to 200,000 days and "
        "values that can be negative. You can see a two-loop answer at once. But 200,000 squared is 4 × 10^10 pairs, about an hour of Python, "
        "and the hidden tests time out after a few seconds, so the constraint itself tells you to find something near O(n)."
    ),
    "metaphor": (
        "Reading constraints first is like checking a recipe's cooking time before you shop. If dinner is in twenty minutes, you do not buy a "
        "joint that needs three hours, however good it would taste. The input size is the time on the clock, and it rules out whole families "
        "of solutions before you write a line."
    ),
    "test": (
        "Change one condition: all the daily values are guaranteed to be zero or positive. Predict whether a sliding window with two pointers "
        "now works for the same question, and why negative values were what ruled it out."
    ),
    "grid": [
        ("How do I know which algorithm the interviewer expects?",
         ["The input bounds in the statement point at a complexity.",
          "Python manages roughly ten million simple steps a second."]),
        ("Match the input size to a complexity, then to a technique.",
         ["Large n with a pair question usually means hashing or sorting.",
          "A window over non-negative values usually means two pointers."]),
        ("Constraints, a brute force, a pattern, an invariant, and tests.",
         ["The brute force doubles as your test oracle later.",
          "The invariant is the sentence your loop keeps true."]),
        ("A subarray from i to j sums to P[j] - P[i] using prefix sums.",
         ["So count pairs with <code>P[j] - P[i] == k</code> using a dict.",
          "Seed the dict with <code>{0: 1}</code> so prefixes from the start count."]),
        ("Values 1, 2, 3, -2, 2 with target 3.",
         ["Prefix sums are 0, 1, 3, 6, 4, 6.",
          "Four pairs differ by 3, so there are four subarrays."]),
        ("Patterns fail when their assumption about the data is false.",
         ["Two pointers need values that never shrink a growing window.",
          "Recursion past about 1,000 levels hits Python's default limit."]),
    ],
    "teach_back": (
        "In a coding round I read the limits first. If n can be 200,000, anything that compares every pair is too slow, so I look for a way "
        "to touch each item a few times. For sums of runs, prefix sums turn every run into the difference of two running totals, and a "
        "dict that counts the totals I have seen finds matching pairs in one pass. On 1, 2, 3, -2, 2 with a target of 3 that gives four runs. "
        "I write the slow two-loop version too, because it checks the fast one. The method stops working when the limits are small, say n up "
        "to 20, because then trying every subset is fine and anything cleverer wastes time."
    ),
    "core": [
        ("Constraints come first", """
Before you design anything, read the largest input size and turn it into a budget. Python runs very roughly 10^7 simple operations a second,
so with a two-second limit you have about 2 × 10^7 steps. With n = 10^5, an O(n^2) solution needs 10^10 steps, which is far over. An O(n log n)
solution needs about 10^5 × 17 = 1.7 × 10^6, which fits easily.

The bounds also carry hints. "Values up to 10^9" means you cannot make an array indexed by value, so you hash. "All values are non-negative"
means a growing window never shrinks its sum, so two pointers work. "n up to 20" means 2^20 ≈ 10^6 subsets is fine, so you may brute force.
Say this reasoning out loud, because interviewers score it.
"""),
        ("A small set of patterns covers most rounds", """
Most medium problems fall into a dozen shapes. Hashing and counting answer "have I seen this?" in O(1). Two pointers on a sorted array find pairs
in O(n). A sliding window finds the longest or shortest range that satisfies a condition that changes in one direction. Prefix sums turn range
sums into subtraction. A heap answers top-k and "what happens next". Breadth-first search finds the fewest steps in an unweighted graph, and
a topological sort orders tasks with dependencies.

The skill is recognizing the shape from the question's wording. "Longest substring without repeats" is a sliding window. "Merge overlapping
intervals" is a sort followed by one pass. "Minimum time to finish all jobs with dependencies" is a topological sort plus a longest path. So when
you practise, write down the cue that gave each problem away, and you will spot it faster next time.
"""),
        ("A routine for 45 minutes", """
Spend the first five minutes restating the problem, working one small example by hand, and asking about edge cases: empty input, ties, duplicates,
negative numbers. Then say the brute force and its cost aloud, and name the pattern that beats it. Agree on the target complexity before you type.

Write the code with clear names, then trace your example through it line by line. Run the edge cases. State the time and space complexity, including
hidden costs such as slicing, which copies, and sorting. A correct O(n log n) solution with tests beats a half-finished O(n) one, so if the clever
idea is not working by the halfway mark, finish the simpler correct version first.
"""),
    ],
    "small_case": """
Count contiguous runs of [1, 2, 3, -2, 2] that sum to 3.

The brute force tries every start and end: 5 × 6 / 2 = 15 runs, each summed. That is fine for 5 values and hopeless for 200,000.

With prefix sums, P[0] = 0 and P[j] is the sum of the first j values: 0, 1, 3, 6, 4, 6. A run from position i to j - 1 sums to P[j] - P[i].
Walk j from left to right and ask how many earlier prefixes equal P[j] - 3:

j = 2: P = 3, need 0, seen once ([1, 2]). j = 3: P = 6, need 3, seen once ([3]). j = 4: P = 4, need 1, seen once ([2, 3, -2]).
j = 5: P = 6, need 3, seen once ([3, -2, 2]). Total: 4 runs, found in one pass with a dict of counts, which is O(n).

A sliding window fails here: from [3] it would grow to [3, -2] with sum 1 and keep going, but it has no rule for when to shrink, because the -2
breaks the "sums only grow" assumption.
""",
    "campus": (
        "In your first round at a quant firm, the interviewer pastes a prompt about finding, in a year of minute bars, the longest stretch where the "
        "price never moved more than 50 cents from the stretch's lowest point. You notice n is about 100,000 and the condition depends on a running "
        "minimum and maximum, so you propose a sliding window with two monotonic deques. You say that aloud, code it, and test it against a slow version."
    ),
    "boundary": (
        "The routine fits algorithm rounds. Some quant firms also run a domain round, such as building an order book or a rate limiter, where the "
        "data structures matter more than a clever algorithm, and Track 3 prepares you for those."
    ),
    "trap": """
The tempting mistake is to start coding the first idea that works on the example. It feels efficient, because typing feels like progress and
the clock is running.

Take the run-sum problem. A two-loop solution passes the five-value example in the prompt and every small hidden test, then times out on the
large ones, and you lose most of the score. Worse, you may spend thirty minutes making it faster before you realize no tweak gets 4 × 10^10 steps
under a second.

The repair is the routine above: say the brute force, write its cost next to the input bound, and only then choose. If the brute force fits the
bound, write it and spend the saved time on tests.
""",
    "moves": [
        ("write-the-slow-version",
         "Always write the slow version first and compare. In the small case the 15-run brute force gives 4, so the prefix-sum code must give 4 too, "
         "and running both on 500 random arrays catches a missing <code>{0: 1}</code> seed in seconds."),
        ("name-the-invariant",
         "For window and pointer problems, name the invariant before the code: for example, the window always holds a range whose sum is at most k. "
         "Every line that moves a pointer must keep that sentence true, and saying it aloud shows the interviewer you know why the loop is correct."),
    ],
    "recall": [
        "With n = 100,000 and a two-second limit, why is O(n^2) too slow in Python?",
        "Why do negative values break the sliding-window approach to subarray sums?",
        "What are the six steps of the 45-minute routine?",
    ],
    "show": (
        "Pick three medium problems from any practice site. For each, before solving, write the input bound, the brute-force cost, the pattern you "
        "expect, and the cue in the statement that suggested it. After solving, check whether the cue was right."
    ),
    "practice": {
        "worked": """
Problem: find two numbers in a sorted array that add to 10. Array: [1, 3, 4, 6, 8, 11]. Put pointers at both ends: 1 + 11 = 12, too big, so move the
right pointer left. 1 + 8 = 9, too small, so move the left pointer right. 3 + 8 = 11, too big. 3 + 6 = 9, too small. 4 + 6 = 10, found. Each step
moves one pointer, so the cost is O(n), and the invariant is that any answer lies between the two pointers.
""",
        "faded": {
            "prompt": """
Problem: the longest substring of "abcabcbb" with no repeated letter. Keep a window [left, right] and a dict of each letter's last position. When
the new letter was seen inside the window, move left past its last position. At right = 3 ("a" again, last seen at 0), left moves to 1.
Finish the walk and give the answer.
""",
            "solution": """
right = 4 ("b", last at 1): left = 2. right = 5 ("c", last at 2): left = 3. right = 6 ("b", last at 4): left = 5. right = 7 ("b", last at 6): left = 7.
The widest window was 3 letters, such as "abc" at positions 0 to 2, so the answer is 3, found in one pass.
""",
        },
        "independent": {
            "prompt": """
You get up to 100,000 meeting intervals, each a start and end time, and must return the largest number of meetings happening at the same moment.
Name the technique, the cost, and the one tie rule you must ask about.
""",
            "model": """
Sweep line: turn each interval into a +1 event at its start and a -1 event at its end, sort the events, and track the running count. Cost is
O(n log n) for the sort. Ask whether a meeting ending at 10:00 overlaps one starting at 10:00; for half-open intervals, put end events before start
events at equal times. A good answer names the sweep, the sort cost, and the tie rule.
""",
        },
        "transfer": {
            "prompt": """
A warehouse needs the shortest number of moves for a robot from one shelf to another on a grid with blocked cells, for grids up to 1,000 × 1,000.
Which pattern fits, what is the cost, and what Python limit must you avoid?
""",
            "model": """
Breadth-first search, because every move costs the same and BFS finds the fewest steps. The cost is O(cells) = 10^6, which fits. Use an iterative
queue with <code>collections.deque</code>, not recursion, because a recursive search on a million cells blows Python's default recursion limit of
about 1,000. The setting changed from trading data to robots; the reading of the constraint did not.
""",
        },
    },
    "quizzes": [
        {
            "q": "A problem has n up to 100,000 and a two-second limit. Why is an O(n^2) Python solution almost certain to time out?",
            "options": [
                "It needs about 10^10 steps, while Python manages roughly 10^7 a second.",
                "It needs about 10^5 steps, which Python runs too slowly to finish at all.",
                "It uses about 10^10 bytes of memory, which no test machine can provide.",
            ],
            "correct": 0,
            "explain": "100,000 squared is 10^10 basic steps, about a thousand times the budget of 2 × 10^7. The cost is time, not memory, since an O(n^2) loop can run in constant space. 10^5 steps would finish in about a hundredth of a second.",
        },
        {
            "q": "You must count subarrays summing to k, and values can be negative. Why does a sliding window fail?",
            "options": [
                "Negatives can lower a growing window's sum, so no rule says when to shrink it.",
                "A sliding window needs the array sorted first, and sorting breaks the original order.",
                "A sliding window can only find the single longest subarray, never count all of them.",
            ],
            "correct": 0,
            "explain": "Two pointers rely on the sum moving in one direction as the window grows, and negatives break that. Sorting is required for two-pointer pair searches, not for windows. Windows can count runs when values are non-negative, so they are not limited to the longest one.",
        },
        {
            "q": "In the prefix-sum solution for subarrays summing to k, why seed the counting dict with <code>{0: 1}</code>?",
            "options": [
                "So a run that starts at index 0 counts, because its sum is P[j] - P[0] and P[0] is 0.",
                "So the dict is never empty, because Python raises an error when you read an empty dict.",
                "So negative prefix sums are offset, because dict keys must be non-negative integers.",
            ],
            "correct": 0,
            "explain": "The empty prefix before index 0 has sum 0, and runs that begin at the start of the array are differences against it. Without the seed, [1, 2] in the small case is missed. Dicts accept negative keys, and reading a missing key from a dict with .get returns a default rather than raising.",
        },
        {
            "q": "Halfway through a 45-minute round, your O(n) idea still fails on the example. What is the best move?",
            "options": [
                "Finish and test the O(n log n) version, then retry O(n) if time remains.",
                "Keep debugging the O(n) idea, because interviewers mark any slower solution as a failure.",
                "Stop coding and explain the O(n) idea in words, because finished code matters less than ideas.",
            ],
            "correct": 0,
            "explain": "A working, tested solution at a reasonable complexity scores far better than a broken optimal one, and it gives you a test oracle for the faster attempt. Interviewers often accept a near-optimal answer with clear reasoning. Talking without code rarely passes a coding round.",
        },
        {
            "q": "A grid search on a 1,000 × 1,000 grid crashes with RecursionError. What is the fix?",
            "options": [
                "Replace the recursive depth-first search with an iterative breadth-first search using a deque.",
                "Raise sys.setrecursionlimit to ten million, so the recursion can go as deep as it needs.",
                "Cache the recursive function with functools.cache, so each cell is visited only once.",
            ],
            "correct": 0,
            "explain": "An explicit queue removes the dependence on the call stack, and BFS also gives the shortest path. Raising the limit can crash the interpreter itself when the C stack overflows. Caching avoids repeated work but still recurses as deep as the path is long.",
        },
        {
            "q": "The statement says n is at most 20. What does that tell you?",
            "options": [
                "Trying every subset is fine, since 2^20 is about a million and fits the time limit.",
                "The answer must be O(log n), since small inputs mean the test is about speed.",
                "A greedy choice must work, since small inputs rule out any exhaustive search.",
            ],
            "correct": 0,
            "explain": "Small bounds are a hint that exhaustive search or bitmask DP is intended: 2^20 × 20 is about 2 × 10^7 steps. Small inputs do not demand logarithmic time, and they do not prove that a greedy rule is correct.",
        },
    ],
    "build": {
        "goal": "A practice harness that runs your solution and a brute force on random inputs and times the solution at the largest bound.",
        "steps": [
            "Write a function that generates random inputs for a problem, including empty, single-element, all-equal, and negative cases.",
            "Write the brute force and your fast solution for the subarray-sum problem from this module.",
            "Run both on 1,000 random inputs of size up to 50 and stop at the first disagreement, printing the input.",
            "Time the fast solution on n = 200,000 and assert it finishes under one second.",
        ],
        "check": "the 1,000 comparisons pass, the timing assert passes, and removing the <code>{0: 1}</code> seed makes the comparison fail.",
        "stretch": "reuse the harness for two more problems from your practice list, so every new solution starts with an oracle.",
        "mine": (
            "Keep a log of the next ten problems you solve under a 45-minute timer: the input bound, the pattern, the cue that gave it away, "
            "your time, and the bug you hit, if any. After ten, write which cue you missed most often."
        ),
        "rubric": [
            ("Brute force and fast version agree", "1,000 random comparisons pass, including edge cases."),
            ("The bound is met", "The fast version handles the largest input within the limit."),
            ("Edge cases are generated", "Inputs include empty, single, all-equal, and negative values."),
            ("Your log names cues", "Each entry states the wording that pointed to the pattern."),
        ],
        "threshold": "all four rows pass, and at least seven of your ten timed problems finish with passing tests.",
        "weak": "solving problems without a timer or a log, which feels like practice but gives you no record of which cues you miss.",
        "repair": "if fewer than seven finish, redo the three slowest from scratch three days later, saying the routine's six steps aloud as you go.",
    },
    "glossary": [
        ("Time complexity", "How the running time of an algorithm grows with input size, written with big-O."),
        ("Two pointers", "Moving two indexes through a sorted array or a window to find pairs or ranges in one pass."),
        ("Sliding window", "Keeping a contiguous range that grows on one side and shrinks on the other as you scan."),
        ("Prefix sum", "A running total, so the sum of any range is the difference of two totals."),
        ("Breadth-first search", "Exploring a graph level by level, which finds the fewest steps between two points."),
        ("Topological sort", "Ordering tasks so each comes after everything it depends on."),
    ],
}

MODULE["deeper"] = [
    ("Sliding windows, written once", r"""
Most window problems share one loop. The right edge moves forward on every step. The left edge moves forward only when the window
breaks the rule. Each edge moves at most n times, so the whole loop is O(n) even though there is a loop inside a loop.

For "longest substring without a repeated character", the rule is that no character appears twice. Store the last index of each
character, and when the new character was seen inside the window, jump the left edge past it:

```python
def longest_unique(s: str) -> int:
    last = {}
    start = best = 0
    for i, ch in enumerate(s):
        if ch in last and last[ch] >= start:
            start = last[ch] + 1
        last[ch] = i
        best = max(best, i - start + 1)
    return best

assert longest_unique("abcabcbb") == 3
assert longest_unique("") == 0
```

The <code>last[ch] >= start</code> test is the line people forget. Without it, a character seen before the window began pulls the left
edge backwards, and "abba" returns 3 instead of 2. Trace "abba" by hand once and you will not forget it again.
"""),
    ("Monotonic deques for rolling extremes", r"""
A rolling maximum over the last k prices comes up in research code and in interviews. Recomputing <code>max</code> over each window is
O(n × k). A monotonic deque does it in O(n). The deque holds indexes whose values are decreasing from front to back. A new value pops
every smaller value off the back, because those can never be the maximum while the new one is in the window. The front falls off when
it leaves the window.

```python
from collections import deque

def window_max(xs: list[int], k: int) -> list[int]:
    dq, out = deque(), []
    for i, x in enumerate(xs):
        while dq and xs[dq[-1]] <= x:
            dq.pop()
        dq.append(i)
        if dq[0] <= i - k:
            dq.popleft()
        if i >= k - 1:
            out.append(xs[dq[0]])
    return out

assert window_max([3, 1, 4, 1, 5, 9, 2], 3) == [4, 4, 5, 9, 9]
```

Every index enters and leaves the deque once, which is where O(n) comes from. The same idea with a stack answers "next greater
element" and "how many days until a higher price", which are common warm-up questions.
"""),
    ("Binary search on the answer", r"""
Some problems ask for the smallest value that makes something possible: the smallest capacity that ships all packages in D days, the
lowest rate limit that clears a backlog in an hour. If a bigger value never makes the task impossible, you can binary search over the
value itself and test each guess with a simple greedy check.

```python
def min_capacity(weights: list[int], days: int) -> int:
    def fits(cap: int) -> bool:
        need, load = 1, 0
        for w in weights:
            if load + w > cap:
                need, load = need + 1, 0
            load += w
        return need <= days

    lo, hi = max(weights), sum(weights)
    while lo < hi:
        mid = (lo + hi) // 2
        if fits(mid):
            hi = mid
        else:
            lo = mid + 1
    return lo

assert min_capacity([1, 2, 3, 4, 5, 6, 7, 8, 9, 10], 5) == 15
```

Say the invariant out loud: the answer is always in <code>[lo, hi]</code>. The loop ends when they meet, and
<code>hi = mid</code> with <code>lo = mid + 1</code> can never loop forever. The cost is O(n log S), where S is the sum of the weights.
"""),
    ("Graphs: order, distance, and cost", r"""
Three graph routines cover most rounds. Breadth-first search finds the fewest steps in an unweighted graph. A topological sort orders
tasks so each one runs after its dependencies, and it also detects cycles. Dijkstra's algorithm finds the cheapest path when edges have
non-negative costs.

Kahn's topological sort keeps a count of unmet dependencies for each node and a queue of nodes whose count is zero:

```python
from collections import defaultdict, deque

def topo_order(n: int, edges: list[tuple[int, int]]) -> list[int]:
    out_edges, indegree = defaultdict(list), [0] * n
    for a, b in edges:               # a must run before b
        out_edges[a].append(b)
        indegree[b] += 1
    ready = deque(i for i in range(n) if indegree[i] == 0)
    order = []
    while ready:
        node = ready.popleft()
        order.append(node)
        for nxt in out_edges[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                ready.append(nxt)
    if len(order) != n:
        raise ValueError("dependency cycle")
    return order
```

This is the same logic a pipeline scheduler runs when it decides which jobs can start. In Dijkstra, push <code>(distance, node)</code>
pairs onto a heap and skip any popped pair whose distance is larger than the best one already recorded. That skip is lazy deletion
again, and forgetting it makes the code slow without making it wrong, which is hard to spot in a test.
"""),
    ("Intervals and sweep lines", r"""
Interval problems become easy once you sort. To merge overlapping intervals, sort by start, then extend the last merged interval while
the next one starts before it ends. To find the most intervals alive at one moment, such as the peak number of open orders or busy
servers, turn each interval into two events and sweep through them in time order:

```python
def max_live(intervals: list[tuple[int, int]]) -> int:
    events = []
    for start, end in intervals:
        events += [(start, 1), (end, -1)]
    events.sort()                   # at equal times, -1 sorts before +1
    live = best = 0
    for _, delta in events:
        live += delta
        best = max(best, live)
    return best

assert max_live([(1, 4), (2, 5), (4, 6), (7, 8)]) == 2
```

The tie rule decides whether an interval ending at 4 overlaps one starting at 4. Here the end comes first, so they do not. Ask the
interviewer which rule they want, because a meeting room that frees at 4:00 can usually be booked at 4:00.
"""),
    ("A first look at dynamic programming", r"""
Dynamic programming fits when the best answer for a big input is built from best answers for smaller inputs, and the same smaller
inputs come up many times. Start by naming the state, the choice at each step, and the base case.

The one-trade stock problem is the gentlest example. You may buy once and sell once later, and you want the most profit. The state is
the lowest price seen so far. At each day the best sale is today's price minus that low:

```python
def best_profit(prices: list[int]) -> int:
    low, best = float("inf"), 0
    for p in prices:
        low = min(low, p)
        best = max(best, p - low)
    return best

assert best_profit([7, 1, 5, 3, 6, 4]) == 5     # buy at 1, sell at 6
```

Harder versions add state. With at most k trades, the state becomes "day, trades used, holding or not", and the table has
n × k × 2 entries. Writing the state down first is the step that makes these problems tractable in 45 minutes. If you cannot name the
state in one sentence, you have not found the recurrence yet.
"""),
]

MODULE["interview"] = [
    ("Given an array of prices and k, return the maximum of each window of size k. What is your plan and its cost?", r"""
Say the brute force first: O(n × k) by taking <code>max</code> of each slice. Then the monotonic deque of indexes with decreasing
values: pop smaller values from the back on each new value, pop the front when it leaves the window, and read the front once the first
window is full. Each index enters and leaves once, so O(n) time and O(k) space. Test with k = 1, k = n, equal values, and a strictly
decreasing input.
"""),
    ("You are 25 minutes into a 45-minute round and your optimal idea is not working. What do you do?", r"""
Tell the interviewer where you are stuck and that you will write the simpler correct solution now, then return to the faster one if
time allows. Code the brute force cleanly with its complexity stated, test it on your examples, and keep it as an oracle. Interviewers
grade working, tested code and clear reasoning above an unfinished clever attempt, and a correct slow version often reveals the
structure that the fast one needs.
"""),
    ("Merge overlapping intervals. What edge cases do you ask about?", r"""
Sort by start, then walk once, extending the current interval while the next one starts at or before its end. O(n log n) for the sort.
Ask whether touching intervals such as [1, 4] and [4, 6] merge, whether the input can be empty, whether intervals can be unsorted or
nested, and whether the end is inclusive. State that a nested interval like [1, 10] and [2, 3] must keep the end at 10, which is why
you take the <code>max</code> of the two ends.
"""),
    ("How would you test a solution you wrote under time pressure?", r"""
Run the small example you worked by hand first. Then run edge cases: empty input, one element, all equal, the largest bound for speed.
If there is time, write a brute force and compare on a few hundred random small inputs with a fixed seed, printing the first input
where they differ. Say this plan aloud even if you only run part of it, because it shows how you would work on real code.
"""),
]

MODULE["deeper"].append(("Union-find for grouping things that are the same", r"""
Some problems give you pairs that say "these two belong together" and ask for the groups. Vendor A says ticker AAPL is ISIN
US0378331005, vendor B says CUSIP 037833100 is the same ISIN, and you need every identifier for one company. Union-find, also called a
disjoint-set structure, answers this with two operations: <code>find</code> returns a group's representative, and <code>union</code>
merges two groups.

```python
class UnionFind:
    def __init__(self):
        self.parent: dict[str, str] = {}
        self.size: dict[str, int] = {}

    def find(self, x: str) -> str:
        self.parent.setdefault(x, x)
        self.size.setdefault(x, 1)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]   # path halving
            x = self.parent[x]
        return x

    def union(self, a: str, b: str) -> None:
        ra, rb = self.find(a), self.find(b)
        if ra == rb:
            return
        if self.size[ra] < self.size[rb]:
            ra, rb = rb, ra
        self.parent[rb] = ra                              # small tree under big
        self.size[ra] += self.size[rb]
```

With union by size and path halving, each operation costs close to O(1) amortized, so n links take about O(n). The same structure
counts connected components, detects a cycle when a union finds both ends already joined, and builds Kruskal's minimum spanning tree.

In an interview, mention the limit that matters in real data: union-find can merge and never split. Tickers get reused, so the same
ticker can point at two companies ten years apart. A security master therefore stores links with validity dates and rebuilds the
groups for each date, instead of keeping one structure forever.
"""))

MODULE["interview"].append(("You get pairs of identifiers that vendors say refer to the same security. How do you group them?", r"""
Treat each identifier as a node and each pair as an edge, then find connected components with union-find, using union by size and path
compression, which is close to O(1) per operation. A BFS over an adjacency list also works in O(n + m). Then raise the data problems:
links are only true over a date range because tickers get reused, so group per date; and one bad link can merge two companies, so
report groups that contain two different ISINs and send them for review.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('04-python-cost-model',
     'A deque adds and removes at both ends in constant time.',
     'A coding round asks for the maximum of each window of k prices. Design the O(n) pass with a deque. What must stay true about the deque after each step?',
     'A deque of indexes, so you can pop from both ends in constant time. The invariant is that prices at the stored indexes decrease from left to right: before pushing a new index, pop every index on the right whose price is not larger, and pop the left index when it falls out of the window. The front is then the maximum, and each index enters and leaves once, so the whole pass is O(n).'),
    ('04-python-cost-model',
     'A size-k heap finds the top k of n items in O(n log k).',
     'In a timed round, when would you sort everything instead of using a heap to get the top 10 of a list?',
     'When n is small enough that O(n log n) fits easily, and you need every item in order, or when the simpler code lowers the risk of a bug. A sort of 100,000 items in Python takes milliseconds, so in a 45-minute round the clearer solution often wins. Say the trade-off aloud and offer the heap if the interviewer asks about a stream.'),
]
