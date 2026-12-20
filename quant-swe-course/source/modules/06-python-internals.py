MODULE = {
    "id": "06-python-internals",
    "lede": "Explain what a Python name, object, and reference are, how memory gets freed, and why aliasing and mutable defaults cause real bugs.",
    "diagram": {
        "alt": "Two names, a and b, both point to one list object with a reference count of 2. A third name, c, points to an int object.",
        "figcaption": "Assignment never copies. a = b makes two names for one list, so a change through either name shows through both.",
        "spec": {
            "archetype": "topology",
            "title": "Names point at objects",
            "nodes": [
                {"id": "a", "label": "name a", "col": 0, "row": 0},
                {"id": "b", "label": "name b", "col": 0, "row": 1},
                {"id": "c", "label": "name c", "col": 0, "row": 2},
                {"id": "lst", "label": "list, 2 refs", "col": 1, "row": 0},
                {"id": "num", "label": "int 5, 1 ref", "col": 1, "row": 1},
            ],
            "edges": [
                {"from": "a", "to": "lst"},
                {"from": "b", "to": "lst"},
                {"from": "c", "to": "num"},
            ],
            "caption": "b.append(102) changes the one list, so a sees [100, 101, 102] too.",
        },
    },
    "example": (
        "Suppose a risk job builds a 3 × 3 grid of zeros with <code>grid = [[0] * 3] * 3</code> and then sets <code>grid[0][0] = 5</code> to record one "
        "exposure. Printing the grid shows 5 in the first column of every row. The outer list holds three references to one inner list, so the job "
        "reports the same exposure three times and nobody notices until totals stop matching."
    ),
    "metaphor": (
        "Python names work like contacts in a phone. Saving a friend's number under \"Sam\" and again under \"Samuel\" does not create a second friend; "
        "both entries ring the same phone. If Sam changes his voicemail, you hear the new one whichever contact you call. Copying the contact never "
        "copies the person."
    ),
    "test": (
        "Change one condition: the grid is built with <code>[[0] * 3 for _ in range(3)]</code> instead. Predict what <code>grid[0][0] = 5</code> "
        "does now, and how many list objects exist in each version."
    ),
    "grid": [
        ("Why did changing one variable change another one too?",
         ["Two names can point at the same object in memory.",
          "A change made through one name is seen through the other."]),
        ("A name is a label stuck on an object, not a box holding a value.",
         ["Assignment sticks another label on the same object.",
          "Only explicit copies or new expressions create new objects."]),
        ("Names, objects, references, reference counts, and the garbage collector.",
         ["Each object counts how many references point at it.",
          "The cycle collector frees groups that only point at each other."]),
        ("An object is freed when its reference count drops to zero.",
         ["<code>sys.getrefcount(x)</code> shows the count, plus one for the call itself.",
          "Objects in a reference cycle wait for the cycle collector."]),
        ("a = [100, 101]; b = a; b.append(102).",
         ["Both a and b now print [100, 101, 102].",
          "a is b returns True, because they are one object."]),
        ("The model has exceptions you must know by name.",
         ["CPython shares one object for each small int, such as 100.",
          "Default argument values are created once, when def runs."]),
    ],
    "teach_back": (
        "In Python a variable is a name that points at an object, and assignment adds another pointer instead of copying. So if a and b point "
        "at the same list and you append through b, a sees it too. Every object keeps a count of how many pointers reach it, and when the count "
        "hits zero Python frees it at once. Groups of objects that point only at each other need the separate cycle collector. The surprises "
        "come from places that create an object once and share it, like a default argument of [] or a list built with * 3, because then every "
        "call or every row shares one object without anyone noticing."
    ),
    "core": [
        ("Names, objects, and mutability", """
Every value in Python is an object with a type, a reference count, and its data. A name is bound to an object, and <code>b = a</code> binds a
second name to the same object. Whether that matters depends on mutability. Ints, floats, strings, and tuples are immutable, so
<code>x += 1</code> builds a new int and rebinds the name. Lists, dicts, and sets are mutable, so <code>lst += [1]</code> changes the one object
every name sees.

<code>is</code> asks whether two names point at the same object, and <code>==</code> asks whether two objects hold equal values. Use
<code>is</code> for <code>None</code> and almost nothing else. CPython caches small ints, from -5 to 256 up to 3.14 and up to 1,024 in 3.15, so <code>a is b</code> can be
True for 100 and False for 100,000 on the same machine, and the answer for 1,000 changed between versions. Code that relies on it breaks
without warning.
"""),
        ("How memory gets freed", """
CPython frees most objects through reference counting. Each new reference adds one, each dropped reference subtracts one, and at zero the
object is freed at once. So <code>del a</code> removes a name, and the list it pointed at is freed only if no other name or container still
refers to it.

Reference counting cannot free a cycle, such as an order that points at its book while the book points back at the order. The cyclic garbage
collector runs from time to time, finds groups nothing outside can reach, and frees them. Collection passes take time in proportion to the
objects they scan, so a service holding millions of small objects can pause. Long-running processes often call <code>gc.freeze()</code> after
start-up so the collector stops rescanning objects that live forever. And freed memory often stays inside Python's allocator, so the process's
size can stay high after objects are gone.
"""),
        ("The data model: making your objects behave", """
Python's built-in behaviour runs through special methods. <code>len(x)</code> calls <code>x.__len__()</code>, <code>x == y</code> calls
<code>__eq__</code>, and a dict uses <code>__hash__</code> to place a key. The rule that ties them together: if <code>a == b</code>, then
<code>hash(a) == hash(b)</code>. Define <code>__eq__</code> without <code>__hash__</code> and Python makes your objects unhashable, so they
cannot be dict keys.

Two tools make this easy and safe for value types such as a price or an order id. <code>@dataclass(frozen=True)</code> generates
<code>__eq__</code> and a matching <code>__hash__</code> and blocks changes after creation. <code>__slots__</code> removes the per-instance
dict, which can cut memory by about half for small objects. Holding ten million fills, that difference is gigabytes.
"""),
    ],
    "small_case": """
Trace three short snippets and predict each output before you read the answer.

<pre><code>a = [100, 101]
b = a
b.append(102)
print(a)            # [100, 101, 102]: one list, two names

def add(fill, fills=[]):
    fills.append(fill)
    return fills
add(1); print(add(2))   # [1, 2]: the default list was made once, at def time

grid = [[0] * 3] * 3
grid[0][0] = 5
print(grid)         # [[5, 0, 0], [5, 0, 0], [5, 0, 0]]: three references to one row</code></pre>

Count the objects: the first snippet has one list, the second has one default list shared by every call that omits <code>fills</code>, and the
third has two lists, one outer and one inner, where you wanted four. The fixes are <code>b = a.copy()</code>, <code>fills=None</code> with a new
list inside the function, and <code>[[0] * 3 for _ in range(3)]</code>.
""",
    "campus": (
        "A teammate's helper <code>def tag_orders(order, tags=[])</code> adds a tag to each order before it goes to the gateway. In testing every order "
        "looks fine, because each test calls the function once. In production the default list grows with every call, so by lunch each order carries "
        "every tag from every earlier order. You find it by printing <code>id(tags)</code> on two calls and seeing the same number."
    ),
    "boundary": (
        "Reference counting and the global interpreter lock describe the default CPython build. PyPy uses a different garbage collector, and the "
        "free-threaded CPython builds from 3.13 change how reference counts are updated, so timing and memory details differ there."
    ),
    "trap": """
The tempting belief is that assignment copies, as it seems to in many other languages. It is tempting because with ints and strings Python behaves
exactly as if it copied: <code>x = y; x += 1</code> leaves <code>y</code> alone.

The grid snippet breaks the belief. <code>[[0] * 3] * 3</code> looks like it builds three rows, but <code>* 3</code> repeats the reference to one row,
so one assignment shows up three times. The same thing happens with a default argument, a class attribute holding a list, or a list passed into a
function that appends to it.

The repair is a habit: whenever you see a mutable object, ask who else holds a reference to it. Create new objects explicitly with a comprehension or
<code>.copy()</code>, and use <code>copy.deepcopy</code> when the object contains other mutable objects.
""",
    "moves": [
        ("measure-before-tuning",
         "When memory looks too high, measure where it goes before you change classes. <code>tracemalloc</code> snapshots show which lines allocated the "
         "most memory, and <code>sys.getsizeof</code> shows one object's own size. On a list of ten million small objects, a snapshot tells you whether "
         "<code>__slots__</code> is worth adding or whether a NumPy array would remove the objects entirely."),
    ],
    "recall": [
        "What does <code>b = a</code> do to the list a points at?",
        "Why does a default argument of [] keep values between calls?",
        "When does reference counting fail to free memory, and what frees it then?",
    ],
    "show": (
        "Write three small functions that each contain an aliasing bug of a different kind: a shared default, a shared row, and a caller's list modified "
        "inside a function. For each, write a test that fails because of the bug, then fix it and show the test passing."
    ),
    "practice": {
        "worked": """
<code>x = (1, [2, 3])</code>, then <code>x[1].append(4)</code>. A tuple is immutable, so you cannot rebind <code>x[1]</code> to a new object. But
<code>x[1]</code> is a list, and the list is mutable, so appending works and <code>x</code> becomes <code>(1, [2, 3, 4])</code>. Immutability is
shallow: it fixes which objects the tuple points at, not what those objects contain. It also makes <code>hash(x)</code> raise
<code>TypeError</code>, because a list inside makes the tuple unhashable.
""",
        "faded": {
            "prompt": """
<code>funcs = [lambda: i for i in range(3)]</code>, then <code>[f() for f in funcs]</code>. Each lambda refers to the name <code>i</code>, not to its
value when the lambda was made. Predict the output, then give a one-line fix.
""",
            "solution": """
The output is <code>[2, 2, 2]</code>, because all three lambdas read <code>i</code> after the loop has finished. Bind the current value with a default
argument: <code>[lambda i=i: i for i in range(3)]</code> gives <code>[0, 1, 2]</code>.
""",
        },
        "independent": {
            "prompt": """
A class <code>Order</code> defines <code>__eq__</code> comparing order ids, and someone tries to put orders in a set. What happens, and how do you fix it
so equal orders collapse to one set entry?
""",
            "model": """
Defining <code>__eq__</code> without <code>__hash__</code> sets <code>__hash__</code> to <code>None</code>, so adding an order to a set raises
<code>TypeError: unhashable type</code>. Add <code>__hash__</code> returning <code>hash(self.order_id)</code>, or use <code>@dataclass(frozen=True)</code>
with only the id compared. A good answer states the rule that equal objects must have equal hashes.
""",
        },
        "transfer": {
            "prompt": """
In JavaScript, a teammate writes <code>const defaults = {limit: 100}; function cfg(opts = defaults) { opts.limit += 1; return opts; }</code>. Does the
same shared-object bug happen? Explain using this module's model.
""",
            "model": """
Yes. JavaScript evaluates default parameters at each call, but here the default points at one existing object, <code>defaults</code>, so every call
mutates it and the limit grows. The model carries over: names point at objects, and a shared mutable object changes for every holder. Fix it by
returning a new object, for example <code>{...defaults, limit: defaults.limit + 1}</code>.
""",
        },
    },
    "quizzes": [
        {
            "q": "After <code>a = [1]; b = a; b.append(2)</code>, what does <code>a</code> print, and why?",
            "options": [
                "[1, 2], because b is a second name for the same list object.",
                "[1], because assignment made b an independent copy of the list.",
                "An error, because a list cannot have two names in one scope.",
            ],
            "correct": 0,
            "explain": "Assignment binds another name to the existing object, so the append is visible through a. Python copies only when you ask, with a.copy() or a slice. Any number of names may point at one object.",
        },
        {
            "q": "Why does <code>def add(x, acc=[])</code> keep values from earlier calls?",
            "options": [
                "The default list is created once when def runs, and every call that omits acc shares it.",
                "Python caches each function's return value, so the second call returns the first result.",
                "The list is a global variable, because names defined in a signature live at module level.",
            ],
            "correct": 0,
            "explain": "Default values are evaluated once and stored on the function, in add.__defaults__. Python does not cache return values unless you add functools.cache, and parameters are local names whose default object is shared by every call.",
        },
        {
            "q": "<code>a = int(\"100\"); b = int(\"100\")</code> gives <code>a is b</code> as True, while the same lines with 100000 give False. Why?",
            "options": [
                "CPython keeps one shared object for each small int, so only small values reuse an object.",
                "Python stores ints above 255 as floats, so is compares two different types.",
                "is compares values rounded to three digits, so 1000 and 1000 lose precision.",
            ],
            "correct": 0,
            "explain": "Small ints are cached as an implementation detail, from -5 to 256 up to CPython 3.14 and up to 1,024 in 3.15, so equal small ints are the same object, while larger ones built at run time are not. Constants written twice in one compiled block can also share an object, which is why the stem builds the values with int(). Ints are never stored as floats, and is compares identity, not values. Use == to compare numbers.",
        },
        {
            "q": "A book object points at its orders and each order points back at the book. You delete every name for the book. When is the memory freed?",
            "options": [
                "When the cyclic garbage collector runs, since the counts in the cycle never reach zero.",
                "At once, since deleting the last name drops every count in the group to zero.",
                "Never, since CPython cannot free objects that refer to each other in a cycle.",
            ],
            "correct": 0,
            "explain": "Each object in the cycle is still referenced by another member, so reference counting alone leaves them alive. The cycle collector exists for exactly this case and frees the group on a later pass. Weak references can break such cycles if you need prompt freeing.",
        },
        {
            "q": "You define <code>__eq__</code> on a class and forget <code>__hash__</code>. What happens when you use an instance as a dict key?",
            "options": [
                "It raises TypeError, because defining __eq__ alone sets __hash__ to None.",
                "It works, but every instance hashes to 0, so lookups slow down to O(n).",
                "It works, using the object's id, so equal objects land in different slots.",
            ],
            "correct": 0,
            "explain": "Python removes the inherited identity hash when you override equality, to stop equal objects from hashing differently. The id-based hash is what you get only when you define neither method. Without __hash__, instances cannot be keys at all.",
        },
        {
            "q": "A service holds ten million small fill objects. Which change cuts their memory the most without changing the code that uses them?",
            "options": [
                "Add __slots__ to the class, removing the per-instance dict from every object.",
                "Call gc.collect() after each batch, freeing the space the objects are using.",
                "Delete unused methods from the class, shrinking the size of every instance.",
            ],
            "correct": 0,
            "explain": "Each normal instance carries its own attribute dict, and __slots__ replaces it with fixed slots, often halving the size. gc.collect frees unreachable cycles, not live objects, and methods live on the class, not on each instance, so deleting them saves nothing per object.",
        },
    ],
    "build": {
        "goal": "A short test file that demonstrates five Python object-model behaviours and the fix for each, as passing tests.",
        "steps": [
            "Write a test showing two names for one list, and a fix with copy that makes the test assert independence.",
            "Write tests for the shared default argument, the repeated row in <code>[[0] * 3] * 3</code>, and late-binding lambdas.",
            "Write a test that a class with __eq__ but no __hash__ cannot go in a set, and a fixed version that can.",
            "Use tracemalloc to measure one million instances with and without __slots__ and assert the slots version uses less.",
        ],
        "check": "every test passes, each bug has a failing assertion before its fix, and the slots measurement prints both totals.",
        "stretch": "build a reference cycle between two objects, delete the names, and show with gc.collect() and a weakref callback when they are freed.",
        "mine": (
            "Search code you have written for one place where a mutable object is shared without your intent, such as a default argument, a class "
            "attribute, or a cached return value. Write the input that exposes it and the one-line fix."
        ),
        "rubric": [
            ("Each bug is shown failing", "Every behaviour has an assertion that fails before the fix."),
            ("Fixes create new objects explicitly", "Fixes use copy, a comprehension, or None as a default."),
            ("Hash rule is stated", "The set test comments that equal objects must have equal hashes."),
            ("Memory is measured", "The slots comparison prints two numbers from tracemalloc."),
        ],
        "threshold": "all four rows pass, and your note on your own code names a real shared object.",
        "weak": "tests that only show the fixed version, which prove the fix works but not that you understood the bug.",
        "repair": "if a bug test passes before the fix, draw the names and objects as in the diagram and find where you created a new object by accident.",
    },
    "glossary": [
        ("Reference", "A pointer from a name or a container to an object. Assignment creates references, not copies."),
        ("Reference counting", "CPython's main way of freeing memory: an object is freed when nothing refers to it."),
        ("Garbage collector", "The CPython pass that finds and frees groups of objects that only refer to each other."),
        ("Mutable", "An object whose contents can change in place, such as a list or dict."),
        ("Data model", "Python's set of special methods, such as __len__ and __eq__, that built-in operations call."),
        ("__slots__", "A class setting that replaces each instance's attribute dict with fixed slots, saving memory."),
    ],
}

MODULE["deeper"] = [
    ("From source to bytecode", r"""
CPython compiles each function to bytecode once, when the <code>def</code> runs, and then a loop in C executes one instruction at a
time. The <code>dis</code> module shows you the instructions. For a function that adds up a list of fills you will see something like
this, though the exact names change between Python versions:

```text
LOAD_FAST     fills
GET_ITER
FOR_ITER      (to end)
STORE_FAST    f
LOAD_FAST     s
LOAD_FAST     f
BINARY_OP     +=
STORE_FAST    s
JUMP_BACKWARD (to FOR_ITER)
```

Every <code>+=</code> in that loop is a dispatch, a type check, an int allocation, and a reference count update. That is why a Python
loop over a million numbers takes tens of milliseconds while <code>np.sum</code> on the same numbers takes well under one: NumPy runs
one C loop over raw machine numbers. Since 3.11 CPython specializes instructions it sees used the same way, for example an add that
always sees two ints, which made ordinary code noticeably faster. It does not change the cost model. Work done per element in Python
is expensive, and work handed to C in one call is cheap.

Local variables live in a fixed array and load by index, while globals and builtins need a dict lookup. In older code you will see
<code>sqrt = math.sqrt</code> before a hot loop for this reason. On current versions the gain is small, so measure before you do it.
"""),
    ("Scopes and closures", r"""
Python looks a name up in four places, in order: the local function, any enclosing functions, the module's globals, and the builtins.
Assigning to a name anywhere in a function makes it local for the whole function. So reading a global and then assigning to it in the
same function raises <code>UnboundLocalError</code> on the read. <code>global</code> and <code>nonlocal</code> change that rule, and
needing either one is often a sign the state belongs in an object.

A closure keeps a reference to the variable, not a copy of its value. That causes a bug that shows up in callback code:

```python
handlers = [lambda: i for i in range(3)]
print([h() for h in handlers])      # [2, 2, 2]: all three read the same i

handlers = [lambda i=i: i for i in range(3)]
print([h() for h in handlers])      # [0, 1, 2]: default captured at definition
```

Each lambda looks up <code>i</code> when it runs, and by then the loop has finished. Binding it as a default argument, or using
<code>functools.partial</code>, freezes the value at the moment the function is made. You will meet the same bug when you register one
callback per symbol in a loop and every callback handles the last symbol.
"""),
    ("Iterators and generators", r"""
A <code>for</code> loop calls <code>iter()</code> on its object and then <code>next()</code> until <code>StopIteration</code>. A list
gives a fresh iterator each time. A generator is its own iterator, so you can read it once:

```python
squares = (x * x for x in range(3))
print(sum(squares), sum(squares))   # 5 0: the second sum sees nothing
```

This bites when a function receives "something iterable", checks it with one pass, and then processes it with a second pass that sees
nothing. Convert to a list when you need two passes, or take an <code>Iterator</code> type hint so the caller knows.

Generators keep only their current state, so they process a 50 GB file line by line in constant memory:

```python
def fills(path):
    with open(path) as f:
        for line in f:
            exec_id, qty, px = line.rstrip().split(",")
            yield exec_id, int(qty), px

big = (q for _, q, _ in fills("fills.csv") if q > 10_000)
```

Nothing is read until something consumes <code>big</code>. The <code>with</code> block also closes the file when the generator
finishes or is garbage collected. A generator abandoned halfway keeps its file open until then, so long-running services close them
explicitly with <code>gen.close()</code> or <code>contextlib.closing</code>.
"""),
    ("Where an attribute comes from", r"""
<code>obj.name</code> runs a lookup with a fixed order. Python first checks the class and its parents for a data descriptor, which is
an object that defines <code>__get__</code> and <code>__set__</code>, such as a <code>property</code>. If there is none, it checks the
instance's own <code>__dict__</code>. Then it falls back to anything else on the class, such as a plain method. Only if all of that
fails does it call <code>__getattr__</code>.

That order explains several everyday behaviors. A <code>property</code> wins over an instance attribute of the same name, so you can
add validation to a field without changing callers:

```python
class Order:
    def __init__(self, qty: int):
        self.qty = qty            # goes through the property setter

    @property
    def qty(self) -> int:
        return self._qty

    @qty.setter
    def qty(self, value: int) -> None:
        if value <= 0:
            raise ValueError(f"qty must be positive, got {value}")
        self._qty = value
```

Methods are descriptors too. <code>order.cancel</code> builds a bound method that remembers <code>order</code>, which is why you can
pass <code>order.cancel</code> as a callback. <code>__slots__</code> works by putting one descriptor per field on the class, which is
how it removes the instance dict.
"""),
    ("Copies, views, and pandas", r"""
<code>b = a</code> copies a reference. <code>a.copy()</code> or <code>copy.copy(a)</code> makes a shallow copy: a new outer container
that holds the same inner objects. <code>copy.deepcopy(a)</code> copies the inner objects too, at a much higher cost. A shallow copy of
a dict of lists still shares the lists, so appending to one of them shows up in both.

NumPy slicing makes a view that shares memory with the original, so <code>window = prices[10:20]; window[:] = 0</code> zeroes part of
<code>prices</code>. Fancy indexing with a list or a mask makes a copy. pandas has had a long-standing confusion here, warned about by
<code>SettingWithCopyWarning</code>: <code>df[df.px > 0]["qty"] = 0</code> may change a temporary copy and leave <code>df</code>
untouched. pandas 3.0 makes copy-on-write the default, so every derived object behaves like a copy and that chained assignment never
changes <code>df</code>. Write <code>df.loc[df.px > 0, "qty"] = 0</code>, which is correct under every version.
"""),
    ("Context managers and cleanup", r"""
A <code>with</code> block calls <code>__enter__</code> at the start and <code>__exit__</code> at the end, including when an exception
escapes. That is how files close, locks release, and transactions commit or roll back without a <code>try</code> and
<code>finally</code> in every caller. <code>contextlib.contextmanager</code> turns a generator into one:

```python
import time
from contextlib import contextmanager

@contextmanager
def timed(label: str, log: list):
    start = time.perf_counter_ns()
    try:
        yield
    finally:
        log.append((label, time.perf_counter_ns() - start))

log = []
with timed("load", log):
    rows = sum(1 for _ in range(1_000_000))
```

Do not rely on <code>__del__</code> for cleanup. It runs when the reference count reaches zero, which in CPython is usually right
away, but objects in a cycle wait for the garbage collector, and an exception during interpreter shutdown may skip it. A database
connection closed in <code>__del__</code> works in tests and leaks in production.
"""),
]

MODULE["interview"] = [
    ("What is the difference between is and ==, and why can 256 is 256 behave differently from 100000 is 100000?", r"""
<code>==</code> calls <code>__eq__</code> and compares values. <code>is</code> compares object identity. CPython keeps one shared
object for each small int, from -5 to 256 up to 3.14 and up to 1,024 in 3.15, so two names holding 256 point at the same object. Larger
ints are created on demand and may or may not be shared, depending on how the code was compiled and which version runs it. So <code>is</code> on numbers or strings is a bug waiting for an
input that changes the answer. Use it for <code>None</code> and for sentinel objects you created.
"""),
    ("A list of callbacks created in a loop all act on the last item. Explain and fix.", r"""
Closures capture the variable, not its value at creation. All the functions share the loop variable and read it after the loop has
ended. Fix it by binding the value when the function is made: a default argument <code>lambda s=s: handle(s)</code>,
<code>functools.partial(handle, s)</code>, or a factory function that takes the value as a parameter.
"""),
    ("How does CPython free memory, and why can a process stay large after you delete a big structure?", r"""
Reference counting frees an object as soon as its count reaches zero, and a cyclic collector finds groups that only refer to each
other. Freed small objects go back to Python's own allocator pools, which keep the memory for reuse instead of returning it to the
operating system. Fragmentation can leave a pool mostly empty but still held. Large buffers, such as NumPy arrays, use the system
allocator and are usually returned. So RSS can stay flat after a <code>del</code> even with no leak, and you confirm a leak by
watching growth over repeated cycles of the same work.
"""),
    ("When would you use a generator instead of returning a list?", r"""
When the data is large or unbounded, such as a file or a stream, and the consumer processes one item at a time, so memory stays
constant. Also when the consumer may stop early, because the producer does no wasted work. Return a list when the caller needs
<code>len</code>, indexing, or more than one pass, and say that a generator can be consumed only once.
"""),
]

MODULE["deeper"].append(("Decorators, and what functools.wraps keeps", r"""
A decorator is a function that takes a function and returns a replacement. <code>@retry(times=3)</code> above a definition means
<code>fetch = retry(times=3)(fetch)</code>, and it runs once, when the module is imported. A decorator with arguments therefore has three
layers: the outer call takes the arguments, the middle one takes the function, and the inner one runs on every call.

```python
import functools, time

def retry(times: int = 3, delay: float = 0.5, on: tuple = (ConnectionError,)):
    def decorate(fn):
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            for attempt in range(1, times + 1):
                try:
                    return fn(*args, **kwargs)
                except on:
                    if attempt == times:
                        raise
                    time.sleep(delay * 2 ** (attempt - 1))
        return wrapper
    return decorate

@retry(times=3, delay=0.2)
def fetch_universe(day: str) -> list[str]:
    "Download the trading universe for one day."
    ...
```

Without <code>functools.wraps</code>, the decorated function's <code>__name__</code> is "wrapper" and its docstring is gone, so logs,
tracebacks, and profilers all name the wrong thing. <code>wraps</code> copies the name, qualified name, module, and docstring, and it
sets <code>__wrapped__</code> to the original, which <code>inspect.signature</code> and test code use to reach the undecorated function.

Stacked decorators apply bottom up, so <code>@a</code> over <code>@b</code> gives <code>a(b(f))</code>, and
a timing decorator above a retry decorator measures all the attempts together. Catch only the errors that are worth retrying, because
catching <code>Exception</code> retries bugs too. And only retry calls that are safe to repeat, which for an order submission means the
request carries an idempotency key.
"""))

MODULE["interview"].append(("Write a decorator that retries a function on connection errors. What must it preserve?", r"""
Three layers: retry(times, delay) returns decorate(fn), which returns wrapper(*args, **kwargs). The wrapper loops over attempts, returns
on success, catches only the listed exception types, sleeps with exponential backoff, and re-raises on the last attempt. Use
functools.wraps so the name, docstring, and __wrapped__ survive for logs and tests. Then add the judgment: retry only idempotent calls,
add jitter so many clients do not retry in step, and cap the total time so a caller is not blocked for minutes.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('04-python-cost-model',
     'A Python list of a million small ints takes about 36 MB; a NumPy int64 array takes about 8 MB.',
     'Using names, objects, and references, explain where the 36 MB goes and why the NumPy array is so much smaller.',
     'The list holds a million 8-byte references, about 8 MB, and each reference points at a separate int object of about 28 bytes, about 28 MB more, because every Python value is a full object with a reference count and a type pointer. A NumPy int64 array stores the raw 8-byte values with no objects, so it needs about 8 MB. Only the cached small ints are shared.'),
    ('04-python-cost-model',
     'A list is a mutable container: <code>append</code> changes the same list in place.',
     "In a coding round you write <code>def window_max(prices, k, out=[])</code> and append each window's maximum to <code>out</code>. The first example passes and the second returns extra values at the front. Explain why.",
     'The default list is created once, when <code>def</code> runs, and every call that omits <code>out</code> appends to that same list. The first call leaves its maxima in it, so the second call starts with them already there. Use <code>out=None</code> and create a new list inside the function, or return a fresh list built inside the call. The bug hides in a single test and appears as soon as two calls share a process.'),
]
