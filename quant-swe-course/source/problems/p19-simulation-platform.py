PROBLEM = {
    "id": "p19-simulation-platform",
    "learner_need": "Run a full system design for a research platform, using numbers to choose every component and naming how each one fails.",
    "starting_intuition": "Start the design by choosing a queue, a database, and a compute cluster, then work out the details.",
    "prerequisite": "You have worked through the modules on storage, compute scheduling, and the system design round, or know their main ideas.",
    "hidden_concepts": ["load from first principles", "fair sharing of compute", "results tied to exact inputs"],
    "expert_terms": ["dominant resource fairness", "fencing token"],
    "artifact": "A one-page design for a simulation platform: requirements, numbers with their arithmetic, a component diagram, the focus area in depth, and five failure cases.",
    "extends_from": "p18-shared-rate-limiter",
    "changed_assumption": "Instead of designing one control, you design a whole platform: many researchers, shared compute, and results that must be reproducible years later.",
    "modules": ["25-research-compute", "26-system-design-round"],
    "lede": "In a senior design round you are asked to design the platform that runs alpha simulations for 2,000 researchers. Work it from requirements and numbers to components and failures.",
    "learner_need_prose": (
        "This is the kind of prompt a senior or lead interview at a research-driven quant firm uses, and it is close to what the platform team builds. It tests "
        "whether you can turn a vague request into requirements, estimate load before choosing technology, keep results correct and reproducible, share compute "
        "fairly, and explain what happens when each part fails. Every earlier module feeds into it."
    ),
    "starting_intuition_prose": (
        "The natural first move is to sketch familiar components: Kafka for jobs, a Kubernetes cluster for compute, a database for results, and a cache, then fill in "
        "how they connect, because naming tools quickly shows experience."
    ),
    "prerequisite_prose": (
        "You need the ideas of fair-share scheduling, attempts that can run twice, columnar data snapshots, and Little's law. Each has its own module if you want a refresher first."
    ),
    "scenario": """
The interviewer says: "Researchers write alpha formulas and submit them for simulation over historical data. We have about 2,000 researchers. Design the system that
runs those simulations and stores the results." You have 45 minutes and a whiteboard.

Assume, and say aloud, that a simulation covers 3,000 stocks over 10 years of daily data, about 2,520 days, reads 30 data fields, and takes about 2 minutes of one
CPU core. Researchers submit about 50 simulations each on a working day, and most arrive in a 4-hour morning window.
""",
    "prediction": {
        "prompt": "Before reading on, write the first three questions you would ask the interviewer and the first number you would compute.",
        "feedback": """
Useful first questions: Must a result be reproducible years later with exactly the same inputs? How fast must a typical simulation return, seconds or minutes?
How should compute be shared when one researcher submits thousands at once? Each answer changes the design.

A useful first number is simulations per second at peak, which leads to cores busy and data read. If your answer started with questions and a number instead of
a list of technologies, you have the main idea.
""",
    },
    "worked_title": "Requirements, numbers, design, focus area",
    "worked": """
Requirements, confirmed with the interviewer: results must be reproducible, so each one is tied to a data snapshot, a code version, and settings; a typical
simulation should finish within a few minutes; one researcher's burst must not block everyone; each result must be stored exactly once.

Numbers. 2,000 researchers × 50 = 100,000 simulations a day. If 60% arrive in 4 hours, the peak is 60,000 / 14,400 s ≈ 4.2 a second. Each takes 120 core-seconds,
so by Little's law about 4.2 × 120 ≈ 500 simulations run at once: 500 cores busy at peak. Each reads 3,000 × 2,520 × 30 × 8 bytes ≈ 1.8 GB, so at peak the platform
reads 4.2 × 1.8 ≈ 7.6 GB a second, and 100,000 × 1.8 GB = 180 TB a day. That data number decides the design: nearly all simulations read the same few snapshot
versions, so a node-local cache keyed by snapshot id means each of, say, 100 worker machines reads a 50 GB snapshot once, about 5 TB a day instead of 180.

Design. An API validates the formula and resolves "latest data" to a fixed snapshot id. A job table in PostgreSQL stores each simulation and each attempt. A
fair-share scheduler admits work per researcher and places it on worker machines with the snapshot cached. Workers write results to a scratch path per attempt, and
publishing is a conditional update that only the current attempt can win. Results are keyed by formula, snapshot id, code version, and settings, so a repeat request
returns the stored result.

Focus area, chosen with the interviewer: a vendor corrects six months of prices. The correction creates a new snapshot id; old results stay valid for the old
snapshot and reproduce exactly, new simulations use the new one, and researchers get a list of their results built on the affected dates.
""",
    "expert_name": """
Sharing a cluster by each tenant's largest share of any resource is called dominant resource fairness. A researcher using 10% of the cores and 40% of the memory
counts as using 40%, so memory-heavy and CPU-heavy work are compared fairly. Combined with per-researcher admission limits, it lets a 5,000-simulation sweep use idle
capacity without blocking a colleague's two-minute check.

The number that makes publication safe when an attempt runs twice is a fencing token. Each attempt carries its attempt number, and the publish is
<code>UPDATE results SET ... WHERE job_id = ? AND current_attempt = ?</code>, so a slow attempt that wakes up after its replacement finished cannot overwrite the
result. The same idea guards cancellation: a cancelled job's late attempt finds its publish rejected.
""",
    "teach_back": (
        "I start with what must never go wrong, reproducible results stored once, and with numbers. 100,000 simulations a day peak at about 4 a second; at 2 minutes "
        "each that is about 500 cores busy, and at 1.8 GB each the platform would read 7.6 GB a second from storage. That last number makes a cache of shared data "
        "snapshots on each machine the heart of the design. Around it: an API that pins every simulation to a snapshot id, a job table with attempts, a fair-share "
        "scheduler, and publishing guarded by the attempt number. The design rests on most simulations reading the same few snapshots; if every researcher used "
        "their own private data, the cache would help much less."
    ),
    "diagram": {
        "alt": "Researchers call an API that writes jobs to a job table; a fair-share scheduler places them on workers with a local snapshot cache; workers publish results with an attempt check.",
        "figcaption": "Every simulation is pinned to a snapshot id, scheduled fairly, run near cached data, and published once with an attempt check.",
        "spec": {
            "archetype": "topology",
            "title": "A simulation platform for 2,000 researchers",
            "nodes": [
                {"id": "r", "label": "Researchers", "col": 0},
                {"id": "api", "label": "API, pin snapshot", "col": 1, "row": 0},
                {"id": "jobs", "label": "Job table", "col": 1, "row": 1},
                {"id": "sched", "label": "Fair-share scheduler", "col": 2, "row": 0},
                {"id": "w", "label": "Workers + cache", "col": 2, "row": 1},
                {"id": "res", "label": "Results by key", "col": 3},
            ],
            "edges": [
                {"from": "r", "to": "api"}, {"from": "api", "to": "jobs"},
                {"from": "jobs", "to": "sched"}, {"from": "sched", "to": "w"},
                {"from": "w", "to": "res", "label": "publish if current"},
            ],
            "caption": "Peak: about 4.2 simulations a second, 500 cores, 7.6 GB/s without the cache.",
        },
    },
    "example": (
        "Suppose a researcher submits a 5,000-simulation parameter sweep at 09:00, when 500 cores are busy. With a plain first-come queue, everyone else waits behind "
        "the sweep for about 20 minutes, because 5,000 × 120 core-seconds spread over 500 cores is 1,200 seconds of the whole cluster. With per-researcher fair share, the sweep "
        "uses whatever is idle, and a colleague's single simulation starts within seconds."
    ),
    "metaphor": (
        "The platform works like a busy print shop. Each order is written up with exactly which file version to print, the shop splits presses fairly between "
        "customers instead of letting one bulk order hog them all, the most-printed paper stock sits next to each press, and each finished job is stamped so a reprint "
        "of an old order comes out identical."
    ),
    "test": (
        "Change one condition: the interviewer says researchers now want results in under 10 seconds instead of a few minutes. Predict which part of the design changes "
        "first, and which number on the board told you."
    ),
    "campus": (
        "In the real interview, the panel lets you finish the numbers and then asks what breaks at ten times the researchers. You point at the board: cores scale by "
        "adding machines, but the job table would see 42 submissions a second at peak and the cache would hold more snapshot versions. You propose sharding the job table "
        "by researcher and capping how many snapshot versions stay hot, and the interviewer moves on to failure cases."
    ),
    "boundary": (
        "This design fits daily-frequency research with shared datasets. Intraday or tick-level simulations read far more data per run and change the numbers enough that "
        "moving compute to where the data lives, or precomputing common features, becomes the main design question."
    ),
    "moves": [
        ("put-numbers-on-it",
         "Put numbers on load before drawing boxes. Simulations per second, cores busy, and bytes read took five lines, and the 7.6 GB a second figure made the snapshot "
         "cache the centre of the design before any technology was named."),
    ],
    "move_choice": (
        "<strong>Moves I chose and why:</strong> I put numbers on it first, because nothing existed yet to measure; I asked what was knowable for the data, pinning every "
        "simulation to a snapshot id so a correction cannot change old results; and I walked the crash windows around publication, which is where the attempt-number "
        "check came from."
    ),
    "trap": """
The tempting opening is a list of technologies: Kafka, Kubernetes, Redis, Spark. It fills the board quickly and signals experience, but it skips the numbers that
decide whether each one is needed. Without the 7.6 GB a second estimate, the design misses the data problem entirely; without the reproducibility requirement, it
misses pinning snapshots. Earn each box with a number or a requirement, and name the technology last.
""",
    "discrimination": {
        "prompt": "Which of these facts would change the design most, and how: (a) simulations take 20 minutes instead of 2, (b) each researcher uses a private dataset, (c) researchers number 500 instead of 2,000?",
        "feedback": """
(b) changes it most: with private datasets, simulations no longer share snapshots, so the cache stops helping and the platform must read most of the 180 TB a day,
which pushes toward computing near storage. (a) raises cores in flight tenfold, by Little's law, to about 5,000, which is a capacity change. (c) shrinks everything
by four and changes little of the structure.
""",
    },
    "transfer": {
        "prompt": "Apply the same method to a continuous-integration service for 1,000 engineers: name the first three questions, the first two numbers, and the part of the design that the numbers make central.",
        "feedback": """
Questions: how fast must a typical build return, are builds reproducible from a commit and a dependency lock, and how is capacity shared between teams? Numbers:
builds per second at the morning peak and bytes of dependencies each build downloads. The dependency number usually makes a shared, versioned cache central,
the same way snapshot caching was central here.
""",
    },
    "practice": {
        "worked": """
At peak, 4.2 simulations a second each take 120 core-seconds, so about 500 run at once. If each worker machine has 32 cores, that is about 16 machines busy at peak,
and 25 machines gives headroom for bursts and failures. Off-peak, the same machines can run large sweeps at lower priority.
""",
        "faded": {
            "prompt": "Each result stores a daily P&L series of 2,520 floats and 20 summary metrics, about 2,520 × 8 + 20 × 8 ≈ 20 KB. Work out the storage for one day of results and for five years, then say what kind of store fits.",
            "solution": "100,000 × 20 KB = 2 GB a day, and 5 years of about 252 working days is about 2.5 TB. That fits a relational database or a columnar store comfortably; the large data in this design is the input snapshots, not the results.",
        },
        "independent": {
            "prompt": "List five failure cases for the design and, for each, what a researcher sees and how the platform recovers.",
            "model": "A worker dies: its lease expires, a new attempt runs, and the researcher sees a short delay. The job table's primary fails: submissions pause until failover, and the API returns a retryable error. A cache machine loses its disk: it refetches the snapshot, slowing its jobs. A vendor correction lands: a new snapshot id, old results unchanged, notices sent. A researcher floods the queue: admission limits cap them while others proceed. A good answer gives both the user-visible effect and the recovery for each.",
        },
        "transfer": {
            "prompt": "A machine-learning team wants a platform where data scientists train models on shared datasets. Which parts of this design carry over unchanged, and which numbers would you recompute first?",
            "model": "Pinning each run to a dataset snapshot and code version, fair sharing of GPUs and memory, attempts with checked publication, and caching shared datasets near compute all carry over. Recompute GPU-hours per run and bytes read per run first, because training runs last longer and read more than simulations, which changes the cluster and cache sizing.",
        },
    },
    "labs": ["littles-law"],
    "quizzes": [
        {
            "q": "At 4.2 simulations a second, each using 120 core-seconds, about how many cores are busy at peak?",
            "options": [
                "About 500, since rate times time in system is 4.2 × 120.",
                "About 29, since 120 divided by 4.2 gives the cores in use.",
                "About 4, since each second about four simulations arrive.",
            ],
            "correct": 0,
            "explain": "Little's law: items in the system equal arrival rate times time spent there, so 4.2 × 120 ≈ 500 simulations, each on one core. Dividing gives the wrong units, and the arrival rate alone ignores how long each stays.",
        },
        {
            "q": "Why does the 7.6 GB a second estimate make a snapshot cache central to the design?",
            "options": [
                "Most simulations read the same snapshots, so caching them avoids rereading 180 TB a day.",
                "Results are 7.6 GB each, so the cache stores results before they reach the database.",
                "The network is 7.6 GB a second, so every simulation must finish before it fills up.",
            ],
            "correct": 0,
            "explain": "Shared inputs mean each machine can read a snapshot once and reuse it for thousands of simulations. Results are about 20 KB each, and the 7.6 GB figure is demand, not the network's speed.",
        },
        {
            "q": "Why is every simulation pinned to a snapshot id when it is submitted?",
            "options": [
                "So a later data correction cannot change the inputs, and results reproduce exactly.",
                "So the scheduler can sort simulations by the age of the data they will read.",
                "So researchers cannot see data newer than the snapshot they were assigned to.",
            ],
            "correct": 0,
            "explain": "A fixed snapshot makes the result a function of fixed inputs, which is the reproducibility requirement. Sorting by data age and restricting what researchers see are not what pinning is for.",
        },
        {
            "q": "A slow attempt finishes after its replacement has already published. What stops it from overwriting the result?",
            "options": [
                "The publish checks the attempt number, so only the job's current attempt can write.",
                "The scheduler kills slow attempts first, so a replaced one never gets to finish.",
                "The results table is append-only, so any later write is stored as a second result.",
            ],
            "correct": 0,
            "explain": "The conditional update rejects any attempt that is no longer current. A slow attempt may be cut off from the scheduler and keep running, so killing it is not guaranteed, and appending a second result would break the stored-once requirement.",
        },
        {
            "q": "Which fact would change this design the most?",
            "options": [
                "Each researcher uses a private dataset that no one else reads.",
                "There are 500 researchers instead of the expected 2,000.",
                "A simulation takes 3 minutes of one core instead of 2.",
            ],
            "correct": 0,
            "explain": "Private datasets remove the sharing that makes the cache work, so the platform must read most of 180 TB a day. Fewer researchers or a longer run change capacity numbers but not the structure.",
        },
    ],
    "build": {
        "goal": "A one-page design for the simulation platform with requirements, numbers, a diagram, the focus area in depth, and five failure cases.",
        "steps": [
            "Write the requirements and non-goals in five bullet points, starting with reproducibility and stored-once results.",
            "Compute simulations per second at peak, cores busy, bytes read per second, and storage for results, each with its inputs.",
            "Draw the components, trace one simulation from submission to published result, and explain the snapshot cache and the attempt-checked publish.",
            "Write the vendor-correction case in detail and list five failure cases with what researchers see and how the platform recovers.",
        ],
        "check": "every component is justified by a number or a requirement, and each estimate is checked against a stated capacity, such as cores per machine or bytes per second a store can serve.",
        "stretch": "rewrite the numbers and the design for ten times the researchers and mark the three decisions that change.",
        "mine": (
            "Run the design as a 45-minute mock with a colleague playing the interviewer, who changes one requirement halfway through. Score yourself on the rubric, "
            "then write the one habit you will change before the real round."
        ),
        "rubric": [
            ("Requirements come first", "Reproducibility and stored-once results are stated before any component."),
            ("Numbers show their work", "Each estimate lists its inputs and arithmetic."),
            ("The focus area is deep", "The vendor correction is traced from snapshot to researcher notice."),
            ("Failures are covered", "Five cases each have a visible effect and a recovery."),
        ],
        "threshold": "all four rows pass, and the mock covers at least three of them under time pressure.",
        "weak": "a diagram with eight technology logos and no numbers, which falls apart at the first question about data volume.",
        "repair": "if a component has no number or requirement behind it, remove it and check whether the design still meets every requirement; if it does, leave it out.",
    },
}

PROBLEM["deeper"] = [
    ("Where one simulation spends its time", r"""
Put numbers on one job before you scale it. A simulation of one alpha over 3,000 stocks and 2,520 days reads a few fields. Each field is
a wide matrix of 7.56 million floats, about 60 MB. Five fields are 300 MB. From object storage at 100 MB a second, that load takes three
seconds. The math on matrices this size takes well under a second in NumPy. So data loading, and not the math, sets the job's speed.

That one estimate shapes the design. Cache hot fields on each worker's local disk, keyed by dataset version, so most jobs read at disk
speed. Route jobs that share inputs to the same workers. Batch many alphas that read the same fields into one job, so the data is loaded
once. Each of these helps more than faster math would.
"""),
    ("Changing the platform without changing results", r"""
Researchers trust the platform only if results stay the same for the same inputs. Every change to the simulator can move numbers. So
keep a fixed set of reference alphas, a few hundred, with their results on pinned data. Run them on every new build.

Any change in a result must be explained before release. Some changes are fixes, such as a leak that was closed. Those go in release
notes, with the list of affected alphas, so their owners can rerun. Others are bugs, and the release stops. Roll out to a small group of
users first, and keep the old version available for a while. Then a researcher who sees a surprise can compare both.
"""),
]

PROBLEM["interview"] = [
    ("A single simulation takes 4 seconds. Where would you look to make the platform faster?", r"""
Split the time into loading, computing, and writing results. For a cross-sectional alpha over years of daily data, loading usually
dominates. So add a node-local cache by dataset version, send jobs to workers that already hold their inputs, and batch alphas that
share fields. Only then tune the math. Measure the share of each stage before and after.
"""),
    ("How do you stop one researcher's 5,000-job sweep from blocking everyone else?", r"""
Use per-user admission limits, so no one holds more than a set share while others wait. Order the queue by fair share, such as dominant
resource fairness, with decay over recent use. Let sweeps run at lower priority on idle capacity, and preempt them, with checkpoints,
when others arrive. Show each user their place and expected wait.
"""),
    ("How would you roll out a new simulator version safely?", r"""
Run a fixed set of reference alphas on pinned data with the old and new builds and compare results. Explain every change as a fix or a
bug before release. Release to a small group first, keep the old version selectable, and record the simulator version with every result,
so any later question can be answered by rerunning the same version.
"""),
]

PROBLEM["interview"].append(('Researchers submit 2 million 4-second simulations a day, mostly during working hours. How many cores do you need?', r"""
Total work is 2 million × 4 s = 8 million core-seconds. Spread over an 8-hour working day of 28,800 seconds, that is about 280 cores busy on
average. Demand is bursty, with sweeps submitted at once, so plan for a peak of two to three times the average, around 600 to 850 cores, or
let queues absorb peaks and use cheaper capacity for them. Then check the assumptions: whether results are cached, whether jobs need memory
that limits packing, and what wait time researchers will accept.
"""))

PROBLEM["recall"] = [
    "Use Little's law: 4.2 simulations a second, each using 120 core-seconds. How many cores are busy at peak?",
    'Why is each simulation pinned to a snapshot id when it is submitted?',
    'How does the platform make sure a slow, replaced attempt cannot overwrite the published result?',
]
