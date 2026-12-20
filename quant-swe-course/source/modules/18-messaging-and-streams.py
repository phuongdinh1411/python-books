MODULE = {
    "id": "18-messaging-and-streams",
    "lede": "Use queues and logs such as Kafka with clear rules for ordering, delivery, and what happens when consumers fall behind.",
    "diagram": {
        "alt": "Two producers write to three partitions of a topic keyed by symbol; a consumer group of three consumers each reads one partition.",
        "figcaption": "A key decides the partition, and each partition keeps its own order. Each consumer in a group owns some partitions and records how far it has read.",
        "spec": {
            "archetype": "topology",
            "title": "A Kafka topic keyed by symbol",
            "nodes": [
                {"id": "p1", "label": "feed handler A", "col": 0, "row": 0},
                {"id": "p2", "label": "feed handler B", "col": 0, "row": 1},
                {"id": "t0", "label": "partition 0", "col": 1, "row": 0},
                {"id": "t1", "label": "partition 1", "col": 1, "row": 1},
                {"id": "t2", "label": "partition 2", "col": 1, "row": 2},
                {"id": "c0", "label": "consumer 0", "col": 2, "row": 0},
                {"id": "c1", "label": "consumer 1", "col": 2, "row": 1},
                {"id": "c2", "label": "consumer 2", "col": 2, "row": 2},
            ],
            "edges": [
                {"from": "p1", "to": "t0"}, {"from": "p1", "to": "t1"}, {"from": "p2", "to": "t2"},
                {"from": "t0", "to": "c0"}, {"from": "t1", "to": "c1"}, {"from": "t2", "to": "c2"},
            ],
            "caption": "Order holds within a partition, so all of one symbol's events must share a key.",
        },
    },
    "example": (
        "Suppose your trade recorder consumes a Kafka topic of executions. It reads a batch, commits the offset, then writes the batch to Postgres. One night "
        "it crashes after the commit and before the write. On restart it resumes after the committed offset, so that batch of 500 trades is never written, "
        "and the morning's trade count is short by exactly 500."
    ),
    "metaphor": (
        "A Kafka topic is like a set of numbered ledgers in a bank vault. Clerks append new entries at the end of a ledger and never erase old ones. Each "
        "auditor keeps a bookmark in the ledgers they check, and a new auditor can start from the first page or from yesterday's bookmark. Moving your "
        "bookmark before you finish checking a page is how pages get skipped."
    ),
    "test": (
        "Change one condition: the recorder writes the batch to Postgres first and commits the offset afterwards. Predict what a crash between the two steps "
        "does now, and what the table needs so the result stays correct."
    ),
    "grid": [
        ("Why did trades go missing when the consumer only restarted?",
         ["It recorded progress before it finished the work.",
          "On restart it trusted the progress marker and skipped ahead."]),
        ("A log keeps events in order per partition, and consumers track their own place.",
         ["Producers append; nothing is removed when a consumer reads.",
          "Each consumer group commits an offset that says how far it got."]),
        ("Topics, partitions, keys, offsets, consumer groups, and consumer lag.",
         ["A key picks the partition, so equal keys share an order.",
          "Lag is how many messages a group still has to read."]),
        ("Commit the offset only after the effect of the messages is durable.",
         ["Process, then commit, gives at-least-once delivery.",
          "Duplicates from replay need an idempotent write to stay harmless."]),
        ("Producers write 50,000 messages a second; consumers handle 40,000.",
         ["Lag grows by 10,000 a second, 6 million after ten minutes.",
          "At 20,000 a second of spare capacity it drains in 300 seconds."]),
        ("Exactly-once claims hold only inside the system that makes them.",
         ["Kafka transactions cover Kafka topics and offsets, not your database.",
          "Order across partitions is never promised."]),
    ],
    "teach_back": (
        "A Kafka topic is an append-only log split into partitions. Producers attach a key, the key picks a partition, and messages with the same key keep "
        "their order. Consumers in a group split the partitions and each keeps an offset, a bookmark saying how far it has processed. If you move the bookmark "
        "before the work is saved, a crash skips messages; if you move it after, a crash replays some, so the write must be idempotent. When producers outrun "
        "consumers, lag grows, for example 10,000 messages a second, and you need more consumers or a slower producer. The guarantee called exactly once is "
        "real only inside Kafka; once a message's effect lands in another system, you are back to at-least-once plus deduplication."
    ),
    "core": [
        ("Queues and logs", """
A work queue such as RabbitMQ or SQS hands each message to one consumer and removes it once acknowledged, which fits jobs that need doing once by
anyone. A log such as Kafka keeps messages for a retention period whatever consumers do, and each consumer group reads at its own pace. So the risk
desk's consumer, the recorder, and a research replay can all read the same trade stream without affecting each other.

Kafka orders messages only within a partition. A key, such as the symbol, decides the partition by hashing, so every event for ACME stays in order.
Events for ACME and for another stock in a different partition have no defined order between them. If your logic needs order across two keys, such as
an order and its cancel, give them the same key.
"""),
        ("Offsets and delivery guarantees", """
A consumer reads messages, does something with them, and commits an offset to record its progress. Where the commit sits decides the guarantee.
Commit first, then process: a crash in between skips those messages, which is at-most-once. Process, then commit: a crash in between replays them,
which is at-least-once. Most systems choose at-least-once, because duplicates can be made harmless and lost data cannot be recovered.

So pair at-least-once delivery with an idempotent write, such as an insert keyed by trade id. Kafka's transactions offer exactly-once processing when
both the input and the output are Kafka topics, by committing the offsets and the output records together. They do not cover a write to Postgres or a
call to another service, which still needs its own key.
"""),
        ("Lag, rebalances, and backpressure", """
Consumer lag is the number of messages written but not yet processed. If producers write 50,000 messages a second and consumers process 40,000, lag grows
by 10,000 a second, which is 6 million messages after ten minutes of a busy open. When the rate drops to 20,000 a second, consumers that can still do
40,000 drain it at 20,000 a second: 6,000,000 / 20,000 = 300 seconds.

You add consumers to a group to go faster, up to one per partition; more consumers than partitions sit idle. When consumers join or leave, the group
rebalances and partitions move, so commit processed offsets before giving a partition up. Inside each consumer, keep the buffer between reading and
writing bounded and pause polling when it is full, or a slow database turns into an out-of-memory crash at the open.
"""),
    ],
    "small_case": """
A topic of executions has 3 partitions keyed by symbol. A consumer group of 3 consumers writes each execution to Postgres with a unique key on trade_id.

Messages for ACME land in partition 1 at offsets 100, 101, and 102: new order, partial fill, cancel. Consumer 1 processes offsets 100 to 102, writes
three rows, and crashes before committing.

On restart, consumer 1 resumes from its last committed offset, 100, and processes 100 to 102 again. The inserts hit the unique key, change nothing, and
the consumer commits offset 103. Final state: three rows, in the right order, exactly once.

Had the consumer committed offset 103 before writing, the crash would have left zero rows for those three events, and nothing in Kafka or Postgres would
show the gap.
""",
    "campus": (
        "The risk team's dashboard falls a few minutes behind every morning at the open and catches up by 10:00. You chart consumer lag and see it climb by "
        "about 8,000 messages a second for the first fifteen minutes. The topic has 6 partitions and the group has 6 consumers, so adding consumers does "
        "nothing; you raise the partition count to 24, add consumers, and batch the database writes."
    ),
    "boundary": (
        "Kafka fits high-volume streams that several readers replay. For a handful of jobs a minute that each must run once, a simple database-backed queue "
        "is easier to operate, and for microsecond trading paths, systems use shared-memory rings instead of a network broker."
    ),
    "trap": """
The tempting belief is that a message system with an "exactly once" setting makes duplicates impossible end to end. It is tempting because the phrase
appears in the documentation, and turning it on feels like solving the problem.

The small case shows the limit. Kafka can make its own offsets and output topics consistent, but consumer 1's insert into Postgres happens outside Kafka,
so a crash after the insert and before the commit still replays three messages. Without the unique key, those replays would be three duplicate rows.

The repair is to treat every boundary between systems as at-least-once, give every message a stable id, and make the receiving side idempotent on that id.
""",
    "moves": [
        ("walk-the-crash-windows",
         "Walk every crash window between read, write, and commit. Putting the commit after the write turned the lost-batch bug into a replay, and the unique "
         "key on trade_id made the replay harmless."),
        ("bound-every-queue",
         "Bound every queue and buffer inside the consumer. A fixed-size buffer between polling and writing, with polling paused when it is full, keeps a slow "
         "database from turning a busy open into an out-of-memory crash."),
    ],
    "recall": [
        "Within what scope does Kafka promise ordering, and how does a key affect it?",
        "What delivery guarantee do you get if you commit offsets before processing?",
        "Why does adding consumers beyond the partition count not reduce lag?",
    ],
    "show": (
        "Write a consumer loop in pseudocode for a topic of trades: poll, write to a database, commit. Mark each crash window, state what a restart does in "
        "each, and show the database constraint that keeps the result exactly once."
    ),
    "practice": {
        "worked": """
A producer sends an order with key ORD-7 and its cancel with key ORD-7-cancel. They land in different partitions, and a consumer processes the cancel
first, finds no order, and drops it; then the order arrives and stays live. Keying both by the order id, ORD-7, puts them in the same partition, so the
cancel always comes after the order.
""",
        "faded": {
            "prompt": """
Producers write 30,000 messages a second during a 20-minute spike, while consumers manage 25,000. After the spike, the write rate falls to 10,000. Lag after
the spike is 5,000 × 1,200 = 6 million. How long does it take to drain?
""",
            "solution": """
Spare capacity after the spike is 25,000 - 10,000 = 15,000 messages a second, so the drain takes 6,000,000 / 15,000 = 400 seconds, about 7 minutes.
During those minutes, every dashboard built on this group is that far behind.
""",
        },
        "independent": {
            "prompt": """
A consumer sometimes receives a message it can never process, such as a malformed record, and it retries forever, blocking its partition. Design a fix.
""",
            "model": """
After a bounded number of attempts, write the message with its error to a dead-letter topic, commit past it, and alert. The partition keeps moving, and a
person or a repair job handles the dead letters later. A good answer bounds retries, keeps the bad message instead of dropping it, and names who is told.
""",
        },
        "transfer": {
            "prompt": """
A food delivery app uses a log of order events to update a restaurant's tablet and a driver's phone. Which ideas from this module apply, and what key would
you choose?
""",
            "model": """
Key by order id so created, paid, cooking, and picked-up events stay in order. Each screen is a consumer group with its own offset, and every update must
be idempotent because replays happen. Lag tells you how stale a tablet is, and a stuck malformed event goes to a dead-letter queue.
""",
        },
    },
    "quizzes": [
        {
            "q": "A consumer commits its offset, then writes the batch to Postgres, and crashes between the two. What happens on restart?",
            "options": [
                "It resumes after the committed offset, so the batch is never written and the loss is silent.",
                "It replays the batch from the last committed offset, so the rows are written a second time.",
                "Kafka notices the missing write and redelivers the batch to another consumer in the group.",
            ],
            "correct": 0,
            "explain": "Committing first marks the messages as done, so the restarted consumer skips them: at-most-once. Replay happens when you commit after writing. Kafka has no knowledge of your database writes, so it cannot detect the gap.",
        },
        {
            "q": "Orders and their cancels arrive in the wrong order at a consumer. What is the most likely cause?",
            "options": [
                "They use different keys, so they land in different partitions with no order between them.",
                "The topic has too few partitions, so Kafka reorders messages to balance the load evenly.",
                "The consumer reads too slowly, so Kafka delivers newer messages before the older ones.",
            ],
            "correct": 0,
            "explain": "Kafka keeps order within a partition only, so related events must share a key. Kafka does not reorder within a partition for load balancing, and a slow consumer still reads each partition in offset order.",
        },
        {
            "q": "A topic has 6 partitions and a consumer group has 6 consumers. Lag grows at the open. What does adding 4 consumers do?",
            "options": [
                "Nothing for throughput, since each partition goes to one consumer and 4 would sit idle.",
                "It cuts lag by 40%, since the work spreads evenly across all ten consumers at once.",
                "It doubles throughput, since Kafka gives each new consumer a copy of every partition.",
            ],
            "correct": 0,
            "explain": "Within a group, a partition is read by one consumer at a time, so parallelism is capped by the partition count. Raise partitions, or make each consumer faster, for example by batching writes. Copies of every partition go to separate groups, not to members of one group.",
        },
        {
            "q": "You enable Kafka transactions. A consumer reads from Kafka and inserts into Postgres. Is each insert now guaranteed to happen once?",
            "options": [
                "No. Kafka transactions cover Kafka topics and offsets, so the Postgres insert still needs its own key.",
                "Yes. Kafka transactions extend to any database the consumer writes to inside the transaction block.",
                "Yes, as long as the consumer commits offsets every second, which closes the window for duplicates.",
            ],
            "correct": 0,
            "explain": "Kafka can atomically commit its own offsets and output records, but an external database is outside that commit. A crash after the insert and before the Kafka commit still replays. Committing often shrinks the window but cannot remove it.",
        },
        {
            "q": "Producers write 50,000 messages a second; consumers process 40,000. How much lag builds up in a 10-minute burst?",
            "options": [
                "About 6 million messages, since lag grows by 10,000 each second for 600 seconds.",
                "About 600,000 messages, since lag grows by 1,000 each second for 600 seconds.",
                "None, since Kafka slows producers to match consumers whenever lag starts to grow.",
            ],
            "correct": 0,
            "explain": "Lag grows by the difference in rates, 10,000 a second, so 600 seconds gives 6 million. Kafka does not throttle producers to match consumers; the log keeps growing within retention, which is what lets slow readers catch up later.",
        },
    ],
    "build": {
        "goal": "A simulated log, a consumer with offset commits, and a crash test that proves the consumer is at-least-once and idempotent.",
        "steps": [
            "Model a partition as a Python list and a committed offset as an integer saved to a file.",
            "Write a consumer that reads a batch, inserts into SQLite with a unique key on message id, and then commits the offset.",
            "Add a crash flag that raises after the insert and before the commit, run with it, then restart and run to the end.",
            "Assert that the table holds each message exactly once and the committed offset equals the log length.",
        ],
        "check": "after the crash and restart, every message appears once, and swapping the order to commit-then-insert makes the test lose a batch.",
        "stretch": "add a poisoned message that always fails, send it to a dead-letter list after three attempts, and assert the consumer still finishes.",
        "mine": (
            "Look at one queue or stream your team uses. Write what its key is, where its consumers commit progress, what guarantee that gives, and how the "
            "receiving side handles a replayed message."
        ),
        "rubric": [
            ("Commit follows the effect", "The offset is saved only after the insert succeeds."),
            ("Replays are harmless", "The unique key makes the replayed batch change nothing."),
            ("The wrong order is shown failing", "Commit-then-insert loses a batch in the crash test."),
            ("Your stream note names the guarantee", "It says at-most-once or at-least-once and why."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a consumer that commits after every message and has no unique key, which survives the happy path and duplicates rows after the first crash.",
        "repair": "if the crash test loses messages, print the committed offset before and after the crash and check where the commit call sits in your loop.",
    },
    "glossary": [
        ("Partition", "One ordered, append-only slice of a Kafka topic. Order is guaranteed only within a partition."),
        ("Offset", "A message's position in a partition, and the bookmark a consumer commits to record its progress."),
        ("Consumer group", "A set of consumers that split a topic's partitions, each partition read by one member."),
        ("Consumer lag", "How many messages have been written to a partition but not yet processed by a group."),
        ("At-least-once delivery", "A guarantee that no message is lost, at the cost of some messages arriving more than once."),
        ("Dead-letter queue", "A place to put messages that repeatedly fail, so they stop blocking the rest."),
    ],
}

MODULE["deeper"] = [
    ("What a Kafka partition is on disk", r"""
A partition is an append-only log split into segment files on a broker's disk. Each message gets the next offset in that partition, and
consumers read by offset, so reading old data is a sequential file read. That is why Kafka can keep days of data cheaply and why many
consumer groups reading the same partition cost the broker little extra.

Each partition has a leader broker and follower replicas. Producers write to the leader, and followers copy from it. The followers that
are caught up form the in-sync replica set. The producer setting <code>acks</code> decides when a write counts as done. With
<code>acks=1</code>, the leader's own write is enough, so a leader crash right after can lose the message. With <code>acks=all</code>,
every in-sync replica must have it. Pair that with a replication factor of 3 and <code>min.insync.replicas=2</code>, and the cluster
can lose one broker without losing acknowledged data, while refusing writes if only one replica is left.

Retries on the producer can reorder or duplicate messages: batch 1 times out, batch 2 succeeds, then batch 1 is retried and lands
after it. The idempotent producer, on by default since Kafka 3.0, gives each batch a sequence number per partition so the broker drops
duplicates and keeps order, as long as no more than five requests are in flight at once.
"""),
    ("Choosing keys and partition counts", r"""
The key decides the partition, by hashing the key and taking it modulo the partition count. Pick a key whose events must stay in order,
such as the symbol or the account. Then check the spread. If one symbol carries 15% of all messages on a busy day, its partition gets
15% of the load whatever the partition count, and that partition's consumer sets your throughput ceiling. A hot key can sometimes be
split, for example by symbol plus venue, if order only matters within that pair.

The partition count caps how many consumers in one group can work in parallel. Raising it later is allowed, but the modulo changes, so
new messages for a key can land in a different partition from the old ones, and ordering across the change is lost. Choose a count with
headroom for a few years of growth, for example two to four times the consumers you expect, and plan any increase as a migration.

Very large counts have costs too: more open files on brokers, longer leader elections after a failure, and more memory in producers
that batch per partition. Tens to a few hundred partitions per topic covers most systems.
"""),
    ("A consumer loop that commits correctly", r"""
Turn off automatic commits for any consumer whose output matters, and commit only after the work is durable:

```python
from confluent_kafka import Consumer, KafkaException

consumer = Consumer({
    "bootstrap.servers": "kafka:9092",
    "group.id": "executions-to-postgres",
    "enable.auto.commit": False,
    "auto.offset.reset": "earliest",
})
consumer.subscribe(["executions"])

while running:
    batch = consumer.consume(num_messages=500, timeout=1.0)
    if not batch:
        continue
    for msg in batch:
        if msg.error():
            raise KafkaException(msg.error())
    write_idempotent([m.value() for m in batch])    # one DB transaction, unique key on trade_id
    consumer.commit(asynchronous=False)              # offsets after the last message consumed
```

Batching makes the database write and the commit cheap per message. The consumer must also call <code>consume</code> or
<code>poll</code> often enough. If processing one batch takes longer than <code>max.poll.interval.ms</code>, five minutes by default,
the group decides the consumer is stuck and gives its partitions to someone else, who then reprocesses the batch. Keep batches small
enough to finish well inside that limit, or move slow work to a separate stage.

Newer cooperative rebalancing moves only the partitions that need to move, instead of stopping every consumer in the group, which
shortens the pause when a consumer joins or leaves.
"""),
    ("Retention, compaction, and replay", r"""
A topic keeps data by time or size, such as seven days. After that, old segments are deleted whether anyone read them or not. So a
consumer that is down for longer than the retention period loses data, and its lag alert needs to fire well before then.

Log compaction is a different policy. Kafka keeps at least the latest message for each key and removes older ones in the background. A
compacted topic of positions keyed by account and instrument always holds the latest position for every key, so a new service can read
the topic from the start and build the full current state. A message with a key and an empty value, called a tombstone, deletes the
key after compaction.

To replay from a point in time, ask the broker for the first offset at or after a timestamp and seek there:

```python
from confluent_kafka import TopicPartition
when_ms = 1_717_400_000_000                     # 2024-06-03 07:33:20 UTC
parts = [TopicPartition("executions", p, when_ms) for p in range(12)]
for tp in consumer.offsets_for_times(parts):
    consumer.seek(tp)                           # call after partitions are assigned
```

Replays are how you rebuild a downstream table after a bug fix. They only work if the consumer is idempotent and the topic still holds
the data you need.
"""),
    ("Schemas and compatibility", r"""
A message format changes over time, and producers and consumers are deployed on different days. A schema registry stores every version
of each topic's schema, and producers tag each message with the id of the schema they used. Formats such as Avro and Protocol Buffers
use those schemas to encode compactly and to check changes.

Compatibility rules say which changes are allowed. Backward compatible means new consumers can read old messages, so you may add a
field with a default or delete a field. Forward compatible means old consumers can read new messages, so you may add a field old readers
will ignore. Full compatibility means both. Renaming a field or changing its type breaks both, so it needs a new field and a migration.

For a trade topic that many teams read, require full compatibility in the registry. Then a producer deploy can never break a consumer
that has not been updated, and the registry rejects a breaking change before it ships.
"""),
    ("Work queues: visibility, acknowledgement, and dead letters", r"""
Queues such as SQS and RabbitMQ track each message separately. In SQS, a consumer receives a message, and the message becomes invisible
to others for a visibility timeout, such as 60 seconds. If the consumer deletes it in time, it is done. If the consumer crashes or takes
too long, the message becomes visible again and another consumer receives it. So set the timeout above the slowest normal processing
time, and extend it for long jobs.

A message that fails every time, such as a malformed record, would cycle forever. A redrive policy moves it to a dead-letter queue after
a set number of receives, for example five, so it stops blocking work. Alert on any message arriving in the dead-letter queue, because
each one is either a bug or bad input that someone must look at.

Standard SQS queues may deliver a message more than once and out of order. FIFO queues keep order within a message group id and remove
duplicates sent within a five-minute window, at lower throughput. Choose the group id the way you would choose a Kafka key.
"""),
]

MODULE["interview"] = [
    ("Design the event stream that carries executions from the trading system to risk, P&L, and a research recorder.", r"""
One Kafka topic of executions keyed by account, or by symbol if per-symbol order matters more, with replication factor 3,
<code>acks=all</code>, <code>min.insync.replicas=2</code>, and the idempotent producer. A schema in the registry with full
compatibility. Each consumer is its own group with manual commits after idempotent writes keyed by execution id. Retention long enough
to rebuild any consumer after an outage, plus a compacted topic for current positions. Monitor lag per group and alert before retention
would drop unread data.
"""),
    ("How does Kafka order messages, and what can break that order?", r"""
Only within a partition, in offset order. Messages with the same key go to the same partition as long as the partition count does not
change. Order breaks if you increase partitions, if a producer without idempotence retries batches with several in flight, if two
producers write the same key, or if a consumer processes a partition's messages in parallel threads. Events that must be ordered together,
such as an order and its cancel, need the same key.
"""),
    ("Consumer lag on one partition keeps growing while the others are fine. Why?", r"""
Most likely a hot key: one symbol or account carries far more messages and its partition gets that load. It could also be a poison
message that fails and retries in a loop, or one consumer instance on a slow machine. Check per-partition message rates and the
consumer's error logs. Fixes include splitting the hot key if order allows, moving a failing message to a dead-letter topic, and making
the consumer's per-message work cheaper or batched.
"""),
    ("What happens if a consumer takes 10 minutes to process one batch?", r"""
With the default five-minute <code>max.poll.interval.ms</code>, the group decides the consumer failed and rebalances its partitions to
another member, which reprocesses from the last committed offset. When the slow consumer finishes, its commit is rejected. You get
duplicate work and possibly a rebalance loop. Shrink the batches, raise the interval with care, or hand slow work to a separate queue,
and keep writes idempotent so the reprocessing is harmless.
"""),
]

MODULE["deeper"].append(("Windows and watermarks: closing a bar when data arrives late", r"""
A stream processor that builds one-minute bars must decide when the 10:00 bar is finished. Messages arrive out of order, so the first
trade stamped 10:01:00 does not prove that every 10:00 trade has arrived. A watermark is the processor's claim that no more events
older than a given time are expected. A simple one is the latest event time seen minus an allowed lateness. A window closes when the
watermark passes its end.

```python
from collections import defaultdict

class BarBuilder:
    def __init__(self, width_s: int = 60, lateness_s: int = 5):
        self.width, self.lateness = width_s, lateness_s
        self.open: dict[int, list[tuple[int, int]]] = defaultdict(list)
        self.watermark = float("-inf")
        self.late = 0

    def on_trade(self, ts: int, price: int) -> list[tuple]:
        start = ts - ts % self.width
        if start + self.width <= self.watermark:
            self.late += 1                     # its window already closed
            return []
        self.open[start].append((ts, price))
        self.watermark = max(self.watermark, ts - self.lateness)
        bars = []
        for s in sorted(self.open):
            if s + self.width > self.watermark:
                break
            px = [p for _, p in sorted(self.open.pop(s))]   # event-time order
            bars.append((s, px[0], max(px), min(px), px[-1]))
        return bars
```

Feed it trades at seconds 0, 30, 59, 62, 58, and 66. The trade at 58 arrives after one at 62 but within the 5-second lateness, so it
joins the first bar. The first bar closes when the trade at 66 moves the watermark to 61. Its close is the price at 59 even though 58
arrived last, because the bar sorts by event time. A trade stamped 3 that arrives after the second bar closed is counted as late and
dropped.

Name the trade-offs. A longer lateness catches more stragglers and delays every bar by that much. Late
events can be dropped and counted, sent to a side output, or used to issue a corrected bar that consumers must handle. And a quiet
symbol never advances its own watermark, so real systems also advance it on a timer or from the feed's heartbeat. Frameworks such as
Flink and Kafka Streams provide these pieces, but they leave the lateness and the late-event policy to you.
"""))

MODULE["interview"].append(("How do you build one-minute bars from a stream when some trades arrive late?", r"""
Assign each trade to a window by its event time, not arrival time, and close a window when a watermark passes its end, for example the
latest event time minus five seconds of allowed lateness. Inside the window, order trades by event time so the open and close are right.
Decide what happens to trades after their window closed: drop and count them, or publish a corrected bar with a version number. Advance
the watermark on a timer or heartbeat for quiet symbols, and watch the late count, since a jump means a clock or feed problem upstream.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('17-reliable-pipelines',
     'An outbox writes the message as a row in the same transaction as the data change.',
     'Connect an outbox table to a Kafka topic. What delivery guarantee does the consumer get, and what must it do about it?',
     'A relay reads unsent outbox rows in order and produces them to Kafka, marking each sent after Kafka acknowledges it. A crash between the two resends the row, so the topic is at least once. The consumer therefore needs idempotent handling, such as a unique key on the event id in its own store. Change data capture on the outbox table is a common way to run the relay.'),
    ('12-python-concurrency',
     'A semaphore limits work in flight; only a bounded queue limits the backlog.',
     "In a Kafka pipeline, where does the backlog live, what bounds the consumer's memory, and what is the new risk?",
     "Kafka itself holds the backlog on disk, as lag: the distance between the newest offset and the group's committed offset. The consumer bounds its own memory with how many records it fetches and how many it processes at once. Backpressure is natural, because the consumer only pulls what it can handle; the risk moves to retention, since lag older than the retention period is deleted."),
]
