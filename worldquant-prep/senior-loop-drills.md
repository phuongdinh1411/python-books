# Senior Loop Drills: Data Modeling, API Design, Incident Root Cause, and Ambiguous Requirements

[Guide index](README.md) · [Senior plan](senior-plan.md) · [Backend foundations](backend-data-foundations.md) · [Week 3 ingestion](week-03-ingestion-correctness.md) · [Week 6 leadership](week-06-leadership.md) · [Practice log](interview-practice.md#mistake-and-evidence-log)

The job description for this role asks for things the rest of the guide covers only in prose: schema design and data modeling, clean REST/gRPC APIs, methodical root-cause analysis of production issues, and turning ambiguous requirements into deliverable plans. Each of these makes a natural 40–45-minute round. Every drill below has a prompt, what the interviewer listens for, a weak-versus-strong rubric, and a reference answer. Drills 1–3 include a `# runnable` reference that the documentation harness executes.

These are practice formats, not WorldQuant's published rounds. Confirm the real loop with the [recruiter questions](interview-practice.md#recruiter-questions).

## In 60 seconds

- **Data modeling:** name the entities and their *identity* first, then time (valid and known), then constraints the database enforces, and only then indexes and storage. Tickers are not keys. Facts are append-only.
- **API design:** model the resources and their lifetimes, pin every read to an immutable release, page with signed keyset cursors, make bulk exports asynchronous jobs, and publish a versioning and deprecation policy before the first client exists.
- **Incident:** mitigate and communicate before you debug; build a timeline; compare a good day with a bad day; distrust "green" signals that measure the process rather than the content; fix the class of bug, not the instance.
- **Ambiguous requirements:** refuse to design until you have a baseline and a success metric; find where the time actually goes; ship the smallest slice that moves the metric; state what you will *not* do.

**Do not confuse**

| Pair | Difference |
|---|---|
| Entity identity vs natural key | An internal ID you mint and never reuse vs a vendor or market label (ticker, ISIN) that changes or gets recycled |
| Retraction vs deletion | An appended record saying "that assertion was wrong" (old backtests still reproduce) vs a row that is physically gone |
| API version vs data release | The contract of the endpoint vs the immutable content a request reads |
| Mitigation vs fix | Stopping the damage now (pause publication, flag data) vs removing the cause (code, contract, gate) |
| Symptom metric vs process metric | "Is the published data correct and fresh?" vs "did the task exit 0?" |
| Requirement vs solution | "Researchers wait 3 weeks for a new dataset" vs "build a self-service ingestion UI" |

**Priority:** Must — Drills 1, 3 · Should — 2, 4 · Later — the variations at the end of each drill

> **Say this in the interview:** "Before I draw boxes, let me pin down identity and time: what uniquely identifies this thing, when was it true, and when could we have known it? Most of the bugs in this kind of system come from getting one of those three wrong."

## How to practise

Do each drill as a 40-minute timed session: 5 minutes of clarifying questions (write them down), 25 minutes for the answer on paper or in a blank file, 10 minutes for self-review against the rubric. Then read the reference. Do the variation three days later without looking. Log what you missed in the [mistake log](interview-practice.md#mistake-and-evidence-log).

## 1. Data modeling from a brief

**Prompt (read it to yourself, then start a timer):**

> Researchers want company fundamentals (EPS, revenue, about 200 metrics) for roughly 5,000 listed companies over 20 years, from three vendors. Vendors send corrections and occasional cancels. Researchers query by ticker and date, and backtests must see only what was known at the time. Design the schema.

### What the interviewer listens for

1. **Identity before columns.** Does the candidate mint an internal `company_id` and model tickers/ISINs as time-ranged identifiers? Tickers change (`FB` → `META`) and are recycled after delistings.
2. **Two kinds of time.** The fiscal period a value describes, and when the platform could first serve it (`available_at`). A model with one timestamp cannot answer "what did we know on 15 May?".
3. **Append-only facts.** Corrections are new revisions, not `UPDATE`s; cancels are tombstones, not `DELETE`s.
4. **Constraints in the database.** Uniqueness of a revision, no overlapping identifier intervals, cancel rows have no value. "The loader checks that" loses points: loaders have bugs and there is more than one loader.
5. **Physical design follows queries.** The two dominant queries are "one company, many periods" and "all companies, one date": the second wants a columnar/partitioned layout, not more B-tree indexes.
6. **Vendor conflict policy.** Three vendors disagree. Keep all of them (vendor is part of the key) and resolve with an explicit, versioned policy in a derived layer, not by overwriting.

### Rubric

| Area | Weak | Strong |
|---|---|---|
| Identity | `PRIMARY KEY (ticker, date)` | Internal ID plus SCD type 2 identifier map with half-open intervals and an overlap constraint |
| Time | One `updated_at` column | Fiscal period plus `available_at`; explains why backfills must keep the real availability time |
| Corrections | `UPDATE ... SET value = ...` | Revision number in the key; cancel as tombstone; latest-revision view for convenience |
| Integrity | Validation in Python only | `CHECK`, `UNIQUE`, exclusion constraint (or trigger), foreign keys; says which invariants cannot be expressed in SQL |
| Scale | "Add an index" | Estimates rows (5,000 × 200 × 80 quarters × 3 vendors × ~1.5 revisions ≈ 360M); PostgreSQL for the authoritative write model, a columnar store or partitioned Parquet for cross-sectional reads |
| Lineage | Not mentioned | `raw_object_id` back to the immutable raw file and parser version |

### Reference answer

**Entities:** `company` (internal identity), `identifier_map` (scheme, value, company, validity interval), `fundamental_revision` (append-only facts), plus a `vendor` table and `metric` dictionary (units, scale, currency) that are omitted below.

**Key decisions to say out loud:**

- `identifier_map` is SCD type 2 with half-open `[valid_from, valid_to)` intervals; `NULL` means current. In PostgreSQL an `EXCLUDE USING gist (... daterange(valid_from, valid_to) WITH &&)` constraint (with `btree_gist`) rejects overlaps; SQLite needs a trigger.
- The fact key is `(company_id, metric, fiscal_period, vendor, revision)`. A late retransmission of revision 1 cannot overwrite revision 2.
- The point-in-time query picks the highest revision whose `available_at <= cutoff`, then hides it if it is a cancel. Note what the cancel does: the value disappears for cutoffs after the cancel, and earlier backtests still reproduce.
- Physical layout: the revision table is the authoritative write model in PostgreSQL. A nightly job (or CDC) publishes immutable, versioned snapshots to Parquet/Iceberg partitioned by period and sorted by company, or to a columnar store, for "all companies on one date" scans. Researchers read releases, not the live table.

<details><summary>Runnable reference schema and tests</summary>

```python
# runnable
import sqlite3

SCHEMA = """
CREATE TABLE company (
    company_id   INTEGER PRIMARY KEY,          -- internal, never reused
    legal_name   TEXT NOT NULL
);

-- SCD type 2: one row per (identifier, validity interval). Half-open [valid_from, valid_to).
CREATE TABLE identifier_map (
    scheme       TEXT NOT NULL CHECK (scheme IN ('TICKER', 'ISIN', 'VENDOR_A')),
    value        TEXT NOT NULL,
    company_id   INTEGER NOT NULL REFERENCES company(company_id),
    valid_from   TEXT NOT NULL,
    valid_to     TEXT,                         -- NULL = still current
    CHECK (valid_to IS NULL OR valid_from < valid_to),
    PRIMARY KEY (scheme, value, valid_from)
);

-- An identifier maps to one company at a time, and a company has one value per scheme at a time.
-- PostgreSQL: EXCLUDE USING gist (scheme WITH =, value WITH =,
--             daterange(valid_from, valid_to) WITH &&)   -- needs btree_gist
CREATE TRIGGER identifier_no_overlap BEFORE INSERT ON identifier_map
WHEN EXISTS (
    SELECT 1 FROM identifier_map m
    WHERE m.scheme = NEW.scheme
      AND (m.value = NEW.value OR m.company_id = NEW.company_id)
      AND m.valid_from < COALESCE(NEW.valid_to, '9999-12-31')
      AND NEW.valid_from < COALESCE(m.valid_to, '9999-12-31')
)
BEGIN SELECT RAISE(ABORT, 'overlapping identifier interval'); END;

-- Append-only fact table: one row per vendor revision. Never UPDATE.
CREATE TABLE fundamental_revision (
    company_id    INTEGER NOT NULL REFERENCES company(company_id),
    metric        TEXT NOT NULL,
    fiscal_period TEXT NOT NULL,               -- e.g. '2025Q1'
    vendor        TEXT NOT NULL,
    revision      INTEGER NOT NULL CHECK (revision >= 1),
    available_at  TEXT NOT NULL,               -- UTC, when we could first serve it
    value         NUMERIC,                     -- NULL only with is_cancel = 1
    is_cancel     INTEGER NOT NULL DEFAULT 0 CHECK (is_cancel IN (0, 1)),
    raw_object_id TEXT NOT NULL,               -- lineage back to the raw file
    CHECK ((is_cancel = 1) = (value IS NULL)),
    PRIMARY KEY (company_id, metric, fiscal_period, vendor, revision)
);
CREATE INDEX fundamental_pit ON fundamental_revision
    (company_id, metric, fiscal_period, vendor, available_at);
"""

# Resolve a ticker on a date, then read what was known at a cutoff.
PIT_QUERY = """
WITH target AS (
    SELECT company_id FROM identifier_map
    WHERE scheme = 'TICKER' AND value = :ticker
      AND valid_from <= :as_of_date AND (valid_to IS NULL OR :as_of_date < valid_to)
), eligible AS (
    SELECT r.*, ROW_NUMBER() OVER (
        PARTITION BY r.company_id, r.metric, r.fiscal_period, r.vendor
        ORDER BY r.revision DESC
    ) AS choice
    FROM fundamental_revision r JOIN target USING (company_id)
    WHERE r.metric = :metric AND r.fiscal_period = :period AND r.vendor = :vendor
      AND r.available_at <= :cutoff
)
SELECT company_id, value FROM eligible WHERE choice = 1 AND is_cancel = 0
"""

db = sqlite3.connect(":memory:")
db.executescript(SCHEMA)
db.executemany("INSERT INTO company VALUES (?, ?)", [(1, "Old Co"), (2, "New Co")])
# Ticker 'ABC' is recycled: company 1 until 2024-01-01, company 2 from 2024-06-01.
db.executemany("INSERT INTO identifier_map VALUES (?, ?, ?, ?, ?)", [
    ("TICKER", "ABC", 1, "2015-01-01", "2024-01-01"),
    ("TICKER", "ABC", 2, "2024-06-01", None),
    ("TICKER", "XYZ", 1, "2024-01-01", None),     # company 1 renamed its ticker
])
db.executemany(
    "INSERT INTO fundamental_revision VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", [
        (1, "eps", "2023Q4", "A", 1, "2024-02-01T08:00Z", 1.20, 0, "raw-1"),
        (1, "eps", "2023Q4", "A", 2, "2024-03-10T08:00Z", 0.90, 0, "raw-2"),
        (2, "eps", "2024Q2", "A", 1, "2024-08-01T08:00Z", 0.50, 0, "raw-3"),
        (2, "eps", "2024Q2", "A", 2, "2024-08-05T08:00Z", None, 1, "raw-4"),  # vendor cancel
    ])

def pit(ticker, as_of_date, period, cutoff):
    return db.execute(PIT_QUERY, dict(ticker=ticker, as_of_date=as_of_date, metric="eps",
                                      period=period, vendor="A", cutoff=cutoff)).fetchall()

# Same ticker, different company depending on the date: no lookahead through identity.
assert pit("ABC", "2023-12-31", "2023Q4", "2024-02-15T00:00Z") == [(1, 1.20)]
assert pit("ABC", "2023-12-31", "2023Q4", "2024-04-01T00:00Z") == [(1, 0.90)]
assert pit("XYZ", "2024-02-01", "2023Q4", "2024-04-01T00:00Z") == [(1, 0.90)]
assert pit("ABC", "2024-03-01", "2023Q4", "2024-04-01T00:00Z") == []      # gap: ticker unused
# A cancel hides the value only for cutoffs after it was available.
assert pit("ABC", "2024-07-01", "2024Q2", "2024-08-02T00:00Z") == [(2, 0.50)]
assert pit("ABC", "2024-07-01", "2024Q2", "2024-08-06T00:00Z") == []

# The database, not the loader, rejects the classic corruptions.
for bad_sql, row in [
    ("INSERT INTO identifier_map VALUES (?, ?, ?, ?, ?)",
     ("TICKER", "ABC", 2, "2023-06-01", "2024-02-01")),           # ticker overlap
    ("INSERT INTO identifier_map VALUES (?, ?, ?, ?, ?)",
     ("TICKER", "QQQ", 1, "2024-05-01", None)),                   # company has two tickers
    ("INSERT INTO fundamental_revision VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
     (1, "eps", "2023Q4", "A", 2, "2024-04-01T08:00Z", 0.95, 0, "raw-5")),  # revision reused
    ("INSERT INTO fundamental_revision VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
     (1, "eps", "2024Q1", "A", 1, "2024-05-01T08:00Z", None, 0, "raw-6")),  # NULL without cancel
]:
    try:
        db.execute(bad_sql, row)
    except sqlite3.IntegrityError:
        pass
    else:
        raise AssertionError(f"accepted corrupt row {row}")
```

</details>

**Limits of the reference:** it models one value per period. Values that change *within* a period (index membership, sector) need valid-time intervals on the fact itself; see [Week 3, two useful representations](week-03-ingestion-correctness.md#two-useful-representations).

### Variations (do these without the reference)

1. Add index membership (S&P 500 constituents over time) so a backtest's universe on date *d* excludes companies that joined later. Which table, which key, which constraint?
2. A vendor restates five years of history in one file. What does the write path do, how long does publication take, and what do researchers see during it?
3. Model corporate actions (splits) so that both raw and adjusted prices are reproducible at any cutoff.

## 2. API design with versioning

**Prompt:**

> Design the API that researchers' notebooks and batch jobs use to fetch datasets from the platform: discover datasets, read their schema and versions, fetch time-series slices (some requests cover 100M+ rows), and request point-in-time views. Several hundred clients, some of them long-lived jobs you cannot redeploy.

### What the interviewer listens for

1. **Resources and lifetimes**, not a list of endpoints: dataset, release (immutable), schema version, query/export job.
2. **Reproducibility in the contract:** every read names a release, explicitly or through a cursor. "Latest" resolves to a release ID in the response so the client can pin it.
3. **Large results:** synchronous pages for small reads; an asynchronous export job that writes Parquet/Arrow to object storage for bulk; a streaming protocol (gRPC server streaming or Arrow Flight) for high-throughput clients. JSON over 100M rows is a red flag.
4. **Pagination that survives concurrent writes:** keyset cursors with a total order, bound to the release and filters, signed so clients cannot forge them. Offset pagination skips or duplicates rows when data changes.
5. **Versioning and evolution:** which changes are compatible, how breaking changes ship, and how long old versions live.
6. **Errors, limits and idempotency:** a consistent error body, per-client quotas, `Retry-After`, idempotency keys on job creation.

### Rubric

| Area | Weak | Strong |
|---|---|---|
| Resource model | `GET /getData?ticker=` | `/datasets/{id}`, `/datasets/{id}/releases/{release_id}`, `/datasets/{id}/releases/{release_id}/rows`, `POST /exports` returning `202` and an export resource |
| Consistency | Reads whatever is current | Response carries `release_id`; cursors pin it; old releases stay readable for a stated retention |
| Pagination | `?page=7&size=100` | Keyset over `(event_time, source_event_id)`; opaque, signed cursor that encodes release, filters, last key |
| Bulk | Bigger page size | Async export to Parquet with a manifest and checksums; or gRPC/Flight streaming with backpressure |
| Versioning | "We'll add v2 later" | Additive changes only within a major version; breaking changes get a new major version (URL or media type); deprecation headers, usage metrics per client, a sunset date |
| gRPC | Not considered | Protobuf evolution rules: never reuse or renumber fields, `reserved` removed numbers and names, add fields as optional; server streaming for large reads; deadlines on every call |
| Errors | Free-text 500s | RFC 9457 problem details (`type`, `title`, `status`, `detail`), stable error codes, `429` with `Retry-After`, `409` on idempotency-key payload mismatch |
| Security | Login only | Entitlement checked per dataset and vendor on every page, not just on the first request; cursors are not credentials |

### Reference answer (sketch)

```text
GET  /v1/datasets                                   list, filtered by entitlement
GET  /v1/datasets/{id}                              metadata, current release_id, schema_version
GET  /v1/datasets/{id}/releases                     immutable releases with created_at, row counts, checksums
GET  /v1/datasets/{id}/releases/{rid}/rows?from=&to=&instrument=&limit=&cursor=
     -> {release_id, items[], next_cursor}           small reads, keyset paged, limit <= 1000
POST /v1/exports   Idempotency-Key: ...              {dataset, release_id | "latest", filters, as_of, format: parquet}
     -> 202 {export_id, status_url}
GET  /v1/exports/{export_id}                        status; when done: manifest of object URLs + checksums
rpc  StreamRows(StreamRowsRequest) returns (stream RowBatch)   gRPC for high-throughput clients, Arrow IPC payloads
```

- **Versioning policy (write it down):** within `v1`, only additive changes: new endpoints, new optional fields, new enum values that clients must tolerate. Removing or renaming a field, changing a type or a default, or tightening validation is breaking and needs `v2`. Run `v1` and `v2` side by side, emit `Deprecation` and `Sunset` headers, and track calls per client so you know who to chase before the sunset.
- **Data schema evolution is a separate axis:** a dataset's schema version can change without changing the API version, if the API returns the schema with the data and clients read by column name.
- **Why exports are jobs:** a 100M-row request outlives an HTTP timeout, a pod restart and a client's patience. A job resource can be retried, cancelled, deduplicated by idempotency key, and audited.

<details><summary>Runnable reference: signed keyset cursor pinned to a release</summary>

```python
# runnable
import base64
import hashlib
import hmac
import json
from dataclasses import dataclass

SECRET = b"rotate-me"          # in production: from a secret store, with key IDs for rotation


class BadCursor(ValueError):
    pass


def encode_cursor(release_id: str, filters: dict, last_key: list) -> str:
    body = json.dumps({"r": release_id, "f": filters, "k": last_key},
                      sort_keys=True, separators=(",", ":")).encode()
    tag = hmac.new(SECRET, body, hashlib.sha256).digest()[:16]
    return base64.urlsafe_b64encode(tag + body).decode().rstrip("=")


def decode_cursor(cursor: str, filters: dict) -> tuple[str, list]:
    try:
        raw = base64.urlsafe_b64decode(cursor + "=" * (-len(cursor) % 4))
    except ValueError as exc:
        raise BadCursor("malformed cursor") from exc
    tag, body = raw[:16], raw[16:]
    if not hmac.compare_digest(tag, hmac.new(SECRET, body, hashlib.sha256).digest()[:16]):
        raise BadCursor("cursor signature mismatch")
    data = json.loads(body)
    if data["f"] != filters:                    # cursor reused with different filters
        raise BadCursor("cursor does not match the request filters")
    return data["r"], data["k"]


@dataclass(frozen=True)
class Row:
    event_time: int
    source_event_id: str
    price: int


class Releases:
    """Immutable published releases: a page always reads the release named in its cursor."""
    def __init__(self):
        self._data: dict[str, list[Row]] = {}
        self.latest = None

    def publish(self, release_id: str, rows: list[Row]) -> None:
        self._data[release_id] = sorted(rows, key=lambda r: (r.event_time, r.source_event_id))
        self.latest = release_id

    def rows(self, release_id: str) -> list[Row]:
        return self._data[release_id]


def get_page(store: Releases, filters: dict, limit: int, cursor: str | None = None):
    if not 1 <= limit <= 1000:
        raise ValueError("limit out of range")       # bound the work per request
    if cursor is None:
        release_id, after = store.latest, None
    else:
        release_id, after = decode_cursor(cursor, filters)
    lo, hi = filters["from"], filters["to"]
    page = []
    for row in store.rows(release_id):               # a real service seeks an index here
        key = [row.event_time, row.source_event_id]
        if not lo <= row.event_time < hi or (after is not None and key <= after):
            continue
        page.append(row)
        if len(page) == limit:
            break
    next_cursor = None
    if len(page) == limit:
        last = page[-1]
        next_cursor = encode_cursor(release_id, filters, [last.event_time, last.source_event_id])
    return {"release_id": release_id, "items": page, "next_cursor": next_cursor}


store = Releases()
# Several rows share a timestamp: the tie-breaker makes the order total.
store.publish("r1", [Row(t // 3, f"e{t:03}", 100 + t) for t in range(30)])
filters = {"from": 2, "to": 8}

seen, cursor = [], None
while True:
    page = get_page(store, filters, limit=4, cursor=cursor)
    seen.extend(page["items"])
    if cursor is None:
        # A new release lands mid-pagination; the client must not see a mix.
        store.publish("r2", [Row(t // 3, f"e{t:03}", 999) for t in range(30)])
    cursor = page["next_cursor"]
    if cursor is None:
        break

expected = [r for r in store.rows("r1") if 2 <= r.event_time < 8]
assert seen == expected, "pages skipped or duplicated rows"
assert all(r.price != 999 for r in seen), "pagination mixed two releases"

c = get_page(store, filters, limit=2)["next_cursor"]
for tampered, request_filters in [
    (c[:-2] + ("AA" if c[-2:] != "AA" else "BB"), filters),   # edited bytes
    (c, {"from": 0, "to": 8}),                               # different filters
    ("not-a-cursor!", filters),
]:
    try:
        get_page(store, request_filters, limit=2, cursor=tampered)
    except BadCursor:
        pass
    else:
        raise AssertionError("accepted a bad cursor")
```

</details>

### Variations

1. A researcher's job paginates for 6 hours; you garbage-collect releases after 2 hours. What does the API return, and what should the policy be?
2. A field `price` was a float; the vendor now sends decimals with 10 digits of precision. How do you ship that without breaking 300 clients?
3. Write the protobuf for `StreamRowsRequest` and show which change in six months would be safe and which would break.

## 3. Incident root cause from evidence

**Prompt:** the interviewer plays the on-call channel. Read the exhibit, then talk through what you do, minute by minute. Stop at each "→" and decide your next step before reading on.

### Exhibit

```text
Thu 09:10  Researcher: "Daily returns for the EU price dataset are exactly 0.0 for every name
           yesterday. My signal blew up overnight. Is the data broken?"
Thu 09:12  Dashboard: ingest_eu_prices DAG green for every run this week.
           Freshness panel: "last successful run 2026-11-05 02:14 UTC" (green, SLO 6h).
           Row count panel: 48,210 rows on Nov 3, 48,210 rows on Nov 4.
Thu 09:15  Task log, run for logical date 2026-11-04:
           INFO  looking for s3://vendor-eu/prices_2026-11-04.csv
           WARN  file not found; falling back to latest file matching prices_????-??-??.csv
           INFO  loaded s3://vendor-eu/prices_2026-11-03.csv (48,210 rows, sha256=9f2c...)
           INFO  upsert complete; published release eu_prices/2026-11-04.1
Thu 09:16  Vendor bucket listing: prices_2026-11-02.csv, prices_2026-11-03.csv, prices_20261104.csv
Thu 09:18  git log: "Fall back to latest file when vendor is late (stop paging on-call)" — 3 weeks ago
```

### What the interviewer listens for

1. **Mitigate and communicate first** (first 10 minutes): who is affected, stop the bleeding, tell people. Not "let me read the code".
2. **A timeline and a comparison:** what changed between the last good day and the first bad day (file name format, the fallback commit, nothing in the code that day).
3. **Recognizing that every green signal measured the process, not the content:** the DAG succeeded, freshness tracked task completion time, row counts matched because it was *the same file*.
4. **Root cause stated as a chain**, not a single culprit: vendor renamed files → exact-name lookup missed → fallback (added to reduce paging) silently loaded the previous day's file → upsert republished yesterday's prices under today's date → returns of 0.0 → no content check blocked publication.
5. **Fixes at several layers** with owners, and a blameless postmortem that addresses why a loud failure was turned into silent wrong data.

### Rubric

| Area | Weak | Strong |
|---|---|---|
| First moves | Opens the code | Declares an incident, pauses downstream publication or flags the affected releases, posts a status update with what is known and the next update time |
| Blast radius | "One dataset" | Which releases (Nov 4, and tonight's Nov 5 run, which will take the same path), which downstream datasets and signals consumed them, which researchers or jobs read them |
| Diagnosis | Guesses | Uses the log, the bucket listing and the commit; confirms with the checksum: Nov 4's input hash equals Nov 3's |
| Root cause | "The vendor changed the file name" | The chain above, including the fallback and the missing content gate |
| Repair | "Rerun the DAG" | Re-ingest the correct file into a new release (`2026-11-04.2`), keep the bad releases for audit and mark them superseded, notify consumers, rerun affected downstream jobs |
| Prevention | "Add monitoring" | Remove the silent fallback (fail loudly, page with context); publication gate on content date, duplicate checksum, and volume band; freshness measured on `max(session_date)` in the published data; a vendor file contract with an alert on unknown file names |
| Postmortem | Names the person who added the fallback | Blameless: the fallback was a reasonable response to noisy paging; the action items fix paging noise *and* the silent failure mode |

### Reference answer

**0–10 minutes:** acknowledge in the channel; declare an incident with an incident lead if you are not one; mark `eu_prices/2026-11-04.1` as suspect in the catalog so new reads fail or warn; pause tonight's ingestion run and the downstream signal-generation runs that consume the release; post: "EU prices for Nov 4 appear to be a copy of Nov 3. Downstream jobs paused. Next update 09:45."

**10–30 minutes:** confirm the hypothesis cheaply: checksums of the Nov 3 and Nov 4 inputs are identical; the bucket shows a new naming format starting Nov 4; the fallback commit explains why nothing failed. Look forward too: tonight's Nov 5 run will miss `prices_2026-11-05.csv`, fall back to `prices_2026-11-03.csv` again, and publish a second bad release unless you pause or fix it first.

**Repair:** fix the lookup to accept the new name (and only the documented names), reprocess Nov 4 into a new release (`2026-11-04.2`), let the Nov 5 run proceed only after the fix, run the publication gate, republish, notify researchers with the list of affected releases and the corrected release IDs, and rerun downstream jobs from the corrected releases.

**Postmortem action items (each with an owner and a date):**

1. Remove the "latest file" fallback. A late vendor file must page (with the vendor contact in the alert), or wait and retry until a deadline, never silently substitute.
2. Add a content-based publication gate (below): the content's session date equals the run's logical date, the input checksum differs from the previous run's, and row counts sit in an expected band.
3. Measure freshness as `max(session_date)` of the published release against the expected trading calendar, not as task end time.
4. Agree a file-naming and schema contract with the vendor, and alert on any unrecognized object in the bucket.
5. Reduce the paging noise that motivated the fallback (for example, a grace period before paging on a late file), so the fix does not get reverted in three weeks.

<details><summary>Runnable reference: content-based publication gate</summary>

```python
# runnable
from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class Batch:
    logical_date: date          # the session this run is supposed to cover
    file_name: str
    sha256: str
    row_count: int
    max_session_date: date      # read from the content, not from the file name


def publication_gate(batch: Batch, previous: Batch | None, expected_rows: tuple[int, int]) -> list[str]:
    """Return blocking reasons; an empty list means the batch may be published.

    Each check looks at the *content*, because task success, file existence and
    row counts were all green during the incident."""
    reasons = []
    if batch.max_session_date != batch.logical_date:
        reasons.append(f"content covers {batch.max_session_date}, run covers {batch.logical_date}")
    if previous is not None and batch.sha256 == previous.sha256:
        reasons.append(f"identical to the {previous.logical_date} input ({batch.file_name})")
    lo, hi = expected_rows
    if not lo <= batch.row_count <= hi:
        reasons.append(f"row count {batch.row_count} outside [{lo}, {hi}]")
    return reasons


nov3 = Batch(date(2026, 11, 3), "prices_2026-11-03.csv", "9f2c", 48_210, date(2026, 11, 3))
# The incident: the vendor renamed its files, the exact-name lookup missed, and a
# "use the latest file" fallback silently reloaded the previous day's file.
nov4 = Batch(date(2026, 11, 4), "prices_2026-11-03.csv", "9f2c", 48_210, date(2026, 11, 3))
fixed = Batch(date(2026, 11, 4), "prices_20261104.csv", "a71e", 48_377, date(2026, 11, 4))

assert publication_gate(nov3, None, (40_000, 60_000)) == []
blocked = publication_gate(nov4, nov3, (40_000, 60_000))
assert len(blocked) == 2 and "identical" in blocked[1], blocked
assert publication_gate(fixed, nov3, (40_000, 60_000)) == []
# A half-delivered file passes the date and checksum checks but not the volume band.
partial = Batch(date(2026, 11, 4), "prices_20261104.csv", "b002", 19_004, date(2026, 11, 4))
assert publication_gate(partial, nov3, (40_000, 60_000)) == ["row count 19004 outside [40000, 60000]"]
```

</details>

**Say this in the interview:** "Everything that was green measured whether the process ran. Nothing measured whether the data was right. The fallback turned a loud failure into silent wrong data, so the fix is to make that failure loud again and add a gate that checks the content."

To practise the hands-on version (running code, measurements, a fix that must pass checks), use the [debugging labs](debugging-labs/README.md).

### Variations

1. Same symptoms, but checksums differ and the row count dropped 40%: the vendor sent a partial file. What changes in your response and in the gate?
2. The data is correct, but one researcher's backtest results changed overnight with no code change. Where do you look? (Hint: which release did each run read?)
3. A Kafka consumer group's lag grows steadily every afternoon and recovers overnight. Walk through your hypotheses and the one measurement that distinguishes each.

## 4. Ambiguous requirements to a delivery plan

**Prompt:**

> The head of research says: "It takes far too long to get a new vendor dataset into researchers' hands. Fix it." You lead a team of four engineers. You have 30 minutes to tell me what you would do in the next quarter.

### What the interviewer listens for

1. **Clarifying questions that produce a baseline:** how long is "too long" today, measured from what to what; how many datasets per quarter; which ones are urgent.
2. **Finding where the time goes** before proposing a solution. Typical answer: most of the elapsed time is waiting (legal and licensing, vendor credentials, entitlement setup, a queue for one overloaded engineer), not coding.
3. **A success metric and a target:** for example, median time from signed contract to first queryable release, from 6 weeks to 2 weeks, with the 90th percentile tracked too.
4. **Thin slices with exit criteria**, ordered by impact on the metric, not a grand platform.
5. **Explicit non-goals and risks**, and how stakeholders hear about progress.
6. **Leadership:** how the work is split across four people, what you do yourself, and what you will say no to.

### Rubric

| Area | Weak | Strong |
|---|---|---|
| Start | "We'll build a self-service ingestion platform" | "Before choosing anything, I'd measure the last 10 onboardings stage by stage" |
| Metric | None, or "faster" | Median and p90 contract-to-first-release time, plus a quality guard (no increase in data incidents) |
| Plan | One big project with a date | Three slices of two to five weeks, each shippable and each moving the metric |
| Trade-offs | Not discussed | What is deliberately not automated yet, and why |
| Stakeholders | Not mentioned | Research sponsor, legal and compliance, vendor management, on-call; a fortnightly update with the metric |
| Team | "We'll all work on it" | Owners per slice, one person protected for operations, pairing to remove a single point of knowledge |

### Reference answer: one-page plan

```text
Problem    Median 6 weeks from signed vendor contract to first queryable release (last 10 datasets;
           to be confirmed in week 1). Researchers say this delays research.
Goal       Median <= 2 weeks, p90 <= 4 weeks by end of quarter, with no increase in data incidents.
Non-goals  A general self-service UI; onboarding streaming datasets; vendor contract negotiation.

Week 1     Measure. Reconstruct the last 10 onboardings stage by stage from tickets and commits:
           contract -> credentials -> sample file -> schema mapping -> pipeline -> validation ->
           entitlements -> release. Hypothesis to test: most time is waiting, not engineering.
Slice 1    (weeks 2-4) Remove waiting. A checklist and intake form started at contract signature;
           credentials and entitlement requests run in parallel with engineering, not after it.
           Exit: the next two onboardings show the waiting stages overlapping.
Slice 2    (weeks 4-8) Template the common path. A declarative dataset spec (schema, keys, time columns,
           calendar, quality rules) generates the standard pipeline, gates and catalog entry.
           Exit: one new CSV/Parquet dataset onboarded from a spec in <= 3 engineer-days.
Slice 3    (weeks 8-12) Early researcher access. Publish a clearly labelled "preview" release from the
           sample file within days, with point-in-time guarantees stated as not yet established.
           Exit: a researcher runs a first query within 1 week of contract signature.

Risks      Datasets that don't fit the template (keep a manual path; don't force them through).
           Preview data mistaken for production (separate namespace and entitlement, banner in metadata).
           The team's operations load (one engineer per sprint stays on operations, rotating).
Team       Slice 1: me + one engineer (mostly process and stakeholders). Slice 2: two engineers, with
           pairing so two people know the generator. Slice 3: one engineer, starting once slice 2's spec is stable.
Reporting  Fortnightly note to the research sponsor: metric, slices shipped, the next decision needed.
```

**Say this in the interview:** "I wouldn't commit to a solution in this meeting. I'd commit to a number: in one week I'll know where the six weeks go, and I'll come back with a plan against a target. My guess is that most of the time is waiting, which is cheaper to fix than code."

### Variations

1. The same head of research wants a date for "the platform" in this meeting. What do you say?
2. Halfway through the quarter, measurement shows the slowest stage is legal review, which you don't control. What changes?
3. A senior engineer on your team strongly prefers to build the general self-service UI first. How do you handle the disagreement?
