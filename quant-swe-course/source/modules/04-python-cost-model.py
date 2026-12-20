MODULE = {
    "id": "04-python-cost-model",
    "lede": "Pick list, dict, set, deque, or heap from the operations your code runs most, and predict the cost before you measure it.",
    "diagram": {
        "alt": "A table of operation costs: append, pop from front, lookup by key, and get minimum, for list, deque, dict, and heap.",
        "figcaption": "The same operation can cost one step in one structure and a million steps in another. Read your code's hot operation, then pick the row that makes it cheap.",
        "spec": {
            "archetype": "matrix",
            "title": "What each operation costs",
            "rows": ["list", "deque", "dict", "heapq"],
            "cols": ["append", "pop front", "find by key", "get min"],
            "cells": [["O(1)*", "O(n)", "O(n)", "O(n)"], ["O(1)", "O(1)", "O(n)", "O(n)"], ["O(1)*", "n/a", "O(1)*", "O(n)"], ["O(log n)", "O(log n)", "O(n)", "O(1)"]],
            "rowTitle": "Structure",
            "colTitle": "Operation (* = average or amortized)",
            "caption": "heapq's pop front means popping the minimum, which costs O(log n).",
        },
    },
    "example": (
        "Suppose your feed handler keeps the last 100,000 ticks in a Python list and drops the oldest with <code>ticks.pop(0)</code> each time a "
        "new tick arrives. Each pop shifts every remaining pointer one place left, so one pop costs about 100,000 moves. At 50,000 ticks a second "
        "that is five billion moves a second, and the handler falls behind the market within minutes."
    ),
    "metaphor": (
        "Choosing a structure is like choosing how to file papers in an office. A stack of papers in arrival order is quick to add to and slow to "
        "search. A drawer of labelled folders finds any one paper at once but keeps no order. A ticket roll at a deli counter serves the front and "
        "takes new tickets at the back with no shuffling. Pick the filing system for the request you will get most often."
    ),
    "test": (
        "Change one condition: the handler must also answer \"what was the highest price in the last 100,000 ticks?\" after every tick. Predict which "
        "structure from the table you would add, and what its cost per tick becomes."
    ),
    "grid": [
        ("Why does code that worked on test data stall on real volumes?",
         ["An operation that is cheap for ten items can be slow for a million.",
          "The cost hides inside a method call that looks harmless."]),
        ("Each structure makes some operations cheap and others expensive.",
         ["Find the operation your code repeats most often.",
          "Choose the structure that makes that one operation cheap."]),
        ("Lists, deques, dicts, sets, heaps, and sorted lists with bisect.",
         ["Lists and deques keep order; dicts and sets find by key.",
          "Heaps give the minimum fast; bisect searches a sorted list fast."]),
        ("Total cost is operations per second times cost per operation.",
         ["Multiply <code>calls * steps_per_call</code> before you write the loop.",
          "Compare the total with roughly ten million Python steps a second."]),
        ("Drop the oldest of 100,000 ticks with list.pop(0).",
         ["One pop shifts 99,999 pointers to the left.",
          "deque.popleft does the same job in one step."]),
        ("Big-O hides constants, memory, and the cost of Python objects.",
         ["A Python int costs 28 bytes plus an 8-byte pointer in a list.",
          "Two O(n) structures can differ tenfold in real speed."]),
    ],
    "teach_back": (
        "Python's containers each make a few operations cheap. A list appends and indexes fast but removes from the front slowly, because it "
        "shifts everything. A deque adds and removes at both ends in one step. A dict or set finds a key in one step on average. A heap hands "
        "you the smallest item at once and adds or removes in a few steps. So you look at what your code does most, multiply by how often, and "
        "pick the structure that makes that cheap. Dropping the oldest of 100,000 ticks is 99,999 moves with a list and one with a deque. The "
        "table stops being enough when memory or constant factors dominate, and then you measure."
    ),
    "core": [
        ("Lists and deques: order and the front of the line", """
A Python list is an array of pointers. Appending at the end is amortized O(1): when the array fills, Python allocates a bigger one and copies,
but that happens rarely enough that the average stays constant. Indexing <code>a[i]</code> is O(1). Removing or inserting at the front is O(n),
because every pointer after it must move.

A <code>collections.deque</code> is built from linked blocks, so <code>append</code>, <code>appendleft</code>, <code>pop</code>, and
<code>popleft</code> are all O(1). Indexing into the middle of a deque is O(n), so it fits queues and sliding windows, not random access.
For a window of the last 100,000 ticks, <code>deque(maxlen=100_000)</code> drops the oldest item on every append with no code from you.
"""),
        ("Dicts and sets: finding by key", """
A dict hashes each key to a slot in a table, so lookup, insert, and delete take O(1) on average. The worst case is O(n) when many keys land in
the same slot, which is why Python randomizes string hashes per process. Since Python 3.7 a dict also keeps insertion order.

So a dict is the right home for orders by id: <code>orders["A123"]</code> finds one order among a million in a single step. Checking
<code>"A123" in some_list</code> instead scans the list, which is O(n). If your code calls <code>x in items</code> inside a loop over another
large list, a set or dict turns an O(n × m) job into an O(n + m) one. For n = m = 100,000, that is ten billion steps against two hundred thousand.
"""),
        ("Heaps and sorted lists: keeping the best item handy", """
<code>heapq</code> keeps a list arranged so <code>heap[0]</code> is always the smallest item. <code>heappush</code> and <code>heappop</code>
cost O(log n), and <code>heapify</code> builds a heap from a list in O(n). For a max-heap, push negated keys. To find the best bid on an order
book, push each bid price negated, read <code>-heap[0]</code>, and skip stale entries when you pop.

A sorted list with <code>bisect</code> finds a position in O(log n), but inserting still costs O(n), because the list must shift. That shift is
fast C code, so a sorted list beats a heap for small sizes in practice. This is where big-O stops deciding and a measurement on your real sizes
decides instead.
"""),
    ],
    "small_case": """
Count the work for a rolling window of n = 100,000 ticks with 50,000 new ticks a second.

With a list and <code>pop(0)</code>: each pop moves 99,999 pointers, so the window costs 50,000 × 99,999 ≈ 5 × 10^9 moves a second. Even as fast
C memory moves, that is several seconds of work for every second of market data.

With <code>deque(maxlen=100_000)</code>: each append drops the oldest in one step, so the cost is 50,000 steps a second.

Now memory. One million Python ints in a list take about 8 MB of pointers plus 28 bytes per int object, roughly 8 + 28 = 36 MB. The same numbers
in a NumPy int64 array take 1,000,000 × 8 = 8 MB, because the array stores raw values with no object per element.
""",
    "campus": (
        "A senior researcher's script that matches 200,000 trades to 200,000 order ids took forty minutes. You read it and find "
        "<code>if trade.order_id in order_ids</code>, where <code>order_ids</code> is a list, inside the loop over trades. Changing one line to build "
        "a set first brings it to under a second, and you add a comment explaining the cost so the next person does not undo it."
    ),
    "boundary": (
        "The cost table assumes ordinary keys and Python's own structures. Adversarial keys can push a dict to its O(n) worst case, and for numeric "
        "arrays the right answer is often to leave Python containers entirely and use NumPy."
    ),
    "trap": """
The tempting belief is that Python is slow everywhere, so the structure you pick does not matter much. It feels true because even good Python
runs slower than C, and small tests finish instantly whatever you use.

The 200,000-trade script shows the gap. Both versions run in Python, but the list version does about 200,000 × 100,000 = 2 × 10^10 comparisons on
average, while the set version does about 400,000 hash steps. The language is the same; the structure changed the count by a factor of 50,000.

The repair is to write the hot operation and its count next to every loop over large data, such as "membership test, 200k per run", and pick the
structure from the table before you run anything.
""",
    "moves": [
        ("name-the-invariant",
         "When a structure has to stay sorted or heap-ordered, name the invariant first. For a min-heap it is <code>heap[k] &lt;= heap[2k+1]</code> and "
         "<code>heap[k] &lt;= heap[2k+2]</code>; for a rolling window it is that the deque holds exactly the last n ticks. A check function for that "
         "sentence catches the bugs that a correct-looking push or pop hides."),
        ("measure-before-tuning",
         "When the table says two choices are close, as with a heap against a sorted list for a few thousand items, measure with <code>timeit</code> "
         "on your real sizes before you choose. The table tells you what grows; only a measurement tells you which constant is smaller."),
    ],
    "recall": [
        "Why is <code>list.pop(0)</code> O(n) while <code>deque.popleft()</code> is O(1)?",
        "Roughly how much memory do one million Python ints in a list take, and why?",
        "Which structure finds the best bid fastest, and how do you handle cancelled bids in it?",
    ],
    "show": (
        "Take one script you wrote recently that loops over large data. For each loop, write the operation it repeats, how many times, and its cost "
        "in the structure you used. Then change one structure, measure before and after with <code>timeit</code>, and write both numbers down."
    ),
    "practice": {
        "worked": """
Task: keep the 10 largest trades from a stream of 1,000,000. A sorted list of all trades costs O(n log n) to sort, about 1,000,000 × 20 =
2 × 10^7 comparisons, and holds a million items. A min-heap of size 10 pushes each trade and pops when the size passes 10: O(n log k), about
1,000,000 × 3.3 ≈ 3.3 × 10^6 steps, holding only 10 items. The heap wins on both time and memory.
""",
        "faded": {
            "prompt": """
Task: for 50,000 incoming orders, check whether each order id was seen before, and remember it. The list version does
<code>if oid in seen: ...; seen.append(oid)</code>. Estimate the total comparisons in the worst case, then pick a replacement.
""",
            "solution": """
The i-th check scans up to i items, so the total is about 50,000 × 50,000 / 2 = 1.25 × 10^9 comparisons. A set makes each check and insert O(1)
on average, about 100,000 steps in total. Replace the list with <code>seen = set()</code> and <code>seen.add(oid)</code>.
""",
        },
        "independent": {
            "prompt": """
A scheduler holds 20,000 timers and must, every millisecond, fire every timer whose time has passed. Timers can also be cancelled. Choose a structure,
give the cost of adding, firing, and cancelling, and say how you handle a cancel.
""",
            "model": """
Use a min-heap keyed by fire time: add O(log n), peek the next timer O(1), fire each due timer O(log n). Cancel by marking the timer's id as dead in
a set and skipping dead entries when they reach the top, which is lazy deletion. A good answer names the heap, gives the three costs, and explains
lazy cancel or an indexed heap.
""",
        },
        "transfer": {
            "prompt": """
A ride-sharing app must always know the five drivers nearest to each waiting rider as drivers move. Which ideas from this module carry over, and what
new cost does movement add?
""",
            "model": """
A heap of size five per rider gives the nearest drivers cheaply, the same top-k idea as trades. Movement adds updates: each driver's distance
changes, so the heap needs decrease-key or lazy deletion, and recomputing every rider's heap on each move is O(riders × drivers). A good answer
carries over the heap and names the update cost as the new problem.
""",
        },
    },
    "quizzes": [
        {
            "q": "A window of the last 100,000 ticks drops the oldest with <code>list.pop(0)</code>. Why does it fall behind at 50,000 ticks a second?",
            "options": [
                "Each pop shifts about 100,000 pointers, so the work is near five billion moves a second.",
                "Each pop frees a Python object, so the garbage collector pauses the process every second.",
                "Each pop copies the entire list into new memory, so the process runs out of RAM quickly.",
            ],
            "correct": 0,
            "explain": "Removing the first element moves every later pointer one place left, which is O(n) per pop. It shifts in place rather than copying to new memory, and reference counting frees ints without a collector pause. deque.popleft is O(1).",
        },
        {
            "q": "A loop over 200,000 trades checks <code>trade.order_id in order_ids</code>, where order_ids is a list of 200,000. What fixes it best?",
            "options": [
                "Build a set of order ids once, so each check is one hash lookup instead of a scan.",
                "Sort the list of order ids first, so Python stops each scan earlier on average.",
                "Run the loop in several threads, so the scans of the list proceed in parallel.",
            ],
            "correct": 0,
            "explain": "A set makes membership O(1) on average, turning about 2 × 10^10 comparisons into 400,000 steps. Python's <code>in</code> on a list does not stop early because the list is sorted; you would need bisect. Threads do not run Python bytecode in parallel on the default build, and they leave the total work unchanged.",
        },
        {
            "q": "You need the 10 largest of a million trades. Why is a size-10 min-heap better than sorting everything?",
            "options": [
                "It costs O(n log 10) time and holds 10 items, against O(n log n) time and a million items.",
                "It returns the trades in sorted order for free, while a sort must run a second pass after.",
                "It avoids comparing trades at all, because a heap places items by their position number.",
            ],
            "correct": 0,
            "explain": "Each trade costs log 10 steps against the small heap, and memory stays at 10 items. A heap is not sorted; you sort its 10 items at the end. And a heap does compare items, it just compares fewer of them.",
        },
        {
            "q": "Roughly how much memory do one million small ints take in a Python list, compared with a NumPy int64 array?",
            "options": [
                "About 36 MB against 8 MB, since each item points to a 28-byte object.",
                "About 8 MB in both, because Python stores small ints as raw 64-bit values in a list.",
                "About 80 MB against 8 MB, because a list over-allocates ten slots for every item stored.",
            ],
            "correct": 0,
            "explain": "A list holds 8-byte pointers to int objects of about 28 bytes each, so roughly 36 MB. CPython shares objects only for small ints, so most values each get their own object. A list over-allocates by a small fraction, not tenfold. The NumPy array stores 8 bytes per value with no objects.",
        },
        {
            "q": "Why does Python randomize string hashes each time a process starts?",
            "options": [
                "To stop attackers choosing keys that all collide and turn dict lookups into O(n) scans.",
                "To spread keys evenly across memory pages, which makes dicts faster on machines with many cores.",
                "To stop two processes from sharing a dict by accident, which would corrupt both copies at once.",
            ],
            "correct": 0,
            "explain": "If hashes were predictable, someone could send keys that all land in one slot and turn every lookup into a scan, a denial-of-service attack called hash flooding. Randomization has nothing to do with memory pages or sharing between processes, which already have separate memory.",
        },
    ],
    "build": {
        "goal": "A short benchmark script that proves the cost table on your machine for three operations at three sizes.",
        "steps": [
            "Pick three operations from this module: pop from the front, membership test, and top-10 of a stream.",
            "Implement each two ways, the slow structure and the right one, behind the same function signature.",
            "Time each with <code>timeit</code> at n = 1,000, 10,000, and 100,000, and print a table of seconds.",
            "Assert that every slow version grows at least five times faster than its fast version from n = 10,000 to 100,000.",
        ],
        "check": "the table prints, the growth assert passes for all three operations, and the two versions of each return the same answers.",
        "stretch": "add a sorted list with bisect against a heap for the top-10 task and find the size where the heap starts to win.",
        "mine": (
            "Run your benchmark against one real data size from your own work, such as the number of rows in a table you query. "
            "Write two sentences on which structure you would now use there and how much time it saves per run."
        ),
        "rubric": [
            ("Answers match", "Slow and fast versions return identical results on every size."),
            ("Growth shows the big-O", "The slow pop and membership timings grow about tenfold or more per tenfold size."),
            ("Timing is fair", "Each timing repeats enough runs to take at least 0.2 seconds."),
            ("Your note uses real numbers", "It names the data size and the measured seconds saved."),
        ],
        "threshold": "all four rows pass. If the growth assert fails, your timings are too short to trust.",
        "weak": "a script that times each operation once at one size and prints a single number, which cannot show growth.",
        "repair": "if growth looks flat, raise the repeat count in timeit and check that the slow version scans the whole list, for example by printing the list length.",
    },
    "glossary": [
        ("Big-O", "How the number of steps grows with input size, ignoring constants. O(n) means steps grow in proportion to n."),
        ("Amortized cost", "The average cost per operation over a long run, even if a rare operation is expensive."),
        ("Hash table", "A structure that turns a key into a slot number so it can find the key in one step on average."),
        ("Heap", "A list arranged so the smallest item is always first, with cheap push and pop."),
        ("Deque", "A double-ended queue that adds and removes at both ends in one step."),
        ("Lazy deletion", "Leaving a removed item in a structure and skipping it when it is reached later."),
    ],
}

MODULE["deeper"] = [
    ("What an object costs in memory", r"""
Every Python value is a full object on the heap with a reference count and a type pointer. On a 64-bit CPython build a small int
takes 28 bytes, a float 24, an empty list 56, and an empty dict 64. A container holds 8-byte pointers to its items, and the items
are counted separately. So the shape you choose for a record decides how much memory a million of them need.

The table below measures 100,000 order records with three integer fields, including the integers themselves, on CPython 3.15.
The numbers move a little between versions, and the ranking stays the same:

```text
shape                         bytes per record
dict {"id":, "px":, "qty":}   288
plain class                   200
tuple (id, px, qty)           176
class with __slots__          160
NumPy structured array         24
```

A plain class stores its fields in a per-instance dict. <code>__slots__</code>, or <code>@dataclass(slots=True)</code>, removes that
dict and stores the fields in fixed places, which saves memory and makes attribute access a little faster. A NumPy array stores raw
8-byte numbers with no object per value, which is why research code holds price history in arrays and keeps Python objects for things
that need behavior, such as live orders.
"""),
    ("Costs hidden in ordinary lines", r"""
Some one-line operations do far more work than they look like. A slice <code>a[i:j]</code> copies j - i pointers, so a loop that
slices the remaining list on every step is O(n^2). <code>x in some_list</code> is a scan. <code>list.insert(0, x)</code> and
<code>del a[0]</code> shift everything. <code>" ".join(parts)</code> is linear, while building a string with <code>+=</code> in a loop
may copy the whole string each time.

Sorting is O(n log n) in general, but Python's sort (Timsort) finds runs that are already in order and merges them. Sorting a list that
is already sorted, or two sorted lists glued together, takes close to O(n). So appending a few late ticks to a sorted day and calling
<code>sort</code> again is cheaper than you might expect, while <code>heapq.merge</code> streams the merge without building a new list.

A <code>key</code> function runs once per item, not once per comparison, so <code>sorted(orders, key=lambda o: (o.px, o.ts))</code>
builds n keys and then compares tuples. Tuple comparison checks fields left to right and stops at the first difference, which makes
compound keys cheap when the first field usually differs.
"""),
    ("Inside a dict", r"""
A CPython dict has two arrays. A dense array holds entries in insertion order, each with the hash, the key, and the value. A sparse
index table maps hash slots to positions in the dense array. Lookup hashes the key, probes the index table, and compares the key at
each candidate until it finds a match or an empty slot. The table is kept at most about two thirds full so probes stay short.

When the table fills, the dict allocates a bigger one and reinserts every entry. That makes most inserts cheap and a few expensive.
For a dict that grows to ten million orders during the day, those resizes show up as latency spikes of many milliseconds. If you know
the size in advance, building the dict in one step with a comprehension or <code>dict.fromkeys</code> avoids repeated growth, and some
systems pre-allocate structures before the market opens for the same reason.

Keys must be hashable and must not change while they sit in the dict. A tuple of ints works. A list does not. If you define
<code>__eq__</code> on your own class, define <code>__hash__</code> from the same fields, or the class becomes unhashable. A frozen
dataclass does both for you.
"""),
    ("Heap patterns for interviews and order books", r"""
<code>heapq</code> compares whole items, so pushing <code>(price, order)</code> fails with a TypeError when two prices tie and Python
tries to compare two order objects. Add a sequence number as a tie breaker. It also gives first-in, first-out order among equal
priorities:

```python
import heapq, itertools
seq = itertools.count()
asks = []
heapq.heappush(asks, (101_00, next(seq), "order-7"))
heapq.heappush(asks, (101_00, next(seq), "order-9"))
print(heapq.heappop(asks)[2])   # order-7: same price, earlier arrival
```

A heap cannot remove an item from the middle in O(log n). The usual fix is lazy deletion. Keep a set of cancelled ids, leave the entry in
the heap, and discard it when it reaches the top. This keeps cancel at O(1). The cost is that the heap can fill with dead entries, so
track how many there are and rebuild with <code>heapify</code> when they pass, say, half of the heap.

For a top-k query over a stream, keep a min-heap of size k. Each new item is compared with <code>heap[0]</code> and replaces it only when
it is bigger. That is O(n log k) time and O(k) memory, against O(n log n) and O(n) for sorting everything.
"""),
    ("The rest of the standard library toolbox", r"""
A few more containers cover most interview and production needs. <code>collections.Counter</code> counts hashable items and has
<code>most_common(k)</code>. <code>defaultdict(list)</code> groups items without the "check, then create" dance.
<code>OrderedDict</code> has <code>move_to_end</code> and <code>popitem(last=False)</code>, so a least-recently-used cache is a few lines.
<code>functools.lru_cache</code> gives you one for a pure function.

<code>bisect</code> works on any sorted list, and since Python 3.10 it accepts a <code>key</code> argument. For a sorted collection that
also needs fast inserts, the third-party <code>sortedcontainers.SortedList</code> keeps a list of short sorted lists, so inserts and
deletes cost about O(log n) and indexing still works. It is a common answer in a coding round when you can name it and say how it works.

The <code>array</code> module stores numbers of one C type compactly, like a one-dimensional NumPy array without the math. It is handy
when you need compact storage and no third-party packages.
"""),
    ("Measuring instead of guessing", r"""
Big-O tells you how cost grows. It does not tell you the constant. To compare two structures on your sizes, use <code>timeit</code>,
which runs a snippet many times and turns off garbage collection while it runs. Report the minimum of several repeats, because the
minimum is the run with the least noise from other processes.

```python
import timeit
setup = "from collections import deque; a = list(range(10_000)); d = deque(a)"
print(min(timeit.repeat("a.insert(0, 1); a.pop(0)", setup, number=10_000, repeat=5)))
print(min(timeit.repeat("d.appendleft(1); d.popleft()", setup, number=10_000, repeat=5)))
```

Time at three sizes, such as 10^3, 10^4, and 10^5. If the time grows ten times when n grows ten times, the operation is linear. If it
grows a hundred times, it is quadratic. That ratio is a better check of your cost model than any single number.
"""),
]

MODULE["interview"] = [
    ("You need to store ten million live orders in Python and look them up by id. What structure and what record type?", r"""
A dict keyed by order id gives O(1) lookup, insert, and delete. For the records, use a class with <code>__slots__</code> or a slotted
dataclass to save memory compared with a dict per order, since a plain dict per record costs roughly twice as much. Estimate the
memory: about 160 bytes per record plus the dict entry and the key, so roughly 2 to 3 GB for ten million. If that is too much, keep
the numeric fields in NumPy arrays indexed by a slot number and map id to slot in the dict.
"""),
    ("Why does Python's heapq not support decrease-key, and how do you work around it?", r"""
A heap knows where an item is only by scanning, which is O(n), so there is no cheap way to find an entry to change. Two workarounds:
lazy deletion, where you push the new entry and mark the old one dead, and an indexed heap, where you keep a dict from item to its
position and update it on every swap. Lazy deletion is simpler and is enough for Dijkstra and for order books, as long as you rebuild
when dead entries pile up.
"""),
    ("When would a sorted list beat a heap even though inserting into it is O(n)?", r"""
When n is small, say a few thousand, because the O(n) shift is one fast memory move in C while each heap operation runs several Python
level comparisons. Also when you need things a heap cannot give, such as the k-th item, a range query, or iteration in order. Say you
would measure on real sizes, and for large n with frequent inserts you would reach for a balanced structure such as
<code>SortedList</code>.
"""),
    ("Find the 100 largest trades in a stream of a billion without storing the stream.", r"""
Keep a min-heap of size 100. For each trade, if the heap has fewer than 100 items push it, otherwise compare with <code>heap[0]</code>
and use <code>heapreplace</code> when the new one is bigger. Time is O(n log 100) and memory O(100). Mention ties, the sequence-number
tie breaker, and that <code>heapq.nlargest</code> does the same thing for an iterable.
"""),
]

MODULE["deeper"].append(("Looking up a value as of a time", r"""
"What was the price at 10:00?" is one of the most common questions on a research platform. The answer is the last update at or before
10:00, not the nearest one, because the nearest one may come from the future. With updates sorted by time, <code>bisect_right</code>
answers it in O(log n):

```python
from bisect import bisect_right

times = [93000, 94500, 100200, 110000]        # HHMMSS, sorted
prices = [18712, 18730, 18695, 18760]         # cents

def price_as_of(t: int) -> int:
    i = bisect_right(times, t) - 1            # last update at or before t
    if i < 0:
        raise LookupError(f"no price at or before {t}")
    return prices[i]

assert price_as_of(100000) == 18730           # 10:02 is in the future
assert price_as_of(94500) == 18730            # an update exactly at t counts
```

The choice between <code>bisect_right</code> and <code>bisect_left</code> decides whether an update stamped exactly at t is visible.
Pick the rule on purpose and write it down, usually <code>available_at <= t</code>. Raise an error before the first update; returning
the first price would leak a later value into the past.

Keep two parallel lists, or one list of times and an index into arrays, so the search compares integers. A list of
<code>(time, price)</code> tuples works too but compares tuples. If updates arrive out of order, <code>insort</code> keeps the list
sorted at O(n) per insert, which is fine for thousands of points and wrong for millions. For many lookups in sorted order, walk both
lists with two pointers in O(n + m), which is what <code>pandas.merge_asof</code> does.
"""))

MODULE["interview"].append(("Given sorted price update times, return the price in effect at time t. What edge cases do you raise?", r"""
Use bisect_right on the times and step back one index, which gives the last update at or before t in O(log n). Edge cases: t before
the first update, which should raise or return None instead of a future price; an update stamped exactly at t, where you state whether
it counts; duplicate timestamps, where the last one should win; and a very old last update, where you may want a staleness limit. For
many queries already sorted by time, a two-pointer merge in O(n + m) beats repeated binary search.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('03-numbers-you-can-trust',
     'Prices can be stored as whole numbers of ticks instead of floats.',
     'You keep a dict of resting volume keyed by price. Compare integer tick keys with float keys: what can go wrong with floats?',
     'Integer keys hash and compare exactly, so the same price always finds the same entry. Float keys can split one price into two entries, because 0.1 + 0.2 and 0.3 are different floats, and a lookup with a computed price misses. Integer ticks also make price levels in a sorted list or heap compare cleanly, which order books depend on.'),
    ('02-returns-pnl-positions',
     'First-in, first-out accounting closes the oldest open lot first when you sell.',
     'Your FIFO lot tracker must remove the oldest lot on every sale. Which container fits, and why is a list a poor choice?',
     "A deque: <code>popleft()</code> removes the oldest lot in constant time, and new buys go on the right with <code>append</code>. A list's <code>pop(0)</code> shifts every remaining lot, so a book with many open lots slows down on every sale. If sales can match lots out of order, for example by tax lot id, you also need a dict from lot id to lot."),
]
