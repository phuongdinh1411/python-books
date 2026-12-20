PROBLEM = {
    "id": "p05-fast-version-same-answer",
    "learner_need": "Prove a fast function is correct on inputs nobody thought to write down, before it ships.",
    "starting_intuition": "If the fast version passes all the examples in the ticket, it is correct.",
    "prerequisite": "You can count pairs in a short list by hand and read a two-pointer loop.",
    "hidden_concepts": ["a slow reference version", "random inputs", "shrinking a failing case"],
    "expert_terms": ["test oracle", "differential testing"],
    "artifact": "A comparison harness that runs a fast function and a slow one on random inputs and prints the smallest input where they disagree.",
    "extends_from": "p04-first-day-return",
    "changed_assumption": "The bug is no longer a missing grouping that a reviewer can spot; it is an off-by-one inside an algorithm that passes every hand-written example.",
    "modules": ["08-testing-money-code", "05-algorithms-under-time"],
    "lede": "A fast pair-counting function passes every example in the ticket and still gets some inputs wrong. Find one without reading the code line by line.",
    "learner_need_prose": (
        "You will replace slow, obvious code with faster versions all the time, in research tools, risk checks, and coding interviews. The fast version is "
        "harder to read, so reviewers trust the examples, and examples cover only the cases the author imagined. A method that checks the fast version "
        "against a simple one on thousands of inputs finds the cases nobody imagined, in seconds."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that three passing examples, including an empty list, mean the function works. The examples came from the ticket, so they "
        "seem to cover what the function is supposed to do."
    ),
    "prerequisite_prose": (
        "All you need is to count, by hand, the pairs in a short list whose difference is at most k, and to follow a loop with two indexes."
    ),
    "scenario": """
The task: count pairs of positions in a list whose values differ by at most k. A teammate wrote a fast version that sorts and uses two pointers:

<pre><code>def count_pairs_fast(values, k):
    a, left, total = sorted(values), 0, 0
    for right in range(len(a)):
        while a[right] - a[left] &gt;= k:
            left += 1
        total += right - left
    return total</code></pre>

It passes the three examples from the ticket: [1, 3, 8, 9] with k = 4 gives 2, [10, 20, 30] with k = 5 gives 0, and [] gives 0. It is merged, and a
week later a researcher says it undercounts on their data.
""",
    "prediction": {
        "prompt": "Before reading on, describe in two or three sentences how you would find an input where the function is wrong, without reading its code line by line.",
        "feedback": """
Write the simplest possible version, which checks every pair with two nested loops, and trust it because it is easy to read. Then run both on many random
lists and small values of k, and stop at the first list where they disagree. Finally shrink that list until it is as small as possible.

If your answer included "compare it with a version I can trust, on many inputs", you have the main idea. Reading clever code line by line is slow and finds
only the bugs you already suspect.
""",
    },
    "worked_title": "Compare with the obvious version",
    "worked": """
The obvious version is four lines:

<pre><code>def count_pairs_slow(values, k):
    n = len(values)
    return sum(1 for i in range(n) for j in range(i + 1, n)
               if abs(values[i] - values[j]) &lt;= k)</code></pre>

It is O(n²), fine for lists of 10 or 20. Generate 2,000 random lists of 0 to 8 integers between 0 and 10, with k between 1 and 4, and run both. The first
disagreement appears within a few dozen tries, for example on [7, 2, 5, 0] with k = 3.

Shrink it: remove one element at a time while the two versions still disagree. Removing 7 still fails, removing 0 still fails, and you end at [2, 5] with
k = 3. The slow version counts 1, because 5 - 2 = 3 is at most 3. The fast version counts 0, because its loop condition is <code>&gt;= k</code>, which pushes
the left pointer past a pair whose difference equals k exactly. Changing it to <code>&gt; k</code> fixes it, and [2, 5] with k = 3 becomes a permanent test.
""",
    "expert_name": """
The four-line nested loop is a test oracle: something that gives the right answer for any test input, so you do not have to work answers out by hand. Running
two implementations on the same inputs and treating any disagreement as a bug is called differential testing. Tools such as Hypothesis automate the
random inputs and the shrinking, so a failure arrives already reduced to its smallest form.

The ticket's examples missed the bug because none of them had a pair whose difference was exactly k. Boundaries like "at most" versus "less than" are where
off-by-one errors live, and a random generator over small values hits them constantly, while people writing examples by hand tend to pick comfortable numbers.
""",
    "teach_back": (
        "To check a fast function I write the slowest, most obvious version I can, such as checking every pair with two loops, because I can trust it by reading "
        "it. Then I run both on thousands of small random inputs and stop at the first disagreement. Here that found [2, 5] with k = 3: the obvious version counts "
        "the pair and the fast one does not, because it used >= where it needed >. Shrinking the failing input to two numbers made the bug obvious. The method "
        "misses bugs where both versions misread the spec the same way, so I still keep a few examples written straight from the ticket."
    ),
    "diagram": {
        "alt": "Pipeline: random lists, the obvious nested-loop count, the fast two-pointer count, and the first mismatch shrunk to [2, 5] with k = 3.",
        "figcaption": "Random inputs go to both versions. The first mismatch is shrunk to two numbers, which points straight at a >= that should be >.",
        "spec": {
            "archetype": "pipeline",
            "title": "Finding an off-by-one without reading the code",
            "boxes": [
                {"label": "Random lists", "sub": "k from 1 to 4"},
                {"label": "Nested loops", "sub": "every pair, O(n^2)"},
                {"label": "Two pointers", "sub": "sorted, O(n log n)"},
                {"label": "Mismatch", "sub": "[2, 5], k = 3"},
            ],
            "caption": "The obvious version counts 1 pair and the fast version counts 0.",
        },
    },
    "example": (
        "Suppose a risk team replaces a slow loop that finds overlapping order intervals with a sort-based version that is 200 times faster. It passes the five "
        "examples in the pull request. A comparison against the slow loop on 5,000 random sets of intervals finds a mismatch on two intervals that touch at "
        "one endpoint, a case none of the five examples included, before the change ever reaches production."
    ),
    "metaphor": (
        "Comparing against the obvious version is like checking a shortcut route against the main road with a GPS on many trips. One trip that arrives at the "
        "wrong address shows the shortcut has a wrong turn somewhere, and replaying just that trip, step by step, shows exactly where."
    ),
    "test": (
        "Change one condition: the random generator draws values between 0 and 1,000,000 instead of 0 and 10. Predict whether the comparison still finds the "
        "bug quickly, and explain why value range matters for boundary bugs."
    ),
    "campus": (
        "In a coding round, you finish a two-pointer solution with ten minutes left. Instead of hand-checking more examples, you write the nested-loop version in "
        "two minutes, run both on 500 random lists in the editor, and the first mismatch shows an off-by-one in your window condition. You fix it, mention the "
        "method to the interviewer, and finish with time to spare."
    ),
    "boundary": (
        "Differential testing needs an oracle that is cheap to run on small inputs. For a large system with no simple version, such as an order book, you check "
        "invariants after each step instead, or compare with a slow model of the system."
    ),
    "moves": [
        ("write-the-slow-version",
         "Write the slow version first and compare. The four-line nested loop found in seconds what three hand-written examples and a code review had missed for "
         "a week."),
    ],
    "trap": """
The tempting response to "it undercounts" is to add the researcher's failing case as one more example and move on. That fixes the one input you were shown and
leaves the cause in place, and the next failing input is still out there. Use the failing case as a starting point: write the oracle, compare on many random
inputs, shrink, fix the cause, and keep the shrunk case as a test.
""",
    "discrimination": {
        "prompt": "Your random inputs use values from 0 to 1,000,000 and lists of up to 10,000 items. The comparison runs for a minute and finds nothing. Which change makes it more likely to find boundary bugs, and why?",
        "feedback": """
Use small values and short lists, such as values 0 to 10 and lists of 0 to 8 items. With small values, ties and differences equal to k happen constantly; with
values up to a million they almost never do. Short lists also make the oracle fast and the failing case easy to read. Bigger inputs test speed, not correctness.
""",
    },
    "transfer": {
        "prompt": "You maintain a fast function that merges overlapping time intervals for a trading calendar. Describe the oracle and the generator you would write to test it.",
        "feedback": """
Oracle: mark every integer minute covered by any interval in a set, then rebuild runs of consecutive minutes; it is slow and obvious. Generator: 0 to 6 intervals
with starts and ends between 0 and 20, including empty ones and intervals that touch exactly at an endpoint. Compare, shrink, and keep each failure. The
problem changed from pairs to intervals; the method did not.
""",
    },
    "practice": {
        "worked": """
A fast function returns the three most traded symbols per day, breaking ties by symbol name. Oracle: sort each day's rows by negative volume, then symbol,
and take three. Random days with 0 to 6 symbols and volumes from 1 to 3 produce frequent ties. The comparison finds that the fast version breaks ties by
arrival order, on a day with volumes A = 2, B = 2, C = 2, D = 1, where the fast version returns B, A, C instead of A, B, C.
""",
        "faded": {
            "prompt": "Your shrinker removes one element at a time while the failure persists. It starts from [7, 2, 5, 0] with k = 3. Removing 7 leaves [2, 5, 0], which still fails. Continue the shrink.",
            "solution": "Try removing 2 from [2, 5, 0]: [5, 0] has difference 5, both versions count 0, so the failure is gone; keep 2. Try removing 5: [2, 0] has difference 2, both count 1; keep 5. Try removing 0: [2, 5] still fails. The smallest failing input is [2, 5] with k = 3.",
        },
        "independent": {
            "prompt": "Write the generator, the comparison loop, and the stopping rule for testing count_pairs_fast, in about ten lines of Python or pseudocode.",
            "model": "Seed a random.Random, then loop 2,000 times: build a list of randint(0, 10) values of length randint(0, 8), pick k = randint(1, 4), and if fast(values, k) != slow(values, k), print values and k and stop. A good answer fixes the seed so a failure replays and keeps values small so boundaries come up often.",
        },
        "transfer": {
            "prompt": "A team rewrote a slow SQL report as a faster query with window functions. How would you apply this problem's method to make sure the new query returns the same rows?",
            "model": "Keep the old query as the oracle. Load small random tables into a test database, including ties, NULLs, and empty groups, run both queries, and compare the result sets as sorted lists. Shrink failing tables by deleting rows. The oracle and the shrink work the same in SQL as in Python.",
        },
    },
    "quizzes": [
        {
            "q": "Why did the three ticket examples miss the bug in count_pairs_fast?",
            "options": [
                "None of them had a pair whose difference was exactly k.",
                "They were too short, so the loop never moved left at all.",
                "They were sorted already, which skipped the sorting step.",
            ],
            "correct": 0,
            "explain": "The bug uses >= where > is needed, so it only matters for a difference exactly equal to k. The left pointer does move in [1, 3, 8, 9], and the function sorts its input anyway, so pre-sorted examples are not the issue.",
        },
        {
            "q": "What makes the nested-loop count a good test oracle?",
            "options": [
                "It is short enough to trust by reading, and it is fast enough on small lists.",
                "It is the version used in production, so its answers are known to be right.",
                "It runs in linear time, so it can check lists of any size very quickly.",
            ],
            "correct": 0,
            "explain": "An oracle earns trust by being obviously correct, and quadratic time is fine for lists of a few items. It is not the production version, and its running time is quadratic, which is why tests use small inputs.",
        },
        {
            "q": "Why generate values between 0 and 10 instead of 0 and 1,000,000?",
            "options": [
                "Small values make ties and boundary cases common, which is where off-by-ones hide.",
                "Large values overflow Python integers, so the comparison would crash on some lists.",
                "Small values make the fast version slower, which exposes performance bugs early.",
            ],
            "correct": 0,
            "explain": "With values from 0 to 10, differences equal to k happen on most lists; with a million possible values they almost never do. Python integers do not overflow, and the aim here is correctness, not speed.",
        },
        {
            "q": "A random comparison fails on a list of 37 values. What should you do next?",
            "options": [
                "Shrink it to the smallest list that still fails, then read the code against that case.",
                "Rerun with a different random seed to check whether the failure was a one-off fluke.",
                "Add the 37-value list as a test case and close the bug once that test passes again.",
            ],
            "correct": 0,
            "explain": "A small failing input shows the cause at a glance, like [2, 5] with k = 3. The function is deterministic, so the failure is real; rerunning throws away evidence. Adding the large case without understanding it leaves the cause in place.",
        },
        {
            "q": "When can a fast version and its oracle agree on every random input and both still be wrong?",
            "options": [
                "When both were written from the same misreading of the spec.",
                "When the random seed is fixed, which makes every test the same.",
                "When the inputs are small, which hides bugs in long lists only.",
            ],
            "correct": 0,
            "explain": "Differential testing checks the two versions against each other, so a shared misunderstanding, such as reading 'at most k' as 'less than k' in both, passes. A fixed seed makes runs repeatable, and most correctness bugs appear on small inputs.",
        },
    ],
    "build": {
        "goal": "A comparison harness that runs a fast function and an oracle on random inputs and prints the smallest input where they disagree.",
        "steps": [
            "Write compare(fast, slow, gen, n, seed) that returns the first generated input where the two disagree, or None.",
            "Write shrink(fast, slow, values, k) that removes one element at a time while the failure persists.",
            "Run it on the buggy count_pairs_fast and confirm it reports a two-element list.",
            "Fix the bug, rerun 5,000 inputs with the same seed, and add the shrunk case as a fixed test.",
        ],
        "check": "the harness reports a minimal failing input for the buggy version and none for the fixed one over 5,000 seeded inputs.",
        "stretch": "rewrite the comparison as a Hypothesis property test and compare its shrunk example with your shrinker's.",
        "mine": (
            "Apply the harness to one function from your own work or practice that has only example tests. Report how many inputs you ran, and the smallest failing "
            "input if you found one."
        ),
        "rubric": [
            ("The oracle is obvious", "The slow version is a few lines anyone can check by reading."),
            ("Inputs hit boundaries", "Values are small enough that ties and exact-k differences are common."),
            ("Failures replay and shrink", "A fixed seed reproduces the failure, and the shrinker reduces it to a few elements."),
            ("The fix is locked in", "The shrunk case is a permanent test."),
        ],
        "threshold": "all four rows pass.",
        "weak": "adding the researcher's one failing case as a test, which fixes nothing about the next input the bug breaks.",
        "repair": "if the harness never finds the bug, shrink the value range and check that k can equal a difference that appears in the list.",
    },
}

PROBLEM["deeper"] = [
    ("The same test with Hypothesis", r"""
A hand-written random loop works, and a property-testing library does the shrinking for you. Here is the pair-count comparison with
Hypothesis, using small values on purpose so equal differences happen often:

```python
from hypothesis import given, strategies as st

@given(st.lists(st.integers(0, 10), max_size=30), st.integers(0, 4))
def test_fast_matches_slow(nums, k):
    assert count_pairs_fast(nums, k) == count_pairs_slow(nums, k)
```

The value range is the important choice. Integers drawn from 0 to 10^9 almost never repeat or differ by exactly k, so the boundary cases
in this lesson would almost never appear. A range of 0 to 10 hits duplicates, zero gaps, and exact differences on nearly every run.
Generate small values to find logic bugs and large values in a separate test to check speed and overflow.

Note that this strategy includes k = 0. The lesson's buggy version crashes there, and Hypothesis will report that crash as the first
failure, shrunk to something like <code>nums=[0], k=0</code>.
"""),
    ("Comparing implementations in production", r"""
The same idea scales past unit tests. When you replace a pipeline stage, run the new version beside the old one on the same live inputs
for a period, and compare outputs without letting the new one affect anything. This is often called shadow mode. Compare row counts,
keys present on only one side, and values per key with a tolerance for floats, and keep the first differing rows for each run.

Decide in advance what counts as a pass, such as "identical keys and values within 1e-9 for 20 business days including a month end".
Some differences will be the old version's bugs. Write each one down with the reason, because those are behavior changes your users will
see, and they deserve a note in the release.
"""),
]

PROBLEM["interview"] = [
    ("How do you choose the inputs for a differential test?", r"""
Small sizes, so failures are easy to read and many cases run quickly. Small value ranges, so duplicates, ties, and exact boundaries happen
often. Edge cases forced in: empty input, one element, all equal, zero and negative parameters. A fixed seed, printed on failure, so the
case reproduces. Then a separate test at the largest sizes for speed only.
"""),
    ("What if the slow reference version is also wrong?", r"""
Then both can agree on a wrong answer, so keep the oracle as simple as possible, ideally a direct translation of the problem statement,
and check it by hand on a few cases. Add invariants that do not depend on either version, such as a count never exceeding n × (n - 1) / 2.
When the two disagree, decide which is right by working the shrunk case by hand.
"""),
    ("How would you check that a rewritten pandas pipeline gives the same output as the old one?", r"""
Run both on the same input snapshots, align on the key columns, and compare with <code>pd.testing.assert_frame_equal</code> using a float
tolerance, after sorting. Report keys missing on either side separately from value differences. Run it over many dates including month
ends and holidays, and in shadow mode on live data before switching.
"""),
]

PROBLEM["interview"].append(('Your differential test passes on thousands of random inputs, but production still finds a mismatch. Why?', r"""
The random inputs did not look like production. Uniform random data rarely produces ties, duplicates, empty groups, NaN, huge values, or
the long sorted runs real data has, and those are where fast versions take shortcuts. Fix the generator: add the edge cases on purpose,
draw sizes and values from distributions seen in production, and include inputs captured from real runs. Then add the failing production
case as a fixed regression test. Hypothesis helps, because it tries boundary values first and shrinks a failure to a small example.
"""))

PROBLEM["recall"] = [
    'What makes a slow, obvious function a good test oracle, and what keeps it from being one?',
    'Why do small random values, such as 0 to 10, find off-by-one bugs faster than large ones?',
    'When can a fast version and its oracle agree on every input and both still be wrong?',
]
