# Week 6 — Technical Leadership, RFC Defense, and the Final Interview Loop

[Guide index](guide.md) · [Previous: coding](week-05-coding.md)

**Preparation checkpoint:** use the local [question bank and tracker](interview-practice.md) as practice prompts, not verified interview rounds. Keep one [mistake/evidence log](interview-practice.md#mistake-and-evidence-log) in python-books. Role-dependent AI and finance awareness live in the [foundation chapter](backend-data-foundations.md#7-role-dependent-ai-tooling-and-finance-awareness). This chapter closes either route. Turn the evidence sheets into resume bullets and a "why this company" answer with the [application kit](application-kit.md), and prepare the opening pitch and short lead prompts with the [behavioural starter](behavioral-starter.md).

## In 60 seconds

- **Senior/lead evidence:** the right problem and success criteria, sound decisions under stated uncertainty, measurable reliability/cost improvements, cross-team ownership, and engineers who no longer depend on you.
- **Two architecture sheets:** problem, constraints, baseline, architecture, your role, two rejected alternatives, correctness, reliability, measured result, and retrospective. Present them as an 8-minute overview, then invite a deep dive.
- **Metrics survive scrutiny only with a baseline and timeframe.** If you did not measure it, say what you observed and what you would instrument now; never invent numbers.
- **STAR+L:** prepare 90-second and 3–5-minute versions, spend most of the time on actions, and separate "I decided" from "we delivered."
- **Always have a failure story and, for a lead role, a people story:** a wrong call you owned and what changed afterward; a struggling engineer, a hiring decision, or a stakeholder you said no to.
- **Incidents:** the commander coordinates while others debug. Bad-but-readable data can be worse than an outage: freeze publication, serve the last approved release, and end with a blameless review.
- **Defending an RFC:** restate the objection → name the invariant it threatens → separate evidence from assumption → compare an alternative → offer a reversible experiment → record the decision.

**Do not confuse**

| Pair | Difference |
|---|---|
| "I" vs "we" | Decisions and work you personally owned vs what the team delivered |
| Incident commander vs operations lead | Coordinates roles, priorities, and communication vs drives the technical mitigation |
| Trigger vs causal mechanism | What started the incident vs why the controls allowed broad impact |
| Blocking objection vs preference | Threatens correctness or an invariant vs a style or taste disagreement |
| Local lab vs production ownership | A practiced design vs a system you operated; never present one as the other |

**Priority:** Must — Sections 2, 3, 5, 9, 11, 12 · Should — 4, 6, 7, 8, 10, 13 · Final check — Section 14

> **Say this in the interview:** "Here is the problem, the two options we rejected and why, what I personally owned, the measured result against the baseline, and what I would change today."

## 1. What senior/lead evidence looks like

For this preparation track, practice showing that you can:

- Define the right problem, constraints, and success criteria.
- Make a technically sound decision without hiding uncertainty.
- Improve correctness, reliability, cost, or delivery—not only add features.
- Establish ownership across teams and timezones.
- Develop engineers and reduce dependence on one expert.
- Handle incidents and migrations with a clear recovery path.

Lead does not mean selecting more technologies or claiming you personally implemented everything.

## 2. Two architecture deep-dives

Choose projects you know in depth and can discuss without breaching confidentiality. Ideally select complementary examples, such as a correctness-sensitive ingestion platform and a performance/multi-tenant compute system.

### One-page evidence sheet for each project

| Section | What to record |
|---|---|
| Business problem | Who needed what, and what was broken or expensive? |
| Constraints | Delivery deadline, scale, budget, compliance, team skills, existing dependencies |
| Baseline | Previous latency/error/cost/maintenance burden and how measured |
| Architecture | Data flow, control flow, authoritative stores, boundaries, ownership |
| Your role | Decisions you owned, code/design you contributed, influence you exercised |
| Alternatives | Two credible options and why they lost under the constraints |
| Correctness | Key invariants, transaction boundaries, versioning, validation |
| Reliability | Failure modes, recovery, rollout/rollback, observability |
| Result | Measured impact over a stated period, plus uncertainty/caveats |
| Retrospective | What changed, what surprised you, what you would redesign |

A simple text/block diagram is enough if it clearly shows data direction, storage, trust boundaries, and ownership. Bring a detailed version for follow-up questions, but do not narrate every component during the overview.

### Eight-minute overview

| Time | Content |
|---|---|
| 0:00–1:00 | User/business need, constraints, scale |
| 1:00–2:30 | Architecture and one record/request moving through it |
| 2:30–4:30 | Two important decisions and rejected alternatives |
| 4:30–6:00 | Correctness/reliability and one meaningful failure mode |
| 6:00–7:00 | Your contribution and measured results |
| 7:00–8:00 | Lessons and what you would change today |

Do not describe every technology before explaining why the system exists. Invite a deep dive after the overview.

### Metrics that can survive scrutiny

- **Throughput:** rows/bytes per unit time, source and peak/average context.
- **Latency:** p50/p95/p99 for a named query mix and concurrency.
- **Freshness:** publication-to-approved-visibility, not merely task completion.
- **Quality:** reconciliation failures, duplicate/correction rates, incidents, coverage.
- **Cost:** total and per-unit costs including requests, egress, retries, staff effort where relevant.
- **Delivery:** migration duration, adoption, lead time, rollback rate, support load.

Always state the baseline and timeframe. “Reduced cost 40%” needs old/new spend, workload comparability, whether usage changed, and whether costs moved to another team. If measurements were unavailable, say what you observed and what you would instrument now. Do not invent metrics to make the story stronger.

### Likely technical follow-ups to rehearse

1. What happened if the service died between those two writes?
2. How did you know the output was right?
3. What was the first bottleneck at 10× load?
4. Why did you choose that storage/order/partition key?
5. How did schema and reference-data changes affect historical results?
6. Which decisions were reversible, and which were expensive to change?
7. How did you roll back without losing or duplicating committed data?
8. Where did your original model turn out to be wrong?
9. What did you build versus adopt, and who operated it?
10. What did the team do that you could not have done alone?

Connect your answers to the earlier weeks: point-in-time semantics, publication gates, bounded memory, resource isolation, and versioned inputs.

## 3. STAR+L: use it as an evidence structure

- **Situation:** context, stakes, and stakeholders.
- **Task:** your responsibility and the specific outcome needed.
- **Action:** your choices, sequence, collaboration, and trade-offs.
- **Result:** measurable or otherwise concrete outcome.
- **Learning:** what changed in your approach afterward.

Prepare a 90-second version and a 3–5-minute version. Allocate most time to actions and evidence, not lengthy background. Distinguish “I proposed/implemented/decided” from “we delivered.” Credit collaborators explicitly.

## 4. Story 1 — Influence across teams without authority

### What the story should demonstrate

You understood different teams' incentives, established a shared decision process, and reduced adoption risk rather than simply winning an argument.

### Preparation questions

- Which teams owned producers, consumers, infrastructure, and support?
- What did each team fear: regressions, migration effort, new dependencies, control loss?
- What evidence changed the decision?
- Did you pilot on a representative but reversible workload?
- How were compatibility, data reconciliation, and rollback handled?
- How did you keep ownership clear after launch?

### Example action sequence to adapt to real experience

```text
map stakeholders and conflicting requirements
  -> document shared success criteria
  -> compare options on representative workloads
  -> pilot with one willing consumer
  -> shadow/dual-run and reconcile output
  -> publish migration tooling and support ownership
  -> staged rollout with stop conditions
```

This is a preparation pattern, not a story to claim you lived. For an Arrow/Polars migration, include type/null/decimal compatibility and researcher workflow changes; for a lakehouse migration, include historical versions, catalog access, and retention.

**Weak answer:** “I convinced everyone Iceberg was better.”

**Stronger evidence:** what objections you incorporated, what benchmark disproved an assumption, which consumers delayed migration for valid reasons, and how you managed that exception.

## 5. Story 2 — High-severity data incident

### Distinguish incident command from debugging

An incident commander coordinates response, priorities, ownership, and communication. The operations lead drives mitigation, and the communications lead manages updates. One person may hold several roles in a small incident, but role separation helps as complexity grows. [Source: Google SRE incident response](https://sre.google/workbook/incident-response/).

For a data platform, bad-but-readable output can be more dangerous than an obvious outage. Determine whether to halt publication, block affected queries, or serve a clearly stale approved release.

### Response sequence

1. Declare severity and identify affected datasets, consumers, and time ranges.
2. Assign command, operations, communications, and note-taking roles.
3. Freeze unsafe publication or rollback to a verified approved release.
4. Preserve raw inputs, logs, versions, and candidate outputs for investigation.
5. Communicate impact, mitigation, unknowns, owners, and next update time.
6. Test hypotheses from evidence; distinguish correlation from causal proof.
7. Repair/reprocess with reconciliation and explicit approval.
8. Notify downstream users that derived results may need reruns.
9. Produce a blameless review with owners, due dates, and verification criteria.

### Status update template

```text
Impact: affected dataset/region/users and known incorrect or stale interval.
Current state: publication halted / last approved release served / unavailable.
Mitigation: action taken and evidence it is working.
Unknowns: what is still being investigated; no speculative root cause.
Owners: operations and communications leads.
Next update: time, even if the investigation has not finished.
```

### Postmortem depth

Capture trigger, causal mechanism, contributing conditions, detection gap, mitigation, recovery validation, and systemic actions. “Engineer made a mistake” does not explain why controls allowed broad impact.

Good actions include contract checks, safer rollout, isolation, reconciliation, runbook exercises, and alert ownership. Avoid a list consisting only of “be more careful” or unrelated tooling purchases. Discuss whether prevention actually reduced repeat risk.

## 6. Story 3 — Pragmatic build versus buy

Evaluate capabilities and lifecycle costs, not brand names.

| Dimension | Questions |
|---|---|
| Functional fit | Does it meet temporal correctness, query, scheduling, or workflow requirements? |
| Integration | Does it support existing catalogs, schemas, identity, languages, deployment? |
| Reliability | What failure/recovery semantics are guaranteed, and by which component? |
| Performance | What representative evidence supports capacity/latency assumptions? |
| Operations | Who upgrades, monitors, restores, and handles incidents? |
| Security/legal | License, supply chain, vendor entitlements, support, data residency |
| Economics | Build effort, running cost, migration cost, and exit cost |
| Strategic value | Is this capability a differentiator or commodity infrastructure? |

### Decision memo structure

```text
Problem and constraints
Required capabilities and acceptance tests
Options: adopt, extend, build, or defer
Measured comparison and missing evidence
Decision and why it is appropriate now
Operational owner and support plan
Rollout, rollback, and exit strategy
Conditions that would trigger reconsideration
```

For example, adopting DuckDB for worker-local analytical queries does not require adopting it as the shared serving plane. Building a thin version-aware research SDK does not require building an Arrow implementation or a distributed scheduler.

**Learning prompt:** was the decision still right after accounting for on-call cost and upgrades? If not, describe the adaptation rather than retroactively presenting perfect foresight.

## 7. Story 4 — Raising the engineering bar

Choose a change with observable team outcomes, not simply a new checklist.

Possible areas:

- Typed interfaces and executable contracts at ingestion/query boundaries.
- CI checks for point-in-time fixtures and schema compatibility.
- Benchmark gates with representative inputs, tolerances, and a stable baseline.
- Better review standards for transactions, retries, and cancellation.
- Shared observability for freshness/completeness, not only HTTP errors.
- Mentorship and ownership rotation that reduce expert bottlenecks.

### Avoid brittle process

A performance gate can fail because runner hardware/cache differs, not because code regressed. Use controlled runs and a deliberate noise policy. A data-quality gate can block genuine market changes; make review and override policies auditable.

### Mentorship evidence

Explain the engineer's starting needs, how you gave feedback or scoped ownership, what they independently delivered, and how the team's dependency on you decreased. Do not take credit for another engineer's work as though you wrote it all.

**Useful results:** fewer escaped correctness defects, faster onboarding, reduced incident load, improved review quality, and more people confidently operating the system. Attribute changes cautiously if many initiatives happened together.

## 8. Story 5 — Cross-timezone execution

Distributed teams need durable decision context and explicit handoffs. More meetings are not always the solution.

### RFC essentials

- Problem, stakeholders, constraints, and non-goals.
- Proposed data/control flow and invariants.
- Alternatives and unresolved questions.
- Compatibility, migration, rollout, and rollback.
- Security/entitlements and operational ownership.
- SLOs, validation plan, and capacity/cost estimates.
- Decision owner, reviewers, comment deadline, and decision log.

Use a clear asynchronous review window with a decision owner. Distinguish blocking correctness objections from preferences. Record why a decision was made, not just which implementation won.

### Handoff template

```text
Current state and verified evidence:
Changes completed and exact versions/releases:
Known impact/risk and what must not be changed:
Next actions, owners, and priority:
Open hypotheses/questions and relevant logs:
Rollback/escalation procedure:
Next acknowledgement/update time:
```

Use explicit dates/timezones and rotating overlap hours where possible. Do not design a process that permanently asks one region to attend at midnight. For incidents, require the incoming owner to acknowledge the handoff.

### Ownership model

Specify who owns the data contract, pipeline, catalog, query service, research consumer integration, and on-call response. A shared platform with no accountable owner produces slow incidents and ambiguous migrations.

**Learning prompt:** what misunderstandings resulted from asynchronous communication, and how did you reduce them without centralizing every decision?

## 9. Story 6 — A wrong call you owned

Senior interviewers nearly always ask for a failure, and they listen for ownership more than for the failure itself. Pick a real decision that you made or strongly influenced and that turned out wrong: an estimate, a design assumption, a dependency, a rollout. A failure caused entirely by someone else is not this story.

### What the story should demonstrate

You noticed the problem from evidence rather than luck, said so early, limited the damage, and changed how you or the team work so it is less likely to recur.

### Preparation questions

- What did you decide, what did you believe at the time, and what evidence did you have?
- Which signal showed it was wrong, and how long after the decision? Could you have seen it sooner?
- Who did you tell, when, and what did you recommend: stop, reduce scope, roll back, or continue with a known risk?
- What did it cost (time, money, trust, a missed date), stated honestly?
- What concrete practice changed afterward: a check, a review step, how you estimate, when you escalate?

### Scaffold to fill with real experience

```text
Decision I owned:            [what, when, under which constraints]
What I believed and why:     [the assumption and its evidence]
First sign it was wrong:     [signal, date, who noticed]
What I did in the first day: [told whom, recommended what]
Cost, stated plainly:        [delay / rework / incident / trust]
What I changed afterward:    [practice, check, or habit, with evidence it stuck]
```

**Weak answer:** a disguised strength ("I cared too much about quality"), or a story where the fault belongs to another team.

**Stronger evidence:** you name your own assumption, the date you raised it, and a later decision that went differently because of what you changed.

## 10. Story 7 — Leading people: performance, hiring, or saying no

A lead role adds questions that are about people rather than systems. Prepare one story from whichever of these you have genuinely done, and know which ones you have not:

- **An engineer who was struggling:** how you found out, the specific expectation that was not met, the support and deadline you set, and the outcome, including if they moved on.
- **Hiring:** a bar you held or changed, a candidate you argued for or against, and how you checked your own bias.
- **Saying no to a stakeholder:** a researcher or product request you declined or reshaped, the trade-off you made visible, and the relationship afterward.

### Preparation questions

- What did you observe directly, as opposed to hear second-hand?
- What did you say, and when? Feedback given months late is part of the story.
- What did you offer: pairing, smaller scope, clearer ownership, an alternative to the request?
- What was the outcome for the person or stakeholder, and for the team?
- What would you do earlier next time?

### Scaffold to fill with real experience

```text
Situation and my role:     [team size, my authority, the person or stakeholder]
What I observed:           [specific behaviour or request, with dates]
Conversation(s):           [what I said, what I asked, what was agreed]
Support or alternative:    [what I offered and the deadline or check-in]
Outcome:                   [for them, for the team, for the relationship]
What I would do earlier:   [one concrete change]
```

Keep other people anonymous and fair. Interviewers judge how you describe someone who is not in the room. If you have not managed performance or hired, say so and describe the nearest real experience, such as mentoring or interview panels, rather than a hypothetical.

## Map the question bank to your stories

Each prompt in the [leadership question bank](interview-practice.md#leadership-question-bank) should point to one prepared story, with a second as backup.

| Question bank prompt | Primary story | Backup |
|---|---|---|
| 1. Rejected the more fashionable architecture | Story 3, build versus buy | An architecture sheet's rejected alternatives |
| 2. An incident and its roles | Story 2, high-severity incident | Story 5, cross-timezone handoff |
| 3. Resolved a technical disagreement | Story 1, influence without authority | Section 11, defending an RFC |
| 4. Improved another engineer's ownership | Story 4, mentorship evidence | Story 7, a struggling engineer |
| 5. A delivery miss or wrong assumption | Story 6, a wrong call you owned | Story 3's learning prompt |
| 6. Researcher speed vs correctness, cost, entitlements | Story 7, saying no to a stakeholder | Story 3's decision memo |
| 7. What would change your mind | Section 11, defending an RFC | An architecture sheet's retrospective |

## 11. Defending an RFC under pressure

A technical disagreement drill:

1. Restate the objection to show you understood it.
2. Identify which requirement or invariant it threatens.
3. Separate known evidence from assumptions.
4. Compare a concrete alternative on correctness, latency, cost, and operations.
5. Offer a reversible experiment or explicit decision criterion where possible.
6. Record the decision and the conditions under which it should change.

Practice objections such as:

- “Why not keep everything in one database?”
- “Our researchers want latest data; why impose snapshots?”
- “A custom framework gives us more control.”
- “Compaction and quality gates delay ingestion.”
- “Let's make both regions writable and resolve conflicts later.”

A good response acknowledges the benefit the alternative offers. It does not dismiss colleagues as uninformed or claim a tool eliminates all trade-offs.

## 12. Final mock loop

### System design — 45 minutes

Use one of the four prompts from Weeks 3–4. Score requirements, capacity, temporal correctness, publication/commit boundaries, resource control, failure recovery, and trade-off defense.

### Live Python coding — 45 minutes

Use the Week 5 routine, reserving extra time for follow-ups and tests. Score contract clarity, invariant, implementation, complexity, edge cases, and explanation. Disable AI autocomplete for this exercise.

### Architecture/leadership — 45 minutes

- 8 min architecture overview.
- 15 min technical follow-ups.
- 15 min two leadership stories plus probing questions.
- 7 min your questions and feedback.

After each mock, write three precise observations: one strong point, one failed assumption/gap, and one next exercise. Do not record only a vague confidence score.

## 13. Questions to ask engineering leads

Choose 3–4 based on the actual role and conversation:

1. **Correctness:** “How do researchers select as-known versus latest-corrected data, and which correctness challenges are hardest today?”
2. **Performance:** “Which bottleneck dominates research turnaround: data discovery, remote I/O, memory, scheduling, or computation?”
3. **Ownership:** “How are responsibilities split between ingestion, platform, and research teams, especially during data incidents?”
4. **Roadmap:** “What outcomes would make the first six months in this role successful, and which architectural decisions are still open?”
5. **Developer experience:** “How do you balance reproducibility and access controls with fast experimentation?”
6. **Operations:** “How are cross-region releases and cross-timezone handoffs validated and operated?”

Ask these as open questions. Do not imply the company uses Iceberg, Ray, active-active catalogs, or any specific design from this guide.

## 14. Final deliverables and readiness

- [ ] Two evidence-backed architecture sheets and eight-minute walkthroughs.
- [ ] At least five real STAR+L stories with short and long versions, always including the wrong-call story (Story 6), and the people story (Story 7) for a lead role.
- [ ] One decision memo defending a build/buy or migration choice.
- [ ] One incident timeline and systemic prevention review.
- [ ] Three completed mocks with concrete follow-up work.
- [ ] A timed 90-second "tell me about yourself" pitch and short answers to the [lead prompts](behavioral-starter.md#4-senior-and-lead-prompts-with-answer-skeletons).
- [ ] Three or four role-relevant questions for interviewers.
- [ ] A resume whose every bullet maps to an evidence sheet or story, and a rehearsed "why this company" answer.
- [ ] A list of topics you know deeply, know conceptually, and have not operated.

Being explicit about the last category improves credibility. A proposal, a local lab, and an operated production platform are different kinds of evidence.
