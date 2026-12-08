# Chapter 9 — Production Engineering and Leadership at a Trading Firm

> **Scope:** trading-technology roles. For a data-platform role, use [`worldquant-prep/week-06-leadership.md`](../../../worldquant-prep/week-06-leadership.md) for stories and [`worldquant-prep/senior-loop-drills.md`](../../../worldquant-prep/senior-loop-drills.md#3-incident-root-cause-from-evidence) for the incident round; §3 (testing at scale) and §4 (code-review round) here still transfer.

**Not in the course outline.** This chapter was added for **senior/lead software engineer** loops. Original material written from general industry knowledge.

The general structure for leadership stories (STAR+L, evidence sheets, five story templates, RFC defense) is already in [`../../../worldquant-prep/week-06-leadership.md`](../../../worldquant-prep/week-06-leadership.md), and review drills are in [`../../../worldquant-prep/code-review-drills.md`](../../../worldquant-prep/code-review-drills.md). This chapter adds what's **specific to trading**: how production works when bugs cost money by the second, how the work is tested, and how leadership questions are framed at these firms.

The small reference function for §2 is `reconcile` in [`../08-system-design/ch08_systems.py`](../08-system-design/ch08_systems.py).

---

## 1. What a senior/lead loop looks like

| Round | What's tested | Where in this guide |
|---|---|---|
| Recruiter / hiring manager | Scope of past work, why trading, why this team | §5, §6 |
| Coding (1–2 rounds) | Same problems as the quant-dev track, but they expect cleaner code, tests unprompted, and extensions handled calmly | Chapters 2–7 |
| **System design (1–2 rounds)** | Real-time trading infrastructure, data platforms | Chapter 8 |
| **Code review / debugging** | Find the bugs in someone else's code and prioritize them | §4 |
| **Behavioral / leadership** | Judgment, influence, incidents, mentoring, delivery | §5 |
| Domain (sometimes) | Order books, market data, P&L, how trading works | Chapters 4, 6, 7 |
| Team match / senior leader | Fit with a specific desk or platform team | §6 |

Whether experienced hires get an online assessment depends on the firm, and you can't assume they don't. Some trading firms skip it or treat it as a formality for senior candidates. WorldQuant's careers page lists a role-dependent assessment after the application, and candidate reports describe a timed coding round early in the process ([`worldquant-prep/first-round-coding.md`](../../../worldquant-prep/first-round-coding.md#1-what-the-first-round-is-reported-to-look-like)). **Ask the recruiter. Until they confirm there's no coding screen, keep timed coding practice in your plan:** a failed first round ends the loop before anyone sees your design or leadership skills.

**What "senior" vs "lead" means to them:**

- **Senior:** you own a system end to end. You make good technical decisions without supervision, you raise the quality bar for the people around you, and you're trusted in production.
- **Lead:** you also set technical direction across several people or systems, make the trade-offs explicit for traders and managers, grow other engineers, and make the team effective, not just yourself. Expect questions on how you decide what *not* to do.

At trading firms, engineers usually sit next to the traders and researchers who use their systems. **Business judgment** ("what does this cost or earn the desk?") is valued as much as technical depth.

---

## 2. Production engineering where bugs cost money per second

### The defining case study: Knight Capital, 1 August 2012

Know this story; interviewers like asking what you'd have done differently.

- A new feature for an order router was deployed manually to **7 of 8 servers**. The eighth still ran old code.
- The release **reused a configuration flag** that, on the old code, activated a long-dead test feature ("Power Peg") that sent orders without tracking that they'd been filled.
- At the open, the eighth server sent millions of orders. Knight lost about **$440 million in roughly 45 minutes**, and the firm had to be rescued.
- Contributing factors: no automated deployment check that all servers matched; dead code left in production; flag reuse; no effective firm-level kill switch or exposure limit on that path; alerts that weren't acted on quickly. The SEC later fined Knight under the market access rule (15c3-5).

Lessons to say out loud: **deploy atomically and verify every host; delete dead code; never reuse flags; have independent exposure limits and a kill switch that someone is empowered to pull; rehearse incident response.**

### How changes reach production

| Practice | Why it's different in trading |
|---|---|
| **Change windows** | Deploy before the open or after the close. Mid-session changes need explicit sign-off and a rollback plan. |
| **Config is code** | Risk limits, symbol lists and strategy parameters are version-controlled, reviewed, diffed before release and audited. A wrong limit is a production bug. |
| **Staged rollout** | One strategy, one symbol, one account, or reduced size first. Then widen. |
| **Shadow mode** | Run the new version on live data with orders *not sent* (or sent to a simulator), and compare its decisions with production's. |
| **Replay and golden tests before release** | Replay yesterday's sequenced log through the new build and diff the outputs against the old build (Chapter 8 §2). Every difference must be explained. |
| **Feature flags** | Off by default; one owner; deleted when the feature is complete (Knight's lesson). |
| **Fast, rehearsed rollback** | Rolling back must be one command and tested. Rolling *forward* under pressure is how outages get worse. |
| **Start/stop checklists** | Start of day: reference data loaded, limits loaded, positions reconciled, sessions logged on, warm-up done. End of day: positions reconciled, logs archived. |

### Daily controls

- **Start- and end-of-day reconciliation** (`reconcile`): our positions vs the clearing broker's. Unexplained breaks block trading in that account until resolved. A position missing on one side is the most important kind of break.
- **Limits hierarchy and kill switches** (Chapter 8 §4): strategy, desk and firm level. Anyone on the desk or in risk should be able to stop trading quickly, and that action should never need a deploy.
- **Clock discipline:** regulators require accurate timestamps (e.g. under MiFID II, firms doing high-frequency trading must keep clocks within 100 µs of UTC with 1 µs granularity). Monitor PTP/NTP offset and alert on drift.
- **Audit trail:** every order message in and out, with timestamps, retained for years. Regulators can ask you to reconstruct exactly what happened.

### Incidents: stop the bleeding first

The order of operations in a trading incident is different from a web outage:

1. **Contain.** Is the system sending wrong orders or holding wrong positions? Kill or pause trading in the affected scope *first*. Losing an hour of trading is cheap compared with trading wrongly.
2. **Assess exposure.** What positions and open orders do we actually have? Use the exchange/broker's view (drop copy) if you don't trust your own.
3. **Communicate.** Traders, risk and management need short, regular updates: what's affected, what's stopped, next update time.
4. **Restore safely.** Restart in reduced mode; reconcile before resuming.
5. **Diagnose** with the recorded data (replay the log), *after* the bleeding has stopped.
6. **Blameless postmortem:** timeline, contributing factors (plural), what detected it, what would have detected it sooner, and owned actions with dates.

Senior candidates are expected to tell an incident story with this shape (§5).

---

## 3. Testing at scale

Chapters 3–7 already compare fast code with a simple oracle on random inputs. The production versions of the same ideas:

| Technique | What it gives you | Example |
|---|---|---|
| **Property-based testing** (`hypothesis`) | Random inputs plus automatic **shrinking** to a minimal failing case | below |
| **Model-based / stateful testing** | Random *sequences of operations* against a model, checking invariants after each | `NaiveBook` vs `OrderBook` in `test_orderbook.py`; `hypothesis.stateful` |
| **Deterministic simulation** | The whole system (exchange simulator, network delays, crashes) under one seeded clock and RNG. Any failure replays exactly from its seed. | A simulated exchange that drops, reorders and duplicates execution reports |
| **Golden / replay regression** | Yesterday's production log through the new build; diff every output | Chapter 8 §2 |
| **Exchange certification** | Exchanges require you to pass their test scenarios before connecting a new gateway | Plan time for it |
| **Fault injection** | Disconnects, gaps, slow consumers and clock jumps, on purpose, in test environments | Kill the feed handler during replay |
| **Invariant checks in production** | Cheap assertions (book not crossed, position = sum of fills) that alert, or halt, at runtime | `check_invariants()` |

What property-based testing looks like (requires `pip install hypothesis`; not used in this folder's tests):

```python
from hypothesis import given, strategies as st
from ch06_quant import Blotter

fills = st.lists(st.tuples(st.integers(-50, 50).filter(bool), st.integers(90, 110)),
                 min_size=1, max_size=50)

@given(fills, st.integers(90, 110))
def test_pnl_conservation(fs, mark):
    b = Blotter()
    for i, (qty, px) in enumerate(fs):
        b.fill(str(i), "X", qty, px)
    cash = -sum(q * p for q, p in fs)
    assert abs(b.total_pnl({"X": mark}) - (cash + b.positions["X"].qty * mark)) < 1e-6
```

This is the same property as `test_pnl_conservation` in [`../06-quant-python/test_ch06.py`](../06-quant-python/test_ch06.py), which hand-rolls the random inputs. When the `hypothesis` version fails, it reports the *smallest* fill list that breaks the property, which is usually two or three fills.

**What to say in an interview:** "The core is a pure, deterministic function of its inputs, so I test it with model-based random sequences and replay production logs before every release. Around it, I use deterministic simulation for the failure modes that are hard to reproduce: disconnects, duplicate fills, gaps."

---

## 4. The code-review round

You get 150–300 lines and 30–45 minutes. Find the problems, **rank them by impact**, and propose fixes. Practice with [`../../../worldquant-prep/code-review-drills.md`](../../../worldquant-prep/code-review-drills.md).

Ranking order, highest first:

1. **Wrong money or wrong positions:** float `==` on prices, sign errors (side vs signed qty), non-idempotent fill handling, lost updates, rounding mid-calculation.
2. **Wrong under failure:** swallowed exceptions, no handling of gaps or disconnects, partial writes, retries that duplicate effects.
3. **Concurrency:** check-then-act, two structures updated under different locks, callbacks called while holding a lock, blocking calls in an event loop (Chapter 6).
4. **Lookahead and time:** future data in features, wall-clock reads in deterministic code, time zones, exchange vs receive time (Chapters 4, 6).
5. **Performance on the hot path:** per-message allocation, O(n) operations in a loop, logging formatted strings on every tick.
6. **Maintainability:** names without units, duplicated logic, missing tests for the change.

How to present: *"The most serious issue is at line 42: a resent fill is applied twice, so the position is wrong. Here's the fix and a test that would have caught it. Next…"* Lead with impact, not with style nits.

---

## 5. Leadership and behavioral questions, trading edition

Use the STAR+L structure and story templates from [`week-06-leadership.md`](../../../worldquant-prep/week-06-leadership.md). Prepare **5–6 stories** that between them cover the questions below. One story can answer several questions from different angles.

### Questions you should expect

- **Production / incident:** "Tell me about the worst production incident you were responsible for. What did you do in the first 10 minutes?" — Show the contain → assess → communicate order from §2.
- **Correctness under pressure:** "A trader wants a change live today; you think it's risky. What do you do?" — Show you can quantify the risk, offer a safer path (reduced size, shadow mode, a flag), and escalate cleanly without being a blocker.
- **Influence without authority:** "Describe convincing another team to change their design." — Data, a prototype, and a decision record, not seniority.
- **Technical judgment:** "Tell me about a decision you'd make differently now." — Name the trade-off you misjudged and what signal you now look for.
- **Build vs buy / simplicity:** "When did you decide *not* to build something?"
- **Raising the bar:** "How have you improved how your team tests or deploys?" — Concrete before/after metrics: deploy frequency, incidents, time to detect.
- **Mentoring:** "Tell me about growing someone on your team." — What they could do afterwards that they couldn't before.
- **Prioritization:** "Three desks want three things; you have capacity for one." — Value to the business, risk, reversibility, and how you communicated the "no".
- **Working with quants and traders:** "How do you work with people who are very smart but not software engineers?" — Respect their domain, make the engineering trade-offs visible in their terms (P&L, risk, research speed), and build tools that make the right thing easy.
- **Why trading / why us?** — Feedback loops measured in money and minutes, small teams with high ownership, hard correctness and performance problems. Be specific to the firm's style (market making vs systematic fund).

### What these firms are wary of

- Stories where *you* did everything; at lead level they want to know how the *team* got better.
- Process for its own sake. Trading firms are usually lean; describe lightweight practices that solved a real problem.
- Vague metrics ("improved performance a lot"). Use numbers you can defend in a follow-up.
- Blaming others in an incident story.
- No opinion. "It depends" is fine only if followed by what it depends on and what you'd choose.

---

## 6. Questions to ask them

Good questions show seniority and help you decide:

- "How are deploys done during trading hours, and who can stop trading?"
- "What's authoritative for positions, and how often do you reconcile with the clearer?"
- "How do engineers and traders/researchers decide priorities together?"
- "What does on-call look like, and how often does it page?"
- "What does the first 6 months look like for someone in this role? What would make it a success?"
- "Where is the biggest technical debt, and is there appetite to fix it?"
- "Which languages run where (hot path vs research vs tooling)?"

---

## 7. Exercises

1. **Knight postmortem.** Write a one-page blameless postmortem of the Knight incident from public sources: timeline, contributing factors, detection, and five owned actions. Then list which of your current team's practices would or wouldn't have caught it.
2. **Release plan.** For "change the pre-trade price band from 5% to 3% for all equity strategies", write the full change plan: config review, shadow comparison, staged rollout, monitoring, rollback, and who signs off.
3. **Reconciliation report.** Using `reconcile`, produce an end-of-day report grouped by account, with a severity for each break (one-sided > large diff > small diff), and a rule for which breaks block the next day's trading.
4. **Property test.** Install `hypothesis` in a scratch environment and convert one oracle test from `test_ch03.py` or `test_orderbook.py` into a property or stateful test. Introduce a bug and compare how quickly each finds it and how small the failing example is.
5. **Story bank.** Write the 5–6 stories from §5 as one-page evidence sheets (template in `week-06-leadership.md`). For each, list the three follow-up questions you'd most dread and answer them.
6. **Code review.** Do two drills from `code-review-drills.md` under a 30-minute timer, then rank your findings with the list in §4.

## 8. Mock interview (45 min, behavioral + production)

"Walk me through the most complex system you've owned." (10 min, expect deep follow-ups on one decision) → "Tell me about an incident in that system." (10 min) → "A trader asks for an urgent change that skips your normal testing. What do you do?" (5 min) → "How would you know, six months in, that your team's engineering had improved?" (5 min) → "You disagree with your manager's architectural decision. Walk me through what happens." (5 min) → your questions (10 min).

**Self-grade:** concrete numbers in every story ☐ · contain-before-diagnose in the incident ☐ · trade-offs named in business terms ☐ · team outcomes, not just personal ones ☐ · a real mistake owned ☐ · good questions asked ☐.
