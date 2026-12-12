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
            "explain": "A list holds 8-byte pointers to int objects of about 28 bytes each, so roughly 36 MB. Ints from -5 to 256 are shared, but larger ones each get an object. A list over-allocates by a small fraction, not tenfold. The NumPy array stores 8 bytes per value with no objects.",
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
