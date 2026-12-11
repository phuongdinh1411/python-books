"""RAII: Cleanup That Happens Automatically.

Source: https://algo.monster/courses/quant/quant_raii_destructors_cleanup
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"What is RAII, and how does it make this order-sending function
exception-safe?"

Model
-----
* **Resource Acquisition Is Initialization**: tie every resource (memory, a
  lock, a file descriptor, a socket, an in-flight-order slot, a timer) to an
  object whose constructor acquires it and whose destructor releases it. The
  language then guarantees release on **every** exit path: normal return,
  early return, `break`, and exceptions during stack unwinding.
* Reverse-order destruction (lesson 2.1) makes nested resources safe: the
  lock guard dies before the buffer it protects.
* Standard RAII types: `unique_ptr`, `vector`, `lock_guard` / `scoped_lock`
  (several mutexes, deadlock-free), `unique_lock` (movable, can unlock early),
  `fstream`, `jthread` (joins in its destructor). Write your own `ScopeExit`
  for one-off cleanups.
* Rules that matter in interviews:
    - **Destructors are `noexcept`.** Throwing during unwinding calls
      `std::terminate`. Report errors through a log or a flag, not by throwing.
    - A constructor that throws doesn't run the destructor of the half-built
      object. Members already built are destroyed, so build from RAII members
      and you never leak.
    - RAII costs nothing at runtime: the destructor call is inlined at each
      exit. There's no GC and no finalizer queue.
    - Exception-safety levels: basic (no leaks, valid state), strong
      (commit-or-rollback), nothrow. Build on the side, then commit with a
      nothrow swap.
* On a trading hot path, RAII also holds "logical" resources: a risk
  reservation released when an order is rejected, or an outstanding-order
  slot freed when an ack or reject arrives.

C++ shape
---------
    void send(Gateway& gw, Order o) {
        std::scoped_lock lk(book_mtx);         // released on every path
        RiskReservation r(risk, o);            // throws if over limit
        gw.send(o);                            // may throw
        r.commit();                            // only now keep the reservation
    }                                          // ~r rolls back unless committed

C++ -> Python
-------------
* RAII in Python is the **context manager**: `with` calls `__exit__` on
  every exit path, exceptions included. `contextlib.ExitStack` manages a
  dynamic number of resources and unwinds them LIFO.
* `__del__` is **not** RAII. It runs when the refcount hits zero (not at
  scope end), it can be delayed indefinitely by cycles, and it's not
  guaranteed at interpreter exit. `weakref.finalize` is the safer last-resort
  hook.
* `@contextmanager` gotcha: wrap the `yield` in `try/finally`, or cleanup is
  skipped when the body raises.
* `__exit__` returning a truthy value swallows the exception, which is
  almost always a bug.

Say it out loud
---------------
"RAII binds a resource's lifetime to a scope, so cleanup runs on every exit
path including exceptions, in reverse order, at zero runtime cost. Destructors
must not throw. For commit-or-rollback I keep a guard that rolls back unless
`commit()` was called."

Checkpoint
----------
Q: `gw.send(o)` throws after the risk reservation was taken. What releases
   the reservation?
A: The `RiskReservation` destructor during stack unwinding, because commit()
   never ran. No catch block is needed.
"""

from __future__ import annotations

from contextlib import ExitStack, contextmanager


class Risk:
    def __init__(self, limit: int) -> None:
        self.limit, self.reserved = limit, 0


class RiskReservation:
    """Commit-or-rollback guard: the C++ RiskReservation as a context manager."""

    def __init__(self, risk: Risk, qty: int) -> None:
        if risk.reserved + qty > risk.limit:
            raise ValueError("over limit")
        self.risk, self.qty, self.committed = risk, qty, False
        risk.reserved += qty

    def commit(self) -> None:
        self.committed = True

    def __enter__(self) -> RiskReservation:
        return self

    def __exit__(self, *exc) -> bool:
        if not self.committed:
            self.risk.reserved -= self.qty  # rollback
        return False  # never swallow the exception


def send(risk: Risk, qty: int, gateway_ok: bool) -> None:
    with RiskReservation(risk, qty) as r:
        if not gateway_ok:
            raise ConnectionError("gateway down")
        r.commit()


@contextmanager
def broken_guard(log: list[str]):
    log.append("acquire")
    yield  # BUG: no try/finally, so release is skipped if the body raises
    log.append("release")


@contextmanager
def correct_guard(log: list[str]):
    log.append("acquire")
    try:
        yield
    finally:
        log.append("release")


def run_guard(guard, raise_inside: bool) -> list[str]:
    log: list[str] = []
    try:
        with guard(log):
            if raise_inside:
                raise RuntimeError
    except RuntimeError:
        pass
    return log


def nested_release_order() -> list[str]:
    log: list[str] = []
    with ExitStack() as stack:
        for r in ("socket", "buffer", "lock"):
            log.append(f"open {r}")
            stack.callback(log.append, f"close {r}")
    return log


def main() -> None:
    risk = Risk(limit=100)
    send(risk, 60, gateway_ok=True)
    try:
        send(risk, 30, gateway_ok=False)
    except ConnectionError:
        pass
    print("reserved after one commit and one failed send:", risk.reserved)
    print("broken  @contextmanager on raise:", run_guard(broken_guard, True))
    print("correct @contextmanager on raise:", run_guard(correct_guard, True))
    print("ExitStack:", nested_release_order())


def check() -> None:
    risk = Risk(100)
    send(risk, 60, True)
    try:
        send(risk, 30, False)
    except ConnectionError:
        pass
    assert risk.reserved == 60
    try:
        send(risk, 50, True)
        raise AssertionError("should be over limit")
    except ValueError:
        pass
    assert run_guard(broken_guard, True) == ["acquire"]
    assert run_guard(correct_guard, True) == ["acquire", "release"]
    assert nested_release_order()[3:] == ["close lock", "close buffer", "close socket"]


if __name__ == "__main__":
    main()
