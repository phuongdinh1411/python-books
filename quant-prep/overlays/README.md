# Company overlays

[Prep start page](../README.md) · [Core guide](../core/guide.md)

The [core](../core/guide.md) is company-neutral: anyone preparing for a senior Python, data-platform or quant-developer loop can use it, and it can be shared as team training material. Anything that only makes sense for one employer lives in an overlay folder here.

| Overlay | Role |
|---|---|
| [`worldquant/`](worldquant/README.md) | Senior Software Engineer (Python & Data Platform), Hanoi/HCMC |

## What belongs in an overlay

- The job description you are mapping against, and the plan you chose for it.
- What public sources report about that firm's process (rounds, platforms, timing), each with its source and kind (official, candidate report, aggregation).
- The "why this company" answer, written from public facts only.
- Provenance notes about where company-specific inputs came from.

Never put confidential material (internal architecture, licensed data, unpublished interview questions) in an overlay, and keep guesses out of the core.

## Adding one

1. Create `overlays/<company>/README.md`. Copy the section headings from the [WorldQuant overlay](worldquant/README.md): target role, reported first round, process and timing, why this company, provenance, sources.
2. Pick the plan with the [decision tree](../README.md#2-pick-one-plan), and note it in section 1.
3. Map each job-description line to core material, the way the [senior plan's coverage table](../core/senior-plan.md#coverage-against-a-senior-data-platform-job-description) does.
4. Add a row to the table above.

The harness (`tests/test_quant_prep_examples.py`) fails if a company name from an overlay leaks into `core/`.
