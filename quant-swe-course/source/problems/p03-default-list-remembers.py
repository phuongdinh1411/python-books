PROBLEM = {
    "id": "p03-default-list-remembers",
    "learner_need": "Spot code where two calls or two names share one object without meaning to, before it corrupts data in production.",
    "starting_intuition": "Each call to a function starts fresh, so a list created in its signature is new every time.",
    "prerequisite": "You can read a Python function with a default argument and predict what one call returns.",
    "hidden_concepts": ["names point at objects", "defaults are evaluated once", "shared mutable state"],
    "expert_terms": ["mutable default argument", "aliasing"],
    "artifact": "Three tests that each expose a shared-object bug, plus the fixed code that makes them pass.",
    "extends_from": "p02-list-front-slow",
    "changed_assumption": "The code is fast enough now; the problem is that data from one call leaks into the next because two names share one object.",
    "modules": ["06-python-internals"],
    "lede": "A helper that tags orders passes every test and, in production, gives each order every tag ever added. Trace where the extra tags come from.",
    "learner_need_prose": (
        "You will write helpers that build lists of orders, tags, or errors, and review other people's. A bug where calls share one list passes every unit "
        "test that calls the function once, then in a long-running service makes each result include data from every earlier call. In a trading system that "
        "can mean orders sent with the wrong flags, and the cause is one character in a function signature."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that a function's arguments are set up fresh on each call, so <code>tags=[]</code> in the signature hands every call its "
        "own empty list, the same way a variable assigned inside the body would."
    ),
    "prerequisite_prose": (
        "All you need is to read a short function and say what one call returns. No knowledge of how Python stores objects is required yet."
    ),
    "scenario": """
A helper adds a tag to each order before it goes to the gateway:

<pre><code>def tag_order(order_id, tag, tags=[]):
    tags.append(tag)
    return {"id": order_id, "tags": tags}

print(tag_order("A1", "urgent"))   # {'id': 'A1', 'tags': ['urgent']}
print(tag_order("A2", "normal"))   # {'id': 'A2', 'tags': ['urgent', 'normal']}</code></pre>

The unit test calls it once and passes. In production, by midday every order carries hundreds of tags, including "urgent" on orders nobody marked urgent.
""",
    "prediction": {
        "prompt": "Before reading on, explain in a sentence or two where order A2's 'urgent' tag came from. Then predict what the first order's dictionary shows after the second call.",
        "feedback": """
Python created the empty list once, when the def line ran, and every call that leaves out <code>tags</code> receives that same list. The first call appended
"urgent" to it; the second call appended "normal" to the same list. So A2's tags include A1's.

The first order's dictionary also changes: it holds a reference to the same list, so after the second call it shows ['urgent', 'normal'] too. If your
guess said "both calls share one list", you have the main idea.
""",
    },
    "worked_title": "Follow the objects, not the names",
    "worked": """
Print the identity of the list in each result: <code>id(tag_order("A1", "urgent")["tags"])</code> and the same for "A2". Both print the same number, so there
is one list object. Python stored it on the function itself; you can see it with <code>tag_order.__defaults__</code>, which now holds ['urgent', 'normal'].

Count the objects in the program after 1,000 calls: one default list holding 1,000 tags, and 1,000 order dictionaries that all point at it. Any order's
"tags" field shows all 1,000. The fix creates a new list on each call:

<pre><code>def tag_order(order_id, tag, tags=None):
    tags = [] if tags is None else list(tags)
    tags.append(tag)
    return {"id": order_id, "tags": tags}</code></pre>

The <code>list(tags)</code> copy also protects a caller who passes their own list from having it changed behind their back.
""",
    "expert_name": """
A default value such as <code>[]</code> or <code>{}</code> that is created once and changed by calls is called a mutable default argument. It is one of the most
common Python bugs, which is why linters warn about it. The general idea behind it is aliasing: two names, or a name and a container slot, that refer to the
same object, so a change through one is visible through the other.

Aliasing is not always a bug; passing a large list to a function without copying it is fast for exactly this reason. It becomes a bug when the code assumes
it has its own copy. Other common forms are <code>grid = [[0] * 3] * 3</code>, which makes three references to one row, and a class attribute holding a list
that every instance shares.
""",
    "teach_back": (
        "In Python a name points at an object, and the default value in a function's signature is one object made when the function is defined. So every call "
        "that leaves out the argument shares that object, and appending to it changes it for all later calls, which is why A2 inherited A1's 'urgent' tag. The "
        "fix is to use None as the default and build a new list inside the function. The same sharing shows up whenever two names point at one mutable object. "
        "It is only a bug when code expects its own copy; for read-only data, sharing is what makes Python fast."
    ),
    "diagram": {
        "alt": "Two calls to tag_order, for orders A1 and A2, both pointing at one default list that holds urgent and normal.",
        "figcaption": "Both calls receive the same list, created when the function was defined. The second append shows up in the first order's result too.",
        "spec": {
            "archetype": "topology",
            "title": "Two calls, one default list",
            "nodes": [
                {"id": "c1", "label": "call A1", "col": 0, "row": 0},
                {"id": "c2", "label": "call A2", "col": 0, "row": 1},
                {"id": "lst", "label": "default list", "col": 1},
                {"id": "val", "label": "urgent, normal", "col": 2},
            ],
            "edges": [
                {"from": "c1", "to": "lst", "label": "tags"},
                {"from": "c2", "to": "lst", "label": "tags"},
                {"from": "lst", "to": "val"},
            ],
            "caption": "tag_order.__defaults__ holds the list that every call is changing.",
        },
    },
    "example": (
        "Suppose a risk check collects error messages with <code>def check(order, errors=[])</code> and the gateway rejects any order whose result has errors. "
        "The first bad order adds \"price outside band\" to the shared list. From then on, every order, including perfectly valid ones, comes back with that "
        "error, and the gateway rejects all trading until someone restarts the process."
    ),
    "metaphor": (
        "A mutable default is like a shared whiteboard nailed to a meeting room door. Each team that books the room without bringing its own board writes on the "
        "nailed one, and the next team walks in to find the last team's notes mixed with theirs. Bringing a fresh board each time, the None-then-new-list fix, "
        "keeps every meeting's notes separate."
    ),
    "test": (
        "Change one condition: the default is a tuple, <code>tags=()</code>, and the function does <code>tags = tags + (tag,)</code>. Predict whether calls still "
        "leak tags into each other, and explain why using what you know about mutable and immutable objects."
    ),
    "campus": (
        "A trader reports that every order from one strategy since 11:00 carries an \"iceberg\" flag, and the exchange is treating them as hidden orders. You find a "
        "flags helper with a list default in the order builder, deployed that morning. Its unit test called the helper once. You change the default to None, add "
        "a test that calls it twice, and the next deploy fixes the flags."
    ),
    "boundary": (
        "The bug needs a mutable object that is changed in place. Defaults that are numbers, strings, tuples, or None are safe, because operations on them build "
        "new objects instead of changing the shared one."
    ),
    "moves": [],
    "trap": """
The tempting fix is to clear the list at the start of the function with <code>tags.clear()</code>. It makes the next call start empty, but every earlier result
still points at the same list, so clearing it erases the tags from orders you already returned, and a caller who passed their own list loses its contents. The
fix must create a new object for each call: use None as the default and build the list inside, and copy any list the caller passes if you plan to change it.
""",
    "discrimination": {
        "prompt": "Which of these defaults can leak data between calls: n=0, name=\"\", items=[], config={}, tags=(), cache=set()? What do the leaky ones share?",
        "feedback": """
items=[], config={}, and cache=set() can leak, because lists, dicts, and sets are mutable and a call can change them in place. n=0, name="", and tags=() are
safe, because ints, strings, and tuples are immutable: any change builds a new object and rebinds the local name. So the test is whether the default can be
changed in place.
""",
    },
    "transfer": {
        "prompt": "In a class, a teammate writes <code>class Strategy: positions = {}</code> and each instance adds to self.positions. Two strategies start reporting each other's positions. Explain using this problem's idea, and fix it.",
        "feedback": """
The dict is a class attribute, created once and shared by every instance, so self.positions on two instances is one object, the same aliasing as the default
list. Create it per instance in __init__: <code>self.positions = {}</code>. The surface moved from a function default to a class body; the shared mutable object
is the same bug.
""",
    },
    "practice": {
        "worked": """
<code>row = [0, 0, 0]; grid = [row, row, row]; grid[1][2] = 7</code>. All three slots of grid point at one list, so every row now shows 7 in its last position:
[[0, 0, 7], [0, 0, 7], [0, 0, 7]]. Building rows separately, <code>[[0, 0, 0] for _ in range(3)]</code>, makes three lists, and only grid[1] changes.
""",
        "faded": {
            "prompt": "<code>def add_fill(fill, book={}): book[fill.id] = fill; return book</code> is called by two services. The first part of the fix is to change the default to None. Write the rest, then say what happens to code that relied on the old behaviour.",
            "solution": "Inside: <code>book = {} if book is None else book</code>, then add the fill and return. Any caller that relied on the function remembering fills across calls now gets a fresh dict each time, so that caller must pass its own dict in and keep it. That was hidden state; making it explicit is the point of the fix.",
        },
        "independent": {
            "prompt": "Write a test that would have caught the tag_order bug, without knowing in advance what the bug was.",
            "model": "Call the function twice with different inputs and assert each result contains only its own tag, and that the first result did not change after the second call. A good test checks both independence of results and that earlier results stay untouched.",
        },
        "transfer": {
            "prompt": "A web framework caches a user's shopping cart in a module-level dict keyed by session id, and one user starts seeing another's items after a refactor. Name the aliasing risk to look for first.",
            "model": "Look for a cart object being stored for one session and then reused for another, for example a default empty cart shared by every new session instead of a new one per session. The idea is the same: one mutable object reachable from two places that each think they own it.",
        },
    },
    "quizzes": [
        {
            "q": "Why does the second call to <code>tag_order</code> return tags from the first call?",
            "options": [
                "The default list is made once when def runs, and both calls append to that one list.",
                "Python caches each function's last return value and starts the next call from it.",
                "The order dictionary is reused between calls, so its tags field carries over.",
            ],
            "correct": 0,
            "explain": "Default values are evaluated once and stored on the function, so every call that omits the argument shares them. Python does not cache return values, and each call builds a new dictionary; only the list inside it is shared.",
        },
        {
            "q": "Which default argument is safe to use without the None pattern?",
            "options": [
                "count=0, because ints cannot change in place and a new int is built on each change.",
                "items=[], because Python makes a fresh copy of a list default for each new call.",
                "cache={}, because dicts are reset automatically when the function returns a value.",
            ],
            "correct": 0,
            "explain": "Immutable defaults cannot be modified in place, so they cannot leak. Python never copies a list default, and dicts are not reset at return; both are the classic leaky cases.",
        },
        {
            "q": "A teammate fixes the bug by calling <code>tags.clear()</code> at the start of the function. What goes wrong?",
            "options": [
                "Earlier results still share the list, so clearing it erases tags from orders already returned.",
                "The clear call raises an error on the first call, because the default list does not exist yet.",
                "The clear call is ignored, because Python does not let functions change their own defaults.",
            ],
            "correct": 0,
            "explain": "Every returned dictionary points at the one shared list, so clearing it changes them all. The default exists from the moment def runs, and functions can change their default objects, which is the bug.",
        },
        {
            "q": "<code>grid = [[0] * 3] * 3</code>, then <code>grid[0][0] = 5</code>. What does grid hold?",
            "options": [
                "[[5, 0, 0], [5, 0, 0], [5, 0, 0]], because all three rows are one list.",
                "[[5, 0, 0], [0, 0, 0], [0, 0, 0]], because * 3 builds three separate rows.",
                "[[5, 5, 5], [0, 0, 0], [0, 0, 0]], because * 3 repeats the 5 across the row.",
            ],
            "correct": 0,
            "explain": "The outer * 3 repeats a reference to the same inner list, so changing one row changes every row. A comprehension builds separate rows. The assignment sets one element, not a whole row.",
        },
        {
            "q": "Two instances of a class share a dict defined in the class body as <code>positions = {}</code>. What is the fix?",
            "options": [
                "Create the dict in __init__ with self.positions = {}, so each instance gets its own.",
                "Rename the attribute on each instance, so the two instances no longer collide.",
                "Make the dict a frozenset, so neither instance can change the shared positions.",
            ],
            "correct": 0,
            "explain": "A class attribute is one object for all instances; assigning in __init__ gives each instance a new one. Renaming does not change what the name points at, and a frozenset cannot hold the mapping or be updated at all.",
        },
    ],
    "build": {
        "goal": "Three tests that expose shared-object bugs and the fixed code that makes them pass.",
        "steps": [
            "Write tag_order as in the scenario and a test that calls it twice and checks each result has only its own tag.",
            "Write a grid builder with <code>[[0] * 3] * 3</code> and a test that changing one cell changes only that cell.",
            "Write a class with a list in its class body and a test that two instances keep separate lists.",
            "Run the tests and watch all three fail, then fix each bug and watch all three pass.",
        ],
        "check": "every test fails before its fix and passes after, and the first test also asserts the first result is unchanged after the second call.",
        "stretch": "add a linter configuration, for example Ruff's mutable-default rule, and show it flags the original tag_order.",
        "mine": (
            "Search your own code, or a project you use, for def lines with [] or {} defaults and for class bodies that hold lists or dicts. For each hit, write "
            "whether it is a real bug and what call sequence would expose it."
        ),
        "rubric": [
            ("Each bug fails first", "Every test fails on the original code."),
            ("Fixes create new objects", "Fixes use None defaults, comprehensions, and __init__ assignment."),
            ("Earlier results stay intact", "The tag test checks the first result after the second call."),
            ("Your search is concrete", "Each hit has a call sequence that would expose it, or a reason it is safe."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a fixed tag_order with a test that calls it once, which passes for the broken version too.",
        "repair": "if a test passes before the fix, make it call the function twice with different inputs and compare object identities with id().",
    },
}

PROBLEM["deeper"] = [
    ("Shared mutable state in other forms", r"""
The default-argument bug has relatives, and all of them come from one object being shared where the code expects a private copy. A
class attribute holding a list is shared by every instance:

```python
class Strategy:
    tags = []                   # one list for the class

    def tag(self, t):
        self.tags.append(t)     # every Strategy sees every tag

a, b = Strategy(), Strategy()
a.tag("momentum")
print(b.tags)                   # ['momentum']
```

Dataclasses refuse this mistake outright. <code>tags: list = []</code> in a dataclass raises <code>ValueError</code> at class creation and
tells you to use <code>field(default_factory=list)</code>.

A cache can share state too. <code>functools.lru_cache</code> returns the same object to every caller, so a caller that appends to a
cached list changes what every later caller gets. Return tuples or frozen objects from cached functions, or copy before handing out a
result.
"""),
    ("Letting tools catch it", r"""
Linters have flagged mutable defaults for years. In Ruff and flake8-bugbear the rule is B006, and B008 flags function calls in defaults,
such as <code>def f(now=datetime.now())</code>, which is evaluated once when the module loads and then frozen. Turn both on in CI.

A test that calls a function twice with no arguments and checks the second result is independent of the first catches the bug class even
where a linter cannot see it, such as state hidden in a module-level dict.
"""),
]

PROBLEM["interview"] = [
    ("What happens if you write tags: list = [] in a dataclass?", r"""
Python raises <code>ValueError</code> when the class is defined, saying mutable defaults are not allowed and suggesting
<code>default_factory</code>. Write <code>tags: list = field(default_factory=list)</code>, which calls <code>list()</code> for each new
instance. It protects against the same sharing bug as a mutable default argument.
"""),
    ("A function decorated with lru_cache returns a list. Callers report that results change over time. Why?", r"""
The cache returns the same list object to every caller. One caller mutates it, and every later cache hit returns the mutated list.
Return an immutable value, such as a tuple or a frozen dataclass, or return a copy. Add a test that mutates a result and calls again.
"""),
    ("Why is def log(msg, at=datetime.now()) a bug?", r"""
Defaults are evaluated once, when the <code>def</code> runs, so every call that omits <code>at</code> gets the time the module was
imported. Use <code>at=None</code> and set <code>at = datetime.now(timezone.utc)</code> inside, or pass a clock object in so tests
can control the time. Ruff's rule B008 flags calls like this in default values, so turn it on in CI.
"""),
]

PROBLEM["interview"].append(('Why does a list defined as a class attribute behave like a mutable default argument?', r"""
A class body runs once, so tags = [] at class level creates one list stored on the class. Every instance that reads self.tags without
assigning it finds that same list through attribute lookup, and self.tags.append changes it for all of them. Assigning self.tags = ...
creates an instance attribute and hides the shared one, which makes the bug look intermittent. Create mutable state in __init__, or use
dataclasses.field(default_factory=list), which the dataclass decorator requires for exactly this reason.
"""))

PROBLEM["recall"] = [
    'When is a default argument value created, and why does that make <code>tags=[]</code> shared across calls?',
    'Write the None pattern from memory, and say why <code>tags.clear()</code> at the top of the function is not a fix.',
    'What does <code>[[0] * 3] * 3</code> build, and how do you build three independent rows?',
]
