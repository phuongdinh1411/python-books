# Chapter 18: Event-driven architecture

## Core idea
In an event-driven design, a producer announces that something happened and does not know who reacts. Consumers subscribe independently, so new reactions can be added without changing the producer. The cost is a flow of control that is harder to trace and delivery that has to be designed.

## How it works
- A producer emits an event when something happens ("ingredient restocked", "order placed")
- A consumer reacts to events it cares about, independently of the producer
- The producer doesn't know or care who (if anyone) is listening

```
Producer → Event → [Broker/Bus] → Consumer A
                                 → Consumer B
                                 → Consumer C
```

### Drawbacks
- Harder to trace execution flow (no direct call stack)
- Debugging across async event boundaries is more complex
- Ordering and delivery guarantees require careful design
- Not suitable for everything: synchronous request/response patterns are often simpler

## Simple events

### Using a message broker (in-process)
```python
class EventBus:
    def __init__(self):
        self._handlers: dict[str, list[Callable]] = {}

    def subscribe(self, event: str, handler: Callable) -> None:
        self._handlers.setdefault(event, []).append(handler)

    def publish(self, event: str, data: Any) -> None:
        for handler in self._handlers.get(event, []):
            handler(data)

bus = EventBus()
bus.subscribe("order_placed", send_confirmation_email)
bus.subscribe("order_placed", update_inventory)
bus.publish("order_placed", order_data)
```
- Producers and consumers are decoupled: neither references the other
- New consumers added by subscribing, no existing code changes (OCP)

### The observer pattern
A classic GoF pattern for event-driven behavior:
```python
class Subject:
    def __init__(self):
        self._observers: list[Observer] = []

    def attach(self, observer: Observer) -> None:
        self._observers.append(observer)

    def notify(self, event: str) -> None:
        for obs in self._observers:
            obs.update(event)
```
- Subject (producer) maintains a list of observers (consumers)
- Consumers implement an `update()` interface
- More structured than a bare message broker; preferred when the observer relationship is a first-class concept

## Streaming events
For high-volume, ordered, or replayable event streams:
- Tools: Apache Kafka, Redis Streams, AWS Kinesis
- Producers append events to a log; consumers read from an offset
- Consumers can replay history, catch up after downtime, and process in parallel
- Python: `confluent-kafka` (librdkafka-based, the usual production choice) or `aiokafka` for Kafka; `redis-py` for Redis Streams

Use streaming events when:
- Events must be persistent and replayable
- Multiple independent consumers need to process the same events
- High throughput is required
- You need ordering guarantees across distributed consumers

## When to use event-driven architecture

Use it for:
- decoupling components that change independently
- fan-out, where one event triggers many reactions
- audit logs and observability
- asynchronous work such as sending email or notifications
- integrating systems that should not know about each other

Avoid it for:
- simple request/response flows
- operations that need tight transactional consistency
- flows that must be easy to trace step by step

## Design questions the chapter leaves open

The in-process bus above stops at the first handler that raises, runs handlers in the publisher's thread, and loses every event if the process dies. Distributed events add more questions:

- Delivery: brokers such as Kafka give at-least-once delivery by default, so consumers must be idempotent (deduplicate by event ID or upsert by business key).
- Ordering: Kafka orders events only within a partition, so choose the message key so that events that must stay in order share it.
- Atomicity: writing to the database and publishing an event are two systems. If one succeeds and the other fails, they disagree. The transactional outbox writes the event to a table in the same database transaction, and a separate process publishes it.
- Failure: route events that keep failing to a dead-letter topic instead of blocking the partition.

Pillar 7 of the [data engineering course](../data-engineering/07-streaming-data/README.md) covers these in depth.

## Interview questions

1. What do you lose when you replace a direct call with an event?
   <details><summary>Answer</summary>

   A visible call chain, an immediate error to the caller, and a single transaction. You gain decoupling and fan-out. You then need tracing across the broker, idempotent consumers, a dead-letter path, and a decision about ordering. For a single synchronous step, a function call is simpler.

   </details>

2. How do you publish an event exactly when a database write commits?
   <details><summary>Answer</summary>

   Use the transactional outbox: insert the event into an outbox table in the same transaction as the business write, and have a relay (a poller or CDC from the database log) publish committed rows to the broker. Publishing is then at least once, so consumers deduplicate by event ID.

   </details>
