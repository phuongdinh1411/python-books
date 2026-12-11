# Sources, Method, and Technical Qualifications

[Guide index](guide.md)

## Method and scope

The six weekly guides expand a senior/lead Python and data-platform roadmap using technical explanations, explicit design assumptions, and primary documentation. Where the roadmap and other company-specific inputs came from is recorded in the [WorldQuant overlay](../overlays/worldquant/README.md#5-provenance).

Selected official documentation was retrieved and inspected for the consequential platform claims listed below. This is **targeted source checking**, not exhaustive verification of every sentence, API/version combination, interview expectation, or deployment configuration. Additional links in the chapters are recommended primary references; not every linked document was retrieved in this pass. Source extracts were temporary local research artifacts, not committed vendor/book material.

The guide does not establish any company's technology stack, actual data scale, interview rounds, or hiring requirements. Confirm those from the role description and recruiter. No proprietary architecture or licensed market data is included.

## Third-party material

Earlier versions of this folder held full copies of third-party articles and question lists. They were removed: the [Quantt index](quantt-index.md) now only links to the source site, and the two question banks ([coding](quant-coding-interview-questions.md), [Python](python-quant-interview-questions.md)) are original. The [AlgoMonster course folder](../algomonster-quant-course/README.md) restates each problem's contract in condensed form and links to the problem page.

## Hiring-process sources

Company-specific hiring sources (careers pages, candidate reports, aggregations) live with their [overlay](../overlays/README.md); see the [WorldQuant overlay's sources](../overlays/worldquant/README.md#6-sources). They prioritize preparation; they don't define a rubric.

The general system-design, low-level design, behavioural, and short-path pages, and the operating-systems, networking, distributed-systems, and probability sections of the rapid-fire deck, were added after a role-fit review for general senior/lead software-engineering loops. They draw on standard references (listed at the end of each file) and are practice material, not reports of any firm's interview content. Latency and throughput figures are order-of-magnitude estimates.

The 75 core problems are a breadth plan derived from commonly reported formats and interview patterns, not a list of known questions from any firm. The same applies to the [SQL](sql-drills.md), [pandas/NumPy](pandas-numpy-drills.md), [Python craft](python-craft-drills.md), and [code-review](code-review-drills.md) drills: they practise skills a Python data-platform role uses, and each file lists its primary documentation sources at the end.

## Primary sources inspected

| Source | Findings used | Where applied |
|---|---|---|
| [Parquet file format](https://parquet.apache.org/docs/file-format/) | Footer metadata and column-chunk locations; readers discover columns through metadata before reading data | Week 1 file anatomy and read path |
| [Iceberg reliability](https://iceberg.apache.org/docs/latest/reliability/) | Immutable snapshot metadata, atomic table-reference updates, optimistic commit retries, validation of rewrite assumptions | Week 1 concurrent writers and maintenance |
| [Iceberg branching](https://iceberg.apache.org/docs/latest/branching/) | Audit branches, Spark WAP configuration, validation before main fast-forward | Weeks 1 and 3 publication gates |
| [Delta batch reads](https://docs.delta.io/delta-batch/) | Time travel and retention require relevant transaction-log history and data files; VACUUM and log cleanup affect reachability | Week 1 format comparison and retention |
| [ClickHouse MergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree) | Sorted parts and background merges; sparse primary index; primary key does not enforce row uniqueness | Week 1 serving-engine design |
| [DuckDB workload tuning](https://duckdb.org/docs/stable/guides/performance/how_to_tune_workloads.html) | Spill-to-disk support, blocking operators, limitations of complex aggregate states and combined operators | Weeks 1 and 2 out-of-core claims |
| [Arrow columnar format](https://arrow.apache.org/docs/format/Columnar.html) | Typed buffer layouts, locality, relocatable shared-memory representation, separation from mutation coordination | Week 2 zero-copy and ownership |
| [Python free-threading guide](https://docs.python.org/3/howto/free-threading-python.html) | Optional builds from 3.13, build/runtime distinction, unsupported extensions can re-enable GIL, explicit synchronization advice | Week 2 concurrency/version notes |
| [PEP 779](https://peps.python.org/pep-0779/) | Free-threaded build experimental in 3.13 (phase I); officially supported but still optional in 3.14 (phase II); default build unchanged | Week 2 and environment matrix |
| [Iceberg configuration](https://iceberg.apache.org/docs/latest/configuration/#write-properties) | `write.delete.mode`, `write.update.mode`, `write.merge.mode` default to copy-on-write; merge-on-read requires format v2+ | Week 1 row-level corrections |
| [Delta deletion vectors](https://docs.delta.io/latest/delta-deletion-vectors.html) | Soft deletes without rewriting Parquet files from Delta 2.3; operation support varies by version; `REORG ... APPLY (PURGE)` and `VACUUM` needed for physical removal | Week 1 row-level corrections |
| [Flink event time](https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/) | Event versus processing time; watermarks signal progress; late events can still occur; multi-input watermark coordination | Weeks 3 and 5 stream correctness |
| [Kubernetes container resources](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) | Requests influence placement, CPU limits throttle, memory enforcement can cause reactive OOM kills | Week 4 isolation |
| [Ray memory management](https://docs.ray.io/en/latest/ray-core/scheduling/memory-management.html) | Worker heap versus object-store memory; shared object references; logical memory requests are not hard limits | Week 4 scheduling versus enforcement |
| [Amazon S3 overview/consistency](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel) | Strong consistency for object operations within S3; scope must not be confused with application-level table/region transactions | Week 4 replication |
| [Airflow release notes (3.0.0)](https://airflow.apache.org/docs/apache-airflow/stable/release_notes.html) | `catchup_by_default` and `create_cron_data_intervals` default to `False`; bare cron strings use `CronTriggerTimetable`; flipping the setting later skips one run; runs can have `logical_date=None` (AIP-83) | Backend chapter orchestration |
| [SQLAlchemy asyncio](https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html) | Implicit lazy loads are not supported under `AsyncSession`; use eager loading and `expire_on_commit=False` | Backend chapter request lifetimes |
| [Google SRE incident response](https://sre.google/workbook/incident-response/) | Incident commander, operations lead, communications lead; coordinated response and periodic communication | Week 6 incident leadership |

The DuckDB `stable` URL redirected to a versioned documentation page during retrieval. The guide uses the stable link for readers and does not require that specific version. All `latest`, `stable`, and unversioned references can evolve; pin documentation/library versions when reproducing a lab.

## Additional primary references by subject

### Storage and table metadata

- [Parquet encodings](https://parquet.apache.org/docs/file-format/data-pages/encodings/)
- [Iceberg table specification](https://iceberg.apache.org/spec/) (format v3: deletion vectors in Puffin, row lineage, `variant`, default values)
- [Iceberg partitioning](https://iceberg.apache.org/docs/latest/partitioning/)
- [DuckDB ASOF join](https://duckdb.org/docs/stable/guides/sql_features/asof_join.html)

### Python, Arrow, and profiling

- [Arrow Flight](https://arrow.apache.org/docs/format/Flight.html)
- [Arrow C Data Interface](https://arrow.apache.org/docs/format/CDataInterface.html)
- [Python asyncio tasks](https://docs.python.org/3/library/asyncio-task.html)
- [Python asyncio queues](https://docs.python.org/3/library/asyncio-queue.html)
- [Python thread queues](https://docs.python.org/3/library/queue.html)
- [Python shared memory](https://docs.python.org/3/library/multiprocessing.shared_memory.html)
- [Polars streaming](https://docs.pola.rs/user-guide/concepts/streaming/)
- [Memray](https://bloomberg.github.io/memray/)
- [py-spy source and usage](https://github.com/benfred/py-spy)
- [Scalene source and usage](https://github.com/plasma-umass/scalene)
- [PEP 734: multiple interpreters in the stdlib](https://peps.python.org/pep-0734/)
- [PEP 684: a per-interpreter GIL](https://peps.python.org/pep-0684/)

### Ingestion and distributed operations

- [Kafka design documentation](https://kafka.apache.org/documentation/#design) (idempotent producer, transactions, `read_committed`)
- [Kubernetes pod QoS classes](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/)
- [Amazon S3 conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html)
- [Amazon S3 Replication Time Control](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-time-control.html)
- [Kubernetes ResourceQuota](https://kubernetes.io/docs/concepts/policy/resource-quotas/)
- [Kubernetes pod priority/preemption](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)
- [Ray task fault tolerance](https://docs.ray.io/en/latest/ray-core/fault_tolerance/tasks.html)
- [Slurm multifactor priority](https://slurm.schedmd.com/priority_multifactor.html)
- [Dask distributed memory management](https://distributed.dask.org/en/stable/worker-memory.html)

## Important qualifications in the expanded roadmap

1. **Six or eight weeks is preparation, not a guaranteed offer.** The source roadmap's activities total 10 hours a week with 2.5 coding hours; this guide plans 20 hours a week so that timed first-round coding practice fits.
2. **Parquet, table formats, catalogs, and engines are different layers.** Their guarantees should not be combined into one generic “lakehouse” claim.
3. **Iceberg and Delta internals differ.** Hidden transforms and branch WAP syntax must not be assumed identical across formats/distributions.
4. **Pruning requires metadata I/O and supported statistics.** A query result's byte size is not scanned bytes.
5. **Zero-copy is boundary-specific.** Parquet decoding, network transport, casts, rechunking, and derived outputs can allocate/copy.
6. **A lazy/columnar pipeline can still exceed memory.** Bound queues and state, account for native/cgroup memory, and test actual operators.
7. **Receipt time and consumer availability can differ.** Backfills must not fabricate earlier platform knowledge.
8. **A snapshot does not by itself eliminate look-ahead bias.** Temporal facts, universes, reference data, and adjustments need an explicit policy.
9. **Exactly-once claims have a transaction scope.** External sink publication needs a concrete idempotency/coordination protocol.
10. **Logical resource admission is not isolation.** Ray memory requests differ from container-level resource enforcement.
11. **Regional object replication is not catalog consistency.** Publish references only after their dependencies are present and valid; fence write authority.
12. **Algorithm complexity must match implementation.** The lexical DAG heap adds a log factor; the TTL sweep makes writes linear in capacity; lazy sliding-median deletion can retain stale state.

## Validation boundaries

The documentation harness executes the eleven blocks labeled `# runnable` in the weekly guides in isolated Python subprocesses and adds randomized/edge/concurrency checks for the seven Week 5 reference solutions, including a brute-force oracle comparison for the order book. It also runs the hands-on drills:

- the ten craft and code-review reference solutions, the consistent-hashing ring in the general system-design chapter, and the three low-level design references;
- the eight pandas/NumPy solutions, on top of their shared setup;
- the eight SQL drills in SQLite, compared with the expected tables and with independent Python oracles on 100 random datasets;
- a compile check of the four deliberately buggy review snippets.

Planted mistakes (filtering after ranking, `DENSE_RANK` for `RANK`, the default window frame, `<` for `<=` in the as-of join, a missing gap check, `"nearest"` for `"backward"`, a swallowed retry failure, shared descriptor storage, a missing single-flight, and a non-idempotent insert) all make the harness fail. It does not execute PostgreSQL-specific SQL, Kubernetes fragments, Iceberg maintenance procedures, or the proposed large-scale labs.

Passing these tests establishes behavior on the tested inputs, not full static-type-checker acceptance, production throughput, distributed correctness, or successful operation under a 2 GiB memory limit. Large-scale lab results must be collected separately with pinned versions and actual workload evidence.

### Standalone validation

The combined documentation suite contains **98 tests**: 49 Fluent Python checks and 49 preparation checks. The preparation checks are:

- eleven runnable examples and seven extended algorithm checks;
- ten craft and code-review solutions, four system-design and low-level design references, and eight pandas/NumPy solutions;
- two SQL checks, one review-snippet compile check, and six structure/link/inventory/standalone checks. Preparation checks validate local file targets and heading anchors, ensure fourteen complete exercise specifications and mapped links, and reject CSES dependencies in active study material. Historical provenance is permitted only in this source document.

Recheck entirely within `python-books`:

```bash
.venv/bin/python -m unittest discover -s tests -v
git diff --check
```

No CSES checkout, Jekyll build, or React build is needed to study or test this guide. The additional exercise examples and oracle plans are specifications, not an executed statistical test suite. These checks do not run the proposed PostgreSQL, backend, large-scale, or distributed labs.
