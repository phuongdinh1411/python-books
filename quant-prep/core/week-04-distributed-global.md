# Week 4: distributed research compute and global architecture

[Guide index](guide.md) · [Previous: correctness](week-03-ingestion-correctness.md) · [Next: coding](week-05-coding.md)

**Preparation checkpoint:** use the local pipeline, queue, storage, and observability prompts as [design scaffolds](interview-practice.md#system-design-practice), then add this chapter's version, entitlement, fairness, and failover contracts. The [operational foundation](backend-data-foundations.md#6-linux-observability-and-delivery) connects Linux/CI symptoms to the platform model. This is foundation Week 6 depth.

## In 60 seconds

- **Control plane versus data plane:** the control plane authenticates, resolves releases, applies quotas, schedules, and publishes; the data plane reads, computes, and checkpoints. Pass versioned references, never giant datasets, through the scheduler.
- **A job is not an attempt:** attempts are at-least-once; a fenced, conditional commit lets only one attempt publish. Cancellation is a request, not proof that workers stopped.
- **Scheduling is three decisions:** admission (may this tenant start more?), ordering (who goes next?), placement (where does it fit?). Dominant-resource fairness: 100 of 400 cores and 1,000 of 2,000 GiB is a 50% dominant share, not 25%.
- **Requests place, limits enforce:** a Kubernetes CPU limit throttles and a memory limit OOM-kills. Memory request below limit makes a pod Burstable, and an early eviction candidate under node pressure once it uses more than its request; request equal to limit makes it Guaranteed. A Ray `memory=` request is admission accounting, not a cap; hard isolation needs per-job containers or pods.
- **Cache keys carry version and entitlement:** immutable history is never invalidated in place; a correction gets a new key. Use single-flight for concurrent misses.
- **Bandwidth math:** 200 jobs × 100 MB/s = 20 GB/s; an 80% byte hit rate still leaves 4 GB/s, and a synchronized cold start needs the full 20 GB/s.
- **Multi-region order:** copy the data, verify it, and only then publish the catalog reference. Keep one fenced write authority per dataset; define RPO/RTO and test failback.

**Do not confuse**

| Pair | Difference |
|---|---|
| Kubernetes request vs limit | Placement input vs enforced ceiling (CPU throttling, memory OOM kill) |
| Ray `memory=` vs container memory limit | Logical admission accounting vs kernel-enforced cgroup limit |
| Same seed vs deterministic output | Fixes random draws vs also requires reduction order, thread count, and library versions |
| S3 strong consistency vs cross-region table consistency | Per-object operations in one service vs multi-object catalog publication across regions |
| RPO vs RTO | How much committed data you may lose vs how long restoring service may take |

**Priority:** Must: Sections 1, 2, 3, 4, 7 · Should: 5, 6, 8 · Later: operating a real multi-region catalog and spot-capacity economics

> **Say this in the interview:** "I separate admission, ordering, placement, and enforcement. Duplicate attempts are allowed, but a fenced conditional commit means only one result is ever published."

## 1. Separate the control plane and data plane

The **control plane** authenticates users, validates jobs, resolves dataset releases, applies quotas, schedules work, tracks attempts, and publishes results.

The **data plane** reads data, runs simulations, checkpoints state, and writes outputs. It needs efficient access to large immutable inputs and explicit resource/failure boundaries.

Keep large datasets out of scheduler messages. Pass versioned references and slice specifications, not giant serialized Python objects. The control plane should remain responsive when a tenant submits expensive research work.

## 2. Prompt C: multi-tenant backtesting orchestrator

### Requirements to clarify

- 1,000 registered researchers is not necessarily 1,000 concurrent jobs.
- Interactive notebooks, short parameter sweeps, and multi-day jobs need different policies.
- Define CPU/GPU, memory, ephemeral disk, data bandwidth, and job duration distributions.
- Define dataset entitlements, allowed regions, and isolation requirements for submitted code.
- Decide whether simulations are deterministic and whether they have external side effects.
- Define priority classes, queue-time objectives, cost limits, and cancellation behavior.

### Architecture sketch

```text
research API / CLI
  -> identity + entitlement check
  -> validated job specification + resolved dataset release
  -> durable job ledger and tenant queue
  -> admission + placement + task orchestration
  -> isolated workers + local cache
  -> checkpoint store + immutable candidate results
  -> conditional final result publication + lineage
```

A durable job ledger records both the logical job and individual attempts. At-least-once task execution is usually simpler to achieve than "exactly one execution." Make duplicate attempts safe.

### Job identity and lifecycle

```text
SUBMITTED -> VALIDATED -> QUEUED -> RUNNING -> SUCCEEDED
                                    |          |
                                    |          -> FAILED / CANCELLED
                                    -> PREEMPTED -> QUEUED (new attempt)
```

Define which transitions require atomic conditional updates. Cancellation is a request, not proof that every worker has stopped. Fence obsolete attempts so a late worker cannot publish after cancellation or after a newer attempt succeeds.

A job specification should include code/container digest, parameters, input release IDs, random-seed policy, calendar/reference-data versions, resource class, and result schema. An attempt has a separate ID, lease, and checkpoint lineage.

## 3. Scheduling and fairness

### Three different decisions

1. **Admission:** may the tenant start more work within policy?
2. **Ordering:** which eligible queued job goes next?
3. **Placement:** which node can fit resources and data locality?

A FIFO queue is simple but can let one bulk submission delay every interactive user. Strict priority can starve low-priority jobs. Weighted fair-share policies divide capacity according to tenant weights while permitting controlled borrowing when capacity is idle.

For multiple resources, dominant-resource fairness considers each tenant's largest normalized resource share. It is a useful model, not a claim that every scheduler implements it identically. Also account for bandwidth and storage-I/O quotas, which CPU-only scheduling overlooks.

**Example:** on a 400-core / 2,000 GiB cluster, a tenant using 100 cores and 1,000 GiB has shares 25% CPU and 50% memory. Its dominant share is 50%. Allocating solely by CPU understates its footprint.

### Preemption trade-offs

- Preempt only jobs eligible under policy.
- Offer checkpoint/drain time where feasible, but do not depend on it always occurring.
- Compare saved interactive latency with wasted work and checkpoint overhead.
- Add minimum run time/aging or limits on repeated preemption to prevent starvation.
- Separate interactive, batch, and oversized-memory queues when their service needs differ.

Checkpoint frequency is a trade-off between write overhead and recomputation loss. Choose it from failure/interruption rates and measured checkpoint cost, not a universal interval.

### Choose technologies by responsibility

| Technology | Useful responsibility | Qualification |
|---|---|---|
| Kubernetes | Container placement, lifecycle, resource controls | Not by itself a rich fair-share research scheduler |
| Ray | Python tasks/actors, task graph and object movement | Logical resource requests are not hard per-task memory isolation |
| Dask | Partitioned collections and task graphs | Graph size, scheduler overhead, shuffles, and spill need care |
| Slurm | Batch/HPC scheduling and fair-share/accounting | Integration and user experience differ from a Python service |
| Custom service | Job API, policy, lineage, publication | Avoid rebuilding a whole scheduler without a real gap |

These tools can be combined. For example, Kubernetes manages worker containers while an orchestration layer schedules logical tasks. Explain which layer owns each policy and failure.

## 4. Isolating a rogue 500 GB job

Kubernetes **requests** influence placement; **limits** govern resource enforcement. CPU limits throttle. Memory-limit violations can cause reactive OOM termination. Node-level pressure and eviction are separate concerns. [Source: Kubernetes resources](https://kubernetes.io/docs/concepts/configuration/manage-resources-containers/).

Requests and limits together set the pod's **QoS class**, which strongly influences who goes first when a node runs short of memory:

| QoS class | When | Under node memory pressure |
|---|---|---|
| Guaranteed | Every container sets CPU and memory requests equal to limits | Evicted last |
| Burstable | Some request is set, but not all equal to limits | Evicted before Guaranteed once its usage exceeds its request, starting with pods furthest above it |
| BestEffort | No requests or limits | Evicted first |

The kubelet's actual ranking is: whether usage exceeds the request, then pod priority, then usage relative to the request. QoS class is the usual consequence of that ranking, not the rule itself, and a high-priority Burstable pod within its request is not an early candidate.

A pod that requests 8 GiB but may grow to 12 GiB lets the scheduler overcommit the node: good for utilisation, but when several such pods burst together, the kubelet evicts the ones above their request. For an isolated high-memory job, set the memory request equal to the limit so the node really reserves it. [Source: Kubernetes pod QoS](https://kubernetes.io/docs/concepts/workloads/pods/pod-qos/).

A deployment fragment (not a complete manifest):

```yaml
# Configuration sketch: container-level resource policy.
# Requests equal limits: Guaranteed QoS for an isolated heavy job.
resources:
  requests:
    cpu: "4"
    memory: "12Gi"
  limits:
    cpu: "4"
    memory: "12Gi"
```

Use admission policies, ResourceQuota/LimitRange where appropriate, measured request sizing, ephemeral-storage limits, bounded `/dev/shm`, and separate node pools for high-memory jobs. Enforce maximum job resource classes before scheduling. CPU-limit choices have latency trade-offs; do not blindly copy the fragment.

Ray's `memory=` request supports admission accounting; it is not a hard cap on that task's process. If several tenants share one worker/container, a container limit may still allow one task to kill siblings. Choose per-job containers/pods, separate clusters, or another enforceable isolation boundary where needed. Ray's node-level memory monitor does kill retriable workers once node memory crosses a usage threshold, but that is reactive and per node: it protects the node, not a specific tenant's task. [Source: Ray memory management](https://docs.ray.io/en/latest/ray-core/scheduling/memory-management.html).

Resource limits are not a complete security sandbox for arbitrary untrusted code. Use least-privilege service identities, network restrictions, read-only inputs, secret isolation, restricted privileges, and a threat-model-appropriate execution boundary.

## 5. Caching: correctness before hit rate

### Cache tiers

- **Worker process:** hot small metadata or decoded reusable arrays; consumes valuable RAM.
- **Node-local NVMe:** downloaded immutable files/chunks; avoids repeated object-store reads.
- **Shared/distributed tier:** can improve reuse across nodes, at the cost of network/service operations.
- **Authoritative object store:** durable source for committed immutable versions.

Arrow Flight is a transport framework, not an eviction/invalidation algorithm. Alluxio or another cache service still needs ownership, security, capacity planning, and failure behavior.

### Cache keys

```text
(dataset identity, release/snapshot, object version or checksum,
 slice/range, schema/transform version, entitlement scope)
```

A ticker and date are not enough when corrections, schema changes, or tenant access differ. Cache physical files by immutable object identity; cache derived results by all inputs that affect semantics.

### Immutable historical data versus mutable intraday views

- **Pinned immutable historical files:** no content invalidation needed; evict for capacity. A later correction produces a new version/key.
- **Intraday "latest" pointer:** resolve it to a published version, then cache immutable content. Use versioned pointers, notifications, TTL, or explicit staleness rules for pointer refresh.
- **Entitlement changes:** recheck access on hits; keys alone may not satisfy revocation policy. Define whether already-issued jobs can continue reading.

Do not overwrite a historical cache entry in place when a new version is published. A running job should finish against its resolved release unless its contract explicitly says otherwise.

### Eviction and stampede protection

LRU is simple but a one-off huge scan can evict genuinely hot data. Consider admission control, size-aware/cost-aware eviction, protected hot tiers, or scan-resistant policies. Measure byte hit rate, requests saved, cold-miss latency, and per-tenant fairness as well as the object-count hit rate.

Use **single-flight** coordination for concurrent misses on the same key, bounded prefetch, request coalescing, and failure backoff. Do not hold a global cache lock during a remote download. Cross-process single-flight requires an actual coordination mechanism.

## 6. Backpressure and bandwidth budgets

If 200 jobs each read at 100 MB/s, demand is 20 GB/s. If a warm cache absorbs 80% of bytes, source demand is still 4 GB/s; a synchronized cold start can briefly require the full 20 GB/s.

Budget network and source reads per tenant/node/region. Admission based only on CPU can overload S3 request rate, network links, or shared cache servers. Source throttling should reduce work creation rather than fill unbounded download queues.

Batch many tiny file accesses where possible. Large files reduce request count but can increase read amplification for selective queries; return to Week 1's measured layout trade-offs.

## 7. Checkpoints and deterministic publication

A useful checkpoint records:

- Logical job and attempt identity.
- Code/configuration/input-release identity.
- Completed slice/partition IDs and validated output references.
- Simulation state, logical event cursor, and random-generator state where applicable.
- Checkpoint schema/version and integrity checksum.

A seed alone does not guarantee deterministic output. Parallel reduction order, floating-point behavior, native libraries, thread count, dependency versions, and external services can matter. State whether the requirement is bitwise identity or numerical equivalence.

Write immutable candidate output/checkpoint objects first. Then conditionally advance a small checkpoint/result pointer in the durable ledger. A stale or duplicate attempt must not replace the current winner. Object writes and ledger writes need a recovery protocol; neither is a magic distributed transaction. On S3, conditional writes give a compare-and-swap primitive: `If-None-Match: *` creates an object only if it does not exist (first attempt wins), and `If-Match: <etag>` overwrites a pointer only if it is unchanged since you read it. [Source: S3 conditional writes](https://docs.aws.amazon.com/AmazonS3/latest/userguide/conditional-writes.html).

### Runnable: reproducibility identity

This example hashes a constrained JSON job specification; it does not implement a durable checkpoint store or a universally canonical serialization format.

```python
# runnable
import hashlib
import json

def identity(spec: dict[str, object]) -> str:
    encoded = json.dumps(
        spec, sort_keys=True, separators=(",", ":"), allow_nan=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()

spec = {
    "code_digest": "sha256:example",
    "dataset_release": "research-release-17",
    "seed": 42,
    "parameters": {"window": 20, "strategy": "demo"},
}
reordered = dict(reversed(list(spec.items())))
assert identity(spec) == identity(reordered)
assert identity(spec) != identity({**spec, "dataset_release": "research-release-18"})
```

For real specifications, define canonical numeric, timestamp, and Unicode representations. Credentials are not part of the public identity payload. A reproducibility hash is neither an authorization check nor proof that execution was deterministic.

### Spot interruption

Treat interruption notices as an optimization, not a guarantee of a final successful flush. Resume from the last complete durable checkpoint. Use on-demand capacity for critical control-plane components and workloads whose restart cost exceeds expected spot savings. Include wasted compute and recovery time in cost comparisons.

## 8. Prompt D: global multi-region replication

### Define the actual consistency contract

Ask for:

- Regions of capture, processing, and research consumption.
- Freshness SLA by dataset and consumer region.
- RPO: acceptable loss of committed data after a disaster.
- RTO: acceptable time to restore service.
- Whether stale approved reads are allowed during isolation.
- Data residency and vendor redistribution rights.
- Catalog ownership and write-authority boundaries.

Regional object availability is not global dataset publication. Strong consistency for S3 object operations does not create a cross-region multi-object transaction. [Source: S3 consistency model](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html#ConsistencyModel). Cross-region replication is asynchronous and makes no ordering promise across objects; base RPO math on a measured lag or on S3 Replication Time Control, which targets most objects within 15 minutes under an SLA. [Source: S3 Replication Time Control](https://docs.aws.amazon.com/AmazonS3/latest/userguide/replication-time-control.html).

### Replication order: data before visible metadata

```text
source approved release
  -> copy immutable data and required metadata
  -> validate target object existence/checksums/access
  -> publish target-region release mapping/catalog reference
  -> acknowledge regional readiness
```

Publishing a catalog reference first can expose missing files. Also verify location mapping: Iceberg metadata may contain absolute file locations. Copying bytes to another bucket does not automatically make the copied metadata point there. Choose globally reachable source paths, a supported relocation strategy, or region-specific publication metadata.

Retain the ability to identify the original logical release across regional representations. Distinguish source approval time from target-region availability time when point-in-time policy is region-specific.

### Active-passive versus active-active

| Choice | Benefit | Cost / failure concern |
|---|---|---|
| Single write authority + regional readers | Simple conflict model | Remote publication latency; failover authority must be controlled |
| Active-passive catalog | Operationally understandable | Promotion requires fencing old primary and reconciling replication lag |
| Active-active by disjoint dataset ownership | Local ingestion, fewer write conflicts | Cross-dataset releases and ownership changes need coordination |
| Concurrent active-active writes to same table | Lower write-path locality in theory | Conflict resolution, consensus, split brain, and catalog support are hard |

A globally reachable catalog service may itself be a single-authority/consensus system, not unconstrained active-active table editing. Do not propose two independent catalogs accepting overlapping commits and assume object replication will merge their histories.

### Split-brain prevention

Use a durable ownership epoch/lease and fencing enforced by the authoritative commit path, for example a conditional write on the commit pointer that fails unless the writer's epoch is current. If an old primary can still commit with expired authority, a monitoring alarm alone does not prevent split brain.

During a partition, choose whether the affected side stops writes or permits only scoped independent work. This is a per-operation consistency/availability choice, and naming CAP does not make it for you.

### Recovery runbook

1. Identify the last complete approved release in each region.
2. Determine committed-but-not-replicated data and declared RPO exposure.
3. Fence the old writer before promoting a new one.
4. Verify data/metadata and entitlement readiness.
5. Advance write authority and resume idempotent ingestion.
6. Reconcile old attempts and replica lag; do not blindly union conflicting table files.
7. Validate failback and historical release reachability.

Test failover and failback. A backup that has never been restored is weak evidence of recovery capability.

## 9. Cost and operations

Estimate separately: compute hours, wasted/retried work, object requests, storage, cross-region bytes, cache capacity, metadata/coordination services, observability, and staff/on-call effort.

The 8 GB/day is raw; the lake stores it as compressed Parquet, so at the assumed 0.35 compressed/raw ratio each copy is 2.8 GB. Copying to two remote regions transfers about 5.6 GB/day of base data, before retries, revisions, snapshots, and derivatives. Research reads and repeated corrections can dwarf this. Replicate once where possible and cache immutable data locally rather than re-fetching it per job.

Build-versus-buy should consider operational ownership and ecosystem compatibility. Building the job API/policy may be valuable; building a custom distributed scheduler or globally consistent catalog may not be.

## 10. Labs and mock drills

**Compute lab:** simulate queued jobs with declared CPU/memory, two tenant weights, retries, and cancellation. Show that admission limits are preserved and duplicate attempts cannot publish twice. A simulation demonstrates policy, not real cgroup enforcement.

**Cache lab:** use immutable version keys, concurrent identical misses, and a bounded disk budget. Test correction publication, entitlement denial, failed downloads, and a cold-start burst.

**Replication tabletop:** interrupt copying between data and metadata publication. Demonstrate that the target exposes either the old complete release or the new complete release, never a partially readable one.

For each 45-minute design, reserve time for math, isolation, duplicate attempts, checkpointing, catalog authority, and recovery, as well as for choosing technologies.

## 11. Interview questions and answer cues

Answer aloud first, then open the cue.

1. **Why doesn't a Ray memory request isolate a rogue job?**
   <details><summary>Answer cue</summary>

   It is logical admission accounting; use enforceable process/container/security boundaries. Ray's memory monitor kills workers only after the node is already under pressure, so it is a backstop, not isolation.

   </details>

2. **How do you stop noisy neighbors beyond RAM?**
   <details><summary>Answer cue</summary>

   CPU, queue, data bandwidth, I/O, request-rate, cache, and ephemeral-storage controls.

   </details>

3. **How do you invalidate immutable history?**
   <details><summary>Answer cue</summary>

   New release/object keys; old pinned readers remain on old content. Eviction and entitlement revocation are separate.

   </details>

4. **How does a duplicate task avoid duplicate results?**
   <details><summary>Answer cue</summary>

   Immutable attempt outputs and a conditional/fenced logical result commit.

   </details>

5. **What if data replicates but the catalog does not?**
   <details><summary>Answer cue</summary>

   The region can serve its last verified release; reconcile readiness before publication.

   </details>

6. **What if two regions both think they are primary?**
   <details><summary>Answer cue</summary>

   Write authority must be fenced by the commit mechanism; diagnose and reconcile before resuming overlapping writes.

   </details>

## 12. Exit checklist

- [ ] Separate admission, ordering, placement, and enforcement.
- [ ] Explain how one tenant's process and bandwidth are isolated.
- [ ] Design cache keys that include version and authorization semantics.
- [ ] Resume an interrupted job from a complete checkpoint and fence stale attempts.
- [ ] Publish replicated data only after dependencies are readable.
- [ ] Defend RPO/RTO, write ownership, and a tested recovery plan.
