# Pillar 7: Streaming data (Kafka & stream processing)

> Duration: 2 weeks. Priority: critical.

## In 60 seconds

- A Kafka topic is a partitioned, replicated, append-only log. Order is guaranteed only within a partition, and the message key picks the partition.
- Consumer group: each partition is read by exactly one consumer in the group, so parallelism ≤ partition count. Offsets are tracked per group.
- Default guarantee is at-least-once: process, then commit, and make the write idempotent. Exactly-once exists only for Kafka→Kafka with transactions; external sinks need idempotent writes or offsets stored with the results.
- Lag is how far a group is behind. Alert on it; scale consumers up to the partition count.
- Spark Structured Streaming runs micro-batches. The checkpoint stores offsets and state; a watermark bounds state for late events.

### Do not confuse

| Pair | Difference |
|---|---|
| Partition vs replica | Unit of parallelism and ordering vs copy for durability. |
| Idempotent producer vs exactly-once | No duplicates from *producer retries* vs transactional read-process-write. |
| Tumbling vs sliding vs session window | Fixed, non-overlapping vs fixed and overlapping vs closes after a gap of inactivity. |
| Event time vs processing time | When it happened vs when the system saw it. |
| Consumer commit vs producer `acks=all` | Records consumer progress vs waits for in-sync replicas before confirming a write. |

Priority: study sections 1, 2, 3 first, then 4, 5, 7. Section 6 can wait.

> Say this in the interview: "Kafka gives at-least-once by default, so I commit offsets only after the write succeeds and make the write idempotent on a business key. Exactly-once is real only inside Kafka with transactions."

## Learning objectives

- Understand Kafka's core concepts: topics, partitions, offsets, consumer groups
- Produce and consume messages with the Python `confluent-kafka` client
- Explain delivery semantics (at-most / at-least / exactly-once) and their scope; handle consumer failures
- Use Spark Structured Streaming for stateful stream processing
- Design streaming pipeline patterns: enrichment, deduplication, windowed aggregations
- Monitor Kafka: consumer lag, throughput, partition leadership

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [*Kafka: The Definitive Guide 2nd Ed* (free PDF from Confluent)](https://www.confluent.io/resources/kafka-the-definitive-guide-v2/) | Book | Free (registration required) |
| [Kafka Official Docs](https://kafka.apache.org/documentation/) | Docs | Free |
| [Confluent Developer: Free Courses](https://developer.confluent.io/courses/) | Course | Free |
| [Spark Structured Streaming Guide](https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html) | Docs | Free |
| [confluent-kafka Python client docs](https://docs.confluent.io/kafka-clients/python/current/overview.html) | Docs | Free |
| [Faust Python Streaming (GitHub)](https://faust-streaming.github.io/faust/) | Docs | Free |

## Section 1: Kafka architecture

```
                        KAFKA CLUSTER
        ┌─────────────────────────────────────────┐
        │                                          │
        │   Broker 1        Broker 2    Broker 3  │
        │   ┌─────────┐    ┌─────────┐  ┌───────┐ │
        │   │Topic A  │    │Topic A  │  │Topic A│ │
        │   │Part 0 L │    │Part 1 L │  │Part 2L│ │
        │   │Part 1 F │    │Part 2 F │  │Part 0F│ │
        │   └─────────┘    └─────────┘  └───────┘ │
        └─────────────────────────────────────────┘
              ↑                           ↓
        Producer                    Consumer Group A
                                    ├── Consumer 1 → Partition 0, 1
                                    └── Consumer 2 → Partition 2

L = Leader (handles reads/writes)
F = Follower (replica for fault tolerance)
```

### Core concepts

```
Topic        → named stream of records (like a database table)
Partition    → ordered, immutable log within a topic
Offset       → position of a record within a partition (monotonically increasing)
Consumer Group → group of consumers sharing partitions (each partition → 1 consumer)
Replication  → partition replicated to N brokers for fault tolerance
Retention    → how long Kafka keeps messages (time-based or size-based)

Key properties:
- Messages are immutable once written
- Consumers track their own offset (Kafka doesn't delete on consume)
- Multiple consumer groups can read the same topic independently
- Max parallelism = partition count (a consumer can own many partitions; extra consumers sit idle)
```

## Section 2: Python Kafka client

```bash
pip install confluent-kafka
```

### Producer

```python
# producers/order_producer.py
import json
import logging
from confluent_kafka import Producer, KafkaException
from confluent_kafka.admin import AdminClient, NewTopic
from dataclasses import dataclass
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

KAFKA_CONFIG = {
    "bootstrap.servers": "localhost:9092",
    "acks": "all",                   # wait for all replicas to acknowledge
    "enable.idempotence": True,       # no duplicates from producer RETRIES (per partition, per session)
    "retries": 10,
    "max.in.flight.requests.per.connection": 5,
    "compression.type": "snappy",
    "batch.size": 32768,             # 32KB batch size
    "linger.ms": 10,                 # wait up to 10ms to batch messages
}


def delivery_callback(err, msg):
    """Called when a message is delivered or fails."""
    if err:
        logger.error(f"Delivery failed for {msg.key()}: {err}")
    else:
        logger.debug(f"Delivered to {msg.topic()} [{msg.partition()}] @ offset {msg.offset()}")


class OrderProducer:
    def __init__(self, config: dict = KAFKA_CONFIG):
        self.producer = Producer(config)
        self.topic = "orders"

    def send_order(self, order: dict) -> None:
        """Send an order event to Kafka."""
        key = str(order["customer_id"]).encode()   # partition by customer_id
        value = json.dumps({
            **order,
            "event_type": "order_created",
            "event_time": datetime.now(timezone.utc).isoformat(),  # utcnow() is deprecated
        }).encode()

        try:
            self.producer.produce(
                topic=self.topic,
                key=key,
                value=value,
                callback=delivery_callback,
            )
            # Poll to trigger delivery callbacks (non-blocking)
            self.producer.poll(0)
        except KafkaException as e:
            logger.error(f"Failed to produce message: {e}")
            raise

    def flush(self, timeout: float = 10.0) -> None:
        """Wait for all messages to be delivered."""
        remaining = self.producer.flush(timeout)
        if remaining > 0:
            logger.warning(f"{remaining} messages still in queue after flush!")

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.flush()


# Usage (get_orders() is your source of order dicts):
with OrderProducer() as producer:
    for order in get_orders():
        producer.send_order(order)
```

### Consumer

```python
# consumers/order_consumer.py
import json
import logging
import signal
from confluent_kafka import Consumer, KafkaException, KafkaError
from typing import Callable

logger = logging.getLogger(__name__)

CONSUMER_CONFIG = {
    "bootstrap.servers": "localhost:9092",
    "group.id": "order-processor",
    "auto.offset.reset": "earliest",   # start from beginning if no offset
    "enable.auto.commit": False,        # commit only after processing → at-least-once
    "max.poll.interval.ms": 300000,     # 5 min max processing time per poll
    "session.timeout.ms": 30000,
    "heartbeat.interval.ms": 10000,
}


class OrderConsumer:
    def __init__(self, topics: list[str], config: dict = CONSUMER_CONFIG):
        self.consumer = Consumer(config)
        self.consumer.subscribe(
            topics,
            on_assign=self._on_assign,
            on_revoke=self._on_revoke,
        )
        self.running = True
        signal.signal(signal.SIGTERM, self._shutdown)
        signal.signal(signal.SIGINT, self._shutdown)

    def _on_assign(self, consumer, partitions):
        logger.info(f"Assigned partitions: {[p.partition for p in partitions]}")

    def _on_revoke(self, consumer, partitions):
        logger.info(f"Revoked partitions: {[p.partition for p in partitions]}")
        # No commit here: close() also fires revoke, and a bare commit() would mark
        # a failed batch as consumed. Each batch is committed after processing.

    def _shutdown(self, signum, frame):
        logger.info("Shutdown signal received")
        self.running = False

    def consume(self, process_fn: Callable[[list[dict]], None], batch_size: int = 100) -> None:
        """Consume and process messages in batches."""
        try:
            while self.running:
                messages = self.consumer.consume(num_messages=batch_size, timeout=1.0)

                if not messages:
                    continue

                batch = []
                for msg in messages:
                    if msg.error():
                        if msg.error().code() == KafkaError._PARTITION_EOF:
                            continue   # end of partition (normal)
                        raise KafkaException(msg.error())

                    try:
                        record = json.loads(msg.value().decode("utf-8"))
                        # keep the source position, so the sink can store it (Section 3)
                        record["_partition"] = msg.partition()
                        record["_offset"] = msg.offset()
                        batch.append(record)
                    except json.JSONDecodeError as e:
                        # Skipped here and committed with the batch, i.e. dropped.
                        # In production send it to a dead-letter topic (Section 7).
                        logger.error(f"Invalid JSON at offset {msg.offset()}: {e}")
                        continue

                if batch:
                    try:
                        process_fn(batch)
                        # Commit AFTER processing — at-least-once delivery
                        self.consumer.commit(asynchronous=False)
                        logger.info(f"Processed and committed batch of {len(batch)}")
                    except Exception as e:
                        logger.error(f"Failed to process batch: {e}")
                        # Don't commit — messages will be redelivered after rebalance
                        raise

        finally:
            self.consumer.close()


# Usage:
def save_to_db(orders: list[dict]) -> None:
    with db_session() as session:
        for order in orders:
            session.execute("""
                INSERT INTO orders (id, customer_id, total, created_at)
                VALUES (:id, :customer_id, :total, :created_at)
                ON CONFLICT (id) DO NOTHING
            """, order)

consumer = OrderConsumer(["orders"])
consumer.consume(save_to_db)
```

### Consumer lag monitoring

```python
from confluent_kafka import Consumer, TopicPartition

def get_consumer_lag(group_id: str, topics: list[str]) -> dict:
    """Check how far behind a consumer group is."""
    consumer = Consumer({
        "bootstrap.servers": "localhost:9092",
        "group.id": group_id,
    })

    lag_report = {}
    for topic in topics:
        metadata = consumer.list_topics(topic)
        partitions = [
            TopicPartition(topic, p)
            for p in metadata.topics[topic].partitions
        ]
        # Committed offsets: where the group is
        committed = consumer.committed(partitions, timeout=10)

        for tp in committed:
            # Watermarks: low = oldest offset still retained, high = next offset to be written
            low, high = consumer.get_watermark_offsets(tp, timeout=10)
            # No commit yet (offset < 0): the group would start from low with "earliest"
            lag = high - tp.offset if tp.offset >= 0 else high - low
            lag_report[f"{topic}[{tp.partition}]"] = lag

    consumer.close()
    return lag_report
```

## Section 3: Delivery semantics

```
At-most-once   → produce: no retry; consume: commit before processing
                 Risk: data loss. Use when: metrics, logs (OK to lose some)

At-least-once  → produce: retry on failure; consume: commit after processing
                 Risk: duplicates. Use when: most real-world cases
                 Fix duplicates with: idempotent consumer (upsert, dedup key)

Exactly-once   → Kafka Transactions: atomically produce outputs + commit input offsets
                 Scope: Kafka → Kafka only (read-process-write). A write to PostgreSQL
                 or an HTTP call is outside the transaction.
                 For external sinks: at-least-once + idempotent sink, or store the
                 offset in the same DB transaction as the result.
```

```python
# Idempotent consumer pattern (at-least-once + dedup = exactly-once *effects*).
# The consumer in Section 2 adds _partition and _offset to each record.
def upsert_orders(orders: list[dict]) -> None:
    with db_session() as session:
        for order in orders:
            session.execute("""
                INSERT INTO orders (id, customer_id, total, kafka_partition, kafka_offset)
                VALUES (:id, :customer_id, :total, :kafka_partition, :kafka_offset)
                ON CONFLICT (id) DO UPDATE
                    SET total           = EXCLUDED.total,
                        kafka_partition = EXCLUDED.kafka_partition,
                        kafka_offset    = EXCLUDED.kafka_offset
                    -- Skip a replay of an OLDER message for this id, which would undo a newer
                    -- update. Offsets only compare within a partition; the key (customer_id)
                    -- keeps one id's messages in one partition.
                    WHERE orders.kafka_partition <> EXCLUDED.kafka_partition
                       OR orders.kafka_offset   <  EXCLUDED.kafka_offset
            """, {**order, "kafka_partition": order["_partition"], "kafka_offset": order["_offset"]})
```

## Section 4: Spark Structured Streaming

```python
from pyspark.sql import SparkSession
from pyspark.sql import functions as F
from pyspark.sql.types import StructType, StringType, DoubleType, TimestampType

# Needs the Kafka connector: spark-submit --packages org.apache.spark:spark-sql-kafka-0-10_2.13:<spark version>
# (spark.streaming.stopGracefullyOnShutdown only affects the old DStream API; a Structured
# Streaming query restarts cleanly from its checkpoint, or you call query.stop().)
spark = SparkSession.builder \
    .appName("Order Stream Processor") \
    .getOrCreate()

# Define schema for JSON messages
order_schema = StructType() \
    .add("id", "integer") \
    .add("customer_id", "integer") \
    .add("total", DoubleType()) \
    .add("status", StringType()) \
    .add("event_time", TimestampType())

# Read from Kafka (streaming source)
raw_stream = spark.readStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "localhost:9092") \
    .option("subscribe", "orders") \
    .option("startingOffsets", "latest") \
    .option("maxOffsetsPerTrigger", 100_000) \
    .load()

# Parse JSON
orders = raw_stream.select(
    F.col("key").cast("string").alias("kafka_key"),
    F.col("offset").alias("kafka_offset"),
    F.col("timestamp").alias("kafka_timestamp"),
    F.from_json(F.col("value").cast("string"), order_schema).alias("data")
).select("kafka_offset", "data.*")

# Filter and clean
valid_orders = orders.filter(
    F.col("id").isNotNull() &
    (F.col("total") > 0) &
    (F.col("status").isin("completed", "pending"))
)
```

### Windowed aggregations

```python
# Tumbling window (non-overlapping)
windowed = valid_orders \
    .withWatermark("event_time", "10 minutes") \
    .groupBy(
        F.window(F.col("event_time"), "5 minutes"),  # 5-minute windows
        F.col("status")
    ).agg(
        F.count("id").alias("order_count"),
        F.sum("total").alias("revenue"),
    )

# Sliding window (overlapping)
sliding = valid_orders \
    .withWatermark("event_time", "30 minutes") \
    .groupBy(
        F.window(F.col("event_time"), "15 minutes", "5 minutes"),  # 15-min window, 5-min slide
        F.col("status")
    ).agg(F.count("id").alias("orders"))
```

### Writing streaming output

```python
# Write to Kafka (output topic)
query_kafka = windowed \
    .select(
        F.col("window.start").cast("string").alias("key"),
        F.to_json(F.struct("*")).alias("value")
    ).writeStream \
    .format("kafka") \
    .option("kafka.bootstrap.servers", "localhost:9092") \
    .option("topic", "order_aggregates") \
    .option("checkpointLocation", "/tmp/checkpoints/order_agg") \
    .outputMode("update") \
    .trigger(processingTime="30 seconds") \
    .start()

# Write to PostgreSQL. "update" mode re-emits a window every time it changes and a
# batch can be replayed after a failure, so the sink must upsert, not append.
import psycopg

PG_DSN = "postgresql://user:pass@host:5432/analytics"
UPSERT = """
    INSERT INTO order_aggregates (window_start, window_end, status, order_count, revenue)
    VALUES (%s, %s, %s, %s, %s)
    ON CONFLICT (window_start, status) DO UPDATE
       SET order_count = EXCLUDED.order_count,
           revenue     = EXCLUDED.revenue
"""

def write_to_postgres(batch_df, batch_id):
    rows = [(r.window.start, r.window.end, r.status, r.order_count, r.revenue)
            for r in batch_df.collect()]          # aggregates: a few rows per trigger
    with psycopg.connect(PG_DSN) as conn:         # commits on clean exit
        conn.cursor().executemany(UPSERT, rows)

query_pg = windowed.writeStream \
    .foreachBatch(write_to_postgres) \
    .option("checkpointLocation", "/tmp/checkpoints/order_pg") \
    .outputMode("update") \
    .start()

# Await termination
query_kafka.awaitTermination()
```

`order_aggregates` needs `PRIMARY KEY (window_start, status)` for the `ON CONFLICT` target.

## Section 5: Streaming pipeline patterns

### Pattern 1: Stream enrichment

```python
# Enrich streaming orders with customer data from a static DataFrame
from pyspark.sql.functions import broadcast

customers = spark.read.parquet("customers/")  # static data, read once at query start
customers.cache()

enriched = valid_orders.join(
    broadcast(customers),
    on="customer_id",
    how="left"
)
```

### Pattern 2: Deduplication

```python
# Deduplicate by order id (Spark 3.5+): drops any repeat of an id seen within the watermark,
# even when the retry carries a different event_time
deduplicated = valid_orders \
    .withWatermark("event_time", "1 hour") \
    .dropDuplicatesWithinWatermark(["id"])

# Older pattern: dropDuplicates(["id", "event_time"]) only drops exact (id, event_time) pairs.
# Tested: a retry of order 1 with event_time 3 minutes later was kept as a second row.
```

### Pattern 3: Late data handling

```python
# Watermark: how late data can arrive before it's dropped
# "10 minutes" = accept events up to 10 minutes late
orders_with_watermark = orders \
    .withWatermark("event_time", "10 minutes") \
    .groupBy(
        F.window("event_time", "5 minutes")
    ).count()
# State is kept until: window end + watermark delay = safe to output
# The watermark (max event time seen - 10 minutes) moves at the end of each micro-batch,
# so an old event in the SAME batch as a newer one is still counted; it is dropped only
# once an earlier batch has moved the watermark past its window.
```

## Section 6: Schema Registry and Avro (production Kafka)

Raw JSON on Kafka has no enforced contract: a producer can rename a field and every consumer breaks at runtime. Avro (or Protobuf) with Schema Registry checks each new producer schema against a compatibility rule before any message is written, and the messages are smaller because field names are not repeated.

```bash
pip install confluent-kafka[avro] fastavro
```

```python
# schemas/order_event.avsc
ORDER_SCHEMA = {
    "type": "record",
    "name": "OrderEvent",
    "namespace": "com.company.ecommerce",
    "fields": [
        {"name": "id",          "type": "int"},
        {"name": "customer_id", "type": "int"},
        {"name": "status",      "type": "string"},
        {"name": "total",       "type": "double"},
        {"name": "event_time",  "type": {"type": "long", "logicalType": "timestamp-millis"}},
    ]
}

# producers/avro_producer.py
import json
from datetime import datetime, timezone

from confluent_kafka import Consumer, Producer
from confluent_kafka.schema_registry import SchemaRegistryClient
from confluent_kafka.schema_registry.avro import AvroDeserializer, AvroSerializer
from confluent_kafka.serialization import MessageField, SerializationContext, StringSerializer

registry = SchemaRegistryClient({"url": "http://localhost:8081"})
serialize_key = StringSerializer("utf_8")
serialize_value = AvroSerializer(registry, json.dumps(ORDER_SCHEMA))  # schema must be a JSON string

producer = Producer({"bootstrap.servers": "localhost:9092", "enable.idempotence": True})
producer.produce(
    topic="orders",
    key=serialize_key(str(order["customer_id"])),
    value=serialize_value(
        {
            "id": order["id"],
            "customer_id": order["customer_id"],
            "status": order["status"],
            "total": float(order["total"]),
            "event_time": int(datetime.now(timezone.utc).timestamp() * 1000),
        },
        SerializationContext("orders", MessageField.VALUE),
    ),
)
producer.flush()

# consumers/avro_consumer.py
deserialize_value = AvroDeserializer(registry)  # looks up the writer schema by the id in each message

consumer = Consumer(
    {
        "bootstrap.servers": "localhost:9092",
        "group.id": "order-processor-v2",
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    }
)
consumer.subscribe(["orders"])

while True:
    msg = consumer.poll(1.0)
    if msg is None:
        continue
    if msg.error():
        print(f"Error: {msg.error()}")
        continue
    order = deserialize_value(msg.value(), SerializationContext(msg.topic(), MessageField.VALUE))
    print(order["id"], order["status"], order["total"])
    consumer.commit(asynchronous=False)
```

## Section 7: Dead-letter queue (DLQ) pattern

A message that fails processing (bad schema, a downstream error that retries cannot fix) should not block the partition or vanish. Route it to a DLQ topic together with the error and its original topic, partition, and offset (here in the message body; Kafka headers work too), then inspect and replay it once the cause is fixed.

```python
import json
import logging
from datetime import datetime, timezone
from confluent_kafka import Consumer, KafkaException, Producer, TopicPartition

logger = logging.getLogger(__name__)

DLQ_TOPIC = "orders.dlq"

dlq_producer = Producer({"bootstrap.servers": "localhost:9092", "enable.idempotence": True})


def send_to_dlq(msg, error: str) -> None:
    """Route a failed message to the Dead-Letter Queue with error metadata."""
    dlq_record = {
        "original_topic":     msg.topic(),
        "original_partition": msg.partition(),
        "original_offset":    msg.offset(),
        "original_key":       msg.key().decode("utf-8") if msg.key() else None,
        "original_value":     msg.value().decode("utf-8", errors="replace") if msg.value() else None,
        "error_message":      error,
        "failed_at":          datetime.now(timezone.utc).isoformat(),
    }
    dlq_producer.produce(
        topic=DLQ_TOPIC,
        key=msg.key(),
        value=json.dumps(dlq_record).encode("utf-8"),
    )
    dlq_producer.poll(0)
    logger.warning("Sent to DLQ: offset=%s error=%s", msg.offset(), error)


def validate(record: dict) -> None:
    if not record.get("id"):
        raise ValueError("Missing field: id")
    total = record.get("total")
    if total is None or total < 0:
        raise ValueError(f"Invalid total: {total!r}")


def process_with_dlq(messages: list) -> None:
    """Process a batch; send bad records to the DLQ instead of crashing.
    The caller commits the batch's offsets after this returns."""
    good, failures = [], 0
    for msg in messages:
        try:
            record = json.loads(msg.value())
            validate(record)
            good.append(record)
        except (json.JSONDecodeError, UnicodeDecodeError, ValueError) as e:
            # Data error: retrying will not help, so park it in the DLQ
            send_to_dlq(msg, str(e))
            failures += 1
    save_to_db(good)            # infrastructure errors propagate: no commit, batch is retried
    # Make sure the DLQ copies are stored before the caller commits the source offsets;
    # otherwise a crash right after the commit loses those messages.
    if dlq_producer.flush(10) > 0:
        raise KafkaException("DLQ messages not delivered; not committing")
    logger.info("Batch complete: saved=%d dlq=%d", len(good), failures)


def replay_dlq(from_timestamp: str) -> None:
    """Re-process DLQ records written at or after from_timestamp, once the bug is fixed.
    Reads up to the end offsets seen at start, so a quiet second (or the 3-second
    group join on startup) does not end the replay early."""
    consumer = Consumer({
        "bootstrap.servers": "localhost:9092",
        "group.id": "dlq-replay",
        "auto.offset.reset": "earliest",
        "enable.auto.commit": False,
    })
    meta = consumer.list_topics(DLQ_TOPIC, timeout=10)
    partitions = [TopicPartition(DLQ_TOPIC, p) for p in meta.topics[DLQ_TOPIC].partitions]
    end = {tp.partition: consumer.get_watermark_offsets(tp, timeout=10)[1] for tp in partitions}
    start = {tp.partition: tp.offset for tp in consumer.committed(partitions, timeout=10)}
    todo = {p for p in end if end[p] > max(start[p], 0)}
    consumer.assign([TopicPartition(DLQ_TOPIC, p, start[p]) for p in todo])

    replayed, still_failing = 0, 0
    while todo:
        msg = consumer.poll(1.0)
        if msg is None:
            continue
        if msg.error():
            raise KafkaException(msg.error())
        dlq_record = json.loads(msg.value())
        if dlq_record["failed_at"] >= from_timestamp:
            try:
                original = json.loads(dlq_record["original_value"])
                validate(original)
                save_to_db([original])         # re-process with the fixed code
                replayed += 1
            except (json.JSONDecodeError, TypeError, ValueError) as e:
                still_failing += 1             # bad data, not a bug: fix by hand or drop
                logger.error("Still failing at DLQ offset %s: %s", msg.offset(), e)
        consumer.commit(message=msg, asynchronous=False)
        if msg.offset() + 1 >= end[msg.partition()]:
            todo.discard(msg.partition())
    consumer.close()
    logger.info("Replay done: replayed=%d still_failing=%d", replayed, still_failing)
```

## Exercises

### Exercise 1: Producer + consumer
Build an order event system:
- Producer: generate 10,000 fake orders and send to Kafka
- Consumer: read and upsert into PostgreSQL
- Handle: bad JSON, delivery failures, consumer rebalance

### Exercise 2: Spark streaming aggregation
Build a streaming job that:
- Reads from `orders` Kafka topic
- Computes 5-minute windowed revenue by country
- Writes results to a `order_metrics` Postgres table
- Handles late data (10-minute watermark)

### Exercise 3: Consumer lag dashboard
Write a script that polls consumer lag every 30 seconds and alerts (print/log)
if any partition's lag exceeds 10,000 messages.

## Interview Q&A

Answer aloud first, then open the answer.

1. What is a Kafka partition and what determines max parallelism?
   <details><summary>Answer</summary>

   An ordered, append-only log that is one shard of a topic, stored on a leader broker and replicated to followers. Messages with the same key go to the same partition, which preserves per-key order. Maximum parallelism inside one consumer group equals the partition count; extra consumers sit idle.

   </details>

2. What is a consumer group?
   <details><summary>Answer</summary>

   Consumers sharing a `group.id` divide a topic's partitions among themselves: each partition goes to exactly one member, and offsets are stored per group. Different groups read the same topic independently.

   </details>

3. What is the difference between at-least-once and exactly-once delivery?
   <details><summary>Answer</summary>

   At-least-once: every message is processed, possibly more than once (e.g. a crash after processing but before the commit). Exactly-once: each message's *effect* appears once. Kafka provides that only for read-process-write inside Kafka (idempotent producer + transactions + `read_committed` consumers). For databases and APIs you need idempotent writes or offsets committed atomically with the results.

   </details>

4. What is consumer lag and why does it matter?
   <details><summary>Answer</summary>

   The gap between a partition's latest offset and the group's committed offset: messages not processed yet. Growing lag means consumers cannot keep up, so data gets stale, and if lag exceeds retention, unread messages are deleted.

   </details>

5. What is a watermark in Spark Structured Streaming?
   <details><summary>Answer</summary>

   A moving threshold on event time: the maximum event time seen minus an allowed delay. Windows older than the watermark can be finalized and their state dropped, and data older than it may be ignored. It bounds state and decides when append-mode results are emitted.

   </details>

6. What is the difference between a tumbling and sliding window?
   <details><summary>Answer</summary>

   Tumbling windows have a fixed size and do not overlap, so each event is in exactly one window (1-minute bars). Sliding windows have a slide smaller than their size, so they overlap and an event belongs to several (a 5-minute window every minute).

   </details>

7. Why should you set `enable.auto.commit = false`?
   <details><summary>Answer</summary>

   Auto-commit commits offsets in the background on a timer, whether or not processing finished. A crash can then lose messages (committed but never processed) or reprocess them. Committing manually after a successful write gives at-least-once with a known boundary.

   </details>

8. What is a checkpoint in Spark Streaming?
   <details><summary>Answer</summary>

   A directory on reliable storage where the query keeps source offsets, a write-ahead log of planned batches, and operator state. On restart the query resumes from it. It belongs to one query; changing the query's shape can make it incompatible.

   </details>

9. What does `outputMode("update")` vs `"append"` vs `"complete"` mean?
   <details><summary>Answer</summary>

   `append`: emit only rows that are final (for aggregations this requires a watermark). `update`: emit rows that changed since the last trigger. `complete`: emit the whole result table every trigger (aggregations only; state keeps growing).

   </details>

10. What is a rebalance and what triggers it?
   <details><summary>Answer</summary>

   Reassigning partitions among group members. Triggers: a consumer joins, leaves, or crashes; it misses heartbeats (`session.timeout.ms`); processing between polls exceeds `max.poll.interval.ms`; or the partition count changes. Eager rebalancing pauses the whole group; the cooperative-sticky assignor moves only the partitions that must move.

   </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| Consumer lag growing (can't keep up with producer) | Scale out consumers (add instances to consumer group, up to partition count); fetch bigger batches (`consume(num_messages=…)` in confluent-kafka; `max.poll.records` is the Java-client setting); profile processing code for bottlenecks |
| Duplicate messages after consumer rebalance | Use `enable.auto.commit = false`; commit offset only after successful processing; make consumer idempotent (upsert in DB) |
| Consumer offset stuck / not advancing | Check `enable.auto.commit` is off and `commit()` is actually called; look for exceptions silently swallowed in the processing loop |
| Producer messages lost silently | Set `acks='all'`; `enable.idempotence=True`; check delivery callback for errors; never fire-and-forget without callback |
| Late events arriving after window closes | Set appropriate watermark (`withWatermark`); larger watermark = more accuracy but higher latency; route very late events to a separate late-data topic |
| Spark Streaming job restarts from scratch | Always set `checkpointLocation`; without it, restart replays from `startingOffsets` and may duplicate or lose state |
| Schema change in Kafka JSON breaks consumer | Introduce Avro + Confluent Schema Registry and pick a compatibility mode. BACKWARD (default; new schema reads old data): upgrade consumers first. FORWARD (old schema reads new data): upgrade producers first. FULL: either order. |
| `outputMode("complete")` OOM for large aggregations | Only use `"complete"` for bounded state; use `"update"` for growing tables; use `"append"` with watermark for time-windowed outputs |
| Kafka disk fills up | Reduce `log.retention.hours` or `log.retention.bytes`; increase broker storage; identify unused topics and reduce their retention |
| Rebalance storm (consumers joining/leaving rapidly) | Tune `session.timeout.ms` and `max.poll.interval.ms`; use static group membership (`group.instance.id`) for predictable partition assignment |
| DLQ messages pile up and are never re-processed | Build a DLQ replay consumer; alert on DLQ topic size; fix root cause, then replay from timestamp |
| Exactly-once needed but Kafka Transactions too expensive | Use at-least-once + idempotent consumer (upsert by message key); this achieves effectively-once at much lower overhead |

## GitHub practice repos

| Repo | Stars | What to do |
|------|----|-----------|
| [DataTalksClub/data-engineering-zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp) | 47k | Week 07: Kafka + Flink streaming homework; the most structured streaming practice available for free |
| [alanchn31/Data-Engineering-Projects](https://github.com/alanchn31/Data-Engineering-Projects) | 1.1k | Kafka + Cassandra project: see an alternative consumer/sink pattern beyond Postgres |
| [shiningflash/data-engineering-practice-problems](https://github.com/shiningflash/data-engineering-practice-problems) | 14 | "Late Data" scenario (10 GB IoT logs arriving out of order) maps exactly to the watermark section of this pillar |

## Key links

- https://kafka.apache.org/documentation/
- https://developer.confluent.io/courses/
- https://spark.apache.org/docs/latest/structured-streaming-programming-guide.html
- https://docs.confluent.io/kafka-clients/python/current/overview.html
