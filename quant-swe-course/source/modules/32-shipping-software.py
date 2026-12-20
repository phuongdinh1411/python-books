MODULE = {
    "id": "32-shipping-software",
    "lede": "Ship code that builds the same way everywhere, passes checks before it merges, deploys without downtime, and changes the database safely, with AI coding agents inside that process instead of around it.",
    "diagram": {
        "alt": "A pipeline: commit, then lint and type check, unit tests, build image, deploy to staging with contract tests, then canary to 5% of production, then full rollout.",
        "figcaption": "Each stage is cheaper than the next, so it should catch what it can. A change reaches all users only after every earlier gate has passed.",
        "spec": {
            "archetype": "pipeline",
            "title": "From commit to production",
            "boxes": [
                {"label": "Checks", "sub": "ruff, mypy, 90 s"},
                {"label": "Tests", "sub": "pytest, 4 min"},
                {"label": "Image", "sub": "locked deps, tagged"},
                {"label": "Canary", "sub": "5%, watch SLO"},
            ],
            "caption": "Fast checks first. The canary compares error rate and latency with the old version before the rest of traffic moves.",
        },
    },
    "example": (
        "Suppose a pipeline service works on every laptop and fails in production with an ImportError on a Monday. Its requirements file lists "
        "<code>pyarrow>=14</code>, and a new pyarrow release came out on Sunday. The production image was rebuilt that night and picked up the new "
        "version, which dropped a function the service used. Nothing in the code changed, and nobody could reproduce the failure locally."
    ),
    "metaphor": (
        "A build without locked versions is like a recipe that says \"some flour\" and \"bake until done\". Each cook gets a slightly different cake, and when one "
        "goes wrong nobody can say why. A locked build is a recipe with brands, weights, and oven settings, so the same recipe gives the same cake in every kitchen."
    ),
    "test": (
        "Change one condition: the service is built from a lock file that pins every package to an exact version and hash. Predict what Sunday's pyarrow "
        "release does to Monday's image, and what a developer must do to move to the new version."
    ),
    "grid": [
        ("How do you change running software every day without breaking it?",
         ["Each change can break code, the build, or the data.",
          "Users notice the breaks you catch only in production."]),
        ("Make every build repeatable and every change pass gates before users see it.",
         ["Lock files and images make builds the same everywhere.",
          "Checks, tests, and canaries catch problems at rising cost."]),
        ("Lock files, type checks, tests, CI pipelines, images, rollouts, and migrations.",
         ["CI runs the same gates on every change.",
          "A rollout moves traffic to the new version in steps."]),
        ("The same commit must build the same artifact, and every deploy must be reversible.",
         ["Pin exact versions with hashes in a lock file.",
          "Keep the old version ready until the new one proves itself."]),
        ("A requirements file allows any pyarrow at version 14 or above.",
         ["A Sunday release breaks Monday's rebuilt image.",
          "A lock file would have kept the tested version."]),
        ("Database changes cannot be rolled back as easily as code.",
         ["Dropping a column destroys data the old code still reads.",
          "So schema changes go in expand and contract steps."]),
    ],
    "teach_back": (
        "Shipping safely means the same commit always builds the same thing and every change passes gates before users see it. I pin every dependency in a lock "
        "file and build an image from it, so production runs what CI tested. CI runs fast checks first, linting and mypy, then tests, then builds the image. A "
        "deploy goes to a small share of traffic first and moves on only if errors and latency match the old version. The database is the hard part, since you "
        "cannot roll back a dropped column, so I change schemas in steps that old and new code can both run against. AI coding agents fit inside the same gates: "
        "their code is reviewed and tested like anyone's."
    ),
    "core": [
        ("Builds that repeat: packaging and lock files", r"""
A Python project declares its direct dependencies in <code>pyproject.toml</code>, with ranges such as <code>pyarrow>=14</code>. Ranges are right for a
library, because its users need room to combine it with other packages. For a service or a pipeline, a range means each build can pick different
versions, so the image you test on Friday is not the one you ship on Monday.

A lock file records the exact version and hash of every package, direct and indirect, that the resolver chose. Tools such as uv, Poetry, and pip-tools
produce one: <code>uv lock</code> writes <code>uv.lock</code>, and <code>uv sync --locked</code> installs exactly that set or fails if the lock is out of
date. Commit the lock file. Upgrades become a pull request that changes it, which CI tests like any other change.

Build the image from the lock file, tag it with the commit hash, and deploy that tag. Then "what is running in production" has one answer, the commit,
and you can rebuild or inspect that exact image a year later.
"""),
        ("Gates in CI, cheapest first", r"""
Continuous integration runs the same checks on every change before it merges. Order them by cost, so most failures are caught in the first minutes.

Formatting and lint, with a tool like ruff, take seconds and catch typos, unused imports, and risky patterns. A type check with mypy or pyright takes
a minute and catches wrong arguments, missing None checks, and mixed-up units if your types carry them, as module 9 suggests. Unit tests with pytest
run next, then slower integration tests against a real PostgreSQL or Kafka in containers. Contract checks, such as the breaking-change check for APIs
in module 28 and schema checks for datasets in module 30, run in the same pipeline.

Keep the main branch always releasable. Small pull requests merge several times a day, behind feature flags if the feature is not finished, which
keeps each change small enough to review and easy to revert. A suite that takes 40 minutes gets skipped or batched, so treat CI speed as a feature:
split slow tests, cache dependencies, and run tests in parallel.
"""),
        ("Deploys that can be undone", r"""
A rolling deploy replaces instances a few at a time, so some users see the new version while others still use the old one. Both versions must work
at once, against the same database and the same message formats, which is why compatibility rules from module 28 apply to your own services too.

A canary sends a small share of traffic, say 5%, to the new version, and compares its error rate and latency with the old version for a set period.
If the canary is worse, traffic goes back and the deploy stops; if not, the share grows to 25%, 50%, and 100%. Blue-green keeps two full environments
and switches all traffic at once, with the old one kept warm for an instant switch back.

Feature flags separate deploying code from turning it on. New code ships switched off, is turned on for one team, then for everyone, and can be turned
off in seconds without a deploy. Remove a flag once its feature is fully on; old flags turn into hidden branches nobody tests.
"""),
    ],
    "small_case": r"""
A team renames a column from <code>px</code> to <code>price_ticks</code> in a table read by a service with 10 instances.

In one step: deploy code that reads <code>price_ticks</code> and run <code>ALTER TABLE ... RENAME COLUMN</code>. During the rolling deploy, the 7 old
instances still running query <code>px</code>, which no longer exists, so 70% of requests fail for the few minutes the rollout takes. Rolling back the
code does not help, because the column is now named <code>price_ticks</code>.

In expand and contract steps:
1. Expand: add <code>price_ticks</code>, and deploy code that writes both columns and reads <code>px</code>.
2. Backfill <code>price_ticks</code> from <code>px</code> for old rows, in batches.
3. Deploy code that reads <code>price_ticks</code>. Any instance, old or new, works at every moment.
4. Contract: once no code reads <code>px</code>, stop writing it, and drop it in a later release.

Four deploys instead of one, and no step has a moment where running code meets a schema it cannot use. Each step can be rolled back on its own.
""",
    "campus": (
        "A data team's nightly job breaks twice a month on dependency changes that nobody made. You move the project to <code>pyproject.toml</code> with a "
        "<code>uv.lock</code>, build one image per commit, and add a weekly automated pull request that upgrades the lock file and runs the full test suite. "
        "Upgrades now arrive as reviewed changes, and the surprise failures stop."
    ),
    "boundary": (
        "Canaries and staged rollouts need enough traffic to compare. A batch job that runs once a night has no 5% of traffic, so it gets a shadow run instead: the "
        "new version writes to a separate table, and a comparison with the current output gates the switch."
    ),
    "trap": r"""
The tempting belief is that a change that passed CI is safe to ship all at once. It is tempting because the tests are green and the change looks small,
and staged rollouts feel slow.

The rename in the small case would pass every test, because each test runs one version of the code against one version of the schema. The failure
lives in the minutes when two versions run together, which tests rarely model. Production also has data, traffic, and configuration that CI does not.

The repair is to plan each change for the mixed period. Ask whether old code works with the new schema and new messages, and whether new code works with
the old ones. If either answer is no, split the change into expand and contract steps. Ship behind a flag or a canary, and watch the same SLO that
module 29 defines, so production can say no before every user is affected.
""",
    "moves": [
        ("make-it-deterministic",
         "Make the build an input you control. Pinning every package in a lock file turned \"the image changed overnight\" into \"the lock file changed in pull request 412\", "
         "which you can review, test, and revert."),
        ("write-the-slow-version",
         "Write the slow version first and compare. Code from an AI agent, like any fast rewrite, is checked against a trusted reference or an existing test suite before "
         "anyone relies on it."),
    ],
    "recall": [
        "Why should a service use a lock file while a library uses version ranges?",
        "In what order should CI gates run, and why?",
        "What are the expand and contract steps for renaming a column?",
    ],
    "show": (
        "Draw the path from a commit to production for a project you know. Mark each gate, its time, and what it catches. Then name one kind of failure that "
        "passes every gate today, and the cheapest gate that would catch it."
    ),
    "practice": {
        "worked": r"""
A team wants to make a nullable column <code>venue</code> required. In one step, the <code>ALTER TABLE ... SET NOT NULL</code> fails on old rows with nulls and
can lock a big table while PostgreSQL checks every row. In steps: deploy code that always writes venue; backfill old nulls in batches; add a
<code>CHECK (venue IS NOT NULL) NOT VALID</code> constraint, then <code>VALIDATE CONSTRAINT</code>, which checks rows without blocking writes; and only then set NOT NULL.
""",
        "faded": {
            "prompt": r"""
CI has four gates: lint 30 s, type check 60 s, unit tests 5 min, integration tests 15 min. Lint catches 30% of failing changes, type check 20%, unit tests 35%,
and integration tests 15%. Gates run in order and stop at the first failure. Finish: how long does an average failing change wait for its result, and how
long if integration tests ran first?
""",
            "solution": r"""
In order: 0.30 × 0.5 + 0.20 × 1.5 + 0.35 × 6.5 + 0.15 × 21.5 = 0.15 + 0.30 + 2.275 + 3.225 = 5.95 minutes. With integration first, every failure waits at least
15 minutes: 0.15 × 15 + 0.30 × 15.5 + 0.20 × 16.5 + 0.35 × 21.5 = 2.25 + 4.65 + 3.30 + 7.525 = 17.7 minutes, about three times longer.
""",
        },
        "independent": {
            "prompt": r"""
Your team will start using an AI coding agent to write pipeline code and tests. Write five rules for how its changes reach production, and say what each rule
protects against.
""",
            "model": r"""
Its changes go through the same pull request, CI, and review as anyone's, so no gate is skipped. A human who understands the change is the author of record, so
someone can answer for it at 3 a.m. Tests for new logic are written or checked by a person, since an agent can write tests that agree with its own bug. It gets no
production credentials, and its sandbox has no secrets, so a bad command cannot touch real data. The repository has a short context file with conventions, commands,
and banned patterns, so its output matches the team's standards.
""",
        },
        "transfer": {
            "prompt": r"""
A restaurant chain wants to change a recipe across 200 branches without a bad week of complaints. Using this module's ideas, how would you roll it out?
""",
            "model": r"""
Write the new recipe down exactly, with weights and suppliers, like a lock file. Try it in a test kitchen first, then in 10 branches as a canary, and compare
complaints and sales with branches still on the old recipe. Keep the old ingredients in stock until the new one has run everywhere for a while, so any branch can
switch back. Retire the old recipe only when no branch uses it.
""",
        },
    },
    "quizzes": [
        {
            "q": "A service's pyproject.toml lists pyarrow>=14 and its image is rebuilt nightly. What is the most direct way to stop surprise breakage?",
            "options": [
                "Commit a lock file with exact versions and hashes, and build images only from it.",
                "Change the range to pyarrow>=14,<15 so that only the bug-fix releases of pyarrow get installed.",
                "Stop rebuilding the image nightly and rebuild it only when the code itself changes.",
            ],
            "correct": 0,
            "explain": "A lock file pins every package, including indirect ones, so the same commit gives the same image. A tighter range still lets indirect dependencies move. Fewer rebuilds just delay the same surprise to the next code change.",
        },
        {
            "q": "Why run lint and type checks before integration tests in CI?",
            "options": [
                "They are far cheaper and catch many failures, so most bad changes fail within a minute.",
                "Integration tests cannot start until the type checker has finished producing the compiled code they run.",
                "Lint failures make integration tests flaky, so they would report the wrong cause.",
            ],
            "correct": 0,
            "explain": "Ordering by cost means a typical failure is reported in seconds instead of a quarter of an hour. Python type checkers do not compile anything, and lint problems do not make integration tests flaky.",
        },
        {
            "q": "During a rolling deploy, old and new instances run together. Which change is unsafe to make in one step?",
            "options": [
                "Renaming a column that the old code still reads in its queries.",
                "Adding a nullable column that only the new code reads and writes.",
                "Adding an index that speeds up a query the new code introduces.",
            ],
            "correct": 0,
            "explain": "Old instances still query the old name and fail until they are replaced, and rolling back the code does not restore the column. A new nullable column and a new index are invisible to old code.",
        },
        {
            "q": "A canary at 5% of traffic shows an error rate of 0.4% against 0.1% for the old version. What should happen?",
            "options": [
                "Move the canary's traffic back to the old version and stop the rollout to investigate.",
                "Continue the rollout, since 0.4% is still a small share of requests overall.",
                "Raise the canary to 50% to get enough traffic for a more reliable comparison.",
            ],
            "correct": 0,
            "explain": "Four times the error rate of the old version is a clear regression, and the canary exists to stop exactly this before all users see it. Expanding it would spread the harm.",
        },
        {
            "q": "An AI coding agent writes a new function and its unit tests in one change, and all tests pass. What is the main remaining risk?",
            "options": [
                "The tests may encode the same misunderstanding as the code, so they agree on a wrong answer.",
                "Code written by an agent always runs slower than code written by a person, so it needs profiling.",
                "The tests will become flaky because generated tests depend on random data at run time.",
            ],
            "correct": 0,
            "explain": "When one author writes both code and tests from the same understanding, the tests check consistency rather than correctness. A person should check the tests against the requirement or a trusted reference. Speed and flakiness depend on the code, not on who wrote it.",
        },
    ],
    "build": {
        "goal": "A small Python service repository with a locked build, a CI pipeline, a container image, and a two-step schema migration, plus a written policy for AI agent changes.",
        "steps": [
            "Create pyproject.toml and uv.lock, and a Dockerfile that installs with uv sync --locked in a build stage and copies only the environment and code into a slim runtime stage.",
            "Write a CI workflow, for GitHub Actions or GitLab CI, that runs ruff, mypy, and pytest in that order, then builds the image tagged with the commit hash.",
            "Add an integration test that runs against PostgreSQL in a service container, and a migration in two releases that renames a column with expand and contract.",
            "Write a one-page AGENTS.md with the project's commands, conventions, and rules for agent-written changes, and use an agent for one small change under those rules.",
        ],
        "check": "two builds of the same commit install identical package versions, a failing type check stops the pipeline before tests run, and the migration test shows old and new code both working against the expanded schema.",
        "stretch": "add a weekly job that upgrades the lock file in a pull request, and a canary step that compares error rates of two image tags in a test environment.",
        "mine": (
            "List the last three production failures in a project you know. For each, name the earliest gate that could have caught it, and say whether that gate exists today."
        ),
        "rubric": [
            ("Builds repeat", "Same commit, same package versions, image tagged by commit."),
            ("Gates run cheapest first", "Lint and types fail before tests run."),
            ("Schema change is safe mid-rollout", "Old and new code both pass against each schema step."),
            ("Agent use is governed", "Written rules exist and one agent change followed them through review."),
        ],
        "threshold": "all four rows pass.",
        "weak": "a requirements.txt with ranges, a CI job that only runs tests, and a migration that renames the column in the same release as the code.",
        "repair": "if two builds differ, check that the Dockerfile uses the lock file with a flag that fails when it is stale; if the migration breaks old code, split it into a separate expand release.",
    },
    "glossary": [
        ("Lock file", "A file that pins the exact version and hash of every dependency so builds repeat."),
        ("Continuous integration", "Running the same checks automatically on every change before it merges."),
        ("Canary release", "Sending a small share of traffic to a new version and comparing it with the old before going further."),
        ("Feature flag", "A switch that turns code on or off at run time, separating deploy from release."),
        ("Expand and contract", "Changing a schema in steps so old and new code both work at every moment."),
        ("Infrastructure as code", "Describing servers, networks, and services in versioned files that a tool applies."),
        ("Multi-stage build", "A Dockerfile that builds in one image and copies only the results into a smaller runtime image."),
    ],
}

MODULE["deeper"] = [
    ("A container image for a Python service", r"""
A container image packages the code, the Python version, and the locked dependencies, so the same artifact runs on a laptop, in CI, and in production.
A multi-stage build keeps the runtime image small and free of build tools:

```dockerfile
FROM python:3.13-slim AS build
COPY --from=ghcr.io/astral-sh/uv:0.8 /uv /bin/uv
WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY src ./src
RUN uv sync --locked --no-dev

FROM python:3.13-slim
WORKDIR /app
COPY --from=build /app /app
ENV PATH="/app/.venv/bin:$PATH"
USER 1000
CMD ["uvicorn", "catalog.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

Copying the lock file before the code means Docker reuses the dependency layer when only code changes, so rebuilds take seconds. Running as a
non-root user limits what a compromised process can do. Pin the base image too, by digest for production, so the operating system layer is as
repeatable as the Python packages.

Inside a container, module 11's limits apply: memory limits trigger the OOM killer with exit code 137, and CPU quotas can throttle a process that
thinks it has the whole machine.
"""),
    ("A CI pipeline, written out", r"""
A CI file describes the gates as jobs. A GitHub Actions version of this module's pipeline:

```yaml
name: ci
on: [pull_request, push]
jobs:
  check:
    runs-on: ubuntu-latest
    services:
      postgres:
        image: postgres:16
        env: { POSTGRES_PASSWORD: test }
        ports: ["5432:5432"]
    steps:
      - uses: actions/checkout@v4
      - uses: astral-sh/setup-uv@v6
      - run: uv sync --locked
      - run: uv run ruff check .
      - run: uv run mypy src
      - run: uv run pytest -q -m "not integration"
      - run: uv run pytest -q -m integration
        env: { DATABASE_URL: "postgresql://postgres:test@localhost:5432/postgres" }
  image:
    needs: check
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: docker build -t catalog:${{ github.sha }} .
```

GitLab CI and Jenkins express the same thing as stages. Whatever the tool, the pipeline file lives in the repository, so changes to the gates are
reviewed like code, and the main branch can require every gate to pass before a merge.
"""),
    ("Type checking that pays for itself", r"""
Type hints are documentation that a tool checks. mypy reads them and reports calls that cannot work, such as passing <code>str | None</code> where a
<code>str</code> is required, before the code runs. On a large codebase, start with the modules people change most, and turn on strict options one at
a time: <code>disallow_untyped_defs</code> for new code, then <code>strict_optional</code> everywhere.

```python
from typing import NewType

PriceTicks = NewType("PriceTicks", int)
Shares = NewType("Shares", int)

def notional(px: PriceTicks, qty: Shares, tick: int) -> int:
    return px * qty * tick

notional(Shares(300), PriceTicks(10_125), 1)   # mypy: argument 1 has incompatible type
```

<code>NewType</code> costs nothing at run time and stops units being swapped, as module 9 describes. Pydantic models at the edges, such as API
requests and vendor files, check types at run time where data comes from outside, and the checked objects then flow through typed code inside.
"""),
    ("Infrastructure as code", r"""
The servers, buckets, queues, and permissions a service needs should be described in files and applied by a tool, not clicked together in a console.
Terraform describes cloud resources declaratively; <code>terraform plan</code> shows what would change, and <code>terraform apply</code> makes the
change. Ansible describes steps to configure machines. Kubernetes manifests or Helm charts describe how containers run.

The gain is the same as a lock file: the environment is a reviewed, versioned input. A plan in the pull request shows that a change will destroy and
recreate a database, before anyone applies it. A new environment for testing is a copy of the same files with different variables, so staging matches
production in shape.

Keep secrets out of these files. Reference them from a secret store, such as Vault or the cloud provider's secret manager, and give each service
only the permissions it needs.
"""),
    ("Working with AI coding agents", r"""
AI coding agents can write code, tests, migrations, and documentation from a description, and run commands to check their work. Used well, they
take the slow, well-specified parts of a change, such as a test matrix, a migration boilerplate, or a first draft of a runbook, and leave people the
decisions. Used badly, they produce plausible code at a rate nobody can review.

A few practices keep them inside the process. Give them a short context file in the repository, often <code>AGENTS.md</code>, with the build and test
commands, conventions, and patterns to avoid, so their output fits the codebase. Ask for small changes with a stated check, such as "make this failing
test pass without changing the test". Read every diff as you would a colleague's, and own it once you merge it. Keep tests for new behaviour under
human control or check them against a reference, because an agent that misunderstands the requirement writes tests that agree with its mistake.

Run agents in a sandbox without production credentials or secrets, and treat text they read, such as issue comments or web pages, as untrusted
input that might contain instructions. Measure the result the way module 27 measures any team change: review time, defect rate, and time to ship,
before and after.
"""),
    ("Releasing data and models", r"""
For a data platform, a release can be a new dataset version or a new transformation as well as new service code. The same ideas apply. Pin inputs:
the code commit, the lock file, and the input dataset versions together define an output. Gate it: audits from module 17 run before publish. Stage it:
a shadow run writes the new version next to the current one, and a comparison of row counts, key coverage, and value distributions decides whether
to switch readers.

Keep the previous version readable after the switch, so rolling back is a pointer move. And record lineage, so if a release turns out to be wrong you
know every downstream output that used it, which is problem p20's first hour.
"""),
]

MODULE["interview"] = [
    ("How would you set up CI/CD for a team of eight working on a data platform service?", r"""
Trunk-based development with small pull requests and a protected main branch. CI runs lint and type checks, unit tests, then integration tests against
real dependencies in containers, plus API and data contract checks, and builds one image per commit from a lock file. Deploys go to staging
automatically and to production through a canary that compares error rate and latency with the current version. Feature flags for unfinished work,
and a target of CI under ten minutes so nobody skips it.
"""),
    ("How do you change a database schema with zero downtime?", r"""
Expand and contract. Add new columns or tables in a way old code ignores, deploy code that writes both shapes, backfill in batches, switch reads to the
new shape, then stop writing the old one and drop it in a later release. Each step is compatible with the code before and after it, so a rolling
deploy and a rollback both work. For constraints on big PostgreSQL tables, add them as NOT VALID and validate separately to avoid long locks.
"""),
    ("How do you use AI coding agents in your work, and what guardrails do you put around them?", r"""
I use them for well-specified tasks with a clear check, such as tests for an existing function, migrations, refactors with a passing suite, and first
drafts of docs, and I review every diff as if a colleague wrote it. Guardrails: the same CI and review as human code, a context file with our
conventions, no production credentials, tests for new behaviour checked by a person, and tracking defect rates so we know whether it helps.
"""),
    ("A deploy went out and error rates doubled. What should already be in place, and what do you do?", r"""
A canary should have caught it at 5% and rolled back automatically. If it reached everyone, roll back first: the previous image tag is one command,
and the schema must still be compatible because changes are expand and contract. Then compare the two versions' diffs and the traces of failing
requests, write the review, and add the missing check, for example a canary metric that would have caught this error.
"""),
]

# Questions that build on an earlier lesson: (earlier module, its general idea as a hint, question, model answer).
MODULE["connect"] = [
    ('14-databases',
     'Some schema changes lock a live table or break code that still uses the old shape.',
     'Sequence a column rename across several deploys so a rolling deploy, with old and new code running together, never breaks.',
     'Expand, migrate, contract. First add the new column and deploy code that writes both and reads the old one. Backfill the new column in batches. Deploy code that reads the new one. Once no running version reads the old column, stop writing it, and in a later deploy drop it. At every step, the old and new versions running together both work.'),
    ('08-testing-money-code',
     'A test is only useful if it can fail, and tests written with the code can share its mistake.',
     'An AI coding agent wrote a function and its tests, and all tests pass. How do you decide whether the tests are worth keeping?',
     "Read the tests before the code, and ask where each expected value came from: a hand calculation, a spec example, or an oracle, not the code's own output. Break one line of the code on purpose and confirm a test fails. Add one property or oracle test the agent did not write. The agent's tests then become evidence rather than a mirror of its assumptions."),
]
