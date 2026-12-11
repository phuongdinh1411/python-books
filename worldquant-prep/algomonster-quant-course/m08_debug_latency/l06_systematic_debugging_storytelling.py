"""Systematic Debugging Storytelling.

Source: https://algo.monster/courses/quant/quant_systematic_debugging_storytelling
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Tell me about the hardest performance bug you've debugged."

Model: what a strong answer contains
------------------------------------
Interviewers score *method* and *ownership*, not war-story drama. Use this
structure (about 3-4 minutes, with numbers in every section):

1. **Context** (2 sentences): system, scale, why latency mattered.
   "Order gateway, 40k msgs/s at peak, p99 SLA 50 us."
2. **Symptom with numbers**: what was observed, by whom, the impact.
   "p99.9 went from 60 us to 2 ms at the open, twice a week, and we lost
   queue priority on quotes."
3. **Hypotheses and how you ranked them**: show you didn't guess randomly.
   "Three candidates: GC-like pauses in our allocator, NIC drops, a lock. The
   open-only pattern pointed at burst-dependent behaviour."
4. **Measurements that discriminated**: the tool and the result for each.
   "Hardware timestamps showed the delay was host-internal. Off-CPU flame
   graphs showed threads blocked in `futex` under `malloc` arena locks;
   counters showed page faults spiking."
5. **Root cause (mechanism, not label)**: "Batch-sized buffers grew at the
   open, glibc trimmed memory in quiet periods, so the next open re-faulted
   pages under the arena lock."
6. **Fix and verification**: "Preallocated pools at startup plus
   `M_TRIM_THRESHOLD`; replayed three opens: p99.9 back to 55 us, zero page
   faults during session."
7. **Prevention / what changed for the team**: a CI replay benchmark, an
   alert on page faults, a postmortem, a coding guideline.
8. **Reflection**: what you'd do faster next time ("I'd have checked fault
   counters on day 1").

Anti-patterns: "we added more servers", no numbers, "the team fixed it" (what
did *you* do?), skipping verification, or a story whose root cause is "a bug".

Follow-ups to prepare: "How did you know it wasn't X?", "What if you couldn't
reproduce it?", "How did you convince others?", "What would you monitor?"

C++ -> Python
-------------
This lesson isn't about language. The Python below is a **story linter**:
`lint_story` checks a draft for the required sections and for concrete
numbers, so you can iterate on your own stories before an interview.
`EXAMPLE_STORY` is a full model answer built from failure modes covered in
this course.

Checkpoint
----------
Q: What separates a "root cause" from a "symptom" in your story?
A: A root cause names the mechanism that produced the symptom and predicts
   other observations (here: faults only after quiet periods, under the arena
   lock), and the fix verifies that prediction. "The allocator was slow" is
   still a symptom.
"""

from __future__ import annotations

import re

SECTIONS = ("context", "symptom", "hypotheses", "measurements", "root cause", "fix", "prevention", "reflection")

EXAMPLE_STORY = {
    "context": "Order gateway handling 40k msgs/s at peak with a 50 us p99 SLA.",
    "symptom": "p99.9 jumped from 60 us to 2 ms in the first 90 s after the open, about twice a week.",
    "hypotheses": "NIC drops, lock contention, allocator/page faults. The open-only pattern pointed at bursts.",
    "measurements": "NIC hardware timestamps showed 0 us added before the host; off-CPU flame graphs put 70% of "
                    "blocked time in futex under malloc; minor faults rose from 0 to 30k per second at the open.",
    "root cause": "Batch buffers grew at the open; glibc trimmed the heap during quiet periods, so the next burst "
                  "re-faulted ~120 MB of pages while holding the arena lock.",
    "fix": "Preallocated pools sized for 3x the peak burst and set M_TRIM_THRESHOLD; replayed 3 opens: p99.9 55 us, "
           "0 page faults in session.",
    "prevention": "Added a CI replay of the 9:30 burst with a p99.9 gate and an alert on page faults > 100/s.",
    "reflection": "I'd check fault and context-switch counters on day 1 next time; it took us 4 days.",
}


def lint_story(story: dict[str, str]) -> list[str]:
    problems = [f"missing section: {s}" for s in SECTIONS if not story.get(s, "").strip()]
    for s in ("symptom", "measurements", "fix"):
        if story.get(s) and not re.search(r"\d", story[s]):
            problems.append(f"{s}: no numbers. Quantify it")
    if story.get("root cause") and re.search(r"\b(a bug|it was slow|bad code)\b", story["root cause"], re.I):
        problems.append("root cause names a label, not a mechanism")
    if any(re.search(r"\bthe team (fixed|solved)\b", v, re.I) for v in story.values()):
        problems.append("ownership: say what *you* did")
    return problems


def main() -> None:
    print("example story lint:", lint_story(EXAMPLE_STORY) or "clean")
    weak = {"context": "Trading system.", "symptom": "It was slow sometimes.",
            "root cause": "It was a bug in the code.", "fix": "The team fixed it."}
    for p in lint_story(weak):
        print("  weak story:", p)


def check() -> None:
    assert lint_story(EXAMPLE_STORY) == []
    weak = {"symptom": "slow", "root cause": "a bug", "fix": "the team fixed it"}
    problems = lint_story(weak)
    assert any("missing section: context" in p for p in problems)
    assert any(p.startswith("symptom: no numbers") for p in problems)
    assert any("mechanism" in p for p in problems) and any("ownership" in p for p in problems)


if __name__ == "__main__":
    main()
