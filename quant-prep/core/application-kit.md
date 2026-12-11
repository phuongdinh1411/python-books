# Application Kit — Getting the Interview and Answering "Why This Company?"

[Guide index](guide.md) · [Leadership and stories](week-06-leadership.md) · [Recruiter questions](interview-practice.md#recruiter-questions) · [First-round coding](first-round-coding.md)

Preparation only pays off if you reach the interview. Most quant firms publish a short official process on their careers page (typically: apply, a role-dependent assessment, meet the team); read it for your target. This kit covers what the guide otherwise leaves out: choosing the role and timing, a resume that survives follow-up questions, recruiters and referrals, and a "why this company" answer built only from public facts. Company-specific versions live in [overlays](../overlays/README.md).

## In 60 seconds

- **There are three ways in:** apply on the careers portal, be contacted by a recruiter, or be referred. Make yourself findable and referable, and still apply directly.
- **Each resume bullet = what you owned + the system and its scale + a measured result.** Every number must survive "tell me more"; never invent one.
- **Use the job description's words where they are true for you,** because recruiters search for them.
- **Time the application to your coding readiness.** Assume the first technical round may come soon after first contact (the gap varies and is not documented, so ask the recruiter), and apply once the first-round core rows are on schedule.
- **Warm up elsewhere first** if you can: one or two other interviews make the important one less novel.
- **"Why this company?" runs company → role → your evidence → curiosity.** A few hours with whatever the firm publishes (a research platform, papers, talks, open-source code) gives you its vocabulary; never claim to know internal systems.

**Do not confuse**

| Pair | Difference |
|---|---|
| Responsibility vs achievement | "Maintained the ingestion pipeline" vs "cut late releases from X to Y by adding a publication gate" |
| "I" vs "we" on a resume | Work you designed or led vs team outcomes you contributed to; say which |
| Public facts vs guesses about the company | What the company publishes vs assumptions about its stack or scale; never present guesses as facts |
| Referral vs endorsement | Asking a contact to submit your application vs asking them to vouch for work they have not seen |

**Priority:** Must — Sections 1, 2, 4 · Should — 3, 5 · Later — 6

> **Say this in the interview:** "A research platform is only as good as researchers' trust in it: point-in-time correctness, reproducibility, and fast iteration are exactly the problems I have worked on, and I want to work on them where they decide research outcomes."

## 1. Choose the role and the timing

- **Read the current openings.** Listings change; apply to the role whose description you can match with real evidence.
- **Match the route to the job description.** If it stresses backend/API delivery, follow the eight-week foundation route; if it stresses lakehouse or platform infrastructure, the six-week sprint. See the [guide index](guide.md#one-curriculum-two-routes).
- **Apply at about foundation Week 5–6, or sprint Week 4,** once the [first-round core rows](first-round-coding.md#5-eight-week-order) through foundation Week 4 (or sprint Week 3) are done and you have started weekly hard problems and your first assessment simulation. Candidate reports for quant-firm engineering roles often describe whole processes of two to four weeks with the coding round early (check your target's reports; the overlay records them), so applying then puts the first round around foundation Weeks 6–8 (sprint Weeks 5–6), after hard-problem and simulation practice has begun.
- **The trade-off:** applying earlier gets an answer sooner but risks meeting a hard online test before you have practised hards under time; applying later costs calendar time. If the role may close, apply earlier and ask for a later first-round date.
- **If a recruiter contacts you earlier,** it is normal to ask for a first-round date one to two weeks out.
- **Warm up first** with one or two interviews for similar roles, if that is honest for you.

## 2. Resume for a senior/lead data-platform role

**Shape:** one or two pages, most relevant and recent work first. A headline such as "Senior Software Engineer — Python, data platforms, distributed data processing", only if it is accurate.

**Bullet formula:** action verb + what you owned + system and scale + measured result + the key technique. Fill these templates only with real facts:

```text
Designed and led <system> ingesting <volume> from <sources>; added <technique, e.g. an idempotent receipt ledger and publication gate>, reducing <failure, e.g. duplicate or late releases> from <X> to <Y> over <period>.
Cut <job> runtime from <X> to <Y> and peak memory to <Z> by <profiling result + change, e.g. columnar batch processing>.
Led migration of <N> consumers from <A> to <B> using dual runs and output reconciliation, with <outcome, e.g. no data loss> over <period>.
Mentored <N> engineers; <one outcome, e.g. a mentee now owns the on-call rotation for system S>.
```

**Make every bullet defensible:**

- Each bullet should map to an [evidence sheet or story](week-06-leadership.md#2-two-architecture-deep-dives) you can expand for ten minutes.
- Use the job description's exact terms (Python, PostgreSQL, Kafka, Airflow, Spark, Parquet, Kubernetes, data quality) only where true.
- Drop tools you could not discuss under follow-up questions; a long skill list without evidence weakens the page.
- A completed lab from this guide can appear under a separate **Projects** heading, labelled as a project. Never present it as production ownership.
- State the baseline and period behind every number, exactly as the [metrics rules](week-06-leadership.md#metrics-that-can-survive-scrutiny) require.

## 3. LinkedIn, recruiters, and referrals

- **LinkedIn:** a headline that matches the resume, a three- or four-sentence summary of what you build, and experience entries consistent with the resume. Decide deliberately whether "open to work" is visible to recruiters only.
- **Recruiters:** reply promptly, and use the [recruiter questions](interview-practice.md#recruiter-questions) to learn the rounds, durations, language, and allowed tools. Ask for the format in writing.
- **Referrals:** start with people you genuinely know or share history with: former colleagues, classmates, community contacts. Keep the request short and easy to decline:

```text
Hi <name>, I'm applying for <role> at <company> (<link>). I work on <one-line relevant system>.
Would you be open to a 15-minute chat about the team, or to referring me if it looks like a fit?
Resume attached; no worries at all if not.
```

One thoughtful message beats twenty copies. Thank the person afterwards and tell them the outcome.

## 4. "Why this company?" and "Why this role?"

Use only public information: what the firm says about itself on its site, its research or engineering publications and talks, open-source code, and any platform it opens to outsiders. Third-party reviews are background, not facts to quote.

**Spend two or three hours on that public material** before the interview. If the firm runs a public research or simulation platform, try it and note which settings change the results; many of them reduce to the availability questions in [Week 3](week-03-ingestion-correctness.md#2-vocabulary-more-than-two-timestamps). Present this as curiosity about the users' side, not as domain expertise.

**Answer structure:**

```text
Company:   what draws you, from public facts (its research model, scale, teams, published work).
Role:      what this team's platform decides for its users (speed of iteration, trust in results)
           and why those are the problems you like.
Evidence:  one real system you built with the same problems, and one measured result.
Curiosity: what you learned from its public material, and the question it raised for you.
```

Avoid claims about the company's internal stack, scale, or culture that you cannot source, and avoid answers that are only about compensation or prestige. A worked example for one firm: [WorldQuant overlay](../overlays/worldquant/README.md#4-why-worldquant).

## 5. Recruiter screen and logistics

- Answer notice period, location, work model, and work-authorization questions factually.
- Before the call, research compensation ranges for the role and location. If asked, either give a researched range you would accept or ask for the role's budget; detailed negotiation belongs after an offer.
- Confirm the interview format, platform, duration, and allowed tools, and ask for preparation time if you need it.

## 6. After each round

- Within a day, write down the questions, your answers, and what went wrong, in the [mistake log](interview-practice.md#mistake-and-evidence-log).
- Send the recruiter a short thank-you and confirm the next step.
- If you are rejected, ask politely for feedback (it may not be given) and for the reapplication policy, then fold the lessons into the next cycle.
