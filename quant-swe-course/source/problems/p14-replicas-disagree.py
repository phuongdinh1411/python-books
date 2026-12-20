PROBLEM = {
    "id": "p14-replicas-disagree",
    "learner_need": "Stop two copies of a service from both acting as the one in charge after a network problem.",
    "starting_intuition": "A lock that expires after 10 seconds guarantees only one node can be in charge at a time.",
    "prerequisite": "You know what a lock is and can follow a timeline of events on two machines.",
    "hidden_concepts": ["a slow node looks like a dead one", "a lock holder that does not know it lost the lock", "storage that rejects old writers"],
    "expert_terms": ["split brain", "fencing token"],
    "artifact": "A simulation of two nodes, a lease, and a store, showing conflicting writes without a guard and none with it.",
    "extends_from": "p13-missing-messages",
    "changed_assumption": "The problem is no longer one consumer losing messages; two copies of the same service each believe they are in charge.",
    "modules": ["19-distributed-systems"],
    "lede": "After a 15-second network blip, two nodes of the risk-limits service both accepted writes, and the FX desk now has two different limits. Find the moment it went wrong and the guard that prevents it.",
    "learner_need_prose": (
        "You will build or depend on services that run on two or more machines for safety, with one of them in charge of writes: schedulers, limit services, "
        "matching engines. When the network hiccups, the one in charge can be cut off without knowing it while another takes over, and both keep acting. In a "
        "trading firm that can mean two different risk limits or a job run twice, and interviewers ask how you prevent it."
    ),
    "starting_intuition_prose": (
        "The natural first guess is that a lock with a 10-second expiry, held by whichever node is in charge, makes it impossible for two nodes to be in charge at "
        "once, because the second node can only get the lock after the first one's has expired."
    ),
    "prerequisite_prose": (
        "All you need is to know that a lock lets one holder at a time do something, and to follow events on two machines along a shared timeline."
    ),
    "scenario": """
A risk-limits service runs on node A and node B. The node in charge holds a lease from a lock service, valid for 10 seconds and renewed every 3. Only the node in
charge accepts limit changes and writes them to a shared store.

At 10:00:05, a network fault cuts node A off from the lock service and from node B for 15 seconds; A can still reach the store and the risk managers' screens.
A's last renewal at 10:00:04 keeps its lease valid at the lock service until 10:00:14. At 10:00:15 node B gets the lease. At 10:00:16 a risk manager on B's screen
sets the FX desk's limit to 6 million. At 10:00:18 another risk manager on A's screen sets it to 5 million. When the network heals, the store holds 5 million and
both managers believe their change was the last word.
""",
    "prediction": {
        "prompt": "Before reading on, explain in two or three sentences why node A accepted a write at 10:00:18, and say where a guard would have to sit to reject it.",
        "feedback": """
Node A could not reach the lock service, so it never learned that its lease had expired at 10:00:14 and that B now held it. From A's side, nothing had told it
to stop, and a paused or cut-off process cannot notice anything until something tells it.

So the guard has to sit where the write lands, in the store. If each new lease carries a number that only goes up, and the store rejects writes carrying a
lower number than the highest it has seen, A's write at 10:00:18 is refused. If your answer put the check in the store, you have the main idea.
""",
    },
    "worked_title": "Walk the timeline and add a number to each lease",
    "worked": """
Give every lease a number that increases by one each time the lock service grants it: A's lease is number 33, B's is 34. Each node sends its lease number with
every write, and the store remembers the highest number it has accepted.

Replay the timeline. Before 10:00:05, A writes with 33, and the store records 33. At 10:00:15 B gets lease 34. At 10:00:16 B writes 6 million with 34; the store
accepts it and now remembers 34. At 10:00:18 A writes 5 million with 33; 33 is lower than 34, so the store rejects it, and A's screen shows an error telling the
risk manager the change did not apply. After the network heals, the store holds 6 million, and A, on its next renewal attempt, learns it lost the lease.

Also shorten what A does on its own: a node that has not renewed for longer than its lease, measured on its own monotonic clock, should stop accepting writes.
That catches the plain partition case early, but it cannot catch a process that was paused, for example by a long garbage collection, which is why the check
in the store is the one you rely on.
""",
    "expert_name": """
Two nodes that each believe they are in charge, and each accept writes, is called split brain. It happens because, from outside, a node that is dead, slow, paused,
or cut off by the network all look the same: it stops answering. Every failover based on timeouts can produce a brief moment where the old leader has not yet
noticed it lost.

The increasing lease number that the store checks is a fencing token. The lock service hands out a higher token with every new grant, and the storage rejects any
write whose token is lower than the highest it has seen, so an old leader is fenced off the moment the new one writes. Consensus systems such as etcd and ZooKeeper
provide such numbers, and the guard only works if every write path checks them.
""",
    "teach_back": (
        "Node A was cut off from the lock service, so it never heard that its lease expired, and it kept accepting writes while B, the new holder, did too. A lock "
        "with a timeout cannot stop that, because a cut-off or paused node does not know time has run out. The fix is to number every lease, 33 for A and 34 for B, "
        "send the number with every write, and have the store reject any write with a number lower than the highest it has seen. A's late write with 33 then bounces "
        "off. The guard only works if every place that writes checks the number; one unchecked write path brings the problem back."
    ),
    "diagram": {
        "alt": "A sequence: node A writes with lease 33; the network cuts A off; node B gets lease 34 and writes; A's later write with 33 is rejected by the store.",
        "figcaption": "The store remembers the highest lease number it has accepted, so a write from the old leader is refused once the new leader has written.",
        "spec": {
            "archetype": "sequence",
            "title": "Two nodes, one store, numbered leases",
            "actors": ["Node A", "Lock service", "Node B", "Store"],
            "messages": [
                {"from": 0, "to": 3, "label": "write, lease 33: ok"},
                {"from": 1, "to": 2, "label": "10:00:15 lease 34"},
                {"from": 2, "to": 3, "label": "6M, lease 34: ok"},
                {"from": 0, "to": 3, "label": "5M, lease 33: rejected"},
            ],
            "caption": "Without the number, the store would have accepted both writes.",
        },
    },
    "example": (
        "Suppose two instances of a job scheduler share a lease so that only one dispatches jobs. One instance pauses for 20 seconds in a long garbage collection, "
        "its 10-second lease expires, and the other takes over and dispatches the 9:00 simulation batch. The paused instance wakes and, believing it still leads, "
        "dispatches the same 400 jobs. With a lease number checked by the job store, its 400 dispatches are rejected."
    ),
    "metaphor": (
        "Split brain is like two captains on a ship after the radio fails: the old captain never heard he was relieved, and the new one has taken the wheel, so both "
        "give orders. A fencing token is like a numbered command code that the engine room checks: once it has seen code 34, it ignores any order signed with code 33."
    ),
    "test": (
        "Change one condition: the store does not check lease numbers, but every node stops accepting writes as soon as it has gone 10 seconds without renewing. "
        "Predict whether node A's 10:00:18 write still lands, and what a 20-second garbage-collection pause on A would do."
    ),
    "campus": (
        "After a data-centre network incident, two copies of the limits service were found to have accepted conflicting changes for 40 seconds, and the risk team asks "
        "how to stop it happening again. You draw the timeline, show that the lease alone could not stop the old leader, and propose lease numbers checked by the "
        "limits table on every update. You add a test that pauses one node past its lease and asserts its write is rejected."
    ),
    "boundary": (
        "Fencing guards a store that can check the number. It does not help when the old leader's action leaves the system before reaching such a store, such as an "
        "order sent straight to an exchange, which needs the gateway or the exchange session itself to enforce a single owner."
    ),
    "moves": [
        ("walk-the-crash-windows",
         "Walk every crash window, including the ones between machines. The window between A's lease expiring at the lock service and A finding out is where both "
         "nodes act, and naming it shows that no setting on A can close it; only the store can."),
    ],
    "trap": """
The tempting fix is to shorten the lease, to 2 seconds instead of 10, so the old leader gives up sooner. It shrinks the window but cannot remove it, because a
paused process cannot check its lease at all, and very short leases cause needless failovers whenever the network is slow for a moment. Keep a sensible lease, and
make the store reject stale writers with a fencing check that does not depend on the old leader noticing anything.
""",
    "discrimination": {
        "prompt": "Which of these situations can produce two nodes acting as leader: a network partition, a 30-second garbage-collection pause, a machine losing power, a lock service restart? For the ones that can, say why.",
        "feedback": """
A partition and a long pause can, because in both the old leader is alive but unaware its lease ended, and it resumes acting. A machine that loses power cannot act
at all, so it cannot conflict. A lock service restart can, if it forgets granted leases and grants a new one while the old holder is still running, which is why
lock services store leases durably and number them.
""",
    },
    "transfer": {
        "prompt": "Two warehouse robots share a rule that only one may enter a narrow aisle, granted by a central controller with a timeout. One robot's radio drops for 20 seconds while it is in the aisle. Apply this problem's ideas.",
        "feedback": """
The robot with the dead radio cannot learn that its permission expired, so the controller may let a second robot in. Number every permission and have something
at the aisle itself, such as a gate that checks the number, reject the older one, which is fencing at the shared resource. A shorter timeout only narrows the
window, as with leases.
""",
    },
    "practice": {
        "worked": """
Lease numbers 40, 41, 42 are granted to nodes C, D, C in that order. The store has accepted 41 from D. C, holding 42, writes and the store accepts it and records 42.
D, still holding 41 after a pause, writes and is rejected. C's earlier lease 40 also cannot write any more. The store only ever moves forward through the numbers,
so at any moment one holder can write.
""",
        "faded": {
            "prompt": "A lease lasts 10 seconds and is renewed every 3. Node A's last successful renewal is at 12:00:04. The lock service grants the lease to B as soon as A's expires. Finish the timeline: when does A's lease expire, and from when can B write?",
            "solution": "A's lease, renewed at 12:00:04, expires at 12:00:14 at the lock service, so B can get the lease and write from about 12:00:14 or just after. Any write from A after that point carries the old number and must be rejected by the store, whatever A's own clock says.",
        },
        "independent": {
            "prompt": "Write the store-side check in SQL for the limits table, assuming each write carries a lease number, and say what the writer does when the check fails.",
            "model": "Keep a fence table with the highest accepted lease per resource and do the update and the check in one transaction: <code>UPDATE limits SET value = ? WHERE desk = ? AND ? &gt;= (SELECT max_lease FROM fence WHERE resource = 'limits')</code>, then raise max_lease to the writer's number. If zero rows change, the writer has been fenced and must stop acting as leader and report the failure. A good answer checks and updates atomically.",
        },
        "transfer": {
            "prompt": "A distributed cron system runs each scheduled task on whichever node holds a per-task lock. After a network split, a nightly report emails clients twice. Using this problem's ideas, where would you put the guard?",
            "model": "Put it where the effect happens: the email step records a per-run identity together with the lock's number, and a second send for the same run with an older number is refused. Shortening the lock helps less than making the action itself check that it is still the current holder.",
        },
    },
    "quizzes": [
        {
            "q": "Why did node A accept a write at 10:00:18 after its lease had expired at 10:00:14?",
            "options": [
                "It was cut off from the lock service, so nothing told it the lease had ended.",
                "Its clock was 5 seconds slow, so it thought the lease ran until 10:00:19.",
                "The lock service extended A's lease, since A had renewed it every 3 seconds.",
            ],
            "correct": 0,
            "explain": "A cut-off node has no way to hear that the lock service moved the lease to B. Clock error can make things worse, but the scenario needs no clock error at all. The lock service let A's lease lapse and granted a new one to B.",
        },
        {
            "q": "Where must the check that rejects the old leader's writes live?",
            "options": [
                "In the store, since it sees every write and can compare lease numbers.",
                "In node A, since it knows best when its own lease has run out.",
                "In the lock service, since it grants leases and can revoke them.",
            ],
            "correct": 0,
            "explain": "A paused or cut-off node cannot check anything, and the lock service cannot reach a node it is cut off from. Only the place where every write arrives can refuse a stale one.",
        },
        {
            "q": "The store has accepted a write with lease 34. A write arrives with lease 33. What does the store do?",
            "options": [
                "Rejects it, because 33 is lower than the highest number it has seen.",
                "Accepts it, because 33 was a valid lease when the node first got it.",
                "Queues it, because it may become valid after lease 34 expires later.",
            ],
            "correct": 0,
            "explain": "The rule is that numbers only move forward, so once 34 has written, 33 is permanently fenced. Whether 33 was ever valid does not matter, and it never becomes valid again.",
        },
        {
            "q": "Why is a shorter lease, such as 2 seconds, not a full fix?",
            "options": [
                "A paused node still cannot check its lease, and short leases cause needless failovers.",
                "Lock services do not support leases under 10 seconds, so the change cannot be made.",
                "A shorter lease makes the store slower, since it must check the lease more often.",
            ],
            "correct": 0,
            "explain": "Shorter leases narrow the window but a paused or cut-off process still acts on stale belief when it resumes, and brief network slowness then triggers failovers. Lock services support short leases, and the store's check cost does not depend on lease length.",
        },
        {
            "q": "Which situation can not produce two nodes acting as leader?",
            "options": [
                "The old leader's machine loses power and stays off.",
                "The old leader pauses for 30 seconds in garbage collection.",
                "The old leader is cut off from the lock service but not the store.",
            ],
            "correct": 0,
            "explain": "A machine that is off cannot act, so it cannot conflict with the new leader. A pause or a partial network cut leaves the old leader alive and unaware, which is exactly when split brain happens.",
        },
    ],
    "build": {
        "goal": "A simulation of two nodes, a lease service, and a store, showing conflicting writes without fencing and none with it.",
        "steps": [
            "Model a lease service that grants a lease with an expiry and an increasing number, and a store that holds a value and the highest number seen.",
            "Model two nodes that renew every 3 ticks and write when they believe they lead, with an option to pause one node for 20 ticks.",
            "Run 1,000 ticks with random pauses, first with the store ignoring numbers, and count writes accepted from a node that was not the current holder.",
            "Turn on the store's number check and rerun with the same seed, asserting zero such writes.",
        ],
        "check": "without the check the simulation records stale writes after pauses, and with it the count is zero on every seed you try.",
        "stretch": "add a node-side rule that stops writing after missing renewals for longer than the lease, and show it reduces stale attempts but cannot reach zero alone.",
        "mine": (
            "Pick one system you know that has a single leader or lock holder. Write what happens if the holder pauses past its lease, which writes would still land, "
            "and where a fencing check could go."
        ),
        "rubric": [
            ("Stale writes are shown", "The unguarded run records writes from a node that lost its lease."),
            ("Fencing removes them", "The guarded run records none, with the same seed."),
            ("Pauses are modelled", "At least one node pauses past its lease during the run."),
            ("Your system note names the check", "It says which store would check the number and how."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a simulation where no node ever pauses or loses contact, which shows the lease working and never shows the failure.",
        "repair": "if stale writes still land with the check on, make sure the store updates its highest number in the same step as accepting the write.",
    },
}

PROBLEM["deeper"] = [
    ("Finding where two copies differ", r"""
Comparing two replicas row by row over the network is slow for a large table. A Merkle tree makes it cheap. Split the key space into
ranges, hash each range's rows, and then hash pairs of hashes upwards to a single root. Two replicas compare roots first. If they match,
the replicas agree. If not, they compare the two children and walk down only the branches that differ, so finding a handful of bad rows
among a billion takes a few dozen hash comparisons. Cassandra's repair works this way.

A simpler version is often enough for a job store: compute a count and a hash per hour of data on each side, compare, and drill into the
hours that differ.
"""),
    ("Repairing after split brain", r"""
Once two leaders have both accepted writes, there is no automatic right answer. List every key written by either side during the
overlap. For each conflict, decide by a business rule, not by whichever timestamp is later. For a job store, an attempt with a lower
fencing token loses. For money or positions, a person reviews the conflict with the source records, because merging two balances
automatically can create or destroy money.

Keep the losing writes in an audit table. Then fix the cause. Leader election should need a majority, storage should check fencing tokens,
and some systems add STONITH, short for "shoot the other node in the head", which powers off the old leader through a management
interface before the new one starts.
"""),
]

PROBLEM["interview"] = [
    ("How would you detect that two replicas of a large table have drifted apart?", r"""
Compare hashes of key ranges rather than rows, organized as a Merkle tree, so matching ranges are skipped after one comparison and only
differing branches are explored. Run it on a schedule and after every failover. For smaller stores, compare counts and hashes per time
bucket and drill down. Alert on any difference, since replicas should match exactly.
"""),
    ("After a split brain, both sides accepted writes. Which writes do you keep?", r"""
Decide by a rule tied to meaning. For leadership-based data, writes from the leader with the higher fencing token or epoch win, and the
others are rejected and audited. For financial records, compare with the source of truth, such as the exchange's execution reports, and
have a person approve repairs. Do not use last-write-wins by clock, since clocks on the two sides cannot be trusted to order the writes.
"""),
    ("What does STONITH do and why would you need it?", r"""
It forcibly powers off or isolates a node suspected of having failed, before another node takes over its role. It removes the chance that
a paused or cut-off leader wakes up and keeps writing. It complements fencing tokens: STONITH stops the old node, and fencing makes
storage reject it if it still gets a write through.
"""),
]

PROBLEM["interview"].append(('Two replicas apply the same log in the same order and still drift apart. What can cause that?', r"""
Something in processing that is not part of the log. Common causes are reading the wall clock, using randomness without a logged seed,
iterating a set or dict whose order differs between processes, floating-point results that depend on thread count, configuration loaded
from local files, and different code versions. Find the first divergent event by comparing state hashes after every N events, then remove
the input: put times, seeds, and config versions into the log, sort before iterating, and refuse to replay with a different version.
"""))

PROBLEM["recall"] = [
    'Why did the old leader keep accepting writes after its lease had expired?',
    "Where must the check that rejects a stale leader's writes live, and what number does it compare?",
    'Why is a shorter lease not a full fix for split brain?',
]
