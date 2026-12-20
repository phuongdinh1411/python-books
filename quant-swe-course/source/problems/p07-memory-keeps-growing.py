PROBLEM = {
    "id": "p07-memory-keeps-growing",
    "learner_need": "Find what is holding memory in a long-running process, instead of restarting it on a timer.",
    "starting_intuition": "Python frees memory automatically, so steady growth must be a bug in a library or in Python itself.",
    "prerequisite": "You can read a decorator in Python and multiply a request rate by a duration.",
    "hidden_concepts": ["references that never go away", "caches that never hit", "comparing memory snapshots"],
    "expert_terms": ["memory leak", "unbounded cache"],
    "artifact": "A short report from two memory snapshots that names the line holding memory, with the fix and a before-and-after chart.",
    "extends_from": "p06-find-the-slow-step",
    "changed_assumption": "The job is fast enough now; the resource that runs out is memory instead of time.",
    "modules": ["06-python-internals", "10-debugging-and-profiling", "11-operating-systems"],
    "lede": "A pricing worker grows by about 1 GB an hour and is killed every six hours. Find the line that keeps the memory, using evidence instead of guesses.",
    "learner_need_prose": (
        "You will run services that stay up for days: pricing workers, feed handlers, API servers. When one grows a little every hour, the usual reaction is a "
        "scheduled restart, which hides the problem until traffic doubles and the restart is no longer frequent enough. Finding the line that holds memory "
        "takes about twenty minutes with the right measurement, and the fix is often one line."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that Python manages memory for you, so growth must come from a C library, a bug in the interpreter, or memory "
        "fragmentation, none of which your code can fix."
    ),
    "prerequisite_prose": (
        "All you need is to read a function with a decorator on it, and to multiply 2,000 requests a second by 600 seconds."
    ),
    "scenario": """
A pricing worker in a container with a 6 GB memory limit answers about 2,000 requests a second. Its memory rises by about 1 GB an hour, and every six hours or
so the container is killed with exit code 137 and restarted. The pricing function looks like this:

<pre><code>@functools.lru_cache(maxsize=None)
def price(symbol, request_ts):
    curve = load_curve(symbol)
    return curve.value_at(request_ts)</code></pre>

Someone added the cache last month to avoid reloading curves. The team has a ticket to restart the worker every four hours.
""",
    "prediction": {
        "prompt": "Before reading on, explain where you think the memory goes, and predict whether the cache is making the worker any faster.",
        "feedback": """
The cache key includes <code>request_ts</code>, the time of each request, which is different on almost every call. So every call adds a new entry and almost
none ever reuse one. With <code>maxsize=None</code>, nothing is ever removed, so the cache grows by about 2,000 entries a second for as long as the worker runs.

It is also not making the worker faster, because a cache only helps when keys repeat. If your guess pointed at the cache and its timestamp key, you have the
main idea.
""",
    },
    "worked_title": "Take two memory snapshots and compare them",
    "worked": """
In a staging copy fed with recorded traffic, start <code>tracemalloc</code>, wait for the worker to warm up, take a snapshot, wait ten minutes, and take another.
<code>snapshot2.compare_to(snapshot1, "lineno")</code> lists the source lines whose allocations grew the most. The top line is inside
<code>functools</code>'s cache wrapper, up about 170 MB, with about 1.2 million new allocations.

Check that against the traffic: 2,000 requests a second × 600 seconds = 1,200,000 calls, each adding one cache entry. At roughly 140 bytes per entry for the key
tuple, the result, and the cache's bookkeeping, that is about 1,200,000 × 140 ≈ 168 MB in ten minutes, or about 1 GB an hour. The numbers match the graph.

The fix keys the cache by what changes the curve, the symbol and the curve's date, and bounds it:
<code>@lru_cache(maxsize=10_000)</code> on <code>load_curve(symbol, curve_date)</code>, with <code>value_at(request_ts)</code> computed outside the cache. After the
change, two snapshots ten minutes apart show no growth, and the hit rate is above 99%.
""",
    "expert_name": """
Memory that a program keeps holding after it stops needing it is called a memory leak. In Python, objects are freed when nothing refers to them, so a Python
leak is almost always a reference that never goes away: an ever-growing list, a dict used as a registry, or, as here, an unbounded cache, one with no size limit
and no expiry.

Two more points come with the name. <code>tracemalloc</code> sees only memory Python allocates itself, so growth inside NumPy, Arrow, or a C library needs a tool
such as <code>memray</code>. And the process size the operating system reports can stay high even after Python frees objects, because Python's allocator keeps
freed memory for reuse, so compare snapshots of live allocations instead of judging from the process size alone.
""",
    "teach_back": (
        "The worker grew because its cache used the request time as part of the key. Every request has a new time, so every request added an entry and none was "
        "ever reused or removed. Two memory snapshots ten minutes apart pointed at the cache, and the arithmetic, 2,000 entries a second at about 140 bytes each, "
        "matched the 1 GB an hour on the graph. Keying the cache by symbol and curve date and giving it a size limit stopped the growth and made the cache useful. "
        "Snapshots of Python allocations miss memory used inside C libraries, so when they show nothing, the growth is somewhere else."
    ),
    "diagram": {
        "alt": "Memory over time: a line rising about 1 GB an hour until it reaches the 6 GB limit at about six hours, and a flat line after the fix.",
        "figcaption": "Before the fix, memory climbs steadily until the container's limit kills the process. After keying and bounding the cache, it stays flat.",
        "spec": {
            "archetype": "curve",
            "title": "Worker memory before and after the cache fix",
            "xlabel": "hours since start",
            "ylabel": "memory used",
            "shape": "line",
            "points": [
                {"x": 0.15, "y": 0.2, "label": "1 h: about 1.5 GB"},
                {"x": 0.85, "y": 0.85, "label": "6 h: 6 GB limit, exit 137"},
                {"x": 0.85, "y": 0.12, "label": "after fix: flat near 0.6 GB"},
            ],
            "caption": "2,000 new cache entries a second × 140 bytes ≈ 1 GB an hour.",
        },
    },
    "example": (
        "Suppose a market data recorder keeps a dict from order id to order so it can match later updates, and removes an entry when the order is filled or "
        "cancelled. Orders that expire at the close never get a fill or cancel message, so their entries stay forever. With about 300,000 expiring orders a day, "
        "the dict grows by roughly 100 MB a day, and the recorder dies on the eleventh trading day after a restart."
    ),
    "metaphor": (
        "An unbounded cache is like a receptionist who keeps a copy of every visitor's badge in a drawer, in case they come back. If visitors return, it saves "
        "time. If every visitor is new, the drawer fills up, nobody is ever helped by it, and one day the drawer will not close."
    ),
    "test": (
        "Change one condition: the cache keeps <code>maxsize=None</code> but the key is only the symbol. Predict how large the cache can grow and whether it helps "
        "speed, given 8,000 symbols."
    ),
    "campus": (
        "Your team inherits a reference-data service that someone set to restart every four hours \"for stability\". You remove the restart in staging, run "
        "recorded traffic, and take two snapshots an hour apart. They show a dict of client sessions that is added to on connect and never cleaned up on "
        "disconnect. Removing entries on disconnect keeps memory flat, and the restart job is deleted."
    ),
    "boundary": (
        "Snapshot comparison finds Python-level references. Growth inside native libraries, or memory the allocator has freed but not returned to the operating "
        "system, does not show in it, and needs native profiling or a look at the process's memory map instead."
    ),
    "moves": [
        ("measure-before-tuning",
         "Measure before you change anything. Two snapshots and one line of arithmetic named the cause; a scheduled restart, a bigger memory limit, or switching "
         "allocators would each have hidden it."),
    ],
    "trap": """
The tempting fix is to raise the container's memory limit or restart the worker more often. Both stop the crash this week. Neither stops the growth, so when
traffic rises from 2,000 to 6,000 requests a second, memory grows three times faster and the new limit or schedule is wrong again. Measure the growth, find the
reference that holds it, and bound or remove that reference; then size the limit from the steady-state memory you measured.
""",
    "discrimination": {
        "prompt": "Two snapshots ten minutes apart show Python allocations flat at 400 MB, while the container's memory rises from 2 GB to 3 GB. What does that tell you, and where would you look next?",
        "feedback": """
The growth is not in objects Python allocated, because those are flat. Look at native memory: buffers held by NumPy, Arrow, or a C extension, which a tool such
as memray with native tracking shows, or allocator fragmentation, where freed memory cannot be returned. The snapshot result rules out the Python-level
reference you would otherwise hunt for.
""",
    },
    "transfer": {
        "prompt": "A browser tab for a trading dashboard uses more and more memory during the day until it slows down. Which ideas from this problem apply, and how would you find the cause?",
        "feedback": """
The same idea applies: something keeps references that are never released, such as an array of every price update kept for a chart, or event listeners added on
each refresh and never removed. Take two heap snapshots in the browser's developer tools a few minutes apart and compare them, which lists the objects that grew,
exactly like tracemalloc's comparison.
""",
    },
    "practice": {
        "worked": """
A service keeps <code>seen_ids = set()</code> to drop duplicate messages and adds every id it sees. At 5,000 messages a second and about 100 bytes per id in the
set, it grows by 5,000 × 100 = 500 KB a second, about 1.8 GB an hour. Duplicates only arrive within 60 seconds of the original, so keeping ids for 60 seconds,
in a dict of id to arrival time cleaned every second, caps the set at about 5,000 × 60 = 300,000 ids, about 30 MB.
""",
        "faded": {
            "prompt": "A cache is keyed by (symbol, minute) with maxsize=None. There are 3,000 symbols and the service runs for 8 hours a day. Estimate the number of entries at the end of a day. Start with the number of minutes.",
            "solution": "8 hours is 480 minutes, so up to 3,000 × 480 = 1,440,000 entries per day if every symbol is priced every minute, and it keeps growing over the following days. A maxsize of a few times 3,000, or clearing entries older than a few minutes, keeps it bounded.",
        },
        "independent": {
            "prompt": "Write the steps you would follow, with commands or code, to find what is growing in a Python service you can restart in staging.",
            "model": "Start tracemalloc at start-up, replay realistic traffic, take a snapshot after warm-up and another after ten minutes, and print the top 10 lines of snapshot2.compare_to(snapshot1, 'lineno'). Multiply the growth rate you see by the traffic rate to check it explains the graph. If Python allocations are flat, switch to native profiling. A good answer compares two snapshots rather than reading one.",
        },
        "transfer": {
            "prompt": "A Java service's heap grows until garbage collection runs constantly. A colleague proposes a bigger heap. What would you ask for first, using this problem's method?",
            "model": "Ask for two heap dumps taken some minutes apart and a comparison of which classes grew, which is the Java version of comparing snapshots. A growing collection of entries that are never removed is the usual cause, the same as the Python cache. A bigger heap only delays the constant collections.",
        },
    },
    "quizzes": [
        {
            "q": "Why did <code>lru_cache(maxsize=None)</code> on <code>price(symbol, request_ts)</code> grow without limit?",
            "options": [
                "Each request has a new timestamp, so every call adds an entry and none is ever removed.",
                "lru_cache copies the whole curve for each call, so each entry holds megabytes of data.",
                "lru_cache never frees memory in Python 3, so any cache grows forever whatever its keys.",
            ],
            "correct": 0,
            "explain": "Unique keys mean no hits and constant inserts, and maxsize=None means no evictions. Each entry holds a small result, about 140 bytes in total here, and a bounded lru_cache does evict old entries.",
        },
        {
            "q": "2,000 requests a second each add about 140 bytes to a cache. Roughly how fast does memory grow?",
            "options": [
                "About 1 GB an hour, since 2,000 × 140 × 3,600 is about 1.0 × 10^9 bytes.",
                "About 280 KB an hour, since 2,000 × 140 is 280,000 bytes in total.",
                "About 1 MB an hour, since the cache stores only a reference per request.",
            ],
            "correct": 0,
            "explain": "2,000 × 140 = 280 KB a second, and an hour has 3,600 seconds, so about 1 GB. The second option forgets to multiply by time, and the third ignores that each entry keeps its key tuple and result alive.",
        },
        {
            "q": "Why is a scheduled restart every four hours a poor fix?",
            "options": [
                "The growth continues, so higher traffic makes memory hit the limit before the next restart.",
                "Restarts are forbidden in containers, because the platform treats them as a crash loop.",
                "Restarts free memory too slowly, because Python returns memory to the OS after a delay.",
            ],
            "correct": 0,
            "explain": "Growth scales with traffic, so a schedule tuned for today breaks when volume rises, and every restart drops in-flight work. Containers restart processes fine, and a restart frees all of a process's memory at once.",
        },
        {
            "q": "Python allocation snapshots are flat while the process's memory keeps rising. What does that suggest?",
            "options": [
                "The growth is outside Python's own allocations, such as native buffers or fragmentation.",
                "The snapshots are wrong, since tracemalloc misses objects created inside functions.",
                "The growth is in the garbage collector, which keeps a copy of every freed object.",
            ],
            "correct": 0,
            "explain": "tracemalloc tracks every Python allocation, so flat snapshots rule out a Python-level reference. Native libraries and allocator behaviour sit outside its view. The collector does not keep copies of freed objects.",
        },
        {
            "q": "What is the best fix for the pricing cache?",
            "options": [
                "Cache curves by symbol and curve date with a size limit, and compute the value outside.",
                "Keep the key, set maxsize to one million, and restart the worker once a day instead.",
                "Remove the cache, since caching never helps a service with 2,000 requests a second.",
            ],
            "correct": 0,
            "explain": "Keying by what changes the curve gives reuse, and the limit bounds memory, so the cache becomes fast and safe. A bounded cache with a unique key still never hits. Caches help high-traffic services a lot when keys repeat.",
        },
    ],
    "build": {
        "goal": "A short memory report from two snapshots that names the line holding memory, with the fix and a before-and-after comparison.",
        "steps": [
            "Write a toy worker with an lru_cache(maxsize=None) keyed by a timestamp, and a loop that calls it 200,000 times with new timestamps.",
            "Start tracemalloc, take a snapshot after 50,000 calls and another after 200,000, and print the top five lines of the comparison.",
            "Estimate the growth from calls and bytes per entry, and check it against the snapshot difference.",
            "Fix the cache key and size, rerun, and show that the second comparison no longer grows.",
        ],
        "check": "the first comparison's top line is the cache, your estimate is within a factor of two of the measured growth, and the fixed version shows no steady growth.",
        "stretch": "add a dict that is added to and never cleaned, and show that the same snapshot comparison finds it with the right line number.",
        "mine": (
            "Pick one long-running process from your work. Write its memory limit, its typical memory over a day if you can find it, and every cache, registry, or "
            "list in its code that grows with traffic, with what bounds each one."
        ),
        "rubric": [
            ("Two snapshots are compared", "The report shows the top growing lines from a comparison."),
            ("Arithmetic checks the evidence", "Calls times bytes per entry roughly matches the growth."),
            ("The fix bounds the reference", "The new cache has a reusable key and a size limit."),
            ("Your process note is concrete", "It lists each growing structure and its bound."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a report that says \"memory grows, so we added a restart\", with no snapshot and no named line.",
        "repair": "if the comparison shows nothing, take the second snapshot later, so the growth is large enough to stand out, and check that tracemalloc started before the cache filled.",
    },
}

PROBLEM["deeper"] = [
    ("Caches that stay bounded", r"""
Every cache needs a size limit, an expiry, or both. <code>functools.lru_cache(maxsize=10_000)</code> evicts the least recently used
entry once it holds 10,000. <code>cachetools.TTLCache(maxsize=10_000, ttl=300)</code> also drops entries after five minutes, which suits
data that goes stale, such as reference data that can change during the day.

Check the key, too. A cache keyed by something unique per call, such as a timestamp or a request id, never gets a hit and only grows.
Log the hit rate. A rate near zero means the cache costs memory and gives nothing back.

When you need a lookup table of objects that live elsewhere, such as open orders indexed by id for a monitoring view,
<code>weakref.WeakValueDictionary</code> holds references that do not keep the objects alive. An entry disappears on its own when the
last strong reference to the order goes away.
"""),
    ("Other ways a long-running worker grows", r"""
A few more causes come up often. Listeners or callbacks registered on every request and never removed keep each request's objects alive.
Exceptions stored in a list for later reporting keep their tracebacks, and every frame in a traceback keeps its local variables, which
can include whole DataFrames. Threads started per task and never joined hold their stacks.

Some growth is not a leak in Python at all. The C allocator can fragment memory so freed space cannot be returned to the system, and on
Linux, many threads each get their own memory arena, which can raise RSS a lot. Setting <code>MALLOC_ARENA_MAX=2</code> in the
environment is a common mitigation for multi-threaded Python services.

As a safety net, many worker frameworks can restart a worker after a set number of tasks, for example Celery's
<code>worker_max_tasks_per_child</code> or Gunicorn's <code>max_requests</code>. That caps the damage from any slow growth, while you
keep looking for the cause.
"""),
]

PROBLEM["interview"] = [
    ("How do you tell a real leak from a cache warming up?", r"""
Run the same workload repeatedly and watch memory after each round. A warming cache grows quickly at first and then levels off once its
working set is loaded. A leak keeps growing in proportion to the work done. Compare <code>tracemalloc</code> snapshots between rounds;
lines whose memory grows every round are the leak.
"""),
    ("When would you use a WeakValueDictionary?", r"""
For an index over objects that some other part of the program owns, when the index should not decide how long they live, such as a
lookup of live orders by id for a dashboard. When the owner drops an order, its entry vanishes. It does not work for values that nothing
else holds, since those would disappear immediately.
"""),
    ("Your service's RSS keeps rising but tracemalloc shows flat Python memory. What next?", r"""
The growth is outside Python's own allocations: native libraries such as NumPy, Arrow, or a database driver, or allocator fragmentation.
Use a native-aware profiler such as memray, check thread count and allocator arena settings, and compare with a run that disables the
suspect library. Restarting workers after N tasks contains it while you find the cause.
"""),
]

PROBLEM["interview"].append(('Memory grows in production on Linux but stays flat on your Mac with the same code. What could differ?', r"""
The allocator and the workload. glibc's malloc keeps separate arenas per thread and returns freed memory to the system reluctantly, so a
threaded service can fragment and grow RSS without any Python leak; tracemalloc then looks flat. Try limiting arenas with MALLOC_ARENA_MAX,
or a different allocator such as jemalloc, and compare. Also check what differs in the data: production may see more distinct keys, so a
cache that never fills on a laptop keeps growing. Compare tracemalloc snapshots and RSS on the same input before blaming either.
"""))

PROBLEM["recall"] = [
    'Why does <code>lru_cache(maxsize=None)</code> on a function that takes a request timestamp grow forever and never hit?',
    'Estimate the growth rate of a cache that adds 140 bytes per request at 2,000 requests a second.',
    'Python allocation snapshots stay flat while the process grows. Where do you look next?',
]
