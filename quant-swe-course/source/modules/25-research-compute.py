MODULE = {
    "id": "25-research-compute",
    "lede": "Run thousands of research jobs on a shared cluster so each tenant gets a fair share, a crashed job resumes, and every result is published exactly once.",
    "diagram": {
        "alt": "A job lifecycle: submitted, queued, running, then succeeded or failed; running can also go to preempted, which returns to queued as a new attempt.",
        "figcaption": "A job can run more than once, as attempts. Only one attempt may publish its result, so the final step is a conditional write guarded by the attempt number.",
        "spec": {
            "archetype": "branching",
            "title": "One job, many possible attempts",
            "states": [
                {"id": "sub", "label": "Submitted", "col": 0},
                {"id": "q", "label": "Queued", "col": 1, "row": 0},
                {"id": "run", "label": "Running", "col": 2, "row": 0},
                {"id": "pre", "label": "Preempted", "col": 2, "row": 1},
                {"id": "ok", "label": "Succeeded", "col": 3, "row": 0, "terminal": True},
                {"id": "bad", "label": "Failed", "col": 3, "row": 1, "terminal": True},
            ],
            "transitions": [
                {"from": "sub", "to": "q", "label": "validated"},
                {"from": "q", "to": "run", "label": "claim"},
                {"from": "run", "to": "ok", "label": "publish"},
                {"from": "run", "to": "bad", "label": "max tries"},
                {"from": "run", "to": "pre", "label": "evicted"},
                {"from": "pre", "to": "q", "label": "new attempt"},
            ],
            "caption": "Attempts are at-least-once; publication must be exactly once.",
        },
    },
    "example": (
        "Suppose 1,500 researchers share a cluster of 400 cores and 2,000 GB of memory. On Monday morning one researcher submits 20,000 parameter-sweep "
        "jobs at once. With a plain first-in, first-out queue, every other researcher waits behind that sweep for most of the day, even for a two-minute "
        "check. A fair-share scheduler lets the sweep use the idle cluster but keeps a slice free for everyone else's short jobs."
    ),
    "metaphor": (
        "A shared cluster is like a public swimming pool with lanes. If whoever arrives first may book every lane for the day, a club booking 200 swimmers "
        "shuts out everyone else. Fair share keeps lanes open for each group in proportion to its allocation, lets a group borrow empty lanes, and asks "
        "borrowers to step out when the owner arrives."
    ),
    "test": (
        "Change one condition: the cluster runs on cheap cloud machines that can be taken back with two minutes' warning. Predict what happens to a "
        "six-hour job with no checkpoints, and how often you would checkpoint it."
    ),
    "grid": [
        ("How do 1,500 researchers share one cluster without someone waiting all day?",
         ["A single first-in, first-out queue lets one big submission block everyone.",
          "The scheduler must divide capacity by tenant, not by arrival."]),
        ("Decide who may start, who goes next, and where each job fits.",
         ["Admission checks a tenant's quota before a job starts.",
          "Ordering picks the next job; placement finds a machine for it."]),
        ("Jobs, attempts, quotas, leases, checkpoints, and a conditional publish.",
         ["An attempt is one try at running a job, with its own id.",
          "A lease says which worker owns an attempt, until when."]),
        ("A tenant's dominant share is its largest share of any one resource.",
         ["100 of 400 cores is 25%; 1,000 of 2,000 GB is 50%.",
          "So that tenant's dominant share is 50%, its memory share."]),
        ("A worker dies and its job is retried on another machine.",
         ["Both attempts may finish if the first was only slow.",
          "Publishing with attempt number checks lets only one result in."]),
        ("Fairness rules break on jobs that are much bigger than any slice.",
         ["A job needing the whole cluster can wait forever under strict fairness.",
          "Preemption wastes work unless jobs checkpoint often enough."]),
    ],
    "teach_back": (
        "A research cluster is shared by many people, so the scheduler makes three decisions: may this tenant start another job under its quota, which "
        "waiting job goes next, and which machine has room. Fair share looks at each tenant's biggest share of any resource, so a tenant using 25% of the "
        "cores and 50% of the memory counts as using 50%. Jobs run as attempts that can fail or be preempted and retried, which means two attempts can both "
        "finish, so the result is published with a check that only the current attempt wins. Long jobs save checkpoints so a retry resumes instead of "
        "starting over. Fairness gets hard for a job that needs the whole cluster, which may need a reserved window instead."
    ),
    "core": [
        ("Admission, ordering, and placement", """
Keep three decisions apart. Admission asks whether a tenant may start more work, for example "at most 20% of cores while others are waiting". Ordering
picks the next job among those admitted: strict priority starves low-priority work, plain first-in, first-out lets one big submission block everyone, and
weighted fair share divides capacity by tenant weight while letting tenants borrow idle capacity. Placement finds a machine with enough free CPU, memory,
and local data.

For several resources at once, dominant resource fairness compares each tenant's largest share. A tenant using 100 of 400 cores and 1,000 of 2,000 GB of
memory holds 25% of the cores and 50% of the memory, so its dominant share is 50%. Scheduling by cores alone would rank it at 25% and let it squeeze out a
tenant whose jobs need little memory.
"""),
        ("Jobs, attempts, and exactly-once publication", """
Store the logical job and each attempt separately in a durable job table. A worker claims an attempt with an atomic update, for example
<code>UPDATE attempts SET state = 'RUNNING', lease_until = now() + 30s WHERE id = ? AND state = 'QUEUED'</code>, and renews the lease while it runs. If the
lease expires, the scheduler creates a new attempt elsewhere. The old worker may not be dead, only slow, so two attempts can finish.

So publish the result with a conditional write that checks the attempt: <code>UPDATE jobs SET result = ?, state = 'DONE' WHERE id = ? AND current_attempt = ?</code>.
The stale attempt's update matches zero rows, and its output stays in a scratch location that a cleaner removes. Execution is at-least-once; publication is
exactly once. Cancellation works the same way: it marks the job cancelled, and a worker that finishes later finds its publish rejected.
"""),
        ("Isolation, checkpoints, and shared inputs", """
Requests and limits are different things. In Kubernetes, a memory request reserves space for placement, while the limit is enforced by the kernel, which kills
a container that exceeds it. A job with a request of 8 GB and no limit can grow and push its neighbours out of memory. Give heavy research jobs their own
containers with requests equal to limits, so one bad job cannot take others with it.

Long jobs checkpoint: they save their progress, such as completed dates and partial results, every so often. On a retry, the new attempt resumes from the
last checkpoint. Choose the interval from costs: checkpointing a 6-hour backtest every 15 minutes caps the lost work at 15 minutes per interruption. And
cache shared inputs: 2,000 jobs reading the same 20 GB of prices from remote storage is 40 TB of reads, while a node-local cache keyed by dataset version
reads it once per machine.
"""),
    ],
    "small_case": """
Two tenants share 400 cores and 2,000 GB. Tenant A runs jobs that each need 1 core and 10 GB. Tenant B runs jobs that each need 4 cores and 4 GB.

With A running 100 jobs: 100 cores (25%) and 1,000 GB (50%), so A's dominant share is 50%. With B running 30 jobs: 120 cores (30%) and 120 GB (6%), so B's
dominant share is 30%. A dominant-resource scheduler gives the next free slot to B, the tenant with the smaller dominant share, even though B already
holds more cores.

Now a retry. Attempt 1 of a job holds a 30-second lease and pauses for 45 seconds. The scheduler starts attempt 2 on another machine. Both finish. Attempt 2
publishes with <code>current_attempt = 2</code> and succeeds. Attempt 1 tries with <code>current_attempt = 1</code>, matches zero rows, and its output is discarded.
""",
    "campus": (
        "Researchers report that results for some simulations change when they open them a second time. You find two attempts of the same job writing to the "
        "same result path: a worker paused in a long garbage collection, its lease expired, a second attempt ran, and then the first woke up and overwrote the "
        "result with output from older code. Making each attempt write to its own path and publishing with an attempt check ends the flapping results."
    ),
    "boundary": (
        "These designs fit batch research jobs that run for minutes to hours. Interactive notebooks and live trading services need low-latency placement and "
        "separate capacity, because waiting minutes in a fair-share queue is fine for a sweep and unacceptable for a trader's tool."
    ),
    "trap": """
The tempting belief is that a scheduler that retries failed jobs gives you exactly-once results. It is tempting because most of the time a failed worker is
dead, and its retry is the only attempt that finishes.

The scene above shows the exception. A worker that is only paused looks dead from outside, so its lease expires and a second attempt starts, and then both
finish. Without a check at publication, the last writer wins, which can be the older, slower attempt.

The repair is to make each attempt's identity part of the write: separate output paths per attempt, and a conditional publish that only the current attempt
can win. Test it by pausing a worker past its lease in a test cluster and checking that the published result comes from the newest attempt.
""",
    "moves": [
        ("walk-the-crash-windows",
         "Walk every crash window between claim, run, and publish. The window where a paused worker outlives its lease is the one that produced two results, and "
         "the conditional publish closes it."),
        ("put-numbers-on-it",
         "Put numbers on load before drawing boxes. 2,000 jobs reading the same 20 GB is 40 TB of remote reads, which shows the shared-input cache matters more "
         "than the queue's sort order."),
    ],
    "recall": [
        "What are the three scheduling decisions, and what does each one answer?",
        "How is a tenant's dominant share computed, and why use it instead of cores alone?",
        "Why can two attempts of one job both finish, and what stops both from publishing?",
    ],
    "show": (
        "Write a small simulation with two tenants, a cluster of fixed cores and memory, and jobs of different shapes. Implement first-in, first-out and dominant "
        "resource fairness, and compare the longest wait for a short job submitted behind a 1,000-job sweep."
    ),
    "practice": {
        "worked": """
A 6-hour backtest runs on cloud machines that are interrupted on average once every 3 hours. With no checkpoints, each interruption loses the work done so
far, and the job may never finish. With a checkpoint every 15 minutes that takes 30 seconds to write, each interruption loses at most 15 minutes, and the
checkpoints cost 24 × 0.5 = 12 minutes over the 6 hours. Two expected interruptions then cost at most 30 minutes, so the job finishes in under 7 hours.
""",
        "faded": {
            "prompt": """
Tenant C uses 40 cores of 400 and 1,400 GB of 2,000. Tenant D uses 200 cores and 200 GB. C's shares are 10% of cores and 70% of memory. Finish D's shares,
give each tenant's dominant share, and say who gets the next slot.
""",
            "solution": """
D holds 200 / 400 = 50% of cores and 200 / 2,000 = 10% of memory, so D's dominant share is 50%. C's dominant share is 70%, its memory share. D has the smaller
dominant share, so D gets the next slot, even though D holds five times as many cores as C.
""",
        },
        "independent": {
            "prompt": """
Two thousand simulation jobs each read the same 20 GB price history from object storage, at up to 2 GB a second per job. The cluster's link to storage is
40 GB a second. Estimate how long the reads take with no cache and propose a design.
""",
            "model": """
Total reads are 2,000 × 20 GB = 40 TB, and at 40 GB a second that is 1,000 seconds of link time even with perfect sharing, about 17 minutes. A node-local cache
keyed by dataset version means each of, say, 100 machines reads 20 GB once: 2 TB in about 50 seconds, and later jobs read from local disk. A good answer
multiplies first and keys the cache by version so a correction does not serve stale data.
""",
        },
        "transfer": {
            "prompt": """
A university's shared GPU cluster has three research groups with different budgets, and one group submits a week-long training run. Which ideas from this
module apply?
""",
            "model": """
Weighted fair share by group budget, admission limits so one run cannot take every GPU, preemption with checkpoints so the week-long run can yield to short
jobs and resume, and attempt-checked publication of model files. GPU memory joins cores and RAM as a resource in each group's dominant share.
""",
        },
    },
    "quizzes": [
        {
            "q": "A tenant holds 100 of 400 cores and 1,000 of 2,000 GB of memory. What is its dominant share?",
            "options": [
                "50%, since its largest share is half of the cluster's memory.",
                "25%, since its share of cores is the one the scheduler counts.",
                "37.5%, since the scheduler averages its core and memory shares.",
            ],
            "correct": 0,
            "explain": "Dominant resource fairness uses the largest share across resources, here memory at 50%. Counting cores alone ignores what the tenant uses most, and averaging hides it too.",
        },
        {
            "q": "A worker paused past its lease, a second attempt ran, and both finished. What makes sure only one result is published?",
            "options": [
                "A conditional publish that only succeeds when the attempt number is the job's current one.",
                "A shorter lease, so the scheduler notices a paused worker before it can finish its work.",
                "A rule that workers check their lease before each step, so a paused one stops itself.",
            ],
            "correct": 0,
            "explain": "The check must happen where the result lands, because a paused process cannot check anything until it resumes, and it may publish the instant it does. Shorter leases and self-checks reduce the chance but cannot remove it.",
        },
        {
            "q": "One researcher submits 20,000 jobs to a first-in, first-out queue. What happens to everyone else?",
            "options": [
                "Their jobs wait behind the whole sweep, even short ones that need two minutes.",
                "Their jobs run first, because the scheduler always favours smaller job sizes.",
                "Nothing changes, because each researcher's jobs always go to a separate queue.",
            ],
            "correct": 0,
            "explain": "A single first-in, first-out queue orders by arrival, so one large submission delays all later work. Neither size-based ordering nor per-tenant queues exist unless the scheduler implements them, which is the point of fair share.",
        },
        {
            "q": "A job sets a memory request of 8 GB and no limit. Why is that risky on a shared node?",
            "options": [
                "It can grow past 8 GB and push the node into memory pressure that kills neighbours.",
                "It cannot start until 8 GB is free, so it waits even when the node is half idle.",
                "It is killed as soon as it uses 8 GB, since the request also acts as its limit.",
            ],
            "correct": 0,
            "explain": "A request reserves space for placement only; without a limit, nothing stops the job from using more and starving other containers. A request does delay placement until room exists, but that is the intended behaviour. The kill at a threshold comes from a limit, not a request.",
        },
        {
            "q": "Why checkpoint a 6-hour backtest that runs on machines interrupted about every 3 hours?",
            "options": [
                "Each interruption then loses only the work since the last checkpoint, so the job can finish.",
                "Checkpoints make the job run faster, since saved state is read more quickly than raw data.",
                "Checkpoints stop interruptions, since the cloud provider avoids reclaiming busy machines.",
            ],
            "correct": 0,
            "explain": "Without checkpoints, every interruption sends the job back to the start, and a 6-hour job with interruptions every 3 hours may never finish. Checkpoints cost a little time to write and do nothing to prevent interruptions.",
        },
    ],
    "build": {
        "goal": "A small job scheduler simulation with per-tenant fair share, leases, retries, and attempt-checked publication.",
        "steps": [
            "Model a cluster with cores and memory, tenants with weights, and jobs with resource needs and durations, in a discrete time loop.",
            "Implement first-in, first-out and dominant resource fairness, and record each job's wait time.",
            "Give each attempt a lease, randomly pause some workers past their leases, and start new attempts when leases expire.",
            "Publish results with a check on the current attempt number, and assert that every job has exactly one published result.",
        ],
        "check": "fair share cuts the longest wait for short jobs behind a big sweep compared with first-in, first-out, and every job publishes exactly once despite paused workers.",
        "stretch": "add preemption with checkpoints and measure how much work is lost with checkpoint intervals of 5, 15, and 60 minutes.",
        "mine": (
            "For a batch system you know, such as a CI service or a data cluster, write how it orders jobs, how it handles a worker that stops answering, and "
            "whether a retried job can write its output twice."
        ),
        "rubric": [
            ("Fairness is measured", "Wait times for short jobs are reported for both policies."),
            ("Leases expire and retry", "Paused workers lose their lease and new attempts start."),
            ("Publication is exactly once", "Every job has one published result, from its current attempt."),
            ("Your system note covers failure", "It says what happens to a worker that stops responding."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a scheduler simulation where no worker ever pauses, so it never shows the double-publish problem.",
        "repair": "if a job publishes twice, check that the publish compares the attempt number in the same atomic step as the write.",
    },
    "glossary": [
        ("Fair share", "Dividing cluster capacity among tenants by weight, while letting them borrow idle capacity."),
        ("Dominant resource fairness", "Comparing tenants by their largest share of any one resource, such as memory."),
        ("Attempt", "One try at running a job. A job can have several attempts after failures or preemption."),
        ("Lease", "A time-limited claim that a worker owns an attempt, renewed while the worker is alive."),
        ("Checkpoint", "Saved progress that lets a restarted job resume instead of starting over."),
        ("Preemption", "Stopping a running job to free resources for higher-priority work."),
    ],
}

MODULE["deeper"] = [
    ("A job queue in PostgreSQL", r"""
Many platforms start with the job table in a relational database, and PostgreSQL has a feature that makes it a decent queue.
<code>FOR UPDATE SKIP LOCKED</code> lets each worker lock a different queued row without waiting for the others:

```sql
-- claim one attempt
WITH next AS (
    SELECT id FROM attempts
     WHERE state = 'QUEUED'
     ORDER BY priority DESC, enqueued_at
     LIMIT 1
     FOR UPDATE SKIP LOCKED
)
UPDATE attempts a
   SET state = 'RUNNING', worker = :worker, lease_until = now() + interval '30 seconds'
  FROM next
 WHERE a.id = next.id
RETURNING a.id, a.job_id;

-- renew while running; zero rows means the lease was lost
UPDATE attempts SET lease_until = now() + interval '30 seconds'
 WHERE id = :id AND worker = :worker AND state = 'RUNNING';
```

The worker renews every 10 seconds, a third of the lease. If a renewal updates zero rows, the scheduler has given up on this attempt,
and the worker stops and discards its scratch output. A reaper query moves attempts whose lease has passed back to the queue as new
attempts. This design is simple, transactional, and easy to inspect with SQL. It holds up to roughly thousands of claims a second, and
past that, teams move the hot queue to a dedicated system while keeping the job records in the database.
"""),
    ("Fair share in more detail", r"""
Weighted fair share gives each tenant a weight, such as 3 for the equities research group and 1 for a new team, and tries to keep each
tenant's running share of the cluster proportional to its weight among tenants that have work waiting. When the new team has nothing
queued, equities may use the whole cluster. When the new team submits, it should get its quarter back in reasonable time.

Getting it back means either waiting for running jobs to finish or preempting some. Waiting is gentle and slow when jobs run for hours.
Preemption is fast and wastes work, so schedulers preempt only jobs that checkpoint, give them a grace period to save, and prefer the
most recently started jobs, which lose the least.

Fair share also needs memory of the past. A tenant that used the whole cluster all night has not been treated unfairly when the morning
starts. Systems such as Slurm compute each tenant's usage with a decay, for example a half-life of a week, and rank tenants by usage
relative to their weight. Explain both pieces in an interview: what each tenant is owed now, and how history shifts the order.
"""),
    ("Choosing a checkpoint interval", r"""
Checkpoint too often and the job spends its time saving. Too rarely and each failure throws away a lot of work. A classic rule of thumb,
Young's approximation, puts the best interval near the square root of two times the checkpoint cost times the mean time between
failures.

Suppose a checkpoint takes 30 seconds and the job runs on cheap preemptible machines that are taken away on average every 2 hours,
7,200 seconds. The interval is about √(2 × 30 × 7,200) = √432,000 ≈ 657 seconds, or about 11 minutes. On reliable machines with a mean
time between failures of a week, the same formula gives about 1.7 hours.

Preemptible capacity changes the economics of research compute. Cloud spot instances often cost a small fraction of the on-demand price,
and AWS gives a two-minute warning before taking one back. A platform that checkpoints well, catches the warning to save one last time,
and resubmits attempts automatically can run most backtests on that capacity and reserve steady machines for interactive work and
deadlines.
"""),
    ("Never compute the same thing twice", r"""
Research platforms see a lot of repeated work. Researchers resubmit the same alpha with the same settings, many alphas share the same
subexpressions, and a team's nightly batch reruns last night's grid with one setting changed. Give each result a key built from
everything that determines it, and look the key up before running:

```python
import hashlib, json

def result_key(expression: str, settings: dict, snapshot_id: str, code_version: str) -> str:
    blob = json.dumps(
        {"expr": expression.strip(), "settings": settings,
         "snapshot": snapshot_id, "code": code_version},
        sort_keys=True, separators=(",", ":"),
    )
    return hashlib.sha256(blob.encode()).hexdigest()
```

A hit returns the stored result at once and costs nothing. Two identical submissions in flight at the same moment should attach to one
job rather than run twice, which the job table can enforce with a unique constraint on the key for active jobs.

The key must include everything that affects the answer, including the data snapshot and the code version, or the cache returns a
result computed under different rules. Normalizing the expression text, so extra spaces or an equivalent ordering of arguments map to
one key, raises the hit rate further.
"""),
    ("Stragglers and gang scheduling", r"""
A grid of 1,000 backtests finishes when the slowest one finishes. If 990 take 10 minutes and 10 land on a slow or overloaded machine and
take 40, the researcher waits 40. Speculative execution starts a second attempt of a task that is running far longer than its peers and
keeps whichever finishes first. Attempt-checked publication from this module makes that safe, because only one attempt can publish.

Some jobs need several machines at once, such as a distributed training run on 8 GPU nodes. Starting 6 of the 8 and waiting for the
rest wastes 6 machines indefinitely, and two such jobs can each hold half of what they need and block each other. Gang scheduling places
all parts of a job together or none, and the scheduler reserves capacity as it frees up until the whole gang fits. Batch schedulers and
Kubernetes add-ons for batch work support this. Mention it when an interviewer asks how GPU jobs fit beside thousands of small CPU jobs.
"""),
    ("Knowing who used what", r"""
A shared cluster needs accounting. Record for every attempt the tenant, the requested and used CPU, memory, and GPU, the wall time, and
whether it was preempted or failed. From that you can report core-hours per team, the share of work lost to failures and preemption, and
the cost of retries.

Those numbers drive decisions. If one team's jobs request 64 GB and use 12, the scheduler is packing far fewer jobs per machine than it
could, and a right-sizing suggestion in the job report saves money for everyone. If 15% of core-hours are lost to preemption, the
checkpoint interval or the share of steady machines needs a look. Quotas and showback, where each team sees its own costs, change
behavior more than any scheduler setting.

For the platform team, the headline metrics are queue wait time per tenant at p50 and p95, cluster utilization, and failed attempts by
cause. A fairness complaint can then be answered with numbers.
"""),
]

MODULE["interview"] = [
    ("Two workers both think they own the same job after a network blip. How do you make sure only one result is published?", r"""
Every claim creates a new attempt with an id, and the job row records the current attempt. A worker whose lease renewal fails stops,
but it may not notice in time, so publication is a conditional update that matches only when the job's current attempt equals the
worker's attempt id, or the write carries a fencing token checked by storage. The stale worker's write matches zero rows. Outputs go to
attempt-specific scratch paths first, so a rejected attempt leaves nothing visible, and a cleaner removes them.
"""),
    ("Explain dominant resource fairness with an example.", r"""
Each tenant's share of each resource is its usage divided by the cluster total, and its dominant share is the largest of those. The
scheduler gives the next slot to the tenant with the smallest dominant share. With 400 cores and 2,000 GB, a tenant using 100 cores and
1,000 GB has shares of 25% and 50%, so 50% dominant. A tenant using 120 cores and 120 GB has 30% and 6%, so 30% dominant, and it goes
next even though it holds more cores. This stops a memory-heavy tenant from crowding out CPU-heavy ones while looking modest on cores.
"""),
    ("A researcher complains their jobs wait an hour while another team's run immediately. How do you investigate?", r"""
Pull queue wait times per tenant and the scheduler's fair-share ranking at the time. Check the tenant's weight and its decayed usage:
heavy use earlier in the week lowers its priority by design. Check whether its jobs request resources that are scarce, such as large
memory or GPUs, so placement fails even when the queue order is fair. Check for quota limits. Then either explain with the numbers, fix
the configuration, or right-size the requests, and add a per-tenant wait-time dashboard so the next question has a ready answer.
"""),
    ("How do you choose how often a 6-hour backtest should checkpoint?", r"""
Balance the cost of saving against the work lost per failure. With checkpoint cost C and mean time between interruptions M, a good
starting point is √(2CM). For C = 30 seconds on preemptible machines with M = 2 hours, that is about 11 minutes. Also checkpoint when the
preemption warning arrives, and make the checkpoint itself atomic, writing to a new path and then updating a pointer, so a crash during
the save leaves the previous checkpoint intact.
"""),
]

MODULE["deeper"].append(("Using cheap capacity that can disappear", r"""
Cloud providers sell spare capacity at a large discount, which AWS calls spot instances and advertises at up to 90% off. The catch is
that they can take a machine back at short notice: about two minutes on AWS and about 30 seconds on Google Cloud and Azure. Research
backtests suit this well, because a result that arrives an hour late is still useful, but only if the platform plans for the
interruption.

Start from the expected loss. Say a 6-hour backtest checkpoints every 15 minutes and a restart costs 3 minutes. An interruption loses
on average half an interval plus the restart, 7.5 + 3 = 10.5 minutes. If a machine is reclaimed about once every 20 hours, a 6-hour job
expects 6 / 20 = 0.3 interruptions, so about 0.3 × 10.5 ≈ 3 minutes of extra work, under 1% of the job. At a 70% discount the job costs
roughly a third of the on-demand price even after the rework. Without checkpoints, each interruption loses on average 3 hours, and the
numbers stop working for long jobs.

The design follows from that. Keep tasks short or checkpointed, so a lost machine costs minutes. Catch the interruption notice, write a
final checkpoint, and release the job's lease so another worker can pick it up at once. Spread the fleet over several instance types and
zones, because reclaims tend to hit one type at a time. Keep work with a deadline, such as the nightly production run and the
scheduler itself, on on-demand machines, and let the queue spill research jobs onto spot capacity. Track the interruption rate and the
rework per job, since both change with demand in the region.
"""))

MODULE["interview"].append(("Spot capacity is about 70% cheaper but can be reclaimed with two minutes' notice. How do you use it for backtests?", r"""
Run interruptible research work on it and keep deadline work and the control plane on on-demand machines. Make every task short or
checkpointed, so expected rework stays small; for example, 15-minute checkpoints and one reclaim per 20 machine-hours cost about 3 minutes
of rework on a 6-hour job. Handle the notice by writing a final checkpoint and releasing the lease so the job is requeued at once, and
rely on idempotent publication so a duplicate attempt cannot publish twice. Spread across instance types and zones, and monitor
interruption rate and rework.
"""))

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('19-distributed-systems',
     'A fencing token is a number that rises with each new owner, and storage rejects writes with an older number.',
     'What plays the role of the fencing token in a job scheduler, and who must check it?',
     "The attempt number. Each time the scheduler gives a job to a worker, it increments the job's attempt number and hands it out with the lease. When a worker publishes a result, the store accepts it only if the attempt number is still the job's current one. The check must live in the store, because a paused worker cannot know it was replaced."),
    ('15-columnar-storage',
     'A research job can pin a table snapshot so it reads one consistent set of files.',
     'Why must a shared compute platform pin a snapshot for every simulation when it is submitted?',
     'A simulation that runs for hours while the nightly load commits new data would otherwise read some days from the old version and some from the new, and its result could not be reproduced. Pinning the snapshot id at submit time fixes the inputs, lets a retry read the same data, and lets the platform cache and share inputs between jobs that pin the same snapshot.'),
]
