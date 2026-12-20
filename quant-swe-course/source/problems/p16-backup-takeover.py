PROBLEM = {
    "id": "p16-backup-takeover",
    "learner_need": "Design a trading engine whose backup can take over with exactly the same state, losing and repeating nothing.",
    "starting_intuition": "Copying the primary's results to the backup every 100 ms keeps the backup close enough to take over.",
    "prerequisite": "You have built or read an order book and can follow a timeline of a crash.",
    "hidden_concepts": ["numbering every input once", "storing inputs before confirming them", "state as a result of inputs"],
    "expert_terms": ["deterministic replay", "sequencer"],
    "artifact": "A primary and backup engine fed from one numbered log, with a test that kills the primary at a random point and checks the backup's state.",
    "extends_from": "p15-better-fill-price",
    "changed_assumption": "One engine matching orders correctly is not enough; a second machine must hold exactly the same state so it can take over in a crash.",
    "modules": ["22-sequenced-log-replay", "19-distributed-systems"],
    "lede": "The primary matching engine crashes at 14:02 and the backup takes over, missing orders the primary had confirmed. Redesign the pair so the backup has exactly what the primary had.",
    "learner_need_prose": (
        "You will design or review systems where a crash cannot be allowed to lose or repeat anything: matching engines, order gateways, position services. The "
        "obvious design copies the primary's state to a backup now and then, and every crash then loses whatever changed since the last copy. Interviewers for "
        "trading roles ask how you make a backup exact, and the answer changes how you think about state."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that sending the primary's current book to the backup every 100 milliseconds keeps the backup almost identical, so after a crash "
        "it loses at most a tenth of a second, which seems acceptable."
    ),
    "prerequisite_prose": (
        "All you need is to know what an order book holds and to follow, on a timeline, what each machine knew at the moment of a crash."
    ),
    "scenario": """
An exchange's matching engine for one group of stocks runs on a primary machine. Every 100 ms, the primary sends a copy of its order books to a backup machine.
Clients send orders to the primary and get a confirmation as soon as the primary has processed them.

At 14:02:03.180 the primary's machine fails. Its last copy to the backup was at 14:02:03.100. The backup takes over within a second, but its books are missing
every order the primary confirmed in the last 80 ms. At about 40,000 orders a second, that is around 3,200 confirmed orders that no longer exist, and clients
whose orders vanished start calling.
""",
    "prediction": {
        "prompt": "Before reading on, describe in two or three sentences a design where the backup never misses a confirmed order, even if the primary dies at any moment.",
        "feedback": """
Stop copying the state, and copy the inputs instead. Give every incoming order a number in one place, write it to storage on two machines before confirming it to
the client, and let both engines build their books by applying the same numbered orders in the same order. Then the backup's book is the primary's book, up to
the last order it has applied, and it can apply any remaining stored orders before taking over.

If your answer said "store each order durably before confirming it, and have the backup apply the same orders", you have the main idea.
""",
    },
    "worked_title": "Copy the inputs, not the state",
    "worked": """
Put one component in front of both engines that receives every order, assigns it the next number, and writes it to a log stored on two machines. Only after both
copies are written does the client get a confirmation. Both engines read the log and apply entries in order, so after applying entry n they hold the same books.

Replay the crash. The last orders the primary confirmed are entries up to, say, 8,402,117, all stored on two machines. The backup has applied up to 8,402,050 when
the primary dies, because it reads slightly behind. On takeover, it applies entries 8,402,051 to 8,402,117 from the log, 67 orders that take well under a
millisecond, and only then starts accepting new ones. No confirmed order is lost.

One more rule makes it exact: the engines must not read anything outside the log. If an engine expires day orders by reading its own clock, the two engines can
expire different orders. So the numbering component also stamps the time into each entry, and both engines use only that time.
""",
    "expert_name": """
The component that gives every command one number in a single total order is a sequencer. Combined with a log replicated before confirmation, it turns the engine's
state into a pure result of the numbered inputs: same entries, same order, same books. Many exchanges and trading systems are built this way, and the LMAX
architecture made the pattern well known.

Rebuilding exactly the same state and outputs by applying the same inputs in the same order is called deterministic replay. It is what lets the backup take over,
and also what lets an engineer load last Tuesday's log on a laptop and step to the exact moment of a disputed fill. It breaks the moment an engine reads a clock,
a random number, or an unordered set that is not part of the log.
""",
    "teach_back": (
        "Copying the primary's books to the backup every 100 ms loses whatever happened since the last copy, about 3,200 confirmed orders here. Instead, one component "
        "numbers every order and stores it on two machines before the client hears it was accepted, and both engines build their books by applying those numbered "
        "orders in order. The backup is then exactly behind the log, and on takeover it applies the few entries it has not yet read. The engines must use only what "
        "is in the log, including the time, or they drift apart. The cost is a little latency, the time to store each order twice before confirming it."
    ),
    "diagram": {
        "alt": "Gateways send orders to a numbering component, which stores each one on two log machines; the primary and backup engines both read the log.",
        "figcaption": "Each order is numbered once and stored twice before it is confirmed. Both engines apply the same log, so either holds the true books.",
        "spec": {
            "archetype": "topology",
            "title": "Primary and backup fed from one numbered log",
            "nodes": [
                {"id": "gw", "label": "Gateways", "col": 0},
                {"id": "seq", "label": "Numbering step", "col": 1},
                {"id": "log1", "label": "Log copy 1", "col": 2, "row": 0},
                {"id": "log2", "label": "Log copy 2", "col": 2, "row": 1},
                {"id": "pri", "label": "Primary engine", "col": 3, "row": 0},
                {"id": "bak", "label": "Backup engine", "col": 3, "row": 1},
            ],
            "edges": [
                {"from": "gw", "to": "seq", "label": "orders"},
                {"from": "seq", "to": "log1"}, {"from": "seq", "to": "log2"},
                {"from": "log1", "to": "pri"}, {"from": "log1", "to": "bak"},
            ],
            "caption": "Confirm to the client only after both log copies hold the order.",
        },
    },
    "example": (
        "Suppose a position service keeps each trader's positions in memory and snapshots them to disk every minute. It crashes at 11:00:45, and the restart loads the "
        "11:00:00 snapshot, so 45 seconds of fills are missing from every position. If the service had written each fill to a log before applying it, the restart "
        "would load the snapshot and replay the 45 seconds of fills from the log, and every position would be exact."
    ),
    "metaphor": (
        "Copying the state is like photographing a chess board every few moves: if the photographer leaves, the next player resumes from the last photo and the latest "
        "moves are lost. Writing down every move as it is played lets anyone rebuild the exact position by replaying the list, and two players following the same list "
        "always reach the same board."
    ),
    "test": (
        "Change one condition: to cut latency, the numbering step confirms each order as soon as the first log copy is written, before the second. Predict what a crash "
        "of the first log machine can now lose, and who would notice."
    ),
    "campus": (
        "In a design interview for a trading-systems team, you are asked how the backup matching engine stays in sync. You describe the numbered log stored on two "
        "machines before confirmation, both engines applying it, time stamped into each entry, and snapshots so a restart replays only the tail. The interviewer asks "
        "what happens if the numbering step itself fails, and you explain its own standby, which takes over from the last stored number."
    ),
    "boundary": (
        "One numbering step for everything is a single point of order, so it must be fast and have its own standby. Systems that cannot route every input through one "
        "place, such as data spread across regions, use consensus protocols instead, which order inputs more slowly."
    ),
    "moves": [
        ("walk-the-crash-windows",
         "Walk every crash window around confirmation. In the original design, the gap between confirming an order and the next state copy is where 3,200 orders "
         "died; storing the order on two machines before confirming closes that window at the cost of a little latency."),
        ("make-it-deterministic",
         "Make time and every other input part of the log. The backup only matches the primary exactly if applying an entry depends on nothing but the entry and the "
         "current books, so the expiry time comes from the stamped entry, never from the engine's own clock."),
    ],
    "trap": """
The tempting fix is to copy the state more often, every 10 ms instead of every 100. It cuts the loss from about 3,200 orders to about 400, still loses confirmed
orders on every crash, and sending a full book every 10 ms is expensive. Copying inputs instead of state removes the loss entirely, and the cost is one durable
write per order before confirmation.
""",
    "discrimination": {
        "prompt": "Which of these, if done inside the engine, can make the primary and backup reach different books from the same log: reading time.time() to expire orders, iterating a Python dict of orders keyed by id, drawing a random number to break ties, applying entries in log order?",
        "feedback": """
Reading the clock and drawing a random number both bring in inputs that are not in the log, so they can differ between engines. Iterating a dict is safe in modern
Python, because dicts keep insertion order and both engines insert in log order; iterating a set of objects would not be. Applying entries in log order is the rule
that makes them agree.
""",
    },
    "transfer": {
        "prompt": "A collaborative document editor wants two servers to hold the same document so either can serve users. Apply this problem's design to it.",
        "feedback": """
Number every edit in one place and store it on both servers before confirming it to the user, then have each server build the document by applying edits in
number order. Any server can take over by applying edits it has not yet seen. Edits must not depend on a server's own clock or random choices, or the copies drift.
""",
    },
    "practice": {
        "worked": """
A log stores 5 million entries a day, and replay runs at 2 million a second. The backup reads 50 ms behind the primary at 40,000 entries a second, so at any moment
it is about 2,000 entries behind. On takeover it replays those 2,000 in about 1 ms. A cold restart with no backup replays the whole day so far, up to 2.5 seconds,
or less if a snapshot was taken.
""",
        "faded": {
            "prompt": "Writing an entry to the second log machine adds about 20 microseconds before an order can be confirmed. Orders arrive at 40,000 a second. Work out the extra time added per order and per second of traffic, and say whether it changes throughput.",
            "solution": "Each order waits about 20 µs more before its confirmation, so latency rises by 20 µs. Throughput need not fall, because writes for many orders can be in flight at once; 40,000 orders × 20 µs is 0.8 seconds of waiting per second spread across overlapping writes, not added end to end.",
        },
        "independent": {
            "prompt": "Write the checks an engine should apply to each log entry before acting on it, and what it should do on each failure.",
            "model": "If the entry's number is at or below the last applied, ignore it as a duplicate. If it is more than one above, stop and fetch the missing entries, because applying out of order changes results. If the entry is malformed, output a deterministic reject instead of raising, so every engine handles it the same way. A good answer covers duplicates, gaps, and bad entries.",
        },
        "transfer": {
            "prompt": "A bank's ledger service applies transfers and keeps balances in memory with a backup. Explain why copying balances every second is risky and what to store instead.",
            "model": "Copying balances loses every transfer since the last copy if the primary dies, and a transfer confirmed to a customer must not vanish. Store each transfer in a replicated log before confirming it, and have both copies compute balances by applying the log in order. Balances become a result of the transfers, which is also what auditors want to see.",
        },
    },
    "quizzes": [
        {
            "q": "Why did the backup miss about 3,200 confirmed orders?",
            "options": [
                "It only had the book from the last 100 ms copy, and orders since then were lost.",
                "It applied orders in a different order, so some of them cancelled one another out.",
                "It rejected orders larger than its limits, which the primary had accepted earlier.",
            ],
            "correct": 0,
            "explain": "Copying state every 100 ms means everything confirmed after the last copy exists only on the primary. The backup did not apply orders at all in that design, and limits play no part in the loss.",
        },
        {
            "q": "When may the client be told an order was accepted, in the corrected design?",
            "options": [
                "After the numbered order is stored on both log machines.",
                "As soon as the primary engine has matched the order.",
                "After the next state copy reaches the backup machine.",
            ],
            "correct": 0,
            "explain": "Confirming only after two durable copies means a single crash cannot lose a confirmed order. Confirming after matching on the primary alone recreates the original loss, and state copies are what the corrected design replaces.",
        },
        {
            "q": "Why must the engines read the time from the log entry instead of their own clocks?",
            "options": [
                "Two clocks differ, so engines reading their own could expire different orders.",
                "Clock reads are slow, so using the entry's time makes each order faster to apply.",
                "Exchanges forbid clock reads, so engines must use time sent by the gateway instead.",
            ],
            "correct": 0,
            "explain": "Any input that is not in the log can differ between engines and between replays, and a clock is such an input. Reading a clock is cheap, and no rule forbids it; determinism is the reason.",
        },
        {
            "q": "The backup has applied up to entry 8,402,050 and the log holds up to 8,402,117 when the primary dies. What does the backup do first?",
            "options": [
                "Applies entries 8,402,051 to 8,402,117 from the log, then starts taking new orders.",
                "Starts taking new orders at once and asks clients to resend anything that is missing.",
                "Copies the primary's last book from its disk, then applies only new orders after it.",
            ],
            "correct": 0,
            "explain": "Catching up from the log brings it to exactly the primary's state, 67 entries that take microseconds. Asking clients to resend loses certainty about what was confirmed, and the failed primary's disk may be unreachable.",
        },
        {
            "q": "Copying the state every 10 ms instead of every 100 ms is proposed. What does it achieve?",
            "options": [
                "It cuts the loss to about 400 orders per crash, but still loses confirmed orders.",
                "It removes the loss entirely, since 10 ms is shorter than any crash can take.",
                "It makes the backup exact, since both machines then hold the same book copy.",
            ],
            "correct": 0,
            "explain": "At 40,000 orders a second, 10 ms of orders is about 400, still lost on a crash. Crashes are instant, so no copy interval removes the window, and the backup is exact only when it applies the same inputs.",
        },
    ],
    "build": {
        "goal": "A primary and backup engine fed from one numbered log, with a test that kills the primary at a random point and checks the backup.",
        "steps": [
            "Write a log that assigns increasing numbers and stamps a time on each command, and stores it in two Python lists standing for two machines.",
            "Run two copies of your order book engine that apply the log in order, using only the entry's fields, with the backup a random number of entries behind.",
            "Kill the primary at a random entry, have the backup apply the rest of the log, and compare its book with an uninterrupted run.",
            "Add an engine that reads time.time() to expire orders and show the comparison fails for it.",
        ],
        "check": "over 200 random kill points the backup's books equal the uninterrupted run, and the clock-reading engine fails the same test.",
        "stretch": "add snapshots every 10,000 entries and show that snapshot plus tail gives the same books as a full replay.",
        "mine": (
            "Pick one stateful service you know. Write whether its backup copies state or inputs, how much a crash can lose today, and what it would take to make the "
            "backup exact."
        ),
        "rubric": [
            ("Inputs are numbered once", "Every command has a unique, increasing number from one place."),
            ("Confirmation waits for storage", "A command is confirmed only after both log copies hold it."),
            ("The backup is exact", "Its books match an uninterrupted run at every kill point."),
            ("Hidden inputs are caught", "The clock-reading engine fails the comparison."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a backup that receives the primary's book every few seconds, which looks close until a crash shows what it never had.",
        "repair": "if the backup disagrees after catch-up, print the first differing order and check whether either engine used anything not in the log entry.",
    },
}

PROBLEM["deeper"] = [
    ("Proving failover works before you need it", r"""
A failover path that runs once a year is a path that has not been tested. Run it on purpose. In a test environment, replay a recorded
day through primary and backup, kill the primary at a random sequence number, let the backup take over, and compare the combined output
stream with a run that had no failure. They must match message for message. Repeat with the kill at many points, including in the middle
of a burst and just after a snapshot.

Then practise in production during quiet hours, with everyone watching. Teams call these game days. Each one tends to find something the
test environment missed, such as an alert that pages the wrong person or a client that reconnects to the old address.
"""),
    ("The client's side of the story", r"""
Clients also retry. A gateway that sent an order and lost its connection before the acknowledgement does not know whether the order
arrived. If it resends blindly, the order may be entered twice. Each client therefore gives every order its own client order id, and the
engine keeps the ids it has seen for the session. A resend with a known id gets the original acknowledgement back instead of a second
order.

That table of seen ids is part of the engine's state, so it is in every snapshot and rebuilt by replay. A backup that took over without it
would accept the resend as new, which is exactly the duplicate the design is meant to prevent.

Recovery targets give the design its numbers. The recovery point objective says how much confirmed work you may lose, which here is
none. The recovery time objective says how long the takeover may take, such as two seconds. Snapshot frequency and replay speed must
fit inside that time.
"""),
]

PROBLEM["interview"] = [
    ("How would you test that a backup engine takes over without losing or duplicating anything?", r"""
Replay a recorded day through both, kill the primary at random sequence numbers, and compare the combined outputs with a failure-free run,
message by message. Include kills during snapshots and bursts. Check state hashes at checkpoints on both machines. Then run supervised
failover drills in production at quiet times and track the takeover time against the target.
"""),
    ("A client resends an order after a timeout. How does the engine avoid entering it twice?", r"""
Each order carries a client order id unique within the client's session. The engine keeps the set of ids it has accepted as part of its
replicated state. A resend with a known id returns the original acknowledgement and status. Because the set is in snapshots and the log,
a backup that takes over makes the same decision.
"""),
    ("What are RPO and RTO for a matching engine, and how do they drive the design?", r"""
The recovery point objective is how much confirmed data may be lost, which for an engine is zero, so the log must be replicated before
any acknowledgement. The recovery time objective is how long takeover may take, which sets the snapshot interval and the replay speed
the backup must reach, and pushes toward a hot standby that is already caught up.
"""),
]

PROBLEM["interview"].append(('How long should a backup wait before deciding the primary is dead?', r"""
Long enough that a pause, such as a garbage collection, a network blip, or a slow disk, does not trigger a false failover, and short enough
to meet the recovery time target. Measure the longest normal heartbeat gap and set the timeout a few times above it, for example 1 to 3
seconds when heartbeats arrive every 100 ms. Whatever the value, assume it will sometimes be wrong, so the takeover must fence the old
primary with a higher epoch. Then a primary that is slow but still alive cannot keep accepting orders.
"""))

PROBLEM["recall"] = [
    'Why does copying the book every 100 ms lose confirmed orders, and why does copying every 10 ms still lose some?',
    'In the corrected design, at what moment may the client be told an order was accepted?',
    'Name two inputs an engine must take from the log instead of its own machine, so that the backup reaches the same book.',
]
