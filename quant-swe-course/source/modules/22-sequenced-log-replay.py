MODULE = {
    "id": "22-sequenced-log-replay",
    "lede": "Build state that you can rebuild exactly by replaying an ordered log, so a backup can take over, an incident can be replayed on a laptop, and nothing depends on luck.",
    "diagram": {
        "alt": "Pipeline: gateways send commands to a sequencer, which numbers them into a replicated log; primary and backup engines apply the same log and reach the same state.",
        "figcaption": "The sequencer gives every command one number, and the log is the only input. Two engines that apply the same log prefix hold the same state, so either can serve.",
        "spec": {
            "archetype": "pipeline",
            "title": "One log, many identical engines",
            "boxes": [
                {"label": "Gateways", "sub": "orders, cancels"},
                {"label": "Sequencer", "sub": "assigns seq 1, 2, 3"},
                {"label": "Replicated log", "sub": "two copies before ack"},
                {"label": "Engines", "sub": "primary, backup"},
            ],
            "caption": "State = apply(log prefix). Same prefix, same state, on any machine, any day.",
        },
    },
    "example": (
        "Suppose your matching engine crashes at 14:02 and the backup takes over. If the backup built its state from the same numbered stream of commands, "
        "it already holds the same book up to the last command, and trading resumes in under a second. If either engine read the wall clock to expire "
        "orders, the two books may differ by a few expired orders, and nobody knows which one was right."
    ),
    "metaphor": (
        "A sequenced log works like the moves of a chess game written in notation. Anyone who replays the moves from the start reaches exactly the same "
        "position, on any board, years later. A saved position halfway through is a snapshot, and you replay only the moves after it. The method fails the "
        "moment a player's move depends on something not written down, like a coin toss nobody recorded."
    ),
    "test": (
        "Change one condition: the engine expires day orders by calling <code>time.time()</code> when it processes each command. Predict whether a replay "
        "tomorrow reproduces today's book, and where the time should come from instead."
    ),
    "grid": [
        ("How can a backup take over without losing or repeating a single order?",
         ["It must hold exactly the state the primary had.",
          "Copying memory between machines is too slow and too fragile."]),
        ("Number every input once, and make state a pure function of the numbered inputs.",
         ["The sequencer decides one total order for all commands.",
          "Every engine applies that order and reaches the same state."]),
        ("A sequencer, a durable log, deterministic engines, snapshots, and sequence checks.",
         ["A snapshot saves state plus the sequence number it reflects.",
          "Sequence checks catch duplicates and gaps in the input."]),
        ("State after n commands equals apply(apply(state0, c1), ..., cn).",
         ["Same inputs in the same order must give identical outputs.",
          "Snapshot at n plus replay of n+1 onward equals full replay."]),
        ("A snapshot at sequence 40 million, then 3 million more events.",
         ["At 2 million events a second, recovery replays 1.5 seconds.",
          "A full replay of 43 million would take 21.5 seconds."]),
        ("Determinism breaks on any input that is not in the log.",
         ["Clock reads, random numbers, and thread timing all leak in.",
          "Iterating an unordered set can differ between runs too."]),
    ],
    "teach_back": (
        "Instead of copying state between machines, you number every command and write it to a log, and every engine builds its state only by applying "
        "that log in order. Two engines with the same log prefix then have the same state, so a backup can take over, and an engineer can replay last "
        "Tuesday's log to reproduce a bug. Snapshots save state with the sequence number it covers, so recovery replays only the tail: 3 million events at "
        "2 million a second is 1.5 seconds. The whole scheme breaks the moment an engine reads something that is not in the log, such as the clock or a "
        "random number, because then two replays can disagree."
    ),
    "core": [
        ("The sequencer and the log", """
A sequencer takes commands from every gateway and stamps each with the next sequence number and a timestamp, giving one total order. It writes them to a
log that is copied to a second machine before any command is acknowledged, so a confirmed order survives a single machine failure. This is the
state-machine replication idea that the LMAX exchange architecture made well known in trading.

The engine reads the log and applies each command in order. It keeps everything in memory, runs on one thread, and needs no locks, which is fast because
there is no coordination at all. To scale, firms run one engine per instrument or group of instruments, each with its own log, instead of making one engine
multithreaded.
"""),
        ("Rules that keep replay exact", """
The log must be the engine's only input. If the engine needs time, for example to expire day orders at the close, the sequencer writes the time into the
command and the engine reads <code>command.timestamp</code>. If it needs randomness, the seed goes in the log. Iterating a Python set or dict whose order
depends on insertion history across processes is another leak; iterate sorted keys when order affects output.

The engine also checks sequence numbers. A command with a number at or below the last applied one is a redelivery, and it is ignored. A command that skips
a number means lost input, and the engine stops and recovers rather than guessing. A malformed command produces a deterministic reject output, never an
exception, because an exception at sequence 812,330 would crash every replica at exactly the same place.
"""),
        ("Snapshots and recovery", """
Replaying a whole day can take a while: 50 million events at 2 million a second is 25 seconds. So the engine takes snapshots: a deep copy of its state
plus the sequence number it reflects. Recovery loads the latest snapshot and replays only the commands after it. Snapshotting every 10 million events
keeps any tail under 5 seconds of replay.

Test this property directly: for random logs, a snapshot at a random point plus the tail must equal a full replay, compared field by field. The same
property is what makes incident analysis possible. When a trader asks why an order traded at 14:02:03, you load the morning snapshot on a laptop, replay to
that sequence number, and step through the exact decision the engine made.
"""),
    ],
    "small_case": """
An engine has applied commands through sequence 43,000,000 when it crashes. Its last snapshot covers sequence 40,000,000. Replay runs at about 2 million
commands a second.

Recovery from the snapshot: load it, then replay 43,000,000 - 40,000,000 = 3,000,000 commands, about 3,000,000 / 2,000,000 = 1.5 seconds.
Recovery from the start of the day: replay 43,000,000 commands, about 21.5 seconds.

Now a sequence check. After the restart, the network redelivers commands 42,999,998 to 43,000,002. The engine has applied through 43,000,000, so it ignores
the first three and applies 43,000,001 and 43,000,002. If 43,000,001 were missing and 43,000,002 arrived, the engine would stop and fetch 43,000,001 from the
log, because applying 002 first could match orders in an order the primary never used.
""",
    "campus": (
        "A trader disputes a fill from 14:02:03 yesterday and says the order should have traded at a better price. You copy the morning snapshot and the log to "
        "a laptop, replay to sequence 18,402,117, and print the book just before the order arrived. The best ask was 100.52, not 100.50 as the trader remembered "
        "from a delayed screen, and the replay shows the exact match the engine made."
    ),
    "boundary": (
        "A single sequencer is a single point of ordering, so it must be fast and highly available, usually with a hot standby. Systems that cannot route every "
        "command through one place, such as a global database, need consensus instead, which orders commands more slowly."
    ),
    "trap": """
The tempting shortcut is to let the engine read the clock for things like order expiry, because the time is right there and passing it in looks like
extra plumbing.

Try the replay with that shortcut. Live, a day order received at 15:59:59.990 was still alive when a sell arrived at 15:59:59.998, because the engine's
clock said 15:59:59.995 when it processed the sell. Replayed tomorrow at full speed, the clock reads tomorrow's date, the order is already expired, and the
replay produces a different fill. The backup during a failover has the same problem with a clock that is a few milliseconds off.

The repair is to stamp time into each command at the sequencer and make the engine use only that timestamp, then test by replaying the same log twice and
asserting the outputs match byte for byte.
""",
    "moves": [
        ("make-it-deterministic",
         "Make time and randomness inputs. The expiry bug disappears once the sequencer writes the timestamp into each command, and a test that replays one log "
         "twice and compares outputs proves no other hidden input remains."),
        ("walk-the-crash-windows",
         "Walk every crash window around acknowledgement. Acknowledging a command before its log entry is on two machines means a crash in that gap loses an "
         "order the client was told was accepted; writing the copy first closes the window at the cost of a little latency."),
    ],
    "recall": [
        "Why must the log be the engine's only input?",
        "What should an engine do with a duplicate sequence number, and with a gap?",
        "Why does a malformed command produce a reject output instead of an exception?",
    ],
    "show": (
        "Take the order book from the previous module and wrap it in a sequenced engine: commands carry sequence numbers and timestamps, the engine ignores "
        "duplicates, stops on gaps, and supports snapshot and restore. Prove that snapshot plus tail equals a full replay on 1,000 random logs."
    ),
    "practice": {
        "worked": """
Two engines replay the same 1,000-command log. Engine A iterates resting orders to expire with <code>for order in self.day_orders:</code>, where
<code>day_orders</code> is a set of order objects. Set order depends on object hashes, which depend on memory addresses, so the two engines expire orders in
different orders and emit cancel messages in different sequences. Changing it to <code>for order in sorted(self.day_orders, key=lambda o: o.seq):</code>
makes the outputs identical.
""",
        "faded": {
            "prompt": """
A day's log has 60 million commands and replay runs at 2.5 million a second. You want any recovery to replay at most 4 seconds of commands. How often should
the engine snapshot, counted in commands? Start from the replay rate times the target time.
""",
            "solution": """
2,500,000 × 4 = 10 million commands, so snapshot at least every 10 million commands, six times over the day. Snapshotting takes time too, so check that a
snapshot of the book finishes well within the gap and does not pause the engine for long.
""",
        },
        "independent": {
            "prompt": """
A command at sequence 812,330 has a quantity of -50, which the engine's code divides by somewhere and crashes. The primary and the backup crash at the same
moment. Explain why, and how the engine should handle it.
""",
            "model": """
Both engines apply the same log deterministically, so the same bad command crashes both at the same sequence; replication gives no protection against bad
input. The engine should validate every command and emit a deterministic reject for invalid ones, and the gateway should reject negative quantities before
sequencing. A good answer names determinism as the reason both crash and moves validation before the state change.
""",
        },
        "transfer": {
            "prompt": """
A multiplayer game keeps all players' screens in sync by sending only their inputs, not the game state. Which ideas from this module does it rely on,
and what breaks it?
""",
            "model": """
It relies on deterministic replay: every client runs the same simulation on the same ordered inputs and reaches the same state. It breaks on any hidden
input, such as a random number generated locally, floating-point results that differ between processors, or a frame-rate-dependent timer, which is why such
games share a random seed and use fixed time steps.
""",
        },
    },
    "quizzes": [
        {
            "q": "Why can a backup engine take over in under a second when both engines apply the same sequenced log?",
            "options": [
                "Its state comes from the same log, so it already matches the primary's.",
                "It copies the primary's memory every second, so it is never more than one second out of date.",
                "It replays the whole day's log on takeover, which modern hardware finishes in under one second.",
            ],
            "correct": 0,
            "explain": "Both engines applied identical inputs in identical order, so the backup's state already matches; it only needs to catch up on any commands it had not yet read. Memory copies are not needed. Replaying a full day takes tens of seconds, which is why snapshots exist.",
        },
        {
            "q": "An engine expires day orders by reading time.time(). What breaks?",
            "options": [
                "Replays and backups read other times, so they expire different orders.",
                "The engine gets slower, because a system call for the clock costs several milliseconds every time.",
                "Orders expire early, because time.time() returns UTC while the market closes in local time.",
            ],
            "correct": 0,
            "explain": "The clock is an input that is not in the log, so two runs of the same log can disagree. Reading the clock is cheap. Time-zone handling is a separate bug; the problem here would occur even with perfect zone handling.",
        },
        {
            "q": "An engine has applied through sequence 1,000 and receives 1,002. What should it do?",
            "options": [
                "Stop and fetch 1,001 from the log, because applying 1,002 first could change the result.",
                "Apply 1,002 and wait for 1,001, because order within a short window does not matter.",
                "Ignore 1,002, because any command with a higher number than expected is a duplicate.",
            ],
            "correct": 0,
            "explain": "A gap means lost input, and applying later commands first can produce matches the primary never made. Order always matters to a matching engine. Duplicates have numbers at or below the last applied one, not above it.",
        },
        {
            "q": "A snapshot covers sequence 40 million and the engine crashed at 43 million. Replay runs at 2 million a second. How long does recovery replay?",
            "options": [
                "About 1.5 seconds, since 3 million commands remain after the snapshot.",
                "About 21.5 seconds, since recovery replays every command of the day.",
                "About 20 seconds, since recovery replays the 40 million in the snapshot.",
            ],
            "correct": 0,
            "explain": "Recovery loads the snapshot and replays only the tail, 43 - 40 = 3 million commands. Full replay from the start would take 21.5 seconds, and replaying the commands the snapshot already covers would redo work it saves.",
        },
        {
            "q": "Why should a malformed command produce a reject message instead of raising an exception?",
            "options": [
                "An exception would crash every replica at the same command, since they all apply the same log.",
                "An exception would roll back the log, since the sequencer removes commands that raise errors.",
                "An exception would slow the engine, since Python exceptions cost several milliseconds each.",
            ],
            "correct": 0,
            "explain": "Determinism means every replica fails identically, so one bad command would stop the primary, the backup, and every replay. The log is append-only and never rolled back, and the problem is correctness, not the cost of an exception.",
        },
    ],
    "build": {
        "goal": "A deterministic engine wrapper with sequence checks and snapshots, and tests proving replay and recovery are exact.",
        "steps": [
            "Define a Command dataclass with seq, timestamp, and payload, and an engine whose apply(cmd) updates an order book using only cmd fields.",
            "Make apply ignore seq at or below the last applied, raise on a gap, and emit a reject output for invalid payloads.",
            "Add snapshot() returning a deep copy of state plus last seq, and restore(snapshot).",
            "On 1,000 random logs, assert that two full replays match, and that snapshot at a random point plus the tail equals a full replay.",
        ],
        "check": "all replays match exactly, snapshot-plus-tail equals full replay on every log, and a redelivered command changes nothing.",
        "stretch": "run a primary and a backup from one log, kill the primary at a random seq, promote the backup, and assert the final state equals an uninterrupted run.",
        "mine": (
            "Pick one stateful service you know. List every input it reads that is not in an ordered log, such as clocks, random numbers, or unordered "
            "iteration, and say what you would have to change to make its state replayable."
        ),
        "rubric": [
            ("The log is the only input", "apply reads nothing but the command and the engine's own state."),
            ("Sequence checks work", "Duplicates are ignored and gaps raise, with tests for each."),
            ("Recovery is exact", "Snapshot plus tail equals full replay on all random logs."),
            ("Your service note is specific", "It names each hidden input and how to remove it."),
        ],
        "threshold": "all four rows pass.",
        "weak": "an engine that passes replay tests only because the tests run fast enough that time.time() never changes between commands.",
        "repair": "if two replays differ, diff their outputs, find the first differing message, and search apply for any call that reads outside the command.",
    },
    "glossary": [
        ("Sequencer", "The component that gives every command one number in a single total order."),
        ("Deterministic replay", "Rebuilding exactly the same state and outputs by applying the same inputs in the same order."),
        ("State machine replication", "Keeping replicas identical by having each apply the same ordered log of commands."),
        ("Snapshot", "A saved copy of state together with the sequence number it reflects."),
        ("Sequence gap", "A missing number in a stream of commands, which means input was lost."),
        ("Failover", "Switching service from a failed primary to a backup."),
    ],
}

MODULE["deeper"] = [
    ("What one log record looks like", r"""
A log file is a sequence of records, each with a small fixed header and a body. The header carries the sequence number, the body
length, and a checksum of the body. On recovery, the reader walks forward and stops at the first record that is short or whose checksum
does not match. That record is the torn tail of a write the machine did not finish before it died.

```python
import struct, zlib

HEADER = struct.Struct("<QII")      # seq, body length, crc32 of body

def append(f, seq: int, body: bytes) -> None:
    f.write(HEADER.pack(seq, len(body), zlib.crc32(body)) + body)

def read_valid(path: str):
    data = open(path, "rb").read()
    pos, records = 0, []
    while pos + HEADER.size <= len(data):
        seq, n, crc = HEADER.unpack_from(data, pos)
        body = data[pos + HEADER.size : pos + HEADER.size + n]
        if len(body) < n or zlib.crc32(body) != crc:
            break                    # torn or corrupt tail
        records.append((seq, body))
        pos += HEADER.size + n
    return records, pos              # truncate the file to pos before appending again
```

Calling fsync after every record is safe and slow. Group commit batches the records that arrived in the last few microseconds, writes
them together, fsyncs once, and then acknowledges all of them. Throughput rises a lot and each command waits a little longer, which is
the usual trade between durability and latency.
"""),
    ("Hot standby and failover", r"""
A backup engine reads the same log as the primary and applies every command, so its state is current at all times. It keeps its outputs
to itself. The only difference between the two machines is which one is allowed to publish.

Failover then has three steps. First, decide that the primary is gone, using an external arbiter or a consensus service rather than the
backup's own guess, because a network cut can make a healthy primary look dead. Second, give the new primary a higher epoch number and
fence the old one, so any message the old primary sends afterwards is rejected downstream. Third, the backup finishes applying every
command in the log, and then starts publishing from the next output sequence number.

Clients reconnect and say the last output sequence they received. The new primary resends anything after it from its own output log.
Because the backup computed exactly the same outputs as the primary, the resent messages match what the primary would have sent, and
clients drop any they already had by sequence number. Nobody guesses which orders made it through.
"""),
    ("Determinism hazards in Python", r"""
Replay only works if the same log always produces the same state and outputs. Python has several ways to break that. String hashes are
randomized per process, so iterating a set of symbols gives a different order in each run:

```text
$ python3 -c "print(list({'ACME', 'BETA', 'GAMMA', 'DELTA'}))"
['GAMMA', 'DELTA', 'ACME', 'BETA']
$ python3 -c "print(list({'ACME', 'BETA', 'GAMMA', 'DELTA'}))"
['GAMMA', 'ACME', 'BETA', 'DELTA']
```

Dicts keep insertion order, which is deterministic if the insertions are. Floats are deterministic on one machine, but summing the same
values in a different order changes the last digits, so a parallel reduction or a changed iteration order can move a price by one unit.
Use integer ticks in engine state.

Other leaks are easier to spot once you look for them: calls to the clock, to <code>random</code> without a seed from the log, to the
network or the filesystem, threads whose interleaving affects state, and a library upgrade that changes a sort or a rounding rule. Pin
library versions with the engine version and record that version in every snapshot.
"""),
    ("Checking that replicas agree", r"""
Two replicas that should hold the same state can drift if one has a bug the other does not trigger, such as code that depends on
memory addresses. Catch drift early by hashing the state at fixed points, for example every million commands, and comparing hashes
between primary and backup.

```python
import hashlib, json

def state_hash(state: dict) -> str:
    blob = json.dumps(state, sort_keys=True, separators=(",", ":")).encode()
    return hashlib.sha256(blob).hexdigest()[:16]
```

The serialization must be canonical: sorted keys, fixed separators, and integers rather than floats, so the same state always produces
the same bytes. Write each checkpoint hash into the log or a side channel. A mismatch tells you the first window of a million commands
where the replicas diverged, and a replay of that window on both code versions finds the command that caused it.

Use the same hash in tests. Run a recorded day through the engine twice, and on two machines, and compare the hashes at every
checkpoint. Run yesterday's production log through every new build in CI, compared with yesterday's output hashes, so a change that
alters behavior shows up as a failed build with a sequence number.
"""),
    ("Taking snapshots without stopping", r"""
A snapshot must reflect the state after exactly one sequence number. The simplest way is to pause applying commands, copy the state,
note the sequence number, and resume. For a large state that pause can take hundreds of milliseconds, which a trading engine cannot
afford at noon.

Three approaches avoid the pause. The backup takes the snapshot, since it does not serve clients, and the primary never stops. A
process can fork, and the child writes the snapshot from its copy-on-write view of memory while the parent keeps running; Redis saves
in the background this way. Or the engine keeps its state in structures that support cheap versioned copies.

Whichever you choose, verify every snapshot. Load it into a fresh engine, replay a short tail, and compare the state hash with the live
engine at the same sequence number. Restore snapshots as a routine job, because a missing field is cheap to find on a quiet afternoon and
expensive to find during a failover.
"""),
    ("The same idea outside trading", r"""
Event sourcing applies this pattern to ordinary services. Instead of storing only the current state of a job, a research platform
stores every event: submitted, queued, started on node 17, checkpointed, failed, retried, succeeded. The current state is a fold over
those events, and other views, such as "time spent queued per team", are new folds over the same log, built at any time.

Events change shape over time, and old events stay in the log forever. Give each event type a version, and when the shape changes,
write an upcaster that turns an old event into the current form as it is read. Never rewrite history in place.

The costs are real. Reading the current state needs a projection kept up to date. Deleting personal data needs a plan, because the log
is meant to be permanent. And the event schema becomes a public contract. For systems where audit, replay, and "what did we know when"
matter, such as job scheduling, order handling, and dataset releases, the trade is usually worth it.
"""),
]

MODULE["interview"] = [
    ("How does a backup engine take over without losing or duplicating an order?", r"""
Every command goes through a sequencer into a replicated log before it is acknowledged, so the backup has every confirmed command. The
backup applies the log continuously with outputs suppressed. On failover, an external arbiter promotes it with a higher epoch and the
old primary is fenced. The backup finishes the log and publishes from the next output sequence. Clients reconnect with their last output
sequence, receive the gap, and drop duplicates by sequence number. Determinism guarantees the backup's outputs match what the primary
would have sent.
"""),
    ("What can make a replay produce different results from the original run?", r"""
Any input that is not in the log: wall-clock reads, unseeded randomness, network or file reads, thread scheduling, iteration order of
hash-randomized sets, float sums in a changed order, and a different library or code version. Fix each by putting the value in the log,
removing the dependency, using integer state, sorting where order matters, and recording code versions with snapshots. Test with state
hashes across repeated runs.
"""),
    ("How often would you snapshot, and how do you know a snapshot is good?", r"""
From the recovery time target: if replay runs at 2 million commands a second and recovery must finish in 5 seconds, snapshot at least
every 10 million commands, with margin. Take snapshots on the backup or with copy-on-write so the primary never pauses. Verify each one
by loading it into a fresh engine, replaying a tail, and comparing the state hash with the live engine at the same sequence number.
"""),
    ("Why does the engine reject a malformed command instead of raising an exception?", r"""
Because every replica applies the same log. An exception at a given sequence number crashes the primary, the backup, and every replay
at exactly that point, so one bad message takes down the whole system and recovery cannot get past it. A deterministic reject output
keeps all replicas in the same state and gives the client a reason code.
"""),
]

MODULE["deeper"].append(("Replaying an old log with new code", r"""
Replay is exact only if the same code processes the same log. The day you fix a bug in the matching logic, last month's log, replayed
through the new engine, produces different fills from the ones clients received. Whether that is right depends on why you are
replaying.

For recovery and for a standby that must match the primary, the replaying code must behave exactly like the code that wrote the
state. So each snapshot and each log segment records the engine version that produced it, and a node refuses to apply a log written
by a version it does not match. Upgrades happen at a boundary, usually between sessions: the old version finishes the day and writes a
snapshot, and the new version starts the next day from that snapshot. A standby running new code beside an old primary in the middle of
the day is the setup in which the two copies drift apart.

For investigation, replaying old logs through new code is a good test of a fix. Run yesterday's log through both versions and compare the
outputs event by event. Every difference should be an instance of the bug you fixed. A difference anywhere else is a change you did not
mean to make. Label these runs as what-if results and keep them out of the official record. The official record is what the engine
sent at the time, and the log is the proof of it.

The same rule covers configuration. Tick sizes, price bands, and symbol lists that change by date must come from the log or from a
versioned file named in the snapshot. If they come from today's config file, a replay of last March applies this year's rules.
"""))

MODULE["interview"].append(("You fixed a bug in the engine. Should replaying last month's log use the old code or the new code?", r"""
For recovery or rebuilding the official state, the old code, because the record must match what clients were sent; snapshots and logs
should carry the engine version so a mismatch is refused. For checking the fix, replay through both versions and diff the outputs: every
difference should be a case of the bug, and anything else is an unintended change. Roll the new version out at a session boundary from a
snapshot, and version date-dependent configuration with the log so replays use the rules that applied then.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('18-messaging-and-streams',
     'A Kafka partition is an ordered log that consumers can replay from any offset.',
     'Could a Kafka partition serve as the sequenced log for a matching engine? Say what works and what you would watch.',
     'Yes in principle: one partition gives a total order and replay by offset. Use one partition per engine or per instrument group, and make the producer idempotent so retries do not insert duplicates in the log. Watch latency, since Kafka adds milliseconds where exchange sequencers aim for microseconds, and retention, since replay needs the log back to the last snapshot.'),
    ('08-testing-money-code',
     'Code becomes repeatable when time and randomness are inputs instead of calls inside it.',
     'Apply that rule to a matching engine and its hot standby. What breaks if the engine reads its own clock?',
     'The sequencer stamps every command with its time, and the engine reads time only from the command, never from the machine. Any randomness, such as a tie break, uses a seed from the log. If the engine reads its own clock, a replay or the hot standby expires different orders and the books split, so a failover publishes a state the primary never had.'),
]
