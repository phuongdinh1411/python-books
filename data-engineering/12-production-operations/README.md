# Pillar 12: Running a data platform in production

> Duration: 1 week. Priority: critical for the WorldQuant posting, which asks you to "diagnose and resolve complex production issues", "drive root-cause analysis, and feed into post-mortems", "improve engineering practices: testing, CI/CD, observability, and documentation", and "build and maintain APIs ... that connect data producers and consumers".
>
> The general versions of these topics (REST and gRPC design, metrics and tracing, CI/CD and containers, leading an incident) are in the [Quant SWE course](../../quant-swe-course/README.md), modules 27, 28, 29, 31, and 32. This pillar applies them to pipelines and datasets, where the failure you most need to catch is a job that succeeded and wrote wrong data.

## In 60 seconds

- A green DAG can still ship wrong data. Monitor the data (freshness, volume, schema, nulls, uniqueness, value ranges) as well as the jobs.
- Write SLOs in the consumer's terms: "Silver daily prices for US equities are complete by 06:30 New York time on 99% of trading days."
- In an incident, contain first: pause downstream jobs, quarantine the bad partition, or roll the table back to its last good snapshot. Then tell consumers which datasets and date ranges were affected. Diagnosis comes after.
- A post-mortem records the timeline, the impact, the contributing causes, why detection was late, and actions with owners. It does not name someone to blame.
- Test data code at three levels: unit tests on transforms, contract tests on schemas, and data tests inside the pipeline that block bad data from moving downstream.
- Researchers pull data in three shapes: small lookups (REST or gRPC), large extracts (an async export job that writes Parquet), and streams (Kafka or gRPC server streaming). Design a separate path for each.

### Do not confuse

| Pair | Difference |
|---|---|
| SLI vs SLO vs SLA | The measurement (minutes late) vs the target (on time 99% of days) vs a contract with penalties. |
| Job monitoring vs data monitoring | Did the task succeed and how long did it take vs is the output complete, fresh, and plausible. |
| Mitigation vs fix | Stops the damage now (rollback, pause, quarantine) vs removes the cause (code change, new check). |
| Trigger vs root cause | The event that exposed the problem (a vendor sent a short file) vs the conditions that let it cause harm (no completeness check, downstream not gated). |
| Backfill vs restatement | Filling intervals that were never loaded vs rewriting intervals that were loaded wrong, which consumers must be told about. |
| Cursor vs offset pagination | Continues from the last key seen, stable under inserts vs skips N rows, slower with depth and shifts when rows change. |

Priority: study sections 1, 3, 4, 6 first, then 2, 5. Section 7 can wait.

> Say this in the interview: "I alert on what consumers feel: data late, data incomplete, checks failing. When something breaks I stop the bad data spreading first, tell the people who use it what is affected, then find the cause and backfill idempotently. The post-mortem asks why we didn't catch it sooner as well as why it broke."

## Learning objectives

- Choose metrics, logs, and traces for each layer of a data platform
- Write data SLOs and alerts that page only when a consumer is affected
- Run a data incident from detection to backfill, and write the post-mortem
- Test pipelines at the unit, contract, and data level, and gate deploys in CI
- Design APIs that serve point-in-time data to researchers at different sizes
- Use AI coding agents on pipeline code without risking production data

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [Google SRE book: Service level objectives](https://sre.google/sre-book/service-level-objectives/) | Book chapter | Free |
| [Google SRE workbook: Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/) | Book chapter | Free |
| [Google SRE book: Postmortem culture](https://sre.google/sre-book/postmortem-culture/) | Book chapter | Free |
| [OpenTelemetry Python docs](https://opentelemetry.io/docs/languages/python/) | Docs | Free |
| [Prometheus: instrumentation practices](https://prometheus.io/docs/practices/instrumentation/) | Docs | Free |
| [dbt: continuous integration](https://docs.getdbt.com/docs/deploy/continuous-integration) | Docs | Free |
| [RFC 9457: Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457) | Standard | Free |
| [gRPC core concepts](https://grpc.io/docs/what-is-grpc/core-concepts/) | Docs | Free |

> Optional paid book: *Data Quality Fundamentals* by Barr Moses, Lior Gavish, and Molly Vorwerck (O'Reilly).

## Section 1: What to observe

A data platform fails at four layers, and each needs its own signals.

| Layer | Signals | Example alert |
|---|---|---|
| Infrastructure | CPU, memory, disk, broker and database health, object-store errors | Postgres disk 85% full; Kafka under-replicated partitions > 0 |
| Jobs | Run duration, queue wait, retries, failures, task slots in use | `silver_prices` duration over 3x its 30-day median |
| Data | Freshness, row count against expectation, schema changes, null rate, duplicate keys, value ranges | No new rows for exchange XTKS in 2 hours during market hours |
| Consumers | Query latency, API error rate, who reads which dataset | p95 of `/v1/prices` above 2 s for 10 minutes |

Jobs and infrastructure are covered by standard tooling (Airflow's own metrics, node exporters, Kafka exporters). The data layer is the one teams skip, and it is the one that catches a job that succeeded with half the rows.

### Instrument a batch job

Batch jobs are short-lived, so a Prometheus server may never scrape them. Push the final metrics to a Pushgateway at the end of the run, and log one structured line per step.

```python
# jobs/silver_prices.py
import json
import logging
import time

from prometheus_client import CollectorRegistry, Gauge, push_to_gateway

log = logging.getLogger("silver_prices")
registry = CollectorRegistry()
rows_written = Gauge("job_rows_written", "Rows written by the last run",
                     ["job", "source"], registry=registry)
duration = Gauge("job_duration_seconds", "Duration of the last run",
                 ["job"], registry=registry)
last_success = Gauge("job_last_success_unixtime", "End time of the last successful run",
                     ["job"], registry=registry)


def log_event(event: str, **fields) -> None:
    # One JSON object per line: easy to search in ELK or Loki by run_id or source
    log.info(json.dumps({"event": event, "job": "silver_prices", **fields}, default=str))


def run(run_id: str, interval_start: str, interval_end: str) -> None:
    started = time.monotonic()
    log_event("start", run_id=run_id, interval_start=interval_start, interval_end=interval_end)
    for source in ("vendor_a", "vendor_b"):
        n = load_source(source, interval_start, interval_end)   # application code
        rows_written.labels("silver_prices", source).set(n)
        log_event("source_loaded", run_id=run_id, source=source, rows=n)
    duration.labels("silver_prices").set(time.monotonic() - started)
    last_success.labels("silver_prices").set_to_current_time()
    push_to_gateway("pushgateway:9091", job="silver_prices", registry=registry)
    log_event("done", run_id=run_id)
```

`job_last_success_unixtime` is the metric to alert on: `time() - job_last_success_unixtime > 26 * 3600` fires when a daily job has not succeeded for more than a day, whatever the reason (it failed, it hung, or the scheduler never started it).

### Check the data itself

Freshness and volume checks in SQL run anywhere and catch most incidents.

```sql
-- Freshness per source: how long since the last row arrived?
SELECT source,
       max(ingested_at)         AS last_ingested,
       now() - max(ingested_at) AS lag
FROM silver.prices
GROUP BY source
HAVING now() - max(ingested_at) > INTERVAL '2 hours';

-- Volume: yesterday's row count per source against the median of the
-- previous four weeks of trading days
WITH daily AS (
    SELECT source, trade_date, count(*) AS n
    FROM silver.prices
    WHERE trade_date >= CURRENT_DATE - 40
    GROUP BY source, trade_date
)
SELECT d.source, d.trade_date, d.n, b.median_n
FROM daily d
CROSS JOIN LATERAL (
    SELECT percentile_cont(0.5) WITHIN GROUP (ORDER BY d2.n) AS median_n
    FROM daily d2
    WHERE d2.source = d.source
      AND d2.trade_date <  d.trade_date
      AND d2.trade_date >= d.trade_date - 28
) b
WHERE d.trade_date = CURRENT_DATE - 1
  AND (d.n < 0.8 * b.median_n OR d.n > 1.5 * b.median_n);
```

Compare against an expectation, not against zero. A file with 60% of the usual rows passes a "not empty" check. For reference data the expectation is often exact: the number of securities in the universe on that date.

### Trace a record across Kafka

Distributed tracing shows where time goes across services. Across a Kafka hop the trace context has to travel in the message headers, because producer and consumer never talk to each other directly.

```python
from opentelemetry import propagate, trace

tracer = trace.get_tracer("ingest")


def produce(producer, topic: str, key: str, value: bytes) -> None:
    with tracer.start_as_current_span("prices publish",
                                      attributes={"messaging.destination.name": topic}):
        carrier: dict[str, str] = {}
        propagate.inject(carrier)                 # adds the W3C traceparent header
        producer.produce(topic, key=key, value=value, headers=list(carrier.items()))


def handle(msg) -> None:
    carrier = {k: v.decode() for k, v in (msg.headers() or [])}
    ctx = propagate.extract(carrier)
    with tracer.start_as_current_span("prices process", context=ctx):
        process(msg)                              # application code
```

For batch pipelines, a `run_id` in every log line and every written row (an `etl_run_id` column, as in Pillar 11's `prices` table) does the same job more cheaply: you can go from a bad row to the run, the code version, and the input files that produced it.

## Section 2: SLOs and alerts for data

An SLO turns "the data should be on time" into a number you can alert on and plan around.

| Dataset | SLI | SLO |
|---|---|---|
| US equity daily prices (Silver) | Minutes after 06:30 New York time until the partition passes its checks | Complete by 06:30 on 99% of trading days in a quarter |
| Intraday bars | Delay between the bar's end and its arrival in the serving store | p99 under 5 s during market hours |
| Fundamentals | Share of filings loaded within 1 hour of publication | 98% |
| Research API | Share of requests under 1 s and not 5xx | 99.5% over 30 days |

With 99% on time over a quarter of about 63 trading days, the error budget is less than one late day per quarter. If one incident uses it up, the team should spend time on reliability instead of new sources, and the SLO gives you that argument with numbers.

Alerting rules that keep on-call sane:

- Page on symptoms a consumer would notice (SLO at risk, a data check failing on a dataset that feeds production) and send everything else to a ticket queue.
- Alert before the deadline, not after it: if the vendor file usually arrives at 04:00 and processing takes an hour, page at 05:15 when the file is missing.
- Every alert links to a runbook with the first three things to check.
- Delete or fix alerts that fire without anyone acting on them. An alert people learn to ignore will be ignored on the night it matters.

## Section 3: Running a data incident

Data incidents differ from service incidents in one way that changes everything: bad data does not go away when the service recovers. It has already been read, cached, and fed into research, so containment and communication matter as much as the fix.

### The sequence

```
1. Detect and declare
   Who noticed (alert, researcher, downstream check)? Declare early; name an
   incident lead and a separate person who handles communication.

2. Contain
   - Pause downstream DAGs that read the affected table (airflow dags pause ...)
   - Mark the affected partitions as quarantined in a status table that readers check
   - Roll the table back to the last good version (Delta RESTORE, Iceberg rollback)
   - Revert the deploy if a release started it

3. Communicate
   Which datasets, which date ranges, since when, what consumers should do
   (stop using X, rerun research that read Y after 05:10). Update on a fixed cadence.

4. Diagnose
   What changed? Deploys, config, upstream files, schemas, volumes, infrastructure.
   Diff the bad output against the last good output.

5. Fix and backfill
   Fix the cause, rerun the affected intervals with the same idempotent job,
   verify with the checks that should have caught it, lift the quarantine.

6. Follow up
   Post-mortem within a few days; actions with owners and dates.
```

### Diff and roll back a table

```python
from delta.tables import DeltaTable

path = "s3://lake/silver/prices"
history = DeltaTable.forPath(spark, path).history(10)
history.select("version", "timestamp", "operation", "operationParameters").show(truncate=False)

good = spark.read.format("delta").option("versionAsOf", 41).load(path)
bad = spark.read.format("delta").option("versionAsOf", 42).load(path)

# Rows that appeared in the bad version, counted by where they came from
bad.exceptAll(good).groupBy("source", "trade_date").count().orderBy("trade_date").show()

# Put the previous version back while you fix the job. RESTORE is itself a new commit,
# so the bad version stays in history for the investigation.
DeltaTable.forPath(spark, path).restoreToVersion(41)
```

```sql
-- Iceberg equivalents (Spark SQL)
SELECT snapshot_id, committed_at, operation FROM prod.silver.prices.snapshots ORDER BY committed_at DESC;
CALL prod.system.rollback_to_snapshot('silver.prices', 8744736658442914487);
```

Find the blast radius from lineage before you tell people what is affected:

```bash
dbt ls --select silver_prices+ --resource-type model   # every model downstream of silver_prices
```

### Four scenarios to rehearse

Each one is a likely interview question in the form "it is 7 a.m. and a researcher says X; what do you do?"

| Symptom | First checks | Usual causes | Prevention |
|---|---|---|---|
| A researcher sees prices missing for some Asian exchanges today | Freshness per exchange; did the vendor file arrive; row count vs expected universe for that exchange | Vendor delivered a partial file; a new holiday not in the calendar; identifier mapping rejected rows into quarantine | Completeness check against the expected universe before publishing; a sensor that checks the vendor's manifest or row count as well as the file's existence |
| Daily volume looks doubled for one day | Duplicate keys in Silver for that partition; task retry history in Airflow | A task timed out after writing, retried, and appended again | MERGE or partition overwrite instead of append; a uniqueness test that blocks publishing |
| A dashboard query went from 50 ms to 4 s overnight | `pg_stat_statements` for the query; `EXPLAIN (ANALYZE, BUFFERS)`; `last_autoanalyze` on the table | A bulk load left statistics stale and the plan flipped; a new partition was created without an index | Run `ANALYZE` as the last task of every bulk load; create indexes on the partitioned parent so new partitions inherit them |
| Kafka consumer lag climbs on one partition only | Per-partition lag; the consumer's error logs; message keys on that partition | One hot key; a poison message retried forever; a slow downstream write for that key | Bounded retries with a DLQ; a key design that spreads load; alerts on per-partition lag, not only the total |

## Section 4: Post-mortems

The point of a post-mortem is to change the system so this class of failure is caught earlier or cannot happen again. Write it so someone who was not there can follow it.

```markdown
# Post-mortem: duplicate rows in silver.prices for 2024-03-14

## Summary
Two loads of the vendor_a file for 2024-03-14 were appended to silver.prices.
Research jobs that ran between 05:10 and 08:40 read doubled volumes for 4,212 securities.

## Impact
- Datasets: silver.prices (trade_date 2024-03-14), gold.daily_volume, gold.adv_20d
- Consumers: 14 research jobs; 2 production signals used adv_20d at 06:00
- Duration of bad data: 05:10 to 08:40 (3 h 30 min); detected at 07:55

## Timeline (all times New York)
- 05:02 load task starts; vendor API slow
- 05:07 task hits its 5-minute timeout after the write committed; Airflow retries
- 05:10 retry appends the same rows again; task succeeds
- 07:55 researcher reports volume spike in #data-help
- 08:05 incident declared; downstream DAGs paused
- 08:40 table restored to version 41; consumers told to rerun jobs that read after 05:10
- 10:30 fixed job deployed; partition reloaded and verified

## Contributing causes
- The load appended instead of merging on (security_id, trade_date, source)
- The task timeout was shorter than the vendor API's slow-day latency
- No uniqueness check ran before gold models read the table
- Volume anomaly check existed but only alerted to a channel nobody watched before 08:00

## What went well
- Delta history made the bad commit easy to find and roll back

## Action items
| Action | Type | Owner | Due |
|---|---|---|---|
| Switch load to MERGE on the natural key | Prevent | A. Nguyen | 2024-03-21 |
| Add unique test on (security_id, trade_date, source); block gold models on failure | Detect | T. Tran | 2024-03-21 |
| Route volume anomaly alerts for production datasets to on-call | Detect | T. Tran | 2024-03-18 |
| Raise task timeout to the p99 of vendor latency plus margin | Mitigate | A. Nguyen | 2024-03-18 |
```

A few habits that make post-mortems useful:

- Separate the trigger (the slow API) from the conditions that let it cause harm (append writes, no gate). The conditions are what you fix.
- Ask "why did detection take 2 h 45 min?" as seriously as "why did it break?".
- "Five whys" is a prompt, not a method: real incidents have several contributing causes, and a single chain hides most of them.
- Write action items that change the system (a check, a constraint, a gate), not ones that ask people to be careful.

## Section 5: Testing and CI/CD for data code

### Three levels of tests

| Level | What it tests | Tool | Runs |
|---|---|---|---|
| Unit | Transform logic on small hand-written inputs: dedup keeps the latest version, a split adjusts earlier prices | pytest with small pandas, Polars, or local Spark DataFrames | Every commit |
| Contract and integration | The schema a producer publishes matches what consumers expect; the job runs end to end against real engines | Schema Registry compatibility checks, dbt contracts, testcontainers (Postgres, Kafka) | Every merge request |
| Data | The data that actually arrived: keys unique, values in range, row counts as expected | dbt tests, Great Expectations, SQL checks | Every pipeline run, between layers |

The first two levels stop bad code; the third stops bad data, which no amount of code testing prevents.

```python
# tests/unit/test_latest_version.py
import polars as pl

from transforms import latest_version   # keeps the last row per key by source sequence number


def test_latest_version_keeps_highest_sequence():
    df = pl.DataFrame({
        "security_id": [1, 1, 2],
        "trade_date": ["2024-03-14"] * 3,
        "close": [10.0, 10.5, 20.0],
        "seq": [1, 2, 1],
    })
    out = latest_version(df, key=["security_id", "trade_date"], order_by="seq")
    assert out.sort("security_id")["close"].to_list() == [10.5, 20.0]


def test_latest_version_is_idempotent():
    df = pl.DataFrame({"security_id": [1, 1], "trade_date": ["2024-03-14"] * 2,
                       "close": [10.0, 10.5], "seq": [1, 2]})
    once = latest_version(df, key=["security_id", "trade_date"], order_by="seq")
    twice = latest_version(pl.concat([once, df]), key=["security_id", "trade_date"], order_by="seq")
    assert once.sort("security_id").equals(twice.sort("security_id"))
```

### A merge-request pipeline

The posting names GitLab CI and Jenkins. The stages are the same in either tool.

```yaml
# .gitlab-ci.yml
stages: [lint, test, build, deploy]

variables:
  UV_CACHE_DIR: .uv-cache

lint:
  stage: lint
  image: ghcr.io/astral-sh/uv:python3.12-bookworm-slim
  script:
    - uv sync --frozen
    - uv run ruff check .
    - uv run mypy src/

unit:
  stage: test
  image: ghcr.io/astral-sh/uv:python3.12-bookworm-slim
  script:
    - uv sync --frozen
    - uv run pytest tests/unit -q

dbt_slim_ci:
  stage: test
  image: ghcr.io/astral-sh/uv:python3.12-bookworm-slim
  script:
    - uv sync --frozen
    # Build only models changed in this MR and their children, reading unchanged
    # parents from production (manifest downloaded from the last prod run)
    - uv run dbt build --select state:modified+ --defer --state prod-artifacts/ --target ci

image:
  stage: build
  image: docker:27
  services: [docker:27-dind]
  script:
    - docker build -t "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA" .
    - docker push "$CI_REGISTRY_IMAGE:$CI_COMMIT_SHA"
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH

deploy_dags:
  stage: deploy
  script:
    - ./deploy/sync_dags.sh "$CI_COMMIT_SHA"   # pins the DAGs to the image just built
  environment: production
  rules:
    - if: $CI_COMMIT_BRANCH == $CI_DEFAULT_BRANCH
      when: manual
```

### Images and infrastructure

A multi-stage Dockerfile keeps build tools out of the image that runs in production:

```dockerfile
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim AS build
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src/ src/
RUN uv sync --frozen --no-dev

FROM python:3.12-slim-bookworm
WORKDIR /app
COPY --from=build /app /app
ENV PATH="/app/.venv/bin:$PATH"
USER 1000
ENTRYPOINT ["python", "-m", "jobs.silver_prices"]
```

Terraform declares infrastructure (buckets, IAM, databases, Kafka topics) so that it is reviewed like code and can be recreated; Ansible configures machines that already exist. A lifecycle rule for the Bronze layer, for example:

```hcl
resource "aws_s3_bucket" "lake" {
  bucket = "research-lake-prod"
}

resource "aws_s3_bucket_lifecycle_configuration" "bronze" {
  bucket = aws_s3_bucket.lake.id

  rule {
    id     = "bronze-to-glacier-ir"
    status = "Enabled"
    filter {
      prefix = "bronze/"
    }
    transition {
      days          = 90
      storage_class = "GLACIER_IR"
    }
  }
}
```

### Changing a schema without breaking readers

Use expand and contract, never a single breaking change:

1. Expand: add the new column (nullable) or the new table. Old readers keep working.
2. Write both: producers fill the old and the new column.
3. Backfill the new column for history, idempotently, in chunks.
4. Move readers to the new column, one consumer at a time; check query logs to confirm nobody reads the old one.
5. Contract: stop writing the old column, then drop it in a later release.

## Section 6: Serving data to researchers

Researchers read data in three sizes, and one API style does not fit all three.

| Access pattern | Example | Good fit |
|---|---|---|
| Small lookups | Security master for 20 tickers; the latest close for one security | REST or gRPC unary call, cached |
| Large extracts | Ten years of daily prices for 5,000 securities as of a date | Async export job that writes Parquet to object storage, or Arrow Flight |
| Streams | Live bars or signals as they are computed | Kafka topic per dataset, or gRPC server streaming to a few clients |

### REST conventions for data APIs

- Every point-in-time endpoint takes an explicit `as_of`. A default of "now" is fine for interactive use, but the response must echo the `as_of` it used so a result can be reproduced.
- Paginate with a cursor on the sort key, not `OFFSET`. Deep offsets get slower page by page and skip or repeat rows when data changes between requests.
- Long work returns `202 Accepted` with a job URL; the client polls the job or receives a callback. Accept an `Idempotency-Key` header so a retried POST does not start a second export.
- Errors use one shape everywhere, such as RFC 9457 problem details, with a machine-readable type and the offending parameter.
- Version in the path (`/v1/`) and make only additive changes within a version.

```python
# api/prices.py (sketch: `pool` is an asyncpg pool created at startup)
import base64
import json
from datetime import date
from typing import Annotated

from fastapi import FastAPI, Query
from pydantic import BaseModel

app = FastAPI()

PIT_PAGE_SQL = """
SELECT p.security_id, p.trade_date, p.close
FROM prices_pit($1::date) AS p                 -- a function wrapping Pillar 11's as-of query
JOIN index_membership m
  ON m.security_id = p.security_id
 AND m.index_code = $2
 AND m.valid @> p.trade_date
WHERE p.trade_date BETWEEN $3 AND $4
  AND (p.security_id, p.trade_date) > ($5, $6)  -- keyset: continue after the cursor
ORDER BY p.security_id, p.trade_date
LIMIT $7
"""


class Bar(BaseModel):
    security_id: int
    trade_date: date
    close: float            # research APIs usually return float64; use Decimal for accounting


class Page(BaseModel):
    as_of: date
    items: list[Bar]
    next_cursor: str | None


def encode_cursor(security_id: int, trade_date: date) -> str:
    raw = json.dumps([security_id, trade_date.isoformat()]).encode()
    return base64.urlsafe_b64encode(raw).decode()


def decode_cursor(cursor: str) -> tuple[int, date]:
    security_id, d = json.loads(base64.urlsafe_b64decode(cursor))
    return security_id, date.fromisoformat(d)


@app.get("/v1/universes/{universe}/prices", response_model=Page)
async def list_prices(
    universe: str,
    start: date,
    end: date,
    as_of: date,
    limit: Annotated[int, Query(ge=1, le=10_000)] = 1_000,
    cursor: str | None = None,
) -> Page:
    after_id, after_date = decode_cursor(cursor) if cursor else (0, date.min)
    rows = await pool.fetch(PIT_PAGE_SQL, as_of, universe, start, end,
                            after_id, after_date, limit + 1)   # one extra row: is there a next page?
    items = [Bar(**dict(r)) for r in rows[:limit]]
    next_cursor = (encode_cursor(items[-1].security_id, items[-1].trade_date)
                   if len(rows) > limit else None)
    return Page(as_of=as_of, items=items, next_cursor=next_cursor)
```

A JSON API like this is fine up to a few hundred thousand rows. Beyond that, serialization dominates; offer an export endpoint that writes Parquet and returns its location, or serve Arrow record batches over Arrow Flight, which skips JSON entirely.

### gRPC for internal streaming

gRPC suits service-to-service calls inside the firm: a typed contract in a `.proto` file, generated clients in Python, C++, and Java, HTTP/2 streams, and deadlines that propagate across calls.

```protobuf
syntax = "proto3";
package marketdata.v1;

import "google/protobuf/timestamp.proto";

service Bars {
  // Server streaming: the client asks once and receives bars as they close
  rpc StreamBars(StreamBarsRequest) returns (stream Bar);
}

message StreamBarsRequest {
  repeated int64 security_ids = 1;
  string interval = 2;                          // "1m", "5m"
  google.protobuf.Timestamp start = 3;          // replay from here, then go live
}

message Bar {
  int64 security_id = 1;
  google.protobuf.Timestamp start = 2;
  double open = 3;
  double high = 4;
  double low = 5;
  double close = 6;
  int64 volume = 7;
  bool is_final = 8;                            // provisional vs final, as in Pillar 11
}
```

Never reuse or renumber a field tag; remove fields by reserving their numbers. Clients set a deadline on every call so a slow server cannot hold their threads forever.

### Caching reference data

Reference lookups (security master, calendars, universes) are read far more often than they change, so a cache-aside layer in Redis in front of Postgres removes most of the load. Two rules specific to point-in-time data: the cache key must include `as_of` (or the cache must hold only "current" answers), and a correction to the source must invalidate or overwrite the cached entry, or researchers keep reading the uncorrected value until the TTL expires. Module 31 of the Quant SWE course covers stampedes, TTL choice, and write-through vs cache-aside.

## Section 7: Working with AI coding agents on pipelines

The posting asks for "openness to working alongside AI coding agents". On a data platform the risk is less that an agent writes bad code than that it runs good code against the wrong data. Ground rules that let you use agents heavily and safely:

- Give the agent the context it cannot guess: table schemas, the natural keys, sample rows, the idempotency rule, and which time column means "known at". Without these it writes plausible SQL that appends instead of merging, or joins on the period date instead of the publication date.
- Run agents with development credentials and read-only access to production metadata. A backfill or a `DELETE` against production is a plan the agent writes and a person runs.
- Require tests with every change, and review the tests first: a generated test that only checks that the function returns a DataFrame proves nothing.
- Review generated SQL for the failures this course keeps returning to: blind appends, `now()` instead of the data interval, look-ahead in as-of joins, `NOT IN` with NULLs, missing partition filters on large tables.
- Use agents for the work that eats senior time: first drafts of runbooks and post-mortem timelines from logs, explaining an unfamiliar DAG, migration boilerplate, and the hundredth dbt schema file.

## Exercises

### Exercise 1: Instrument the capstone
Add the metrics and log lines from Section 1 to the capstone's Silver job. Write the alert rule for "no successful run in 26 hours" and the SQL freshness and volume checks for `silver.orders`. Break the job on purpose (truncate the input file) and confirm which alert fires first.

### Exercise 2: Game day
With a partner, inject one of the four scenarios from Section 3 into the capstone without telling them which. Time how long it takes to detect, contain, and explain the impact. Swap roles.

### Exercise 3: Write the post-mortem
For the game day, write a post-mortem using the template in Section 4. Every action item must change the system, and at least one must improve detection.

### Exercise 4: A point-in-time API
Implement the `/v1/universes/{universe}/prices` endpoint against Pillar 11's schema. Write a test that fetches all pages and checks that the union equals a single unpaginated query, including while another process inserts new rows.

## Interview Q&A

Answer aloud first, then open the answer.

1. A pipeline succeeded but the data is wrong. How would you have caught it?
   <details><summary>Answer</summary>

   With checks on the output, not on the job: row counts against an expectation (the universe size, the trailing median), uniqueness of the natural key, null rates on required columns, value ranges, and freshness per source. Run them between layers and block publishing when a critical one fails, so the bad partition never reaches consumers. Then alert on the check, not only on task failure.

   </details>

2. How do you define an SLO for a dataset?
   <details><summary>Answer</summary>

   In the consumer's terms: which dataset, ready by when, how often. For example, "US daily prices complete and passing checks by 06:30 New York time on 99% of trading days per quarter." The SLI is measured from the pipeline's own status table. The error budget (here under one late day per quarter) decides when reliability work takes priority over new features.

   </details>

3. Walk me through the first 30 minutes of a data incident.
   <details><summary>Answer</summary>

   Confirm the symptom and declare an incident with a lead. Contain: pause downstream jobs, quarantine or roll back the affected table to its last good version. Find the blast radius from lineage and tell consumers which datasets and date ranges are affected and what to do. Only then diagnose: what changed (deploys, vendor files, schema, volume), and diff the bad output against the last good version.

   </details>

4. What is the difference between a trigger and a root cause, and why does it matter for the action items?
   <details><summary>Answer</summary>

   The trigger is the event that exposed the problem, such as a slow vendor API. The causes are the conditions that let it do harm: an append-only write, a timeout shorter than normal latency, no uniqueness gate. Triggers recur and are often outside your control; the conditions are what you can fix, so the action items target them.

   </details>

5. How do you trace a single record through Kafka and several services?
   <details><summary>Answer</summary>

   Propagate the trace context in message headers: the producer injects the W3C `traceparent`, and the consumer extracts it and starts its span as a child. For batch hops, stamp every row and log line with a run ID and keep a table that maps run IDs to code version, inputs, and parameters.

   </details>

6. Why cursor pagination instead of `OFFSET` for a data API?
   <details><summary>Answer</summary>

   `OFFSET N` makes the database read and discard N rows, so later pages get slower, and inserts or deletes between requests shift rows so pages skip or repeat them. A cursor encodes the last sort key returned, and the next query uses `WHERE (key) > (cursor) ORDER BY key LIMIT n`, which is an index range scan at any depth and stable under concurrent inserts.

   </details>

7. A researcher needs ten years of daily data for 5,000 securities. How should the API serve it?
   <details><summary>Answer</summary>

   Not as paged JSON. Accept the request as an export job (`POST` returns 202 and a job URL, with an idempotency key), run the point-in-time query in the warehouse or Spark, write Parquet to object storage, and return the location. For interactive tools, Arrow Flight streams columnar batches without JSON serialization.

   </details>

8. How do you change a column type that ten consumers read?
   <details><summary>Answer</summary>

   Expand and contract: add a new column, write both, backfill history, move consumers one at a time while checking query logs, then stop writing and drop the old column in a later release. In Kafka the equivalent is a compatible schema evolution, or a new versioned topic when the change cannot be compatible.

   </details>

9. What does a good CI pipeline for a dbt and Airflow repository check?
   <details><summary>Answer</summary>

   Lint and type checks on the Python, unit tests on transform functions, DAG import tests (every DAG parses, no cycles), and a dbt slim CI build of changed models and their children against a CI schema, deferring unchanged parents to production. Deploys pin DAGs to the image built from the same commit.

   </details>

10. How do you use an AI coding agent on pipeline code safely?
    <details><summary>Answer</summary>

    Give it the schemas, keys, and the idempotency and point-in-time rules; keep it on development credentials; require tests and review them before the code; and check generated SQL for appends, `now()`, look-ahead joins, and missing partition filters. Anything that writes to production, such as a backfill, is a plan the agent drafts and a person runs.

    </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| Alerts fire constantly and get ignored | Page only on consumer-facing symptoms; route the rest to tickets; review every alert that fired without action and fix or delete it |
| A daily job never started and nobody noticed | Alert on time since the last success (`job_last_success_unixtime`), which catches failures, hangs, and runs that were never scheduled |
| Partial vendor file passed every check | Compare row counts with the expected universe or the trailing median instead of checking for an empty file; check the vendor's manifest |
| Researchers used bad data before the alert fired | Gate publishing on critical checks, and expose a dataset status (quarantined, provisional, final) that readers and the API check |
| Nobody knows which downstream tables an incident affects | Keep lineage (dbt graph, OpenLineage) and use it to list affected models before announcing impact |
| Backfill after the fix created new duplicates | Backfill with the same idempotent job (MERGE or partition overwrite) and run the uniqueness check before lifting the quarantine |
| Post-mortem action items never get done | Each item has an owner, a date, and a type (detect, mitigate, prevent); review open items in a weekly team meeting |
| dbt CI builds the whole project and takes an hour | Slim CI with `state:modified+` and `--defer` against the production manifest |
| API timeouts on large requests | Cap page size, move large pulls to async export jobs, and return Parquet instead of JSON |

## Key links

- [Google SRE book: Service level objectives](https://sre.google/sre-book/service-level-objectives/)
- [Google SRE workbook: Alerting on SLOs](https://sre.google/workbook/alerting-on-slos/)
- [Google SRE book: Postmortem culture](https://sre.google/sre-book/postmortem-culture/)
- [OpenTelemetry: context propagation](https://opentelemetry.io/docs/concepts/context-propagation/)
- [Prometheus Pushgateway: when to use it](https://prometheus.io/docs/practices/pushing/)
- [dbt: state selection and defer](https://docs.getdbt.com/reference/node-selection/defer)
- [Apache Arrow Flight](https://arrow.apache.org/docs/format/Flight.html)
- [RFC 9457: Problem Details for HTTP APIs](https://www.rfc-editor.org/rfc/rfc9457)
