"""Course map: the single place that lists every module, problem, and pattern.

Module and problem bodies live in source/modules/<id>.py and
source/problems/<id>.py. An entry here without a body file is rendered as
"in preparation" and is skipped by the content gates until it is written.
"""

COURSE = {
    "title": "Quant Software Engineer",
    "slug": "quant-swe-course",
    "promise": (
        "build the software fundamentals a quant firm relies on and interviews "
        "for: exact numbers, the right data structures, Python internals, "
        "concurrency, networks, databases, data that never leaks the future, "
        "the APIs, pipelines, observability, and delivery practices a data "
        "platform runs on, and the design work that senior and lead rounds probe."
    ),
    "bigQuestion": (
        "How do you build software that turns market data into decisions "
        "without lying about time, money, or speed?"
    ),
    "habits": [
        "Ask what was knowable at the moment of the decision",
        "Count money in integer units and say the scale",
        "Write the slow, obvious version first and compare against it",
        "Put numbers on load and latency before drawing boxes",
    ],
}

TRACKS = [
    {
        "id": "foundations",
        "title": "Track 1: Programming foundations",
        "blurb": "The domain in brief, then numbers, data structures, algorithms, Python internals, testing, and debugging",
        "modules": [
            ("01-quant-firm-pipeline", "How a quant firm uses software",
             "follow one data point from a vendor file to a trade and name who owns each step",
             ["alpha", "research pipeline", "simulation"]),
            ("02-returns-pnl-positions", "Returns, P&L, and positions",
             "compute returns and profit from a list of fills without sign errors",
             ["return", "mark-to-market", "average cost"]),
            ("03-numbers-you-can-trust", "Numbers you can trust",
             "store prices and money so sums and comparisons stay exact",
             ["fixed point", "floating point", "rounding"]),
            ("04-python-cost-model", "Python data structures and their costs",
             "pick list, dict, deque, or heap from the operations you run most",
             ["complexity", "hash table", "heap"]),
            ("05-algorithms-under-time", "Algorithms under a time limit",
             "read the constraints, pick the technique, and finish a coding round with tests",
             ["two pointers", "sliding window", "graph search"]),
            ("06-python-internals", "Python internals",
             "explain references, memory, garbage collection, and the data model from first principles",
             ["reference counting", "mutability", "data model"]),
            ("07-vectorized-research-code", "Vectorized code with NumPy and pandas",
             "write pandas and NumPy code that respects groups, time, and missing values",
             ["groupby", "rolling window", "as-of join"]),
            ("08-testing-money-code", "Testing code that has to be right",
             "catch wrong answers with oracles, invariants, random inputs, and fixed clocks",
             ["test oracle", "property test", "determinism"]),
            ("09-clean-code-and-review", "Clean code and code review",
             "write code others can trust and review a pull request by impact",
             ["types", "error handling", "code review"]),
            ("10-debugging-and-profiling", "Debugging and profiling",
             "find the cause of a slow or broken program with evidence instead of guesses",
             ["profiler", "tracemalloc", "git bisect"]),
        ],
    },
    {
        "id": "toolkit",
        "title": "Track 2: Systems fundamentals",
        "blurb": "Operating systems, concurrency, networks, databases, storage, data correctness, pipelines, and distributed systems",
        "modules": [
            ("11-operating-systems", "Operating systems for engineers",
             "explain processes, threads, virtual memory, file descriptors, and signals",
             ["process", "virtual memory", "signal"]),
            ("12-python-concurrency", "Concurrency in Python",
             "choose threads, processes, or asyncio and bound every queue",
             ["GIL", "asyncio", "backpressure"]),
            ("13-networking", "Networking for trading systems",
             "reason about TCP, UDP, multicast, latency, and how bytes get framed",
             ["TCP", "multicast", "framing"]),
            ("14-databases", "Databases: queries, indexes, transactions",
             "write correct SQL, read a query plan, and pick an isolation level",
             ["index", "transaction", "isolation level"]),
            ("15-columnar-storage", "Storage: columnar files and partitions",
             "lay out Parquet tables so the common queries read little data",
             ["Parquet", "partition pruning", "snapshot"]),
            ("16-time-and-correctness", "Time and correctness in data",
             "keep event time, knowledge time, and revisions apart so no reader sees the future",
             ["event time", "availability time", "point-in-time join"]),
            ("17-reliable-pipelines", "Reliable data pipelines",
             "make every load safe to retry by walking its crash windows",
             ["idempotency", "retry", "crash window"]),
            ("18-messaging-and-streams", "Messaging and streams",
             "use queues and logs with clear ordering, delivery, and backpressure guarantees",
             ["Kafka", "consumer offset", "at-least-once"]),
            ("19-distributed-systems", "Distributed systems basics",
             "reason about replication, consistency, consensus, and partial failure",
             ["replication", "consistency", "consensus"]),
        ],
    },
    {
        "id": "advanced",
        "title": "Track 3: Advanced systems and the senior role",
        "blurb": "Order books, matching, replay, low latency, design, and leadership",
        "modules": [
            ("20-orders-and-the-book", "Orders, prices, and the order book",
             "read a limit order book and predict the price a new order gets",
             ["bid and ask", "spread", "limit order"]),
            ("21-matching-engine", "Designing a matching engine",
             "implement price-time priority with add, cancel, and partial fills",
             ["price-time priority", "matching engine", "lazy deletion"]),
            ("22-sequenced-log-replay", "Sequenced logs and deterministic replay",
             "rebuild any state by replaying an ordered log and fail over without guessing",
             ["sequencer", "deterministic replay", "snapshot"]),
            ("23-low-latency-basics", "Low-latency fundamentals",
             "explain where microseconds go and measure the tail correctly",
             ["cache line", "tail latency", "allocation"]),
            ("24-low-level-design", "Low-level design",
             "turn a fuzzy requirement into classes with clear owners, seams, and tests",
             ["interface", "composition", "dependency injection"]),
            ("25-research-compute", "Distributed compute and job scheduling",
             "schedule thousands of jobs fairly and publish each result exactly once",
             ["fair share", "fencing token", "checkpoint"]),
            ("26-system-design-round", "The system design round",
             "run a 45-minute design for a research platform with numbers and failure modes",
             ["capacity estimate", "Little's law", "trade-off"]),
            ("27-leading-as-senior", "Leading as a senior or lead engineer",
             "handle incidents, defend designs, and tell stories that survive follow-ups",
             ["incident command", "RFC", "STAR story"]),
        ],
    },
    {
        "id": "platform",
        "title": "Track 4: Data platform engineering",
        "blurb": "APIs, observability and incident analysis, large-scale batch processing, caching and service boundaries, and shipping software safely",
        "modules": [
            ("28-api-design", "Designing REST and gRPC APIs",
             "design APIs other teams can page, retry, and keep using after you change them",
             ["backward compatibility", "idempotency key", "cursor pagination"]),
            ("29-observability", "Observability and root-cause analysis",
             "find where time and errors go with metrics, logs, and traces, and set targets users feel",
             ["distributed tracing", "SLO", "error budget"]),
            ("30-batch-at-scale", "Large-scale batch processing and data modelling",
             "run Spark-style jobs without skew and model data as facts and dimensions",
             ["shuffle", "data skew", "star schema"]),
            ("31-caching-and-services", "Caching, service boundaries, and events",
             "pick a caching strategy that stays correct and split services by data ownership",
             ["cache-aside", "cache stampede", "event-driven"]),
            ("32-shipping-software", "Shipping software: CI/CD, containers, and AI agents",
             "build repeatably, gate every change, deploy reversibly, and use coding agents safely",
             ["lock file", "canary release", "expand and contract"]),
        ],
    },
]

PROBLEM_TRACKS = [
    {
        "id": "p-footholds",
        "title": "Problems 1: Everyday footholds",
        "problems": [
            ("p01-float-position-report", "Why does my position report say 0.30000000000000004?", "easy"),
            ("p02-list-front-slow", "Why does removing items from the front of my list get slower as it grows?", "easy"),
            ("p03-default-list-remembers", "Why does my function's default list remember values from the last call?", "easy"),
            ("p04-first-day-return", "Why does stock B lose half its value on its first day in my data?", "working"),
            ("p05-fast-version-same-answer", "How do I know my fast version gives the same answer as the slow one?", "working"),
            ("p06-find-the-slow-step", "How do I find the slow step before I rewrite anything?", "working"),
            ("p07-memory-keeps-growing", "Why does my worker's memory keep growing until it is killed?", "working"),
        ],
    },
    {
        "id": "p-tools",
        "title": "Problems 2: Systems tools",
        "problems": [
            ("p08-threads-slower", "Why did adding threads make my CPU-bound loop slower?", "working"),
            ("p09-query-slower-monthly", "Why does this query get slower every month as the table grows?", "working"),
            ("p10-double-counted-rows", "Why did the nightly load double-count rows after a retry?", "hard"),
            ("p11-one-day-query-slow", "Why does a one-day query read the whole table?", "working"),
            ("p12-backtest-too-good", "Why does my backtest make money it could never have made?", "working"),
            ("p13-missing-messages", "Why do some market data messages arrive out of order or not at all?", "hard"),
            ("p14-replicas-disagree", "Why did two replicas disagree after a network blip?", "hard"),
        ],
    },
    {
        "id": "p-judgment",
        "title": "Problems 3: Judgment and capstones",
        "problems": [
            ("p15-better-fill-price", "Why did my buy order fill at a better price than I asked for?", "working"),
            ("p16-backup-takeover", "How can a backup engine take over without losing or repeating an order?", "hard"),
            ("p17-average-fine-users-angry", "Why do users complain about lag when our average latency looks fine?", "hard"),
            ("p18-shared-rate-limiter", "How would you build a rate limiter that many services share?", "hard"),
            ("p19-simulation-platform", "How would you design a simulation platform for thousands of researchers?", "capstone"),
            ("p20-stale-prices-shipped", "A dataset shipped yesterday's prices as today's. What do you do in the first hour?", "capstone"),
        ],
    },
    {
        "id": "p-platform",
        "title": "Problems 4: Data platform",
        "problems": [
            ("p21-rename-broke-jobs", "Why did a one-word rename in our API break eleven jobs our tests never saw?", "working"),
            ("p22-which-call-is-slow", "The report endpoint takes four seconds. Which of its six calls is slow?", "hard"),
            ("p23-one-task-runs-for-an-hour", "Why does one task of my Spark job run for an hour while the other 199 finish in a minute?", "hard"),
        ],
    },
]
