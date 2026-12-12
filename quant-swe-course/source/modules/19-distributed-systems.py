MODULE = {
    "id": "19-distributed-systems",
    "lede": "Reason about systems that run on several machines: how they copy data, what readers may see, how they agree, and why a slow machine looks like a dead one.",
    "diagram": {
        "alt": "A sequence: a client writes to the leader, the leader acknowledges at once, and the follower receives the write 200 ms later; the leader crashes in between.",
        "figcaption": "With asynchronous replication the leader confirms a write before any follower has it. If the leader dies in that gap, the promoted follower never heard of the write.",
        "spec": {
            "archetype": "sequence",
            "title": "An acknowledged write that failover loses",
            "actors": ["Client", "Leader", "Follower"],
            "messages": [
                {"from": 0, "to": 1, "label": "write limit = 5M"},
                {"from": 1, "to": 0, "label": "ack"},
                {"from": 1, "to": 1, "label": "leader crashes"},
                {"from": 2, "to": 2, "label": "promoted, limit = 4M"},
            ],
            "caption": "The client was told the write succeeded; the new leader still has the old value.",
        },
    },
    "example": (
        "Suppose a risk-limits service stores each desk's limit in a database with one leader and one asynchronous follower in another rack. A risk manager "
        "raises a desk's limit from 4 to 5 million at 10:31:07, and the leader confirms it. At 10:31:07.1 the leader's machine loses power, and the follower, "
        "about 200 ms behind, is promoted. The manager's change is gone, and the screen that confirmed it was telling the truth when it did."
    ),
    "metaphor": (
        "Keeping replicas in step is like a group of friends planning a trip over text messages with bad reception. Messages arrive late, out of order, or "
        "not at all, and when someone goes quiet you cannot tell whether their phone died or they are reading slowly. You only trust a plan once a majority "
        "has replied yes, and you number each version of the plan so an old message cannot overwrite a newer one."
    ),
    "test": (
        "Change one condition: the leader waits for the follower to confirm each write before acknowledging the client. Predict what happens to the risk "
        "manager's change in the same crash, and what happens to every write while the follower's rack is unreachable."
    ),
    "grid": [
        ("Why did a write the system confirmed disappear after a failover?",
         ["The leader confirmed it before any follower had a copy.",
          "The promoted follower could only know what it had received."]),
        ("Copies of data drift apart, so you choose what readers may see.",
         ["Waiting for followers keeps copies close but slows writes.",
          "Not waiting keeps writes fast but risks losing recent ones."]),
        ("Leaders, followers, quorums, consensus, timeouts, and fencing tokens.",
         ["A quorum is a majority whose agreement makes a decision stick.",
          "A fencing token is a number that grows with each new leader."]),
        ("A cluster of 2f + 1 nodes keeps working with f of them down.",
         ["Three nodes survive one failure; five nodes survive two.",
          "Reads and writes overlap when W + R is greater than N."]),
        ("A follower 200 ms behind a leader taking 5,000 writes a second.",
         ["A failover loses about 0.2 × 5,000 = 1,000 confirmed writes.",
          "Synchronous replication loses none but waits for each copy."]),
        ("Timeouts cannot tell a dead node from a slow one.",
         ["A 30-second pause looks exactly like a crash from outside.",
          "Two nodes can both believe they lead without fencing."]),
    ],
    "teach_back": (
        "Distributed systems keep copies of data on several machines so one failure does not stop them. The leader takes writes and sends them to "
        "followers. If it confirms a write before any follower has it, a crash at the wrong moment loses confirmed writes: 200 ms of lag at 5,000 writes a "
        "second is about 1,000 of them. Waiting for followers prevents that and makes every write slower. Agreement needs a majority, so three nodes survive "
        "one failure and five survive two. The hardest part is that a slow machine looks like a dead one, so an old leader that wakes up must be stopped "
        "from writing, which is what fencing tokens do."
    ),
    "core": [
        ("Replication and what it promises", """
Most databases replicate with a single leader. Clients write to the leader, and the leader sends each change to followers. With synchronous
replication, the leader waits for at least one follower to confirm before telling the client the write succeeded; a crash then loses nothing confirmed,
but every write waits for a network round trip. With asynchronous replication, the leader confirms at once; writes are fast, and a failover can lose
whatever the followers had not received.

Reading from a follower can return old data, because followers lag. A user who writes a new limit and then reads from a follower may see the old one.
Systems offer read-your-writes by sending a user's reads to the leader for a short time after a write, or by waiting until the follower has caught up to
the user's last write position. Say which guarantee each read path offers, because "eventually consistent" alone tells the reader nothing about how late.
"""),
        ("Agreement needs a majority", """
To agree on one value despite failures, nodes vote, and a decision needs a majority, called a quorum. Any two majorities of the same group share at least
one node, so two conflicting decisions cannot both win. That is why clusters have odd sizes: 2f + 1 nodes tolerate f failures, so 3 nodes survive one and
5 nodes survive two. Four nodes survive only one, like three, because a majority of four is three.

Consensus protocols such as Raft build on this. One leader is elected per numbered term, it appends each command to a log, and an entry counts as committed
once a majority has stored it. Every node then applies the committed log in the same order, so all replicas reach the same state. You almost never write
Raft yourself; you use etcd, ZooKeeper, or a database built on it, and you need to know what guarantee it gives.
"""),
        ("Partial failure, timeouts, and fencing", """
A remote node that does not reply might be dead, slow, or cut off by the network, and from outside these look identical. So failure detection uses
timeouts, and every timeout is a guess. Set it too short and a garbage-collection pause causes a needless failover; too long and a real crash leaves you
waiting.

The dangerous case is a node that was declared dead and comes back. A leader that paused for 30 seconds may resume and keep writing as if it still leads,
while a new leader has taken over. Fencing stops this: each new leader gets a higher token number, and the storage rejects any write carrying a token lower
than the highest it has seen. The old leader's writes, with token 33, bounce off once the new leader has written with token 34.
"""),
    ],
    "small_case": """
A leader takes 5,000 writes a second, and its asynchronous follower runs 200 ms behind.

Writes in flight to the follower at any moment: 5,000 × 0.2 = 1,000. If the leader dies and the follower is promoted, those 1,000 confirmed writes are
lost. With synchronous replication to that follower, none are lost, and each write waits one extra round trip, about 0.5 ms within a data centre. A
single client that writes one row at a time can then do at most 1 / 0.0005 = 2,000 writes a second, so high write rates need batching or many clients.

Now the quorum sizes. A 3-node cluster has a majority of 2 and keeps working with one node down. A 5-node cluster has a majority of 3 and keeps working
with two down. A 4-node cluster has a majority of 3, so it also keeps working with only one down, which is why nobody runs 4.
""",
    "campus": (
        "Two instances of a job scheduler both believed they were the leader after a network partition healed, and both dispatched the same 400 simulations, "
        "so researchers saw duplicate results. You trace it to a leader lock with a 10-second lease and no fencing: the first instance paused for 15 seconds "
        "during a long garbage collection, lost the lease, and resumed dispatching. Adding a lease number that the job store checks on every dispatch stops it."
    ),
    "boundary": (
        "These ideas assume nodes fail by stopping or going silent. They do not cover nodes that lie, send corrupted data on purpose, or are run by different "
        "owners, which needs Byzantine fault tolerance and is rare inside one firm's systems."
    ),
    "trap": """
The tempting belief is that a confirmed write is a durable write. It is tempting because that is what a single-machine database with a working disk
gives you, and most application code is written as if the database were one machine.

The small case shows the gap. With asynchronous replication, the leader confirms a write while it exists on one machine only, and a failover loses about
1,000 of them. The risk manager's limit change in the example was confirmed and then lost, and no error ever reached anyone.

The repair is to know the replication mode behind every write path that matters. For limits, positions, and anything money depends on, require a
synchronous copy or a quorum commit, and accept the extra latency, or keep an audit log the system can reconcile against after a failover.
""",
    "moves": [
        ("walk-the-crash-windows",
         "Walk every crash window, including the ones between machines. The window between the leader's acknowledgement and the follower's copy is where the "
         "limit change died, and naming it is what tells you which writes need synchronous replication."),
        ("make-it-deterministic",
         "Make every replica deterministic. Consensus works because each node applies the same committed log in the same order; if applying an entry reads the "
         "clock or a random number, replicas drift apart even when the log is identical."),
    ],
    "recall": [
        "Why can asynchronous replication lose a write the client was told succeeded?",
        "How many node failures do 3, 4, and 5-node clusters tolerate, and why?",
        "What problem does a fencing token solve, and how does storage use it?",
    ],
    "show": (
        "Pick one service you depend on that stores data on several machines. Find out whether its writes are confirmed before or after a replica has them, how "
        "far behind readers can be, and what happens to an old leader after failover. Write it in five sentences."
    ),
    "practice": {
        "worked": """
A lock service grants a lease with token 33 to scheduler A. A pauses for 20 seconds; the lease expires after 10, and scheduler B gets token 34 and writes
"dispatch job 17" with token 34. A wakes up and writes "dispatch job 17" with token 33. The job store has seen 34, so it rejects 33, and job 17 runs once.
Without the token, the store accepts both writes and job 17 runs twice.
""",
        "faded": {
            "prompt": """
A store keeps N = 3 copies of each key. Writes wait for W copies to confirm, and reads ask R copies and take the newest. With W = 2, which values of R
guarantee that a read sees the latest confirmed write? Start from the rule W + R &gt; N.
""",
            "solution": """
W + R &gt; 3 with W = 2 needs R &gt; 1, so R = 2 or R = 3. With R = 2, any two copies read overlap the two copies written in at least one node, so the
newest value is always among them. R = 1 can land on the one copy that missed the write.
""",
        },
        "independent": {
            "prompt": """
A trading dashboard reads positions from a follower that lags the leader by up to 2 seconds. A trader executes a big order and refreshes the dashboard at once.
What may the trader see, and offer two fixes.
""",
            "model": """
The trader may see the old position, without the new fill, and think the order failed. Fix one: route each user's reads to the leader for a few seconds after
they trade, which gives read-your-writes. Fix two: return the leader's log position with the trade confirmation and have the dashboard wait until its follower
has applied that position. A good answer names the lag as the cause and gives a guarantee scoped to the trader's own writes.
""",
        },
        "transfer": {
            "prompt": """
A shared online document lets two people edit the same paragraph while one is offline on a train. Which ideas from this module apply when the offline
person reconnects?
""",
            "model": """
The two copies diverged while partitioned, the same as replicas. The system must either let only one side write during the partition, as a leader with a
quorum does, or merge both sides' edits after, using rules for conflicts. Version numbers, like fencing tokens, tell the system which edit is newer.
""",
        },
    },
    "quizzes": [
        {
            "q": "With asynchronous replication, why can a failover lose writes the client was told succeeded?",
            "options": [
                "The leader confirms before followers have the write, so a promoted follower may lack it.",
                "Followers delete their oldest writes when promoted, to make room for new incoming writes.",
                "The client caches each confirmation, so it reports success for writes the leader never got.",
            ],
            "correct": 0,
            "explain": "Async replication acknowledges once the leader has the write, and the copy to followers happens later. A follower promoted in that gap never saw it. Followers do not delete data on promotion, and the leader did receive the write.",
        },
        {
            "q": "Why do consensus clusters usually have 3 or 5 nodes rather than 4?",
            "options": [
                "Four nodes need 3 for a majority, so they survive one failure, like 3.",
                "Consensus needs an odd count, since voting on an even count always ties.",
                "Four nodes split evenly across two racks, so a rack failure stops writes.",
            ],
            "correct": 0,
            "explain": "Tolerated failures are floor((N - 1) / 2), so 4 nodes buy no extra safety over 3 and cost an extra machine. Even counts do not always tie, since a majority is still well defined. Rack placement is a separate decision.",
        },
        {
            "q": "A scheduler paused by garbage collection for 20 seconds resumes and keeps dispatching jobs after a new leader took over. What stops duplicate dispatches?",
            "options": [
                "A fencing token, so storage rejects writes with a token older than the newest.",
                "A shorter timeout: the old leader notices its lease expired before it can write again.",
                "A faster garbage collector: pauses under a second mean no lease ever expires in a pause.",
            ],
            "correct": 0,
            "explain": "The paused process cannot notice anything while paused, and it may write the instant it resumes, so the check must happen at the storage. Shorter timeouts and faster GC reduce how often it happens but cannot rule it out.",
        },
        {
            "q": "N = 3 copies, writes wait for W = 2. Which read count R guarantees seeing the latest confirmed write?",
            "options": [
                "R = 2, since W + R = 4 exceeds 3, so the sets overlap.",
                "R = 1, since any one copy is enough once a write has been confirmed.",
                "R = 3 only, since reads must ask every copy to be sure of the newest.",
            ],
            "correct": 0,
            "explain": "When W + R > N, every read set shares at least one node with every write set, so R = 2 suffices. R = 1 can hit the copy that missed the write. R = 3 also works but costs an extra read for no added guarantee.",
        },
        {
            "q": "A node stops answering health checks. What can the rest of the cluster know for certain?",
            "options": [
                "Only that it missed the deadline; it may be dead, slow, or cut off.",
                "That it has crashed, since a healthy node always replies to health checks within a second.",
                "That the network has failed, since machines rarely crash while their networks stay up.",
            ],
            "correct": 0,
            "explain": "From outside, a crash, a long pause, and a partition look identical, so a timeout is a guess. Healthy nodes can stall in garbage collection or swap, and both machine failures and network failures happen often enough to plan for.",
        },
    ],
    "build": {
        "goal": "A Python simulation of a leader, a follower, and a job store with fencing, that shows lost writes under async replication and duplicates without fencing.",
        "steps": [
            "Model a leader that appends writes to a log and a follower that copies entries after a configurable delay in ticks.",
            "Crash the leader at a random tick, promote the follower, and count confirmed writes the new leader lacks, for async and sync modes.",
            "Model two schedulers sharing a lease with an expiry, pause one past the expiry, and let both dispatch to a job store.",
            "Add fencing tokens to the store, rerun the pause scenario, and count dispatches per job.",
        ],
        "check": "async mode loses writes in proportion to the delay, sync mode loses none, and with fencing every job is dispatched exactly once.",
        "stretch": "add a third node and a majority rule for commits, and show that any one node can fail without losing a committed write.",
        "mine": (
            "For one system you work with that keeps several copies of data, write down its replication mode, its failover procedure, and the worst-case data "
            "loss in seconds of writes, with the numbers you used."
        ),
        "rubric": [
            ("Loss scales with lag", "Lost writes rise as the follower delay rises."),
            ("Sync mode loses nothing", "No confirmed write is missing after failover in sync mode."),
            ("Fencing prevents duplicates", "Every job is dispatched once once tokens are checked."),
            ("Your system note has numbers", "It gives a worst-case loss computed from rates and lag."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a simulation that never pauses or crashes anything, which shows replication working and teaches nothing about failure.",
        "repair": "if fencing does not stop duplicates, check that the store compares the token on every write and keeps the highest token it has seen.",
    },
    "glossary": [
        ("Replication", "Keeping copies of the same data on several machines."),
        ("Leader election", "Choosing one node to coordinate writes, and choosing again when it fails."),
        ("Quorum", "A majority of nodes whose agreement makes a decision final."),
        ("Consensus", "A protocol, such as Raft, that lets nodes agree on one sequence of decisions despite failures."),
        ("Read-your-writes", "A guarantee that a user always sees their own recent writes, even when reading from a replica."),
        ("Fencing token", "A number that grows with each new leader, so storage can reject writes from an old one."),
    ],
}
