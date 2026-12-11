"""Move Semantics Without Magic.

Source: https://algo.monster/courses/quant/quant_move_semantics_interview_depth
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Explain lvalues, rvalues and `std::move`. Why does `vector<Order>` copy
every element when it grows, even though Order has a move constructor?"

Model
-----
* **Value categories**: an *lvalue* has identity and you can't move from it
  implicitly (a named variable). A *prvalue* is a pure temporary that
  initializes its result directly (C++17 elision). An *xvalue* is "expiring":
  it has identity and may be moved from (`std::move(x)`, `f()` returning
  `T&&`).
* `std::move(x)` is `static_cast<T&&>(x)`. It moves nothing. Overload
  resolution then picks the `T&&` constructor if one exists. `const T` binds
  to `const T&`, so **moving a const object silently copies**.
* `std::forward<T>(x)` keeps the category inside templates taking `T&&`
  (forwarding references). Use it only there.
* A move constructor should steal resources, leave the source valid (usually
  empty), and be **`noexcept`**. That last part is the interview trap:
  `vector` reallocation uses `std::move_if_noexcept`. If the move constructor
  might throw, vector **copies** every element to keep the strong exception
  guarantee. A user-declared destructor also suppresses the implicit move
  constructor, which silently turns moves into copies.
* Moves aren't always cheap:
    - `std::array<char, 4096>`, or any struct of inline data: move = copy;
    - SSO strings: a move copies the inline characters;
    - `std::list`, `std::map`: O(1) but they still touch the nodes and
      sentinel.
* Rule of 0 (preferred: members manage themselves) vs rule of 5 (a resource
  owner defines the destructor, copy ctor/assign and move ctor/assign).
  `p02_rule_of_five_buffer.py` in this module is the drill.
* Don't write `return std::move(local);` (it blocks NRVO), and don't move
  from an object you're going to use again.

C++ -> Python
-------------
* Python has no moves and no copies on assignment, only rebinding references.
  "Transfer" is a convention: hand over the object and drop your reference
  (`buf, self._buf = self._buf, []`).
* The noexcept trap has no Python analogue. The *spirit* of it, preserving
  the strong guarantee during growth, shows up when you build a new structure
  and swap it in (lesson 2.2's commit-or-rollback).
* `reallocation_cost` models vector growth under both rules so you can quote
  the numbers.

Say it out loud
---------------
"`std::move` is a cast. The move constructor does the work. Mark it noexcept,
or vector growth falls back to copying to keep the strong guarantee. A const
source, a user-declared destructor, or inline-only data all make a 'move' into
a copy."

Checkpoint
----------
Q: `struct Order { std::string id; std::vector<Fill> fills; ~Order() {} };`
   Is `vector<Order>` growth cheap?
A: No. The user-declared destructor suppresses the implicit move
   constructor, so growth copy-constructs every Order (string and fills
   included). Delete the destructor (rule of 0) or `= default` the moves and
   mark them noexcept.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class GrowthCost:
    copies: int = 0
    moves: int = 0
    reallocations: int = 0


def reallocation_cost(n: int, move_noexcept: bool, has_move_ctor: bool = True) -> GrowthCost:
    """push_back n elements into an empty doubling vector."""
    cost, size, cap = GrowthCost(), 0, 0
    for _ in range(n):
        if size == cap:
            cost.reallocations += 1
            if has_move_ctor and move_noexcept:
                cost.moves += size  # move_if_noexcept -> move
            else:
                cost.copies += size  # keep the strong guarantee
            cap = max(1, cap * 2)
        size += 1
    return cost


def move_kind(*, source_const: bool, user_dtor: bool, inline_only: bool) -> str:
    if source_const:
        return "copy (const T binds to const T&)"
    if user_dtor:
        return "copy (implicit move suppressed by user-declared destructor)"
    if inline_only:
        return "move == copy of inline bytes"
    return "O(1) pointer steal"


class Buffer:
    """Python 'move': transfer ownership by convention and leave the source empty."""

    def __init__(self, data: list[int] | None = None) -> None:
        self.data = data if data is not None else []

    def take(self) -> Buffer:
        out, self.data = Buffer(self.data), []
        return out


def main() -> None:
    for noexcept in (True, False):
        c = reallocation_cost(1_000_000, noexcept)
        print(f"move ctor noexcept={noexcept!s:5}: copies {c.copies:>9,} moves {c.moves:>9,} reallocs {c.reallocations}")
    for kw in (dict(source_const=True, user_dtor=False, inline_only=False),
               dict(source_const=False, user_dtor=True, inline_only=False),
               dict(source_const=False, user_dtor=False, inline_only=True),
               dict(source_const=False, user_dtor=False, inline_only=False)):
        print(kw, "->", move_kind(**kw))
    a = Buffer([1, 2, 3])
    b = a.take()
    print("after take: a", a.data, "b", b.data)


def check() -> None:
    assert reallocation_cost(5, True) == GrowthCost(copies=0, moves=7, reallocations=4)
    assert reallocation_cost(5, False) == GrowthCost(copies=7, moves=0, reallocations=4)
    assert reallocation_cost(5, True, has_move_ctor=False).copies == 7
    assert move_kind(source_const=True, user_dtor=False, inline_only=False).startswith("copy")
    a = Buffer([1])
    original = a.data
    b = a.take()
    assert b.data is original and a.data == []


if __name__ == "__main__":
    main()
