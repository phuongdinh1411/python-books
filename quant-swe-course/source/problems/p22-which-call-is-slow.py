PROBLEM = {
    "id": "p22-which-call-is-slow",
    "learner_need": "Find which of many downstream calls makes a request slow, using evidence from one request instead of guesses from averages.",
    "starting_intuition": "The service that looks busiest on the dashboards, usually the database, is the one making requests slow.",
    "prerequisite": "You know that one API request can call other services and a database, and you can add up a few durations.",
    "hidden_concepts": ["one request's timeline", "calls that run in parallel", "the chain of waits that sets the total"],
    "expert_terms": ["distributed trace", "critical path"],
    "artifact": "A timeline of one slow request with each call's start and duration, the chain of calls that sets the total, and the fix that shortens it, with before and after numbers.",
    "extends_from": "p21-rename-broke-jobs",
    "changed_assumption": "The API's shape is stable; the question now is why one endpoint is slow when every service it calls looks healthy.",
    "modules": ["29-observability", "10-debugging-and-profiling"],
    "lede": "A risk report endpoint takes about 4 seconds, and the target is 1 second. It makes six calls to other services. Every dashboard looks normal. Find which call to fix, and prove it before you change anything.",
    "learner_need_prose": (
        "On a data platform, most requests fan out: one report call reads positions, prices, reference data, and limits from different services. When it gets slow, "
        "each owning team can show you a healthy dashboard, and an hour of meetings can pass without anyone knowing where the time goes. You need a way to see one "
        "slow request's whole timeline, and to tell which waits set the total and which ones do not matter."
    ),
    "starting_intuition_prose": (
        "The natural first move is to look at the dashboards of each service the endpoint calls and pick the one that looks worst, which is usually the database, "
        "because databases are the classic bottleneck."
    ),
    "prerequisite_prose": (
        "All you need is to know that one request can call other services in sequence or at the same time, and to add and compare a few durations in milliseconds."
    ),
    "scenario": r"""
<code>GET /reports/risk?desk=rates</code> makes these calls:

<pre><code>1. auth service: check token                     30 ms
2. positions service: open positions for desk   400 ms
3. in parallel, for the 120 instruments held:
   a. prices service: one call per instrument    each 25 ms, 120 calls
   b. reference service: one call per instrument each 15 ms, 120 calls
4. limits service: desk limits                   200 ms
5. PostgreSQL: write an audit row                  8 ms</code></pre>

The endpoint takes 3.9 to 4.1 seconds. The database team says PostgreSQL is at 70% CPU, the highest of any dependency. The prices team says their p99 is 30 ms.
The reference team says theirs is 20 ms. Step 3 runs "in parallel" through a thread pool that the report service creates with <code>max_workers=4</code>.
""",
    "prediction": {
        "prompt": "Before reading on, estimate how long each step takes in this request, find the step that explains most of the 4 seconds, and say whether making PostgreSQL faster would help.",
        "feedback": r"""
Steps 1, 2, 4, and 5 add up to 30 + 400 + 200 + 8 = 638 ms. Step 3 has 240 calls of 15 to 25 ms, about 4,800 ms of calls in total. With 4 workers they run 4 at a time,
so step 3 takes about 4,800 / 4 = 1,200 ms if the pool is shared fairly. That gives about 1.8 seconds, which is short of 4. So something else in step 3 is slower
than the dashboards suggest, and only a timeline of one real request can show what.

PostgreSQL is 8 ms of the request, so making it faster cannot save more than 8 ms. If you set it aside, you have the main idea.
""",
    },
    "worked_title": "Record one request's timeline",
    "worked": r"""
Add timing around every outgoing call, tagged with one request id, and print the start time and duration of each for one slow request. The timeline shows:

<pre><code>  0 ms   auth                 30 ms
 30 ms   positions           400 ms
430 ms   prices + reference  3,350 ms total, 4 at a time
         each prices call:   25 ms on the server, 55 ms seen by the client
3,780 ms limits              200 ms
3,980 ms audit write           8 ms
3,988 ms done</code></pre>

Each prices call takes 25 ms on the server but 55 ms from the client, because the client opens a new HTTPS connection for every call, and the handshake to the
prices service adds about 30 ms. With 240 calls at an average of (55 + 45) / 2 = 50 ms, four at a time, step 3 takes about 240 × 50 / 4 = 3,000 ms, plus queueing.

Three changes follow, in order of payoff. Reuse connections with a session, which takes each prices call back to about 25 ms. Use the prices and reference
services' batch endpoints, one call each for 120 instruments, about 60 ms and 40 ms. And run limits in parallel with step 3, since it does not depend on it. The
new timeline is 30 + 400 + max(60, 40, 200) + 8 ≈ 640 ms, with no change to PostgreSQL.
""",
    "expert_name": r"""
The timeline you built by hand is a distributed trace: the record of one request across every service it touched, made of spans, one per unit of work, each with
a start time, a duration, and a parent. OpenTelemetry instruments HTTP clients, servers, and database drivers to produce spans automatically, and passes the
trace id between services in a <code>traceparent</code> header, so the prices service's own spans join the report's trace.

The chain of spans that determines the end time is the critical path. A span off that path, such as a call that runs in parallel with a longer one, can get
much faster without changing the total. Here the critical path ran through the 240 calls in step 3; PostgreSQL's 8 ms was on it but tiny, and the database
dashboard's 70% CPU belonged to other traffic. Tracing tools draw the trace as a waterfall, and many highlight the critical path for you.
""",
    "teach_back": (
        "The report took 4 seconds and every team's dashboard looked fine, because each dashboard shows one service's own time, and none shows one request's whole "
        "path. Timing every outgoing call for one slow request showed that 240 small calls ran four at a time, each paying a new connection handshake, and that "
        "chain set the total. Reusing connections, using batch endpoints, and running the limits call alongside brought it to about 640 ms. The database was busy, "
        "but it was 8 ms of this request, so tuning it could never have helped."
    ),
    "diagram": {
        "alt": "Bars of time spent in each step of the slow request: fan-out calls 3,350 ms, positions 400 ms, limits 200 ms, auth 30 ms, database write 8 ms.",
        "figcaption": "The busiest service, PostgreSQL, is the smallest bar. The fan-out of 240 small calls holds most of the 4 seconds.",
        "spec": {
            "archetype": "scorecard",
            "title": "Where the 3,988 ms went",
            "rows": [
                {"label": "Fan-out calls", "score": 3350, "max": 3988},
                {"label": "Positions", "score": 400, "max": 3988},
                {"label": "Limits", "score": 200, "max": 3988},
                {"label": "Auth", "score": 30, "max": 3988},
                {"label": "Database write", "score": 8, "max": 3988},
            ],
            "caption": "Milliseconds per step of one slow request. The busiest service, PostgreSQL, has the shortest bar.",
        },
    },
    "example": (
        "Suppose a dashboard page loads in 6 seconds and calls 12 widgets' back ends at once. One widget's back end takes 5.8 seconds because it scans a table, and "
        "the other 11 finish in under 300 ms. Making the 11 fast ones twice as fast changes nothing the user sees, because the page waits for the slowest widget."
    ),
    "metaphor": (
        "Finding the slow call is like finding why a dinner party starts late. The kitchen looks busiest, but the meal was ready on time. The guests were waiting "
        "for one friend, whose taxi stopped at every corner. Only a timeline of the evening, not a look at how busy each room was, shows whom everyone waited for."
    ),
    "test": (
        "Change one condition: the 240 calls in step 3 run with 240 workers instead of 4, each on a reused connection. Predict how long step 3 takes, and what new "
        "problem the prices service may see."
    ),
    "campus": (
        "Researchers complain that the factor exposure page is slow, and three teams each say their service is fine. You open the traces for requests over two "
        "seconds, sort spans by time on the critical path, and see 300 sequential calls to the reference service. You switch the client to its batch endpoint, "
        "and p99 for the page falls from 2.6 seconds to 450 ms."
    ),
    "boundary": (
        "A trace shows where time went between services and inside spans you created. It cannot see inside a span that nobody instrumented, such as a slow loop "
        "inside one function, which needs a profiler from module 10, and it only covers requests it kept, so keep every slow trace."
    ),
    "moves": [
        ("measure-before-tuning",
         "Measure where the time goes first. One request's timeline put 3,350 of 3,988 ms in the fan-out and 8 ms in the database, which ended the debate about "
         "tuning PostgreSQL before anyone touched it."),
    ],
    "trap": r"""
The tempting fix is to raise the thread pool to 240 workers so all calls run at once. It would cut step 3 to about one call's time, which looks like a win. It
also sends 240 simultaneous requests to the prices service for every report, and ten reports at once become 2,400 concurrent calls, which can push that
service into its own slow tail and make every report slower. Fix the number of calls first, with batch endpoints and reused connections, and bound the pool so
one request cannot flood a dependency, as module 12 describes.
""",
    "discrimination": {
        "prompt": "For each finding, say whether fixing it shortens this request: (a) PostgreSQL write drops from 8 ms to 2 ms; (b) limits call drops from 200 ms to 50 ms while it still runs after step 3; (c) the same limits change once limits runs in parallel with a 1,200 ms step 3.",
        "feedback": r"""
(a) Saves 6 ms, too small to notice. (b) Saves 150 ms, because limits runs after step 3 on the critical path. (c) Saves nothing, because limits now runs alongside a
longer step and is no longer on the critical path. Whether a faster call helps depends on whether the total waits for it.
""",
    },
    "transfer": {
        "prompt": "A nightly pipeline of 30 tasks takes 6 hours, and the team wants to speed up the largest task, which takes 2 hours. What should they check first?",
        "feedback": r"""
Draw the task graph with start and end times for one run and find the chain of dependent tasks that ends last. If the 2-hour task runs alongside a longer chain,
speeding it up saves nothing. Speed up a task on that chain, or break a dependency on it, and recompute the chain after each change, since a new one may take over.
""",
    },
    "practice": {
        "worked": r"""
A request calls A (100 ms), then B and C in parallel (B 300 ms, C 500 ms), then D (50 ms). The total is 100 + max(300, 500) + 50 = 650 ms. The critical path is A, C,
D. Making B 10 times faster saves nothing; making C 200 ms faster saves 200 ms, until C drops below B's 300 ms, after which B is on the path.
""",
        "faded": {
            "prompt": "120 calls of 25 ms each run through a pool of 4 workers, and each call also pays a 30 ms connection handshake. Finish: how long do the calls take with new connections, with reused connections, and with one batch call of 60 ms?",
            "solution": "New connections: 120 × 55 / 4 = 1,650 ms. Reused: 120 × 25 / 4 = 750 ms. One batch call: 60 ms. The batch call removes the per-call overhead and the pool limit together.",
        },
        "independent": {
            "prompt": "Write the span list you would expect to see in a trace of the fixed report request, with parents, start times, and durations.",
            "model": "Root span GET /reports/risk, 0 to 640 ms. Children: auth 0 to 30; positions 30 to 430; prices batch 430 to 490 and reference batch 430 to 470 and limits 430 to 630, all in parallel; audit write 630 to 638. Each child of an HTTP call has a server span in the called service under the same trace id. The critical path is root, auth, positions, limits, audit.",
        },
        "transfer": {
            "prompt": "Getting a building permit takes 14 weeks, and the city wants it under 6. Six departments each say their review takes two weeks or less. Using this problem's ideas, what would you do?",
            "model": "Follow several applications through the process and record when each arrived and left every department, which is a trace. The total is the chain of waits, so look for reviews done one after another that could run in parallel, and for time spent waiting between departments, which no department's own numbers show.",
        },
    },
    "quizzes": [
        {
            "q": "PostgreSQL is at 70% CPU and the report request spends 8 ms in it. What can tuning PostgreSQL save on this request?",
            "options": [
                "At most 8 ms, since that is all the time this request spends in the database.",
                "About 70% of the total, since the database is the busiest dependency the report has.",
                "About 1 second, since high CPU slows every query the service sends to the database.",
            ],
            "correct": 0,
            "explain": "A dependency can only save the time a request spends waiting on it. The database's CPU comes from other traffic, and this request's write already takes 8 ms.",
        },
        {
            "q": "Each prices call takes 25 ms on the server and 55 ms from the client. What is the most likely cause of the gap?",
            "options": [
                "The client opens a new connection for every call and pays a handshake each time.",
                "The server's clock runs slow, so its own duration figures are under-reported.",
                "The prices service queues requests for 30 ms before it starts timing them.",
            ],
            "correct": 0,
            "explain": "Time outside the server's span but inside the client's is network and connection setup. A new HTTPS connection per call adds a handshake of tens of milliseconds, which a reused session avoids. Durations come from one clock each, so clock offset does not change them.",
        },
        {
            "q": "A request calls B (300 ms) and C (500 ms) in parallel. B becomes 10 times faster. How much faster is the request?",
            "options": [
                "Not at all, because the request still waits for C to finish.",
                "270 ms, because B's time dropped from 300 ms to 30 ms.",
                "135 ms, because parallel savings are shared between calls.",
            ],
            "correct": 0,
            "explain": "The parallel step ends when its slowest call ends, so only C sets its length. B is not on the chain of waits that decides the total.",
        },
        {
            "q": "Why is raising the pool from 4 to 240 workers a risky fix?",
            "options": [
                "Each report would send 240 calls at once, which can overload the prices service.",
                "Python threads cannot run more than 32 at a time, so most would sit idle.",
                "More workers make each call slower because they share one connection.",
            ],
            "correct": 0,
            "explain": "The burst multiplies with concurrent reports and can push the dependency into its slow tail for everyone. Python can run hundreds of threads for I/O, and the fix is fewer calls, not more parallel ones.",
        },
        {
            "q": "Your tracing samples 1% of requests at random, and slow reports are 2% of traffic. How do you make sure you can see slow ones?",
            "options": [
                "Keep every trace slower than a threshold, decided after the request ends.",
                "Raise random sampling to 50% so that most slow requests are kept.",
                "Add more dashboards for each service so the slow one stands out.",
            ],
            "correct": 0,
            "explain": "Deciding after the request ends keeps all the slow traces at little cost. Half of all traffic is expensive to store and still drops half the slow ones. Dashboards are what failed in the first place.",
        },
    ],
    "build": {
        "goal": "A timeline of one slow request with each call's start and duration, the chain of calls that sets the total, and the fix that shortens it, with before and after numbers.",
        "steps": [
            "Write a small FastAPI report endpoint that calls three fake services with asyncio.sleep delays, including a fan-out of 120 calls through a semaphore of 4.",
            "Add OpenTelemetry tracing with the console exporter, and spans around each outgoing call, with the instrument count as an attribute.",
            "Print the spans for one request, mark the chain of spans that sets the end time, and compute the total from it.",
            "Replace the fan-out with one batch call and run limits in parallel, and print the new trace and total.",
        ],
        "check": "your marked chain adds up to the measured total within a few milliseconds, and the fixed version is under one second with the saving explained span by span.",
        "stretch": "run the fake services as separate processes and check that their server spans join the report's trace through the traceparent header.",
        "mine": (
            "Pick one slow page or request you know. Write the calls it makes, which ones run in parallel, and which chain you think sets the total. Then check that "
            "guess with timings from one real request."
        ),
        "rubric": [
            ("One request is measured", "Every outgoing call has a start time and duration under one request id."),
            ("The chain is right", "The marked chain adds up to the total."),
            ("The fix targets the chain", "The change shortens a call on the chain, with before and after numbers."),
            ("Your own guess is checked", "You compared your guess with a measured timeline."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a fix chosen from service dashboards, such as adding a database index, with no timeline of a slow request.",
        "repair": "if your chain does not add up to the total, look for time between spans, such as connection setup or waiting for a pool slot, and add spans for it.",
    },
}

PROBLEM["deeper"] = [
    ("Time that no span covers", r"""
Sometimes the spans you have do not add up to the total, and the gap is the clue. Time between a parent starting and its first child is usually work in the parent:
parsing, serialising, or waiting for a pool slot. Time between a client span and the matching server span is network, connection setup, or a queue in front of the
server, such as a load balancer or a full thread pool.

Add spans for the waits themselves. A span around acquiring a connection from the pool, or a semaphore slot, shows when requests wait for capacity instead of
work. A <code>pool.wait_ms</code> attribute that grows under load points at a pool that is too small, or a dependency that is holding connections too long.
"""),
    ("Fan-out and the tail", r"""
A request that waits for many calls is as slow as the slowest one. If each prices call has a 1% chance of taking 200 ms instead of 25 ms, a request that makes 120
of them hits at least one slow call with probability 1 minus 0.99 to the power 120, about 70%. So most reports pay the tail of the prices service, even though
the prices service meets its own p99.

That is why batch endpoints help twice: fewer calls means fewer chances to hit the tail. For fan-out you cannot remove, send a second copy of a call that is
slower than the dependency's p95, and use whichever answer arrives first, which is called a hedged request. Cap hedges at a small share of calls, such as 5%,
so they do not double the load. Module 23 covers the fan-out arithmetic in more detail.
"""),
]

PROBLEM["interview"] = [
    ("An endpoint calls six services and takes 4 seconds. Each service's dashboard looks healthy. How do you find the problem?", r"""
Get a timeline of one slow request: a distributed trace if the services are instrumented, or timing logs around every outgoing call with a request id
if not. Find the chain of calls that sets the end time and look for the largest span on it, and for gaps between spans, such as connection setup or
pool waits. Then fix the biggest item on that chain, measure again, and repeat, since the chain can move after each fix.
"""),
    ("What is the critical path of a request, and why does it matter?", r"""
It is the chain of dependent work whose durations add up to the request's total time. Only work on that chain changes the total when it gets faster;
work in parallel with a longer branch does not. So you find it before optimising, otherwise you can make a call ten times faster and see no change.
Tracing tools compute it from parent and child spans.
"""),
    ("How do you stop one request from overwhelming a downstream service with a large fan-out?", r"""
Reduce the number of calls first with batch endpoints. Then bound the concurrency per request with a semaphore or a small pool, and bound it per process,
so ten concurrent requests cannot send thousands of calls. Reuse connections, set deadlines so abandoned work stops, and hedge only a small share of
slow calls. Ask the downstream team for the rate they can take and test at that rate.
"""),
    ("Your trace shows a 600 ms gap between a client span ending and the server span starting. What could it be?", r"""
If the client span covers the whole call, the gap is inside it: DNS lookup, TCP and TLS setup, a wait for a connection from the pool, or a queue in front
of the server, such as a load balancer or a saturated server thread pool. Check whether connections are reused, add spans for pool acquisition, and look
at the server's queue or accept backlog. Clock offset between hosts can also shift spans, so compare durations rather than start times across hosts.
"""),
]

PROBLEM["recall"] = [
    'What is the critical path of a request, and why does speeding up a call off that path change nothing?',
    'A call takes 25 ms on the server and 55 ms from the client. What is the likely cause of the gap?',
    'Why keep every slow or failed trace instead of a random 1% sample?',
]
