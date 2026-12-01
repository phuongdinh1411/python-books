# Sources, Method, and Technical Qualifications

[Guide index](README.md)

## Method and scope

The starting outline was the user's local `worldquant_senior_lead_swe_roadmap.md`. The six weekly guides expand its subjects using technical explanations, explicit design assumptions, and primary documentation.

Selected official documentation was retrieved and inspected for the consequential platform claims listed below. This is **targeted source checking**, not exhaustive verification of every sentence, API/version combination, interview expectation, or deployment configuration. Additional links in the chapters are recommended primary references; not every linked document was retrieved in this pass.

Source extracts are temporary local research artifacts under `/tmp/worldquant-prep-sources/`, not committed vendor/book material. An agent-delegation capability was not available; the source checks were performed directly rather than by a background research agent.

The guide does not establish WorldQuant's technology stack, actual data scale, interview rounds, or hiring requirements. Confirm those from the role description and recruiter. No proprietary architecture or licensed market data is included.

## Cross-repository merge

The integrated curriculum also draws on these existing preparation materials in `cses_analyses`:

- [`worldquant_study_plan.md`](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/worldquant_study_plan.md): eight-week foundation schedule, backend/SQL/orchestration notes, DSA and design resource map.
- [`worldquant_senior_swe_prep.md`](https://github.com/phuongdinh1411/cses-analyses/blob/main/worldquant/worldquant_senior_swe_prep.md): checklists, historical November 2025 job-listing notes, archived candidate reports, question bank, and progress tracker.
- [Fourteen problem analyses](https://github.com/phuongdinh1411/cses-analyses/tree/main/worldquant): inspected for contracts, invariants, filenames, and permalinks; linked rather than copied.
- [`hedge_fund_swe_interviews.md`](https://github.com/phuongdinh1411/cses-analyses/blob/main/quick_reference/hedge_fund_swe_interviews.md) and [`study_guide.md`](https://github.com/phuongdinh1411/cses-analyses/blob/main/quick_reference/study_guide.md): optional interview context and long-term DSA reference.

The merge reconciles six- and eight-week routes and workload budgets, preserves the CSES research/question bank and problem implementations, adds backend and numerical-contract explanations here, and updates the companion schedule/checklists. The downloaded source roadmap remains unchanged.

**Evidence boundary:** the old job-listing quotations, compensation notes, and candidate reports were not re-fetched or authenticated during this merge. They remain historical notes, not independently verified current facts. The question bank is practice material, not a guaranteed interview script. Additional primary links in the foundation chapter are reading recommendations; do not count them among the retrieved sources below. CSES implementations are outside this repository's executable-example harness.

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
| [Flink event time](https://nightlies.apache.org/flink/flink-docs-stable/docs/concepts/time/) | Event versus processing time; watermarks signal progress; late events can still occur; multi-input watermark coordination | Weeks 3 and 5 stream correctness |
| [Kubernetes container resources](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/) | Requests influence placement, CPU limits throttle, memory enforcement can cause reactive OOM kills | Week 4 isolation |
| [Ray memory management](https://docs.ray.io/en/latest/ray-core/scheduling/memory-management.html) | Worker heap versus object-store memory; shared object references; logical memory requests are not hard limits | Week 4 scheduling versus enforcement |
| [Amazon S3 overview/consistency](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel) | Strong consistency for object operations within S3; scope must not be confused with application-level table/region transactions | Week 4 replication |
| [Google SRE incident response](https://sre.google/workbook/incident-response/) | Incident commander, operations lead, communications lead; coordinated response and periodic communication | Week 6 incident leadership |

The DuckDB `stable` URL redirected to a versioned documentation page during retrieval. The guide uses the stable link for readers and does not require that specific version. All `latest`, `stable`, and unversioned references can evolve; pin documentation/library versions when reproducing a lab.

## Additional primary references by subject

### Storage and table metadata

- [Parquet encodings](https://parquet.apache.org/docs/file-format/data-pages/encodings/)
- [Iceberg table specification](https://iceberg.apache.org/spec/)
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

### Ingestion and distributed operations

- [Kafka design documentation](https://kafka.apache.org/documentation/#design)
- [Kubernetes ResourceQuota](https://kubernetes.io/docs/concepts/policy/resource-quotas/)
- [Kubernetes pod priority/preemption](https://kubernetes.io/docs/concepts/scheduling-eviction/pod-priority-preemption/)
- [Ray task fault tolerance](https://docs.ray.io/en/latest/ray-core/fault_tolerance/tasks.html)
- [Slurm multifactor priority](https://slurm.schedmd.com/priority_multifactor.html)
- [Dask distributed memory management](https://distributed.dask.org/en/stable/worker-memory.html)

## Important qualifications in the expanded roadmap

1. **Six weeks is preparation, not guaranteed mastery.** The supplied schedule has 10 hours of listed activities; daily full coding problems need extra time.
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

The documentation harness executes the ten blocks labeled `# runnable` in isolated Python subprocesses and adds randomized/edge/concurrency checks for the six Week 5 reference solutions. It does not execute third-party SQL, Kubernetes fragments, Iceberg maintenance procedures, or the proposed large-scale labs.

Passing these tests establishes behavior on the tested inputs, not full static-type-checker acceptance, production throughput, distributed correctness, or successful operation under a 2 GiB memory limit. Large-scale lab results must be collected separately with pinned versions and actual workload evidence.

### Merge validation

- The combined Python documentation suite passes **69 tests**: 49 Fluent Python checks and 20 preparation example/algorithm/structure/link/inventory checks.
- Local inspection validates 285 file/permalink/heading references across 15 touched Markdown documents, maps all fourteen CSES analyses, and checks both CSES sidebar labels. Cross-repository GitHub links are checked against local files, not verified as already published remote content.
- The CSES Jekyll build passes using the already installed Ruby 3.4.5/Bundler environment. The system Ruby 2.6 invocation initially failed because it lacked locked Bundler 2.7.1; no dependency files were changed to work around it.
- The CSES React production build passes (`npm run build`). It reports bundle-size/plugin-timing warnings; no bundle optimization or browser-level UI test is claimed.
- Companion-plan/checklist links use relative site routes so they retain the GitHub Pages base path and also resolve in the React frontend. An additional generated-HTML check resolves all 61 internal links in those two pages to built files/anchors while preserving `/cses-analyses/`. Existing problem implementations and unrelated pages are unchanged.

Recheck from `python-books` with `.venv/bin/python -m unittest discover -s tests -v` and `git diff --check`. In `cses_analyses`, run `bundle exec jekyll build` under its compatible Ruby environment, then `cd react-app && npm run build`, and check its diff as well. These are documentation/build checks, not execution of the proposed SQL, backend, statistical, or distributed labs.
