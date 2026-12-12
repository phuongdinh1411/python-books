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
