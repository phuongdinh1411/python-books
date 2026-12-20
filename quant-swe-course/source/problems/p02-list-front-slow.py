PROBLEM = {
    "id": "p02-list-front-slow",
    "learner_need": "Predict when a container operation gets slower as data grows, before it slows a live system.",
    "starting_intuition": "Removing one item is one step, so it should take the same time however long the list is.",
    "prerequisite": "You know what a Python list is and can count how many items move when you delete one.",
    "hidden_concepts": ["array layout", "cost that grows with size", "removing from both ends"],
    "expert_terms": ["linear time", "double-ended queue"],
    "artifact": "A benchmark that times removing from the front of a list and of a deque at three sizes, with the growth explained.",
    "extends_from": "p01-float-position-report",
    "changed_assumption": "The numbers are now exact, so the question moves from what is stored to how long each operation takes as the data grows.",
    "modules": ["04-python-cost-model"],
    "lede": "A rolling window that drops its oldest tick slows down as it grows. Count the work hidden inside one innocent-looking call.",
    "learner_need_prose": (
        "You will write and review code that keeps recent ticks, orders, or log lines in memory, and that code runs thousands of times a second. If one "
        "operation costs work in proportion to the container's size, a feed handler that kept up in testing falls minutes behind the market on the "
        "first busy morning, and nobody can see why from the code."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that <code>ticks.pop(0)</code> removes one item, so it does one unit of work, the same whether the list holds ten ticks or "
        "a million. The method name and the single line both suggest a small, fixed cost."
    ),
    "prerequisite_prose": (
        "All you need is to picture a list as a row of numbered slots and to count how many slots change when you take out the first one."
    ),
    "scenario": """
A feed handler keeps the last N ticks for a stock so it can compute a moving average. Each time a tick arrives, it appends the new one and drops the oldest:

<pre><code>ticks.append(new_tick)
if len(ticks) &gt; N:
    ticks.pop(0)</code></pre>

With N = 1,000 the handler keeps up easily. Someone changes N to 1,000,000 to compute a longer average, and the handler now falls further behind the
exchange every second during the busy open, at about 50,000 ticks a second.
""",
    "prediction": {
        "prompt": "Before reading on, explain why making the window bigger made each tick slower. Then predict how much more work one pop(0) does at N = 1,000,000 than at N = 1,000.",
        "feedback": """
A Python list stores its items in one row of slots in memory. Removing the first item leaves a hole at the front, so every remaining item shifts one slot to
the left. With 1,000 ticks that is 999 moves; with 1,000,000 it is 999,999, about a thousand times more work for the same one-line call.

If your guess said "the list has to shuffle everything after the removed item", you have the main idea. The cost is hidden inside the method, not visible in
the code that calls it.
""",
    },
    "worked_title": "Count the moves per tick",
    "worked": """
At N = 1,000, each pop(0) moves 999 pointers. At 50,000 ticks a second that is 50,000 × 999 ≈ 50 million moves a second, which modern memory handles quickly.

At N = 1,000,000, each pop(0) moves 999,999 pointers, so 50,000 ticks a second need about 50,000 × 999,999 ≈ 5 × 10^10 moves a second. Even at billions of
pointer moves a second in fast C code, that is many seconds of work for every second of market data, so the handler falls behind and never catches up.

Python's <code>collections.deque</code> is built from linked blocks, so removing from the front moves nothing: it advances a pointer. With
<code>ticks = deque(maxlen=1_000_000)</code>, each append drops the oldest tick in one step, and the work is 50,000 steps a second whatever N is.
""",
    "expert_name": """
An operation whose work grows in proportion to the size of its input runs in linear time, written O(n). <code>list.pop(0)</code>,
<code>list.insert(0, x)</code>, and <code>x in some_list</code> are all linear in the list's length. <code>list.append</code> and <code>list.pop()</code> from
the end are constant time on average, O(1), because nothing has to shift.

A <code>deque</code>, short for double-ended queue, gives constant-time adds and removes at both ends. That makes it the right container for a queue or a
sliding window, and the wrong one for indexing into the middle, which is linear for a deque. So the choice follows the operation you repeat most.
""",
    "teach_back": (
        "A Python list is one row of slots, so taking the first item out means shifting every other item one place left. That is a thousand moves for a "
        "thousand items and a million moves for a million, which is why the bigger window made every tick slower. A deque removes from the front by moving a "
        "pointer, so it costs the same at any size. The general lesson is to check what each repeated call costs as the data grows, however short the line "
        "looks. The deque is not always better, though: reading the middle element of a deque is slow, so random access still wants a list."
    ),
    "diagram": {
        "alt": "Two lines: work per tick for list.pop(0) rising steeply with window size, and work per tick for deque.popleft staying flat.",
        "figcaption": "The list's cost per tick grows with the window size; the deque's cost stays flat. At a million ticks the gap is about a million to one.",
        "spec": {
            "archetype": "curve",
            "title": "Work to drop the oldest tick",
            "xlabel": "window size N",
            "ylabel": "pointer moves per tick",
            "shape": "line",
            "points": [
                {"x": 0.15, "y": 0.15, "label": "list, N = 1,000: 999"},
                {"x": 0.85, "y": 0.85, "label": "list, N = 10^6: 999,999"},
                {"x": 0.85, "y": 0.05, "label": "deque: 1 at any N"},
            ],
            "caption": "Linear for the list, constant for the deque.",
        },
    },
    "example": (
        "Suppose an order router keeps pending orders in a list and removes each one when it is acknowledged with <code>pending.remove(order)</code>. With 200 "
        "pending orders nobody notices. On a volatile day with 40,000 pending, each removal scans and then shifts up to 40,000 entries, and acknowledgements "
        "start queueing behind each other until traders see orders that look stuck."
    ),
    "metaphor": (
        "Removing the first item from a list is like the front person leaving a queue of people standing on numbered floor tiles, where everyone must step "
        "forward one tile. A deque is like a queue at a deli counter with a ticket roll: the next number is called and nobody moves."
    ),
    "test": (
        "Change one condition: the handler only appends ticks and never removes any, and it reads the last 100 with a slice. Predict which operations are slow "
        "now, and whether a deque would still be the better choice."
    ),
    "campus": (
        "A teammate's moving-average job ran fine on a ten-minute sample and took four hours on a full day of data. You profile it and see almost all the time "
        "inside <code>list.pop</code> called from the window update. Swapping the list for <code>deque(maxlen=N)</code> takes the full day to under a minute, "
        "and you add a comment on the line explaining why."
    ),
    "boundary": (
        "Counting moves predicts how cost grows, not exact speed. For small lists, a list's shift is a fast block copy and can beat fancier structures, so "
        "measure before switching when sizes stay in the hundreds."
    ),
    "moves": [
        ("measure-before-tuning",
         "Measure where the time goes before you change code. The profile of the moving-average job pointed straight at list.pop, which is how you know the "
         "container, not the arithmetic, was the problem."),
    ],
    "trap": """
The tempting reaction is to blame Python and propose a rewrite in C++ or Rust. A compiled language makes each pointer move faster, but a list that shifts a
million items per tick in C++ still shifts a million items per tick, so the handler still falls behind as N grows. Changing the container removes the shift
entirely, and it is a one-line change in Python.
""",
    "discrimination": {
        "prompt": "For a Python list of n items, which of these get slower as n grows: append(x), pop(), pop(0), insert(0, x), lst[i], x in lst? Say why for each slow one.",
        "feedback": """
pop(0) and insert(0, x) are linear because everything after the front shifts. x in lst is linear because it may check every item. append(x), pop() from the
end, and lst[i] are constant time on average: nothing shifts, and indexing jumps straight to a slot. So "front of a list" and "search a list" are the two
patterns to watch for.
""",
    },
    "transfer": {
        "prompt": "A print server holds jobs in arrival order, prints from the front, and lets users cancel any job by its id. Choose containers for it and give the cost of each operation.",
        "feedback": """
A deque keeps arrival order with constant-time adds at the back and removals at the front. Cancel by id needs a lookup, so add a dict from job id to job and
mark cancelled jobs, skipping them when they reach the front, which keeps cancel constant time. This is the same mix an order book uses: a queue for order and
a dict for lookup.
""",
    },
    "practice": {
        "worked": """
A list holds 500,000 log lines and the code calls <code>lines.insert(0, new_line)</code> for each of 10,000 new lines. Each insert shifts about 500,000 pointers,
so the batch moves about 10,000 × 500,000 = 5 × 10^9 pointers. Appending to the end and reversing once at the read side, or using
<code>deque.appendleft</code>, does the batch in about 10,000 steps.
""",
        "faded": {
            "prompt": "Code checks <code>if order_id in seen_list</code> for each of 100,000 incoming orders, appending new ids. Estimate the total comparisons in the worst case. The first order checks 0 items, the second checks 1.",
            "solution": "The checks cost 0 + 1 + ... + 99,999 ≈ 100,000 × 100,000 / 2 = 5 × 10^9 comparisons. A set makes each check constant time on average, about 100,000 steps for the whole stream.",
        },
        "independent": {
            "prompt": "Write the replacement for the scenario's three lines with a deque, and explain what maxlen does when the window is full.",
            "model": "<code>ticks = deque(maxlen=N)</code> once, then <code>ticks.append(new_tick)</code> per tick. When the deque already holds N items, append drops the oldest from the other end in the same step, so no length check or pop is needed. A good answer removes the if statement entirely.",
        },
        "transfer": {
            "prompt": "A text editor keeps every keystroke for undo in a list and removes the oldest when the history passes 10,000. Users report typing lag in long sessions. Diagnose and fix it.",
            "model": "Dropping the oldest keystroke with pop(0) shifts up to 10,000 entries per key press, which adds up with fast typing. A deque with maxlen=10,000 drops the oldest in one step. The undo action pops from the newest end, which is constant time for either container.",
        },
    },
    "quizzes": [
        {
            "q": "Why does <code>ticks.pop(0)</code> cost more on a list of a million items than on a list of a thousand?",
            "options": [
                "Every remaining item shifts one slot left, so a million items means a million moves.",
                "Python searches the list for item 0 first, and the search takes longer in a long list.",
                "Python copies the whole list to a new place in memory before removing the first item.",
            ],
            "correct": 0,
            "explain": "The list keeps items in one contiguous row, so removing from the front shifts the rest in place. Index 0 needs no search, and Python shifts in place rather than copying the list elsewhere.",
        },
        {
            "q": "What does <code>deque(maxlen=1_000_000)</code> do when you append to a full deque?",
            "options": [
                "It drops the oldest item from the other end in the same constant-time step.",
                "It raises an error, so the caller must pop an item before adding another.",
                "It doubles its size, so the deque keeps every item ever appended to it.",
            ],
            "correct": 0,
            "explain": "maxlen makes the deque a fixed-size window that evicts from the opposite end on each append. It never raises for being full, and it never grows past maxlen.",
        },
        {
            "q": "A log of a million ticks is kept in a list. Which line still runs in about the same time when the list grows to ten million?",
            "options": [
                "<code>ticks.append(t)</code>, since nothing has to shift to make room at the end.",
                "<code>ticks.insert(0, t)</code>, since Python keeps spare room at the front of a list.",
                "<code>t in ticks</code>, since Python keeps lists sorted so it can search them fast.",
            ],
            "correct": 0,
            "explain": "append is amortized constant time. Python reserves spare room only at the end, so inserting at the front shifts everything, and lists are not kept sorted, so membership scans.",
        },
        {
            "q": "A teammate proposes rewriting the slow window in C++. Why is that the wrong first fix?",
            "options": [
                "A C++ array that shifts a million items per tick still falls behind; the container is the cause.",
                "C++ cannot hold a million items in one array, so the rewrite would need several smaller arrays.",
                "C++ does not have a queue type, so the window would need to be built from scratch by hand.",
            ],
            "correct": 0,
            "explain": "The work grows with N in any language if the structure shifts on every removal, so changing the structure fixes the growth. C++ arrays can hold millions of items, and C++ has std::deque.",
        },
        {
            "q": "Where is a deque the wrong choice?",
            "options": [
                "When code reads items by position in the middle, because deque indexing is linear.",
                "When code appends at the end, because a deque is slower there than a Python list.",
                "When code needs a queue, because a deque only supports adding at its front.",
            ],
            "correct": 0,
            "explain": "Random access into the middle of a deque walks its blocks, so a list fits that pattern better. Deque appends at either end are constant time, and adding at both ends is exactly what it is for.",
        },
    ],
    "build": {
        "goal": "A benchmark that times dropping the oldest item from a list and from a deque at three window sizes and explains the growth.",
        "steps": [
            "Write two window classes with the same push(x) method: one with a list and pop(0), one with deque(maxlen=N).",
            "Time 100,000 pushes into each at N = 1,000, 10,000, and 100,000 using timeit.",
            "Print a table of seconds and the ratio between consecutive sizes for each class.",
            "Assert that both classes hold identical contents after the same pushes, and that the list's time grows at least five times from 10,000 to 100,000.",
        ],
        "check": "both windows agree on contents, the list's time grows with N, and the deque's time stays within a factor of two across the three sizes.",
        "stretch": "add a third version that keeps a fixed-size Python list as a ring buffer with a head index, and compare it with the deque.",
        "mine": (
            "Search code you have written for pop(0), insert(0, ...), or \"in\" on a list inside a loop. For one hit, write the size it can reach and the cost per "
            "loop, and replace it if the cost grows with the data."
        ),
        "rubric": [
            ("Both windows agree", "Contents match exactly after identical pushes."),
            ("Growth is shown", "The list's time grows with N while the deque's stays flat."),
            ("Timings are trustworthy", "Each timing runs long enough to exceed 0.1 seconds."),
            ("Your code search found a real case", "The note names the line, its size, and its cost."),
        ],
        "threshold": "all four rows pass.",
        "weak": "timing each version once at one size, which shows a difference but not that the list's cost grows with N.",
        "repair": "if the list's time does not grow, check that pop(0) runs on every push once the window is full.",
    },
}

PROBLEM["deeper"] = [
    ("The same shape in other clothes", r"""
Any loop that does linear work on each step is quadratic in total, and Python makes several of these easy to write. Removing by value
with <code>items.remove(x)</code> scans the list. Building a string with <code>s += part</code> can copy the whole string each time.
Calling <code>sorted</code> inside a loop to keep a list in order re-sorts everything on every insert. The pandas version is the most
common in research code:

```python
frames = []
out = pd.DataFrame()
for path in paths:
    out = pd.concat([out, pd.read_parquet(path)])   # copies everything so far, every time

frames = [pd.read_parquet(p) for p in paths]
out = pd.concat(frames, ignore_index=True)         # one copy at the end
```

With 1,000 files of 100,000 rows each, the first loop copies about 1,000 × 1,000 / 2 × 100,000 = 5 × 10^10 rows in total, and the second
copies 10^8. <code>DataFrame.append</code>, which did the same thing, was removed in pandas 2.0 for this reason.
"""),
    ("Catching quadratic code before production does", r"""
Quadratic code is fast on test data and slow on real data, so time it at two sizes. Run the function on n and on 10n items. If the time
grows about ten times, it is linear. If it grows about a hundred times, something inside is linear per item. A small test like this,
run in CI on the hot functions, catches the regression the day it is written:

```python
def test_window_scales_linearly():
    small = timed(lambda: run_window(10_000))
    large = timed(lambda: run_window(100_000))
    assert large / small < 20      # linear is about 10; quadratic is about 100
```

Use a loose bound such as 20, because timing on shared CI machines is noisy. The test is there to catch a factor of ten, not to measure
precisely.
"""),
]

PROBLEM["interview"] = [
    ("Implement a FIFO queue using two stacks. What is the cost per operation?", r"""
Push onto an inbox stack. To pop, if the outbox is empty, move every item from the inbox to the outbox, which reverses the order, then
pop from the outbox. Each item moves at most once, so pop is amortized O(1) though a single pop can be O(n). In Python you would use
<code>collections.deque</code> instead, but the question tests amortized reasoning.
"""),
    ("Why is indexing into the middle of a deque slow when both ends are fast?", r"""
A CPython deque is a doubly linked list of fixed-size blocks. The ends are always at hand, but reaching position i means walking blocks
from the nearer end, which is O(n). Use a deque for queues and windows, and a list when you need random access by index.
"""),
    ("A research script that concatenates daily files takes hours. What do you suspect?", r"""
<code>pd.concat</code> inside the loop, which copies the growing result every iteration and makes the total quadratic. Collect the
frames in a list and concatenate once, or read the whole folder with one Parquet or Arrow dataset call. Confirm with a profile showing
most time in concat and with timing at two sizes.
"""),
]

PROBLEM["interview"].append(('You need a FIFO queue of orders that also supports cancelling any order by id. What do you use?', r"""
A deque of order ids plus a dict from id to order. Enqueue appends to the deque and adds to the dict; cancel deletes from the dict in O(1);
dequeue pops from the left and skips ids no longer in the dict. That is lazy deletion, and it keeps every operation O(1) amortized. If
cancels are frequent, the deque fills with dead ids, so compact it when they outnumber live ones. An OrderedDict also works, since it
removes any key in O(1) and pops the oldest with popitem(last=False).
"""))

PROBLEM["recall"] = [
    'How many moves does one <code>pop(0)</code> make on a list of a million ticks, and why?',
    'What does <code>deque(maxlen=n)</code> do when you append to a full deque, and what does it cost?',
    'Name one access pattern where a deque is the wrong container, and say what you would use instead.',
]
