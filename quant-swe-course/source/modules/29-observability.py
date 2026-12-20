MODULE = {
    "id": "29-observability",
    "lede": "Instrument a service and a pipeline with metrics, structured logs, and traces, set targets that match what users feel, and run a root-cause analysis that changes the system.",
    "diagram": {
        "alt": "A sequence of one request: the gateway calls the catalog service, which calls Postgres and then object storage, with each call's duration shown as a span.",
        "figcaption": "A trace is one request's path, broken into timed spans. The slowest span on the critical path is where to look first.",
        "spec": {
            "archetype": "sequence",
            "title": "One traced request, 1,840 ms end to end",
            "actors": ["Gateway", "Catalog", "Postgres", "Object store"],
            "messages": [
                {"from": 0, "to": 1, "label": "GET snapshot (trace 9c1e)"},
                {"from": 1, "to": 2, "label": "query: 12 ms"},
                {"from": 1, "to": 3, "label": "list files: 1,790 ms"},
                {"from": 1, "to": 0, "label": "200 OK"},
            ],
            "caption": "The database looked guilty; the trace shows the time went to listing 40,000 small files.",
        },
    },
    "example": (
        "Suppose the dataset catalog's p99 latency jumps from 150 ms to 1.8 seconds on Monday morning. The CPU graph is flat, the database dashboard looks normal, "
        "and the logs say only \"request completed\". Three engineers spend an hour guessing. A trace of one slow request would have shown that 1.79 seconds went "
        "to listing files in object storage, because a weekend job wrote 40,000 small files into one folder."
    ),
    "metaphor": (
        "Observability is like the tracking on a parcel. A dashboard that says the depot is busy tells you little about your parcel. A tracking record that "
        "stamps the parcel at every hand-off, with times, tells you it sat for two days at one sorting centre, and you know whom to call."
    ),
    "test": (
        "Change one condition: the slow requests are only 1% of traffic, and your tracing keeps a random 1% sample. Predict how many slow traces you will "
        "have after 10,000 requests, and how you would make sure slow requests are always kept."
    ),
    "grid": [
        ("When a service gets slow or wrong, how do you find where without guessing?",
         ["Dashboards show that something changed, rarely where.",
          "Logs alone show events, not how time was spent."]),
        ("Record enough about each request and job that you can ask new questions later.",
         ["Metrics count and time things cheaply across all traffic.",
          "Traces and logs explain single requests in detail."]),
        ("Metrics, structured logs, traces, and the request id that links them.",
         ["Counters, gauges, and histograms make up the metrics.",
          "Spans carry a trace id across every service boundary."]),
        ("An SLO says what share of requests must be good over a window, such as 99.9% in 28 days.",
         ["The error budget is the remaining 0.1% of requests.",
          "Alert on how fast the budget burns, not raw errors."]),
        ("p99 jumps from 150 ms to 1.8 s while CPU and the database look normal.",
         ["A trace shows 1.79 s spent listing files in storage.",
          "40,000 small files from a weekend job caused it."]),
        ("Labels with unbounded values, such as user id, can explode a metrics system.",
         ["Each label combination becomes its own stored time series.",
          "Put high-cardinality detail in logs and traces instead."]),
    ],
    "teach_back": (
        "When something gets slow, the question is where the time went, and you can only answer it if the system recorded it. Metrics are cheap counts and timings "
        "for all traffic, so they tell you that p99 jumped and when. Traces follow single requests through every service, so they tell you which call took the "
        "time. Structured logs carry the details, and a shared request id links all three. I set an SLO on what users feel, such as 99.9% of requests under 300 ms, "
        "and alert when the error budget burns fast. After an incident, I write a blameless review that finds why the system allowed the failure and adds a fix "
        "with an owner."
    ),
    "core": [
        ("Metrics, logs, and traces", r"""
Three kinds of telemetry answer different questions, and you need all three.

Metrics are numbers aggregated over time: a counter of requests by status, a histogram of latency, a gauge of queue depth. They are cheap, because
a counter is one number however much traffic passes, so you keep them for every request and for months. They tell you that something changed and
when. The RED method gives you a starting set for any service: rate of requests, errors, and duration. The USE method does the same for a resource
such as a disk or a pool: utilization, saturation, and errors.

Logs are records of events. Write them as structured key-value records, usually JSON, so you can filter on <code>dataset=eu_prices</code> instead of
searching free text. They tell you what happened to one request or job.

Traces follow one request across services. A trace is a tree of spans; each span is one unit of work, such as an HTTP call or a query, with a start
time, a duration, and attributes. Traces tell you where the time went. The request id, or trace id, ties all three together: a log line carries the
trace id, and a metric exemplar can point at a trace.
"""),
        ("Targets users feel: SLIs, SLOs, and error budgets", r"""
A service level indicator, or SLI, is a measured ratio of good events to all events, such as the share of catalog requests that return a non-5xx
status in under 300 ms. For a pipeline, a useful SLI is freshness: the share of days on which the dataset was published by 06:00.

A service level objective, or SLO, is the target for that ratio over a window, for example 99.9% over 28 days. The gap between 100% and the target
is the error budget. At 1 million requests in 28 days, 99.9% allows 1,000 bad requests. While budget remains, the team ships features; when it runs
out, the team spends its time on reliability.

Pick targets from what users need, not from what the graphs show today. Researchers in notebooks notice a two-second wait, while a nightly job
notices only whether the data was there by 06:00. So the catalog and the pipeline get different SLIs, and neither one uses CPU.
"""),
        ("Alerts that wake the right person", r"""
Alert on symptoms users feel, such as an SLO burning, and not on causes, such as CPU at 85%. High CPU with happy users is not an emergency, and a
broken service at 20% CPU is.

Burn rate is how fast you are spending the error budget, compared with the rate that would spend it exactly over the window. A burn rate of 1 uses the
budget in 28 days; a burn rate of 14.4 uses 2% of a 28-day budget in one hour. A common setup pages when the 1-hour burn rate passes 14.4 and the
5-minute rate agrees, which catches outages fast without paging on a brief blip. A slower ticket-level alert catches the 6-hour leak at burn rate 6.

Every page should be actionable and link to a runbook: what this alert means, the first three things to check, and how to stop the damage. An alert
that is ignored twice should be fixed or deleted, because people learn to ignore the whole pager.
"""),
    ],
    "small_case": r"""
The catalog serves 1,000,000 requests in a 28-day window with an SLO of 99.9% good. The budget is 1,000,000 × 0.001 = 1,000 bad requests.

On day 10, a bad deploy makes 5% of requests fail for 40 minutes. Traffic is about 1,000,000 / (28 × 24 × 60) ≈ 25 requests a minute, so 40 minutes is
about 1,000 requests, and 5% of them is 50 bad requests: 5% of the budget.

The burn rate during the incident is the bad share divided by the allowed share: 0.05 / 0.001 = 50. At that rate the whole budget would last 28 days / 50,
about 13 hours. A page at burn rate 14.4 fires within minutes. A threshold of "error rate above 10%" would never have fired, though users saw failures for
40 minutes.
""",
    "campus": (
        "A researcher reports that the catalog was slow all morning. Your dashboards show p99 rose from 150 ms to 1.8 s at 08:05. You filter traces for that window "
        "with duration over one second, open three of them, and each shows a 1.7-second span listing an object storage prefix. The logs on that span show the "
        "prefix holds 40,000 files. You compact the folder, add a file-count check to the weekend job, and add the trace to the incident review."
    ),
    "boundary": (
        "Telemetry tells you where time and errors go in code you instrumented. It cannot see inside a vendor's system or a library you never wrapped, and sampled "
        "traces can miss rare events unless you keep every slow or failed request. Profilers, covered in module 10, find the slow line inside one process."
    ),
    "trap": r"""
The tempting belief is that more dashboards make a system easier to debug. It is tempting because every incident ends with someone saying "we had
no graph for that", and adding one feels like progress.

The example shows the limit. The team had dashboards for CPU, memory, database load, and request rate, and every one looked normal. Dashboards answer
questions somebody thought of in advance. The slow requests had a cause nobody had predicted, a folder of 40,000 files, and only per-request detail could
show it.

The repair is to instrument requests and jobs as well as machines. Put a trace id on every request, add spans around every call that leaves the process,
record attributes such as dataset name and file count on the spans, and keep every slow or failed trace. Then you can ask a new question during an incident
without shipping new code.
""",
    "moves": [
        ("measure-before-tuning",
         "Measure where the time goes first. Three engineers guessed at the database for an hour; one trace of a slow request pointed at object storage in a minute."),
        ("judge-latency-by-tail",
         "Judge latency by its tail. The mean rose only a little because most requests skipped the big folder, while p99 rose twelve times, and p99 is what the "
         "researchers felt."),
    ],
    "recall": [
        "What question does each of metrics, logs, and traces answer best?",
        "What is an error budget, and what does a burn rate of 14.4 mean?",
        "Why is user id a bad metric label and a good span attribute?",
    ],
    "show": (
        "Pick one service or job you run. Write its SLI as a ratio of good to total events, choose an SLO and window, compute the error budget in events, and "
        "write the one alert you would page on."
    ),
    "practice": {
        "worked": r"""
A pipeline should publish by 06:00 on each of 20 business days a month, with an SLO of 95%. The budget is 20 × 0.05 = 1 late day a month. It was late on
day 3 and day 11, so the budget is spent twice over, and the team pauses feature work to fix the cause of lateness, which was a vendor file that arrives
after 05:00 on Mondays.
""",
        "faded": {
            "prompt": r"""
A service handles 2,000,000 requests in 28 days with an SLO of 99.95%. For one hour, 2% of requests fail. Traffic is even. Find the budget in requests,
the requests in that hour, the bad requests, and the burn rate. Start with: budget = 2,000,000 × 0.0005 = ...
""",
            "solution": r"""
Budget = 1,000 bad requests. One hour is 2,000,000 / 672 ≈ 2,976 requests, of which 2% ≈ 60 are bad, 6% of the budget. Burn rate = 0.02 / 0.0005 = 40, so the
budget would last 672 / 40 ≈ 17 hours at that rate. A 14.4 burn-rate page fires.
""",
        },
        "independent": {
            "prompt": r"""
A team wants a metric <code>request_latency_seconds</code> labelled by endpoint (20 values), status (5), and researcher id (3,000). How many time series is
that per histogram bucket, and what would you change?
""",
            "model": r"""
20 × 5 × 3,000 = 300,000 series per bucket, and a histogram with 12 buckets has about 3.6 million. That will slow or break most metrics backends. Drop
researcher id from the labels, leaving 100 series per bucket, and record the researcher id as a span attribute and a log field, where per-request detail
belongs. If you need per-team numbers, label by team, which has tens of values.
""",
        },
        "transfer": {
            "prompt": r"""
A hospital wants to know why some patients wait four hours in the emergency department while the average wait is 50 minutes. Using this module's ideas,
what would you record?
""",
            "model": r"""
Record each patient's visit as a trace: a span for triage, waiting, each test, the doctor, and discharge, with start and end times and attributes such as
priority and test type. Track the tail of total wait as the key measure, and set a target such as 95% of patients seen within two hours. Then open the
slowest visits and see which span holds the time, for example waiting for a scan.
""",
        },
    },
    "quizzes": [
        {
            "q": "A service's CPU is at 90% and every request meets its latency target. What should the alerting do?",
            "options": [
                "Nothing urgent; at most open a ticket to plan capacity before users are affected.",
                "Page the on-call engineer right away, since 90% CPU means an outage is coming.",
                "Restart the service so CPU drops back under 80% before anyone notices a problem.",
            ],
            "correct": 0,
            "explain": "Pages are for symptoms users feel, and users are fine. High CPU is worth planning around, not waking someone for. A restart without a cause just hides the signal.",
        },
        {
            "q": "With an SLO of 99.9% over 28 days, what does a burn rate of 2 mean?",
            "options": [
                "Bad requests arrive at twice the allowed rate, so the budget lasts 14 days.",
                "Two out of every thousand requests fail, so the target is still being met.",
                "The service has failed its SLO twice in the current 28-day window so far.",
            ],
            "correct": 0,
            "explain": "Burn rate compares the current bad share with the allowed share of 0.1%. At twice that rate the 28-day budget is gone in 14 days. Two in a thousand is 0.2%, which is above the target, not within it.",
        },
        {
            "q": "Why should researcher id not be a label on a latency histogram?",
            "options": [
                "Every distinct value creates more stored series, so thousands of ids multiply storage.",
                "Metric labels cannot hold strings, so researcher ids would have to be hashed first.",
                "Latency does not depend on who sends a request, so the label carries no information.",
            ],
            "correct": 0,
            "explain": "Each label combination is its own time series, so a label with thousands of values multiplies the series count. Labels can hold strings, and latency can vary by caller, which is why the id belongs on spans and logs instead.",
        },
        {
            "q": "Your tracing samples 1% of requests at random. Slow requests are 0.5% of traffic. What is the most useful change?",
            "options": [
                "Decide after the request ends and keep every trace that was slow or failed.",
                "Raise the random sample to 10% so that more of the slow requests are caught.",
                "Turn tracing off and rely on logs, since a 1% sample cannot be trusted.",
            ],
            "correct": 0,
            "explain": "Tail-based sampling keeps the traces you need for debugging at little cost, since slow and failed requests are few. Ten times more random samples costs ten times more and still misses most slow ones. Logs cannot show where time went across services.",
        },
        {
            "q": "A blameless incident review concludes that an engineer ran the wrong script. What is missing?",
            "options": [
                "Why the system let that script run against production without a check or confirmation.",
                "A record of which engineer it was, so that the mistake can be tracked over time.",
                "A rule that only senior engineers may run scripts against any production data.",
            ],
            "correct": 0,
            "explain": "People make mistakes at a steady rate, so a review that stops at the person leaves the next mistake free to happen. Asking why the system allowed it leads to guards, such as a dry-run default or a confirmation step. Naming or restricting people makes the next report less honest.",
        },
    ],
    "build": {
        "goal": "Instrument a small FastAPI service and a batch job with OpenTelemetry traces, Prometheus-style metrics, and JSON logs that share one trace id, then write an SLO and an incident review for a fault you inject.",
        "steps": [
            "Add a request counter by endpoint and status, and a latency histogram by endpoint, and expose them on /metrics.",
            "Add OpenTelemetry tracing with a span around each database query and storage call, with the dataset name and row or file count as attributes.",
            "Log one JSON line per request with the trace id, endpoint, status, and duration, using a logging filter so every line carries the id.",
            "Inject a fault, such as a 1.5-second sleep in the storage call for one dataset, find it from the metrics to the trace to the log line, and write a one-page review.",
        ],
        "check": "you can go from a p99 jump on the latency histogram to a slow trace and its log line using only the trace id, and your review names the cause, the detection gap, and two actions with owners.",
        "stretch": "add a burn-rate alert rule for a 99.9% SLO and test it by replaying a fault for ten minutes.",
        "mine": (
            "Take the last incident or slow day you remember at work. Write what telemetry existed, how long it took to find the cause, and which single span, metric, "
            "or log field would have cut that time the most."
        ),
        "rubric": [
            ("All three signals exist", "Metrics, traces, and JSON logs are produced for every request."),
            ("They are linked", "A trace id in a log line opens the matching trace."),
            ("The SLO is user-facing", "It is a ratio of good to total requests with a window and a budget."),
            ("The review changes the system", "It names why the system allowed the fault and two actions with owners."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a dashboard of CPU and memory, free-text log lines with no request id, and a review that ends with \"be more careful\".",
        "repair": "if you cannot get from a slow metric to a trace, check that the trace id is in the log context and that slow traces are kept by the sampler.",
    },
    "glossary": [
        ("Span", "One timed unit of work inside a trace, such as an HTTP call or a query, with attributes."),
        ("Trace", "The tree of spans for one request across every service it touched."),
        ("SLO", "Service level objective: a target share of good events over a window, such as 99.9% in 28 days."),
        ("Error budget", "The share of bad events an SLO allows; spending it is the signal to work on reliability."),
        ("Burn rate", "How fast the error budget is being used, relative to spending it evenly over the window."),
        ("Cardinality", "The number of distinct label combinations a metric has, each stored as a separate series."),
        ("Blameless review", "An incident write-up that asks why the system allowed a failure instead of who caused it."),
    ],
}

MODULE["deeper"] = [
    ("Tracing a Python service with OpenTelemetry", r"""
OpenTelemetry is the open standard for producing traces, metrics, and logs, with SDKs for most languages and exporters to most backends, such as
Jaeger, Tempo, or a vendor. Automatic instrumentation covers common libraries, and you add spans for your own steps:

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

provider = TracerProvider()
provider.add_span_processor(BatchSpanProcessor(ConsoleSpanExporter()))
trace.set_tracer_provider(provider)
tracer = trace.get_tracer("catalog")

def load_snapshot(dataset: str, version: str) -> list[str]:
    with tracer.start_as_current_span("load_snapshot") as span:
        span.set_attribute("dataset", dataset)
        span.set_attribute("version", version)
        with tracer.start_as_current_span("list_files") as child:
            files = list_files(f"s3://lake/{dataset}/{version}/")
            child.set_attribute("file_count", len(files))
        return files
```

Across a process boundary, the trace context travels in a <code>traceparent</code> HTTP header, defined by the W3C Trace Context standard. The
instrumented HTTP client adds it, and the instrumented server reads it, so the server's spans join the caller's trace. For a message queue, put the
same context in the message headers, so a consumer's work links back to the producer's request.

<code>BatchSpanProcessor</code> exports spans on a background thread, so tracing adds microseconds to a request, not a network call.
"""),
    ("Structured logs that join up", r"""
A free-text line such as <code>loaded 9,812 rows for eu_prices</code> is easy to write and hard to query. A structured line puts each fact in a field:

```python
import json, logging
from opentelemetry import trace

class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        ctx = trace.get_current_span().get_span_context()
        return json.dumps({
            "ts": self.formatTime(record, "%Y-%m-%dT%H:%M:%S"),
            "level": record.levelname,
            "msg": record.getMessage(),
            "trace_id": format(ctx.trace_id, "032x") if ctx.is_valid else None,
            **getattr(record, "fields", {}),
        })

log = logging.getLogger("loader")
log.info("loaded", extra={"fields": {"dataset": "eu_prices", "rows": 9812}})
```

Now you can count rows loaded per dataset per day, find every line for one trace, or alert when <code>rows</code> drops by half. Keep message text
fixed, such as "loaded", and put the variable parts in fields, so the same event always has the same message.

Log at the edges: one line per request or job with its outcome and duration, and one line per error with the exception. A loop that logs every row
fills the disk and hides the lines that matter.
"""),
    ("Histograms and percentiles that add up", r"""
Latency must be stored as a histogram, because percentiles cannot be averaged. If ten servers each report a p99, the mean of those ten numbers is not
the fleet's p99, and module 23 shows by how much it can be wrong. A histogram stores counts per bucket, such as requests under 10 ms, 25 ms, 50 ms, and
so on. Counts from many servers add up exactly, and you compute the percentile from the merged counts.

Choose bucket edges around your SLO threshold, so "share of requests under 300 ms" can be read directly from the 300 ms bucket. Prometheus-style
histograms are cumulative counters per bucket, and <code>histogram_quantile(0.99, sum by (le) (rate(latency_bucket[5m])))</code> estimates the fleet p99
from them. Newer exponential or native histograms pick buckets for you with a fixed relative error.

For a batch pipeline, record durations per stage and per run as well. A stage that takes 10% longer each week shows up in the histogram months
before it misses a deadline.
"""),
    ("Root-cause analysis without guessing", r"""
A root-cause analysis works backward from the symptom with evidence at each step, and it usually finds more than one cause. A useful routine:

1. Write the timeline from telemetry and chat: when it started, when it was noticed, each action, and when it ended. Times come from logs, not memory.
2. For the symptom, ask what had to be true for it to happen, and check each answer against data. "The query was slow" leads to "it listed 40,000
files", which leads to "the weekend job wrote small files", which leads to "nothing checks file counts before publishing".
3. Separate the trigger, the weekend job's change, from the conditions that let it hurt, the missing check and the lack of an alert on p99.
4. For each condition, write an action that removes it, with an owner and a date, and a way to prove it works, such as a test that fails on 10,000 files.

The "five whys" is a name for step 2, but stop when you reach something you can change, not at exactly five. And stop at the system, not at a person:
"Ana deployed on Friday" is a fact in the timeline, not a cause.
"""),
    ("The incident review document", r"""
A review is written within a few days, while memory is fresh, and shared widely. A one-page shape works for most incidents: a summary in three
sentences, the impact in numbers, such as 2.1% of requests over 300 ms for 3 hours and 14 researchers affected, the timeline, the contributing
causes, what went well, what went badly, and the actions.

Blameless does not mean nobody is responsible for the actions. It means the review assumes people acted sensibly with what they knew, and asks why
the system made the wrong action easy or the right information hard to find. Teams that punish people for incidents get fewer and vaguer reports,
which makes the next incident longer.

Track the actions like any other work. A review whose actions sit open for a quarter teaches the team that reviews are paperwork. Module 27 covers
leading the incident itself; this document is how the lesson outlives it.
"""),
    ("Observability for data pipelines", r"""
A pipeline's users care about data, so its telemetry should describe data as well as tasks. For each dataset, record four signals: freshness, the age
of the newest published partition; volume, rows per run against recent runs; schema, columns and types against the contract; and quality, the share
of rows passing each check, such as non-null prices.

Emit them as metrics labelled by dataset, so one dashboard and one alert rule covers every dataset. A freshness SLI, such as published by 06:00 on 99%
of business days, is the pipeline's equivalent of a latency SLO.

Put a trace around each run too. A run is a trace and each task a span, with the input and output partitions as attributes. When a run is slow, the
trace shows whether the time went to waiting for a vendor file, to a shuffle, or to the write, which saves guessing across several systems' logs.
"""),
]

MODULE["interview"] = [
    ("Your API's p99 latency doubled this morning and nothing was deployed. How do you find out why?", r"""
Confirm the change on the latency histogram and narrow it down by endpoint, status, and instance. Then pull traces from the slow window, kept by a
tail sampler, and compare their spans with normal traces to find which call grew. Check what that dependency changed: data size, a vendor, a config
push, or traffic mix. Logs on the slow span give details such as row or file counts. Mitigate first if users are hurting, then write up the cause.
"""),
    ("How would you choose an SLO for an internal dataset catalog used by researchers?", r"""
Start from what users notice: researchers in notebooks notice waits over about a second, and nightly jobs notice failures. So I would pick two SLIs,
the share of requests that succeed, and the share under 300 ms, measured at the load balancer. I would set targets a little better than current
performance, such as 99.9% over 28 days, agree them with the research leads, and review them each quarter against complaints and the error budget.
"""),
    ("What is the difference between monitoring and observability?", r"""
Monitoring checks known failure modes with predefined dashboards and alerts, such as error rate above a threshold. Observability is the ability to answer
new questions about the system's behaviour from its telemetry without shipping new code, which needs rich, linked data: traces with attributes,
structured logs, and high-resolution metrics. You need monitoring to be told something is wrong, and observability to find out why when the cause is new.
"""),
    ("Walk me through a production incident you handled and the root-cause analysis.", r"""
Give the impact in numbers and the timeline first. Then show the chain of evidence: what the metrics showed, which trace or log pointed at the cause, and
how you confirmed it. Separate the trigger from the conditions that let it hurt. Name the actions, who owned them, and how you proved each one worked.
End with what changed in the team's practice, such as a new check in CI or an alert on a data signal.
"""),
    ("How do you avoid alert fatigue on a team that runs 30 pipelines?", r"""
Page only on user-facing symptoms with a runbook: freshness and quality SLOs burning, not individual task retries. Send everything else to tickets or a
daily digest. Review every page weekly and delete or fix alerts that were not actionable. Use one rule template for all datasets so thresholds are
consistent, and route each dataset's alerts to its owning team so nobody is paged for data they cannot fix.
"""),
]

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('23-low-latency-basics',
     'Averages hide slow requests, and percentiles from different servers cannot be averaged.',
     'How should each instance record latency so a dashboard can show a correct fleet-wide p99?',
     "As histograms with fixed buckets on every instance, which can be summed across instances and over time, then the percentile computed from the merged histogram. Averaging each instance's p99 gives a number that means nothing, and storing raw samples costs too much. Pick buckets that cover the SLO threshold finely, so the alert compares against an exact bucket edge."),
    ('17-reliable-pipelines',
     'A pipeline should be watched by what its data looks like, as well as by whether its jobs ran.',
     'Name three data signals that would have caught a stale price file before a researcher did.',
     "Freshness: the newest business date in the published table is today. Volume: today's row count is within a few percent of the recent average. Change: the share of prices that differ from yesterday's is above a floor, since identical prices across a market mean a stale copy. Each signal compares data with an expectation, and each can page before publication."),
]
