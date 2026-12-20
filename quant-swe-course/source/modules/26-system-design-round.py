MODULE = {
    "id": "26-system-design-round",
    "lede": "Run a 45-minute system design interview for a research platform: pin the requirements, put numbers on the load, draw the simplest design that fits, and defend it under failure.",
    "diagram": {
        "alt": "A time budget for a 45-minute design round: requirements 5 minutes, numbers 5, interfaces 5, high-level design 10, focus area 15, failures and trade-offs 5.",
        "figcaption": "Most candidates lose the round by drawing boxes in minute two. Spending the first ten minutes on requirements and numbers is what makes the rest of the design defensible.",
        "spec": {
            "archetype": "stack",
            "title": "Where the 45 minutes go",
            "segments": [
                {"label": "Needs 5", "frac": 0.111},
                {"label": "Numbers 5", "frac": 0.111},
                {"label": "API 5", "frac": 0.111},
                {"label": "Design 10", "frac": 0.222},
                {"label": "Focus 15", "frac": 0.333},
                {"label": "Fail 5", "frac": 0.112},
            ],
            "totalLabel": "45 minutes, with the focus area chosen together with the interviewer",
            "caption": "Write the numbers on the board and point back at them when you choose.",
        },
    },
    "example": (
        "Suppose the prompt is: design a service that serves point-in-time features to 2,000 researchers. A candidate who starts by drawing Kafka, Redis, and a "
        "Spark cluster has no way to say why. A candidate who first asks how many queries arrive at peak, how large a typical answer is, and whether a "
        "backtest must see exactly what was known on each date can show that one design fits and another cannot, using numbers written on the board."
    ),
    "metaphor": (
        "A design interview works like an architect's first meeting with a client. Before any drawing, the architect asks how many people will live there, "
        "what the budget is, and what must never go wrong, such as a basement that floods. The sketch that follows is judged by how well it answers those "
        "facts, and the client trusts an architect who can say which wall can move and which one holds the roof up."
    ),
    "test": (
        "Change one condition: the interviewer says researchers now want results within one second instead of one minute. Predict which part of your "
        "design changes first, and which number on the board told you."
    ),
    "grid": [
        ("Why do strong engineers fail design rounds?",
         ["They draw boxes before they know the load or the key guarantee.",
          "They cannot say why their design beats a simpler one."]),
        ("Requirements, numbers, interface, design, focus area, failures, in that order.",
         ["The numbers decide which components the design needs.",
          "The focus area shows depth on the hardest part."]),
        ("Peak rates, data sizes, latency targets, guarantees, and failure modes.",
         ["The key guarantee is the one thing that must never go wrong.",
          "Every component needs an owner of its state and a failure story."]),
        ("Little's law: requests in flight equal arrival rate times time in system.",
         ["At 2,000 requests a second and 50 ms each, 100 are in flight.",
          "That number sizes thread pools and database connections."]),
        ("2,000 researchers each run 50 queries a day, mostly in 8 hours.",
         ["That is 100,000 a day, about 3.5 a second on average.",
          "Allow ten times at peak: about 35 queries a second."]),
        ("Rules of thumb are guesses, so state them as assumptions.",
         ["Peaks at the open or month-end can be far above ten times.",
          "Interviewers change the numbers to see whether you adapt."]),
    ],
    "teach_back": (
        "In a design round I spend the first ten minutes asking what the system must do, what must never go wrong, and how big the load is, and I write the "
        "numbers on the board. For a feature service, 2,000 researchers with 50 queries a day is about 3.5 queries a second, maybe 35 at peak, which one "
        "database and a cache can serve. Then I draw the simplest design that meets those numbers, trace one request through it, and go deep on the hardest "
        "part, here the point-in-time correctness of every answer. I finish with what breaks and what I would change at ten times the load. The method fails "
        "when I skip the numbers, because then every choice is a matter of taste."
    ),
    "core": [
        ("Requirements and the key guarantee", """
Start by restating the problem and asking the questions whose answers change the design. Who calls the system and how often? How fresh must the data be?
How large is a typical request and response? What is the one guarantee that must hold, such as "a backtest sees only what was knowable on each date" or
"an order is never sent twice"? What is explicitly out of scope?

Write the answers on the board as assumptions, with numbers. Interviewers at quant firms care most about correctness of time, money, and identity, so name
that guarantee early and come back to it in the focus area. A design that is fast and occasionally leaks the future is a failing design for a research
platform, and saying so shows you know what the firm is paying for.
"""),
        ("Numbers that decide the design", """
Turn the requirements into rates and sizes. Per day becomes per second by dividing by about 86,400, or by the working hours if load is concentrated: 100,000
queries in 8 hours is 100,000 / 28,800 ≈ 3.5 a second. Assume a peak of several times the average and say why. Multiply rate by size for bandwidth and by
retention for storage, and use Little's law, in flight = rate × latency, to size pools and queues.

Then compare each number with something you know a single component can do. One PostgreSQL primary handles thousands of simple writes a second; one Kafka
partition handles tens of megabytes a second; a 10 Gbit/s link moves about 1.25 GB a second. The first number that does not fit tells you where the design
needs sharding, caching, batching, or a different store, and that is the reasoning the interviewer wants to hear.
"""),
        ("Design, focus area, and failure", """
Draw the simplest design that fits the numbers, and trace one request through it from client to storage and back. For each box, say what state it owns and
what happens when it fails. Then offer the interviewer two candidates for the focus area, such as "point-in-time joins at scale, or cache invalidation when
vendors correct history", and follow their choice.

Close with failures and trade-offs: a node dies, a zone goes away, a dependency gets slow, a bad file arrives, load triples. For each, say what the user sees
and how the system recovers. Finish with what you optimized for, what you gave up, and the first metric you would put on a dashboard, such as p99 query
latency or the age of the newest published data.
"""),
    ],
    "small_case": """
Prompt: serve point-in-time features to 2,000 researchers.

Load: 2,000 researchers × 50 queries a day = 100,000 queries a day. Most run in 8 working hours: 100,000 / 28,800 ≈ 3.5 a second. Assume 10 times at the
morning peak: about 35 a second.

Size: a query asks for 20 features for 3,000 stocks over 250 days, 8 bytes each: 20 × 3,000 × 250 × 8 = 120 MB per answer. At 35 queries a second that is
35 × 120 MB = 4.2 GB a second, more than a 10 Gbit/s link's 1.25 GB a second. So the numbers rule out streaming every answer from one central service; the design
should push computation to where the data sits, cache popular feature sets near the compute, or return compact columnar files.

Pool sizing with Little's law: if each query takes 2 seconds at the server, 35 × 2 = 70 queries are in flight at peak, so the service needs room for about 70
concurrent requests and 70 database connections, or a queue in front of them.
""",
    "campus": (
        "In a senior loop at a quant firm, the interviewer asks you to design the system that lets researchers run alpha simulations on demand. You spend five "
        "minutes on requirements and ask whether results must be reproducible years later; the answer is yes. That guarantee shapes the whole design: pinned data "
        "snapshots, versioned code, and results keyed by both, and you spend the focus area on how a vendor correction creates a new snapshot instead of changing old results."
    ),
    "boundary": (
        "The framework fits open-ended architecture rounds. Some firms run narrower design rounds, such as designing one class hierarchy or one data structure "
        "in code, where the low-level design routine from module 24 fits better than capacity math."
    ),
    "trap": """
The tempting opening is to list the technologies you know: "we'll put Kafka in front, Redis as a cache, Spark for compute". It feels strong because the
names signal experience, and the board fills up quickly.

The small case shows why it fails. Without the numbers, nobody notices that 35 queries a second of 120 MB answers is 4.2 GB a second, more than the network
can carry from one place. The technology list never touches that problem, and the interviewer's first follow-up, "how much data moves?", collapses the design.

The repair is to earn every box with a number or a guarantee. Say "we need a cache because the same 20 feature sets make up most queries and each is 120 MB",
not "we need Redis". Name a technology only after its job is clear.
""",
    "moves": [
        ("put-numbers-on-it",
         "Put numbers on load before drawing boxes. Four lines of arithmetic in the small case turned a vague feature service into a concrete problem, moving 4.2 "
         "GB a second, and that problem chose the architecture."),
        ("judge-latency-by-tail",
         "Judge latency by its tail when you set targets. A p50 of 2 seconds with a p99 of 90 seconds means researchers regularly wait minutes, so state the p99 "
         "target in the requirements and show how the design meets it at peak."),
    ],
    "recall": [
        "Name the six parts of the 45-minute framework and their rough time budgets.",
        "How do you turn 100,000 queries a day into a peak rate, and what assumptions do you state?",
        "What does Little's law size, and how do you apply it?",
    ],
    "show": (
        "Pick one design prompt, such as a market data distribution service or a job scheduler. Do it alone with a 45-minute timer and a sheet of paper, then "
        "check your design against the framework: did every box have a number or a guarantee behind it, and did you cover failures?"
    ),
    "practice": {
        "worked": """
Prompt: distribute normalized market data to 300 internal consumers. Numbers: 500,000 messages a second at peak, 100 bytes each, 50 MB a second in. Each consumer
wants about 10% of symbols, so outbound is 300 × 5 MB = 1.5 GB a second, more than one 10 Gbit/s link. So the design needs a tier of distribution nodes or multicast,
and conflation for slow consumers such as dashboards. The key guarantee is per-symbol order and visible gaps, so the focus area covers sequence numbers and recovery.
""",
        "faded": {
            "prompt": """
Prompt: store every order event from 50 strategies for 7 years for regulators. Each strategy sends about 2,000 events a second during a 6.5-hour session, 300 bytes
each. Daily volume is 50 × 2,000 × 23,400 seconds = 2.34 billion events. Finish the storage estimate for one day and for 7 years, then name the storage type.
""",
            "solution": """
One day is 2.34 × 10^9 × 300 bytes ≈ 702 GB. Seven years of about 252 trading days is 702 GB × 1,764 ≈ 1.24 PB before compression. That points at compressed,
immutable files in object storage partitioned by date, with a small index for lookups by order id, not a transactional database.
""",
        },
        "independent": {
            "prompt": """
An interviewer asks: "What happens in your feature service when a vendor corrects six months of prices?" Answer in five sentences covering what changes, what does
not, and what researchers see.
""",
            "model": """
The correction lands as new revisions with a new availability time; old revisions stay. A new data snapshot is published, and the cache keys include the snapshot,
so old cached answers stay valid for old snapshots. Simulations pinned to the old snapshot reproduce exactly; new simulations see corrected data. Researchers get a
notice listing affected dates. A good answer keeps old results reproducible and makes the change visible.
""",
        },
        "transfer": {
            "prompt": """
Apply the framework to a ride-hailing app's "find nearby drivers" feature. List the first three questions you would ask and the first number you would compute.
""",
            "model": """
Questions: how many active drivers and riders at peak, how fresh must driver locations be, and what is the latency target for a search. First number: location
updates per second, for example 200,000 drivers sending one update every 4 seconds is 50,000 writes a second, which rules out a single relational database and
points at an in-memory geospatial index sharded by area.
""",
        },
    },
    "labs": ["littles-law"],
    "quizzes": [
        {
            "q": "A design prompt gives 100,000 queries a day, mostly during 8 working hours. What average rate should you write down?",
            "options": [
                "About 3.5 a second, since 100,000 / 28,800 ≈ 3.5 over the working hours.",
                "About 1.2 a second, since 100,000 / 86,400 ≈ 1.2 over the whole day.",
                "About 100 a second, since queries arrive in bursts of a hundred together.",
            ],
            "correct": 0,
            "explain": "Concentrated load should be divided by the hours it arrives in. Dividing by the whole day understates it threefold. Bursts matter for the peak estimate, which you state separately, not for the average.",
        },
        {
            "q": "At peak, a service receives 35 requests a second and each takes 2 seconds. How many are in flight?",
            "options": [
                "About 70, since rate times time in system is 35 × 2.",
                "About 17, since rate divided by time is 35 / 2.",
                "About 35, since in-flight requests equal the arrival rate.",
            ],
            "correct": 0,
            "explain": "Little's law multiplies arrival rate by time spent inside. Dividing has the wrong units, and the arrival rate alone ignores how long each request stays.",
        },
        {
            "q": "Why spend the first ten minutes of a design round on requirements and numbers?",
            "options": [
                "The numbers decide which components the design needs, so later choices can be defended.",
                "Interviewers grade the length of the requirements list more than the design that follows.",
                "Drawing early is against the rules of most firms' design rounds, so you must wait first.",
            ],
            "correct": 0,
            "explain": "Requirements and load turn opinions into reasons: a 4.2 GB a second data flow forces a different design than 50 MB a second. No firm grades list length or forbids drawing; candidates fail by drawing before they know what the design must carry.",
        },
        {
            "q": "Your estimate shows 4.2 GB a second leaving one service, and its network link is 10 Gbit/s. What should you conclude?",
            "options": [
                "The link carries about 1.25 GB a second, so the design must move less data or move compute.",
                "The link carries 10 GB a second, so it handles 4.2 GB a second with plenty of room left.",
                "The link speed does not matter, since compression will shrink the data by a factor of ten.",
            ],
            "correct": 0,
            "explain": "10 gigabits is about 1.25 gigabytes a second, so the estimate is over three times the link. Mixing bits and bytes is the tempting error. Compression helps, but assuming ten times without evidence is not a design.",
        },
        {
            "q": "The interviewer asks what breaks first at ten times the load. What makes a good answer?",
            "options": [
                "Name the first component whose number stops fitting and the specific change it needs.",
                "Propose redesigning the whole system on a new set of technologies built for scale.",
                "Say that the cloud will scale automatically, so the design already handles any load.",
            ],
            "correct": 0,
            "explain": "Pointing at the first bottleneck from your own numbers, such as the single write path or a hot partition, shows you understand the design. A full redesign dodges the question, and automatic scaling does not fix a shared database or a hot key.",
        },
    ],
    "build": {
        "goal": "A one-page design document for a point-in-time feature service, with requirements, numbers, a diagram, a focus area, and failure modes.",
        "steps": [
            "Write the requirements, the key guarantee, and the non-goals in five bullet points.",
            "Compute peak query rate, response size, bandwidth, storage, and in-flight requests, each with its inputs shown.",
            "Draw the components and trace one query, then write half a page on point-in-time correctness when a vendor corrects history.",
            "List five failures, what a researcher sees in each, and how the system recovers.",
        ],
        "check": "every component in the diagram is justified by a number or the key guarantee, and each estimate falls within the sanity bound of a known component's capacity, which you state next to it.",
        "stretch": "rewrite the document for ten times the researchers and mark which three decisions change.",
        "mine": (
            "Run a 45-minute mock with a colleague playing the interviewer, using a prompt they choose. Record yourself, then score the recording against the "
            "rubric and write the one habit you will change next time."
        ),
        "rubric": [
            ("Requirements come first", "The key guarantee and non-goals are written before any component."),
            ("Numbers show their work", "Each estimate lists its inputs and arithmetic."),
            ("The focus area goes into detail", "Point-in-time correctness under corrections is explained step by step."),
            ("Failures are covered", "Five failure cases each have a user-visible effect and a recovery."),
        ],
        "threshold": "all four rows pass in your own document, and the mock covers at least three of the four.",
        "weak": "a diagram with eight technology logos and no numbers, which cannot answer the first follow-up question about load.",
        "repair": "if a box has no number or guarantee behind it, delete it and see whether the design still meets the requirements; if it does, leave it out.",
    },
    "glossary": [
        ("Capacity estimate", "A rough calculation of rates, sizes, and storage that tells you what a design must carry."),
        ("Little's law", "Items in a system equal arrival rate times time spent in the system."),
        ("Key guarantee", "The one property a system must never violate, stated before the design."),
        ("Focus area", "The part of a design round spent on the hardest component in detail, chosen with the interviewer."),
        ("Bottleneck", "The component that limits the whole system's capacity first."),
        ("Non-goal", "Something a design explicitly does not try to do, written down so nobody assumes it."),
    ],
}

MODULE["deeper"] = [
    ("A minute-by-minute plan", r"""
Forty-five minutes go fast, so plan them. Minutes 0 to 5: restate the problem, ask the questions that change the design, and write the
key guarantee. Minutes 5 to 10: estimate load, size, and growth, and circle the number that does not fit one machine. Minutes 10 to 20:
draw the simplest design that fits, name each component's state, and trace one write and one read end to end. Minutes 20 to 35: go
deep on the focus area the interviewer picks. Minutes 35 to 42: failures, overload, and operations. The last few minutes: trade-offs and
what you would build first.

Check the clock at each boundary and say where you are: "That covers the basic flow. Would you like me to go deeper on storage layout or
on how corrections propagate?" Interviewers often have a part they want to see, and offering a choice finds it quickly.

Keep the board tidy. Assumptions and numbers in one corner, the diagram in the middle, open questions in another corner. When the
interviewer changes an assumption, update the corner and say which part of the design it moves.
"""),
    ("Numbers worth knowing by heart", r"""
Estimates need reference points. These are rough and change with hardware, so state them as assumptions:

<div class="table-wrap"><table><thead><tr><th>Thing</th><th>Rough figure</th></tr></thead><tbody>
<tr><td>Seconds in a day, in an 8-hour working day</td><td>86,400; 28,800</td></tr>
<tr><td>Memory read, SSD random read, disk seek</td><td>100 ns; 100 µs; 10 ms</td></tr>
<tr><td>Round trip in a data centre, across the US, London to New York</td><td>0.5 ms; 60 ms; 70 ms</td></tr>
<tr><td>Sequential read from NVMe SSD, from one object storage stream</td><td>2 to 7 GB/s; 50 to 100 MB/s</td></tr>
<tr><td>10 Gbit/s network link</td><td>1.25 GB/s</td></tr>
<tr><td>One PostgreSQL primary, simple writes</td><td>thousands to tens of thousands a second</td></tr>
<tr><td>One Kafka partition</td><td>tens of MB/s</td></tr>
<tr><td>One large server</td><td>64 to 192 cores; 512 GB to 2 TB RAM</td></tr>
<tr><td>US stocks, trading days a year, years of daily history</td><td>about 8,000 listed; 252; 20 years is about 5,000 days</td></tr>
</tbody></table></div>

Use them to reject designs quickly. If a design needs 4 GB a second out of one service, as in the small case, it cannot be one box
behind one 10 Gbit/s link. If it needs 100,000 random reads a second from object storage at 50 ms each, Little's law says 5,000 requests
in flight, which calls for a cache or a different layout.
"""),
    ("Worked prompt: record and replay market data", r"""
Prompt: record every message from the firm's equity market data feeds and let researchers replay any day at any speed. Ask: which feeds,
how long to keep, how fast must replay start, and must replay be exact down to message order? Assume exact order per feed, ten years of
retention, and replay starting within a minute.

Numbers. Assume 2 billion messages a day at an average of 60 bytes: 120 GB a day raw, perhaps 30 GB compressed. Ten years of 252 days is
about 76 TB compressed, which fits object storage cheaply. Peak rate at the open, assume 3 million messages a second: 180 MB a second,
about 1.4 Gbit/s, fine for one capture host per feed with a 10 Gbit/s card.

Design. Capture hosts read each feed's A and B lines, arbitrate by sequence number, stamp a hardware receive time, and append to local
files rotated every few minutes, keeping the raw bytes. A gap fills from the exchange's recovery service and is recorded. An uploader
copies closed files to object storage, checksums them, and records them in a catalog by feed, date, and sequence range. At day end a job
checks that sequence ranges are complete and builds an index of sequence number to file offset every few seconds of market time.

Replay reads the catalog, streams files in order, and offers a cursor: start at a time or sequence, play at real speed or as fast as
possible. Focus areas to offer: gap handling and completeness proofs, or converting raw messages into Parquet for research queries.
Failures: capture host dies, so run two per feed in different racks and compare; upload fails, so local disks keep two days; a corrupt
file, so checksums are verified on read.
"""),
    ("Worked prompt: real-time risk across strategies", r"""
Prompt: show the firm's current exposure by strategy, sector, and in total, updated as fills arrive, and block new orders that would
breach a limit. Ask: how many strategies and instruments, how fast must the view update, and is the pre-trade check in the order path?
Assume 500 strategies, 10,000 instruments, 50,000 fills a second at peak, view updates within a second, and a pre-trade check under
50 µs.

The numbers split the problem in two. The pre-trade check is on the order path with a microsecond budget, so it cannot call a remote
service. Each order gateway keeps the positions and limits it needs in memory, updates them from its own fills at once, and checks
locally. The firm-wide view can be a second behind, so it can be a stream job.

Design. Fills flow into a Kafka topic keyed by strategy. Gateways consume it to see fills from other gateways that share a limit. A risk
aggregator consumes the same topic, keeps positions per strategy and instrument, multiplies by prices from the market data service, and
publishes exposures every few hundred milliseconds to a dashboard and an alerting service.

The focus area is usually the shared limit. Two gateways each see 60% of a limit used and each send an order for 30%: the local checks
pass and the firm breaches. Options: give each gateway a fixed slice of the limit, have gateways reserve capacity from a central service
in batches ahead of time, or route every strategy that shares a limit through one gateway. Say which you choose and what it costs.
Failures: the aggregator falls behind, so the dashboard shows its lag; a gateway loses its stream, so it fails closed on shared limits.
"""),
    ("A vocabulary for failure", r"""
Name the failure, then the mitigation, then the cost. A short list covers most rounds. Replication keeps a copy for when a node dies,
at the cost of write latency or possible loss on failover. Timeouts and retries with backoff handle slow or flaky dependencies, at the
cost of extra load. Circuit breakers stop calling a failing dependency so it can recover. Bulkheads separate resources, such as a
thread pool per downstream service, so one slow dependency cannot use up every thread.

Backpressure and bounded queues turn overload into slower producers or explicit drops instead of memory exhaustion. Load shedding
rejects low-priority work first, for example research queries before production reports. Idempotency keys make retries safe.
Fencing tokens stop a deposed leader from writing. Snapshots plus logs make recovery fast and exact. Checksums and audits catch bad data
before it spreads, and an atomic publish step keeps readers on the last good version.

For each, the interviewer wants the trade-off and the signal you would watch, such as "replica lag in seconds" or "share of requests
shed", more than the name itself.
"""),
    ("What the interviewer is scoring", r"""
Most firms score a design round on a small set of things, whatever the prompt. Requirements: did you ask questions that changed the
design, and did you name the guarantee that matters? Estimation: are your numbers in the right order of magnitude, and did they drive a
decision? Design: is it the simplest thing that works, with clear ownership of state? Depth: in the focus area, did you know how the
parts work inside, such as how a quorum write or a Parquet footer behaves? Operations: did you cover failure, monitoring, deployment, and
data migrations? Communication: could the interviewer follow and steer you?

Senior and lead candidates are also judged on judgment: knowing what to leave out, saying what you would build first, and recognizing
when an off-the-shelf system is the right answer. "I would use PostgreSQL here until writes pass about 10,000 a second, and here is how
I would know we are getting close" scores better than a custom distributed store.
"""),
]

MODULE["interview"] = [
    ("Design a service that tells any researcher whether a dataset version is safe to use.", r"""
Clarify what "safe" means: passed audits, complete for the date range, no open incident. Store dataset versions with their audit
results, lineage, and status in a transactional store, and expose a read API plus a change stream. Publishing a version and recording its
status happen in one transaction. Clients cache status with a short time to live and subscribe to changes, so an incident that marks a
version unsafe reaches running jobs within seconds. Numbers are small, so the focus is correctness and propagation: what happens to
simulations already run on a version later marked bad, which the lineage graph answers.
"""),
    ("The interviewer says your design must handle ten times the load. What do you do?", r"""
Rerun the numbers on the board with the new load and find the first component that no longer fits. Change only that part, for example
by sharding the store by a key that spreads load, adding a cache with a stated hit rate, batching writes, or moving work closer to the
data. Say what the change costs in complexity, consistency, or money, and which metric would tell you when you need it, rather than
redrawing the whole design.
"""),
    ("How do you decide between building a component and using an existing system?", r"""
Start from the guarantee and the numbers. If a well-known system meets both, use it, because it comes with years of fixes, tooling, and
people who know it. Build when the requirement is unusual for the firm's core business, such as deterministic replay of a matching
engine or microsecond risk checks, or when the numbers are past what existing systems do well. Mention the operating cost, since a
system your team runs needs on-call, upgrades, and documentation.
"""),
    ("You are 30 minutes in and realize your storage choice is wrong. What do you do?", r"""
Say it out loud, explain which requirement or number it fails, and propose the replacement and what else it changes. Interviewers treat a
mistake you catch and fix yourself as a good sign. Keep the rest of the board, adjust the parts the
change touches, and use the remaining time on the focus area.
"""),
]

MODULE["deeper"].append(("Worked prompt: a firm-wide price service", r"""
"Design a service that gives every research tool and dashboard the latest price of any instrument." Ask first: how many instruments,
how fresh, how many clients, and whether clients need every tick or only the latest value. Assume 50,000 instruments, 20 updates a
second on average per instrument, 2,000 clients, and a staleness target of 100 ms.

The numbers decide the shape. 50,000 × 20 = 1 million updates a second, and at about 50 bytes each that is 50 MB/s coming in. Sending
every update to every client would be 2,000 × 50 MB/s = 100 GB/s, which no fan-out tier should attempt. Two choices bring it down.
Clients subscribe to the symbols they use, say 500 on average. And the service conflates: it sends a client the latest value of each
subscribed symbol at most every 100 ms, so a client never receives a stale update it would only overwrite. That is 500 × 10 × 50 bytes
= 250 KB/s per client and 500 MB/s, about 4 Gbit/s, in total, spread over a handful of gateway nodes.

The pipeline: feed handlers normalize vendor and exchange data onto one sequenced stream. Gateway nodes consume the whole stream and
keep the latest value and sequence number per symbol in memory, which is 50,000 small records. A client connects, subscribes, receives a
snapshot of its symbols with their sequence numbers, then deltas. If a gap appears, it asks for a fresh snapshot. A recorder writes the
full stream to Parquet for history, and the live service never serves history queries.

Then the focus areas. A slow client must not slow the others, so each client gets a bounded per-symbol slot that conflation overwrites
and a disconnect when it stays behind. Staleness must be visible, so every value carries its source time and the gateway flags symbols
whose feed has gone quiet. And a gateway failure is cheap, because clients reconnect to another node and take a new snapshot. State the
guarantee plainly: latest value within 100 ms, not every tick. A consumer that needs every tick, such as the recorder, reads the
sequenced stream directly.
"""))

MODULE["interview"].append(("Estimate the bandwidth to push every price update for 50,000 instruments to 2,000 clients. What do you change?", r"""
At 20 updates a second per instrument and about 50 bytes each, the input is 1 million updates and 50 MB a second, and broadcasting all of it
to 2,000 clients is about 100 GB a second. So clients subscribe only to the symbols they need and the service conflates, sending at most the
latest value per symbol every 100 ms. With 500 symbols per client that is about 250 KB a second each and 500 MB a second in total, spread
over several gateways. Clients that need every tick read the sequenced stream instead.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('15-columnar-storage',
     'Reading one day of three columns from columnar files is about 75 MB, against far more for a row store.',
     'How do you use estimates like that in the first ten minutes of a design round? Work one example.',
     'Turn the requirements into bytes and requests a second at peak, then compare with what one machine, one disk, and one network link can do. If one query reads 75 MB and 100 run at once, that is 7.5 GB, which says columnar files with pruning and a cache, not a row store. The numbers pick the components, and you can defend each box with them.'),
    ('19-distributed-systems',
     'During a network split, a system must choose between answering and staying consistent.',
     'State that trade-off for a dataset catalog, operation by operation, as you would in a design round.',
     'Name the operation and what it may return. Reads of published, immutable snapshot metadata can be served from any replica, because a slightly old list is harmless. Publishing a new version needs one leader and a majority, so during a split the minority side refuses to publish rather than create two different "latest" versions. Saying which operations choose availability and which choose consistency is stronger than naming CAP.'),
]
