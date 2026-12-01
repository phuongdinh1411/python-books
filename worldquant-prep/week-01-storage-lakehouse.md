# Week 1 — Modern Lakehouse and Time-Series Storage Internals

[Guide index](README.md) · [Next: Python performance](week-02-python-performance.md)

**Merged preparation checkpoint:** pair this chapter with [PostgreSQL/SQL foundations](backend-data-foundations.md#3-postgresql-correctness-before-index-slogans). For the eight-week route, use it in foundation Week 3. The [CSES practice map](quant-research-coding.md#2-all-fourteen-companion-analyses) starts with pair counting and keyed summaries; keep storage benchmarks and coding evidence separate.

## 1. Mental model: three independent layers

Do not use “Parquet,” “Iceberg,” and “DuckDB” interchangeably.

| Layer | Responsibility | Examples |
|---|---|---|
| File format | How bytes encode columns, pages, and statistics | Parquet |
| Table format/catalog | Which files form a committed table version; schema and partition evolution | Iceberg, Delta Lake; a compatible catalog |
| Query engine | Plan scans, filter, join, aggregate, spill, and return results | DuckDB, Spark, Trino, ClickHouse |

Object storage holds files; it does not by itself implement multi-file table transactions. A query engine can read standalone Parquet without a table format, but then someone must define publication, file discovery, concurrent writes, and deletion safety.

**Interview sentence:** “I choose the physical layout from the access patterns, the table format from correctness and maintenance requirements, and the serving engine from latency and concurrency requirements.”

## 2. Parquet: what a reader actually does

### File anatomy

A conventional Parquet file contains data followed by footer metadata and a footer-length marker. A reader can fetch the footer using a range request, discover column locations, then fetch the relevant column chunks. [Source: Parquet file format](https://parquet.apache.org/docs/file-format/).

- **Row group:** a horizontal set of rows. It contains one column chunk for each physical leaf column.
- **Column chunk:** one column's data for that row group, usually split into pages.
- **Data page:** an encoding/compression unit containing values and, for nested/nullable data, level information.
- **Dictionary page:** a dictionary used by dictionary-encoded data pages where applicable.
- **Footer metadata:** schemas, row-group information, column-chunk locations, and available statistics.
- **Page index / Bloom filter:** optional structures that may enable finer pruning. Writer output and reader support must both be checked.

### Four kinds of skipping

1. **Partition pruning:** the table planner excludes entire partitions.
2. **File pruning:** metadata proves that no rows in a file can match.
3. **Row-group pruning:** column statistics exclude row groups.
4. **Page pruning:** a supported page index excludes pages within surviving chunks.

**Projection pushdown** is different: read only requested columns, even in a surviving row group.

For `price >= 100`, a group with trustworthy `max(price) = 99` can be skipped. A group with `min = 50, max = 150` cannot be skipped: the statistics show possible matches, not their locations. Missing or unsuitable statistics require a conservative scan. Nulls, NaNs, truncated string bounds, and physical/logical type semantics complicate comparison.

“Without reading data pages” does not mean “without any I/O.” Footer and manifest reads still happen, and a remote scan may involve many range requests.

### Runnable: conservative pruning decision

This example models one numeric predicate. It is **not** a Parquet reader and excludes null/NaN/type-ordering concerns.

```python
# runnable
from dataclasses import dataclass

@dataclass(frozen=True)
class Bounds:
    minimum: int | None
    maximum: int | None

def may_match_at_least(bounds: Bounds, threshold: int) -> bool:
    # Unknown metadata cannot justify excluding data.
    return bounds.maximum is None or bounds.maximum >= threshold

assert not may_match_at_least(Bounds(10, 99), 100)
assert may_match_at_least(Bounds(50, 150), 100)
assert may_match_at_least(Bounds(None, None), 100)
assert may_match_at_least(Bounds(100, 100), 100)
```

### Encoding versus compression

- **Dictionary encoding:** substitutes repeated values with dictionary indices. Good for vendor IDs or repeated symbols; high-cardinality values can make it ineffective.
- **RLE / bit-packing:** efficiently represents repeated or low-bit-width integers, including dictionary indices and levels.
- **Delta encodings:** can exploit relationships between successive values, depending on type and writer.
- **Compression:** codecs such as Zstandard or Snappy compress the encoded pages. The codec choice trades CPU, size, and reader compatibility.

Do not promise that all timestamps use delta encoding or that all strings use dictionaries. Inspect the actual output. See [Parquet encodings](https://parquet.apache.org/docs/file-format/data-pages/encodings/).

### File size and row-group size are not the same knob

Large files reduce object count and planning/request overhead. Large row groups can improve sequential scanning but weaken skipping granularity and increase working memory. Very small groups introduce metadata and scheduling overhead.

Start with a plausible file-size range, such as 128–512 MiB, as a **benchmark hypothesis**, not a universal recommendation. Record compressed file sizes and uncompressed row-group sizes separately. Optimize for the query mix and writer/reader memory budget.

## 3. Iceberg: snapshots and safe publication

A simplified metadata path is:

```text
catalog table reference
  -> table metadata JSON
  -> selected snapshot
  -> manifest list
  -> manifest files
  -> data/delete files
```

The manifest list describes manifests; manifests contain file entries and partition/column metrics. A snapshot selects a stable set of files. Readers do not define the committed table by blindly listing a directory. See [Iceberg specification](https://iceberg.apache.org/spec/).

### Concurrent writers: optimistic concurrency control

1. Read the current table metadata reference.
2. Write new immutable data and candidate metadata.
3. Validate the operation's assumptions.
4. Attempt the catalog's atomic update of the table reference.
5. If another commit won, refresh and determine whether the operation can safely retry.

An append often can reuse its output files after a conflict. A compaction must verify that the files it replaces are still valid inputs. A conflicting delete/rewrite can invalidate those assumptions. Not every conflict is solved by retrying the same pointer swap forever. [Source: Iceberg reliability](https://iceberg.apache.org/docs/latest/reliability/).

The atomic operation belongs to the catalog/commit implementation; object storage does not provide a general transaction over all table files. Table-level guarantees also do not imply automatic atomic publication across five unrelated tables.

### Hidden partitioning and evolution

Iceberg can define transforms such as `days(event_time)` and `bucket(32, instrument_id)`. Users query logical columns; the planner translates predicates into partition constraints when supported.

Partition evolution permits old files to keep an old partition specification while new files use another. It does **not** physically reorganize all existing data. A rewrite is still needed when the old layout is the problem. See [Iceberg partitioning](https://iceberg.apache.org/docs/latest/partitioning/).

An Iceberg bucket transform has specified hashing semantics. Do not implement it with Python's process-randomized `hash()` and assume compatibility.

### Write-Audit-Publish

A candidate workflow is:

```text
write to isolated candidate branch
  -> validate counts, contracts, distributions, and lineage
  -> approve against a documented policy
  -> publish a compatible candidate to main
```

Iceberg documents branch-based audit workflows, including Spark `spark.wap.branch` and a `fast_forward` procedure. The syntax requires a configured Iceberg catalog and supporting engine; it is not generic SQL. [Source: branching](https://iceberg.apache.org/docs/latest/branching/).

A fast-forward has ancestry requirements. If main advances independently, define retry/revalidation/rebase behavior instead of assuming any candidate can overwrite main. Concurrent candidate branches and multi-table releases need an explicit coordination policy.

### Maintenance lifecycle

| Operation | Purpose | Safety concern |
|---|---|---|
| Data-file compaction | Replace many small files with larger files | Validate rewrite inputs and preserve content |
| Sorted rewrite | Improve clustering and pruning | More CPU/I/O than simple bin packing |
| Manifest rewrite | Improve metadata planning | Different from rewriting data files |
| Snapshot expiration | Retire historical table versions | Can invalidate reproducibility/time travel |
| Orphan-file cleanup | Remove unreferenced abandoned output | Avoid deleting in-progress writes; use safe age thresholds |

Snapshot retention is part of the research contract. Keep required snapshots and their referenced files, not just a snapshot ID in an experiment log.

## 4. Delta Lake: similar goals, different internals

Delta tracks table actions in its transaction log, with checkpoints to make reconstruction efficient. It is not an Iceberg manifest tree. Time travel requires the relevant log history **and** data files. `VACUUM` can remove files needed for old versions. [Source: Delta batch reads and retention](https://docs.delta.io/delta-batch/).

| Question | Iceberg | Delta Lake |
|---|---|---|
| Metadata model | Table metadata, snapshots, manifest lists/manifests | Transaction log and checkpoints |
| Partition model | Hidden transforms and partition-spec evolution | Traditional partition columns; other layout capabilities depend on implementation/version |
| Candidate publication | Branch/WAP support in compatible engines | Do not assume Iceberg branch syntax or identical OSS branch semantics |
| Choosing a format | Interoperability, catalog, engine support, operations | Same criteria; assess features in the actual distribution |

Evaluate row-level changes, schema evolution, catalog compatibility, writer concurrency, and retention using the engines you will operate. “Both are ACID” is not a sufficient decision memo.

## 5. Access patterns: time series versus cross section

Assume two queries:

- **Time series:** one instrument over many years.
- **Cross section:** many instruments for one trading session.

### Layout alternatives

| Layout | Time series | Cross section | Cost/risk |
|---|---|---|---|
| Session date only | Touches many dates; sorting can still prune | Natural session pruning | Simple; potentially broad instrument scans |
| Date + instrument bucket | Fewer files per instrument per date | Reads all buckets for a date | More partitions/files; hot buckets remain possible |
| Coarse date + sort by instrument/time | Good within-file instrument locality | Reads relevant coarse period | Sorting/rewrite cost; trade-off depends on session selectivity |
| Separate serving projection | Can tailor each access path | Can tailor each access path | Duplicate storage, refresh, lineage, and validation |

Do not partition by all 50,000 individual symbols per day without computing file-size implications.

At 100M rows/day × 80 raw bytes = 8 GB/day, 32 buckets average only 250 MB **raw** per day/bucket. At an assumed 0.35 compressed/raw ratio, that is 87.5 MB compressed. Streaming micro-batches can create many much smaller files. A 512 MiB target does not magically merge different partitions into one file.

The average also hides concentration: a few instruments can dominate volume. Measure bucket skew and hot-key behavior.

### Bin packing versus clustering

Bin packing mainly reduces file count. If it preserves broad symbol ranges in every file, a one-symbol query may still scan many groups. Sorting or clustering is a separate optimization. Compare both scanned bytes and maintenance cost.

## 6. ClickHouse and DuckDB

**ClickHouse MergeTree:** inserts create sorted parts, and background merges consolidate parts. The sparse primary index points to granules rather than unique rows. `PRIMARY KEY` does not enforce uniqueness. Partitioning is also a lifecycle-management tool; `ORDER BY` is central to access-path design. [Source: MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree).

A sketch for a serving table, not a full replicated deployment:

```sql
-- SQL sketch: ClickHouse; assumes the referenced columns exist.
ENGINE = MergeTree
PARTITION BY toYYYYMM(session_date)
ORDER BY (instrument_id, event_time, vendor_id)
```

For cross-sectional access, evaluate an alternative projection/order. `ReplacingMergeTree` reconciliation is not equivalent to immediate unique-key enforcement, nor is it a complete bitemporal model.

**DuckDB:** an embedded analytical engine suitable for local/worker-side scans and substantial queries. It supports out-of-core execution for many operators, but complex aggregate states or multiple blocking operators can still cause OOM. It is not automatically a shared multi-tenant serving service. [Source: workload tuning](https://duckdb.org/docs/stable/guides/performance/how_to_tune_workloads.html).

**Object storage + Iceberg:** useful for durable, versioned datasets and multiple engines. Interactive latency depends on planning, file locality, network requests, caching, and concurrency.

A defensible hybrid is an authoritative versioned lake plus a selectively materialized serving layer. Explain replication lag, correction propagation, and how a result identifies its source snapshot.

## 7. Lab: compare layouts, not slogans

### Minimum experiment

1. Start with 100K rows to validate generation and exact results.
2. Scale to 1M, then the roadmap's 10M rows if hardware/time permit.
3. Generate skewed instruments, several sessions, duplicates, and corrections with a fixed seed.
4. Use a configured PyIceberg catalog or a Spark/Iceberg setup that supports the required partition transforms and maintenance operations. Pin versions; engine APIs are not interchangeable.
5. Write two tables with the **same logical rows**: date-only and date-plus-bucket.
6. Keep codec, schema, row-group target, and writer concurrency fixed where possible.
7. Run time-series, cross-section, and broad aggregate queries.
8. Repeat before/after bin packing; separately test sorted rewriting if supported.
9. Compare deterministic row counts/checksums or exact sorted outputs. Duplicate handling must be identical.

Local storage can demonstrate metadata/layout effects. It cannot establish S3 request cost, remote tail latency, or production concurrent-writer throughput.

### Benchmark record

```text
engine/catalog/library versions:
hardware, filesystem, available memory:
seed, rows, symbols, sessions, skew:
partition specification and sort order:
file count, size distribution, row-group distribution:
query SQL and expected result:
cold-ish/warm methodology and cache limitations:
files/groups/bytes actually read, where measurable:
wall-clock p50/p95 across repeated runs:
rewrite duration, bytes rewritten, temporary space:
```

`EXPLAIN` is an estimate/plan, not proof of bytes transferred. Use actual engine scan metrics, filesystem/object-request instrumentation, or supported profiling fields. Do not substitute result size for scanned bytes.

### Failure extension

Run two writers and a compactor concurrently. Record which operations retry, which conflict, and whether a pinned reader remains consistent. Test retention only on disposable data; never run aggressive cleanup against important snapshots.

## 8. Interview questions and answer cues

1. **Why can a date filter still scan lots of data?** Partition granularity, broad file statistics, unsupported predicate translation, and cross-section breadth can all matter.
2. **Why might compaction make a selective query worse?** Larger groups/files can weaken pruning unless clustering is preserved or improved.
3. **What happens after data files are written but before commit?** They are not part of the visible snapshot; retry/cleanup needs an explicit policy.
4. **Why is time travel not sufficient for bitemporal correctness?** A table snapshot is a physical version; economic validity and consumer availability require a semantic model. See Week 3.
5. **Why not simply put all historical data in ClickHouse?** Discuss latency/concurrency, retention cost, ecosystem interoperability, corrections, and maintenance; it may be appropriate, but must be justified.
6. **What changes with 1,000 simultaneous readers?** Admission control, cache misses, network bandwidth, catalog pressure, query budgets, and serving-layer capacity.

## 9. Exit checklist

- [ ] Draw the file-format/table-format/engine boundaries without mixing them.
- [ ] Explain the metadata reads required for pruning.
- [ ] Trace an append/compaction conflict and a safe retry.
- [ ] Distinguish bin packing, sorting, manifest maintenance, and retention.
- [ ] Produce a result-equivalent layout benchmark, or explicitly report why it is unfinished.
- [ ] Defend a serving-engine choice for stated latency and concurrency needs.
