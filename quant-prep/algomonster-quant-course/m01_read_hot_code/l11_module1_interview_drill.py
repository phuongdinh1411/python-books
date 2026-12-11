"""Module 1 Interview Drill: Reading Hot Code.

Source: https://algo.monster/courses/quant/quant_module1_interview_drill
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

How to run the drill
--------------------
`python l11_module1_interview_drill.py` prints one prompt at a time with its
follow-up ladder. Answer out loud with a 2-minute timer, then run with
`--answers` to compare. Score each prompt against the rubric:

    3 = names the mechanism, the cost order of magnitude, the fix, AND the measurement
    2 = mechanism + fix
    1 = "it's faster because cache" (a slogan with no mechanism)
    0 = argues from Big-O alone

Interviewers climb the ladder until you stop at 1, so practise going two rungs
deeper than feels natural.
"""

from __future__ import annotations

import sys
from dataclasses import dataclass


@dataclass(frozen=True)
class Prompt:
    question: str
    ladder: tuple[str, ...]
    answer: str


DRILL = (
    Prompt(
        "Both loops are O(n): one scans std::vector<MarketUpdate>, the other std::list. Which is faster and why?",
        ("Roughly how much faster?", "What if it's vector<MarketUpdate*>?", "How would you prove it?"),
        "Vector: contiguous 32 B elements, two per 64 B line, prefetcher-friendly. The list chases a pointer per "
        "node, so each hop can be a dependent miss (~100 ns from DRAM vs ~1 ns for an L1 hit). With large "
        "working sets the gap is often 5-50x. vector<T*> has contiguous pointers but scattered objects, so it "
        "behaves like the list. Proof: perf stat cache-misses and IPC on both, plus a working-set sweep.",
    ),
    Prompt(
        "This loop has no `new`. Can it still allocate?",
        ("Which iteration pays?", "How do you remove it?", "Does reserve make push_back free?"),
        "Yes: vector growth, unordered_map insertion or rehash, string building past SSO, std::function captures "
        "beyond SBO. Only the growth iteration pays O(n) plus an allocator slow path, and that's a tail-latency "
        "event. Fix: reserve outside the loop, reuse buffers (clear keeps capacity), integer keys. reserve "
        "removes growth, not the element copy.",
    ),
    Prompt(
        "sizeof(MarketUpdate) is 32 but the fields add up to 28. Explain, then add a bool at the front.",
        ("How would you shrink it?", "Why does it matter for a vector scan?"),
        "Alignment: qty ends at 28, alignof is 8, so sizeof rounds up to 32. A leading bool forces 7 bytes of "
        "padding before the uint64 and sizeof becomes 40. Reordering by decreasing alignment gets back to 32. "
        "Fewer bytes per element means more elements per line and fewer lines per scan.",
    ),
    Prompt(
        "Replace `apply_update(u)` with `handler(u)` through a function pointer. What changes?",
        ("And a virtual call?", "When is the BTB enough?", "How do you keep polymorphism?"),
        "The call becomes indirect: a target load plus BTB prediction, and above all no inlining, so registers "
        "spill and nothing optimizes across the call. A virtual call adds a vptr load. A monomorphic site "
        "predicts well; a mixed-type container mispredicts. Keep polymorphism with templates or variant+visit, "
        "or invert the loop to one virtual call per batch.",
    ),
    Prompt(
        "`if (side == BUY) total += qty;` runs 2x slower on today's data than yesterday's. Same code. Why?",
        ("Fix without changing the data?", "When is branchless worse?"),
        "Prediction: yesterday's data was runs of buys, today's alternates randomly, so ~50% mispredicts at "
        "15-20 cycles each. Use a branchless select (cmov or a mask) or partition the batch. Branchless is worse "
        "when the branch is predictable, because it always pays for both sides and adds a data dependency.",
    ),
    Prompt(
        "Your benchmark shows 0.3 ns per update. Believe it?",
        ("What would you check first?", "How do you report results?"),
        "Not without evidence. That's about one cycle per update: possible only for a vectorized loop "
        "(check the asm for SIMD), otherwise the work was probably deleted (unused result) or "
        "constant-folded. Keep the result alive, feed runtime data, warm up, pin cores, and report "
        "median/p99 over interleaved A/B repeats with counters to confirm the mechanism.",
    ),
)


def main(argv: list[str] | None = None) -> None:
    show = "--answers" in (argv if argv is not None else sys.argv[1:])
    for i, p in enumerate(DRILL, 1):
        print(f"\n[{i}] {p.question}")
        for rung in p.ladder:
            print(f"    -> {rung}")
        if show:
            print(f"    ANSWER: {p.answer}")
    if not show:
        print("\nRe-run with --answers to compare.")


def check() -> None:
    assert len(DRILL) >= 5
    for p in DRILL:
        assert p.question.strip() and p.ladder and len(p.answer) > 100


if __name__ == "__main__":
    main()
