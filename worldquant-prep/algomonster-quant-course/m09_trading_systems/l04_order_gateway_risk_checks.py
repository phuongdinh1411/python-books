"""Order Gateway and Risk Checks.

Source: https://algo.monster/courses/quant/quant_order_gateway_risk_checks
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Design the order gateway between your strategies and the exchange. Which
risk checks run before an order leaves, how fast must they be, and what's a
kill switch?"

Model
-----
* The gateway's jobs:
    - **protocol**: translate internal orders to the venue's protocol
      (binary OUCH/BOE/iLink SBE, or FIX), manage the session (logon,
      heartbeats, **sequence numbers**, resend on reconnect), and map
      exchange acks and fills back to internal ids;
    - **order state** per order (`p01_order_lifecycle.py`), plus open-order
      and position bookkeeping;
    - **pre-trade risk**, the last line of defence before real money moves.
* Pre-trade checks (US: **SEC Rule 15c3-5** requires broker-dealers to have
  them; similar rules apply elsewhere):
    - **fat finger**: max order quantity and notional;
    - **price collar / band**: reject prices too far from the reference (last
      trade, mid). This catches unit errors (dollars vs cents);
    - **position and exposure limits** per instrument, account and firm,
      including *open* orders ("worst case if everything fills"). Hierarchical
      limits roll up the account -> desk -> firm tree (`p04_hierarchical_risk_limits.py`);
    - **rate limits / throttles**: orders per second per session (the
      exchange's limit, and your own), a token bucket or sliding window;
    - restricted lists, short-sale rules (locate), credit;
    - **duplicate / runaway detection**: the same order repeated N times in
      T ms means a strategy loop bug.
  `p03_pre_trade_risk_gateway.py` (this module) is the full graded version.
* **Speed**: checks sit on the hot path, so they take nanoseconds to low
  microseconds. Use preloaded limits in flat arrays indexed by instrument id,
  integer math, no locks (single writer per session), and no allocation.
  FPGA risk gateways do it in hardware.
* **Kill switch**: one action (by an operator, an automated breach or a loss
  limit) that blocks all new orders *and* mass-cancels open ones, for a
  session, account or the whole firm. It must be tested regularly and must
  not depend on the component that's misbehaving (Knight Capital, 2012:
  $440M in 45 minutes).
* Fail closed: an unknown instrument, missing limits or a stale reference
  price means reject.

C++ -> Python
-------------
* `RiskGateway` below implements fat-finger, collar, position-including-open-
  orders, a sliding-window throttle and a kill switch, with reject reasons as
  strings. Python is commonly used for the *configuration and monitoring* of
  these limits, and for replaying order logs against them.

Say it out loud
---------------
"The gateway owns protocol and session sequencing, order state and pre-trade
risk: max qty and notional, a price collar against a fresh reference,
position limits including open orders, throttles, and duplicate detection,
all fail-closed, in flat arrays and integer math within a microsecond. A kill
switch blocks new orders and mass-cancels, independent of the strategy."

Checkpoint
----------
Q: Position limit 1,000. You're long 600 with a resting buy for 300. A new buy
   for 200 arrives. Accept?
A: Reject. The worst case if everything fills is 600 + 300 + 200 = 1,100 >
   1,000. Open orders count against the limit.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field


@dataclass
class Limits:
    max_qty: int = 1_000
    max_notional: int = 50_000_000  # in price ticks x qty
    collar_ticks: int = 50
    position_limit: int = 1_000
    max_orders_per_window: int = 5
    window_ns: int = 1_000_000  # 1 ms


@dataclass
class RiskGateway:
    limits: Limits = field(default_factory=Limits)
    position: int = 0
    open_buy: int = 0
    open_sell: int = 0
    killed: bool = False
    sent_at: deque = field(default_factory=deque)

    def check(self, side: str, qty: int, price: int, ref_price: int | None, now_ns: int) -> str:
        L = self.limits
        if self.killed:
            return "REJECT kill switch"
        if ref_price is None:
            return "REJECT no reference price (fail closed)"
        if qty <= 0 or qty > L.max_qty:
            return "REJECT max qty"
        if qty * price > L.max_notional:
            return "REJECT max notional"
        if abs(price - ref_price) > L.collar_ticks:
            return "REJECT price collar"
        worst = (self.position + self.open_buy + qty) if side == "B" else (self.position - self.open_sell - qty)
        if abs(worst) > L.position_limit:
            return "REJECT position limit (incl. open orders)"
        while self.sent_at and now_ns - self.sent_at[0] >= L.window_ns:
            self.sent_at.popleft()
        if len(self.sent_at) >= L.max_orders_per_window:
            return "REJECT throttle"
        self.sent_at.append(now_ns)
        if side == "B":
            self.open_buy += qty
        else:
            self.open_sell += qty
        return "ACCEPT"

    def on_fill(self, side: str, qty: int) -> None:
        if side == "B":
            self.open_buy -= qty
            self.position += qty
        else:
            self.open_sell -= qty
            self.position -= qty

    def kill(self) -> int:
        """Block new orders and return how much open quantity to mass-cancel."""
        self.killed = True
        to_cancel, self.open_buy, self.open_sell = self.open_buy + self.open_sell, 0, 0
        return to_cancel


def main() -> None:
    g = RiskGateway(position=600, open_buy=300)
    ref = 19_010
    for args in (("B", 200, 19_010), ("S", 100, 19_200), ("S", 5_000, 19_010), ("S", 100, 19_005)):
        print(args, "->", g.check(*args, ref_price=ref, now_ns=0))
    t = 0
    burst = [g.check("S", 1, ref, ref, now_ns=(t := t + 1000)) for _ in range(6)]
    print("throttle burst:", burst)
    print("kill switch: cancel open qty", g.kill(), "| next:", g.check("B", 1, ref, ref, 10**9))


def check() -> None:
    g = RiskGateway(position=600, open_buy=300)
    assert g.check("B", 200, 100, 100, 0).startswith("REJECT position")
    assert g.check("B", 100, 100, 100, 0) == "ACCEPT"
    assert g.check("S", 10, 200, 100, 1).startswith("REJECT price collar")
    assert g.check("S", 10, 100, None, 2).startswith("REJECT no reference")
    assert g.check("S", 2_000, 100, 100, 3) == "REJECT max qty"
    h = RiskGateway()
    res = [h.check("S", 1, 100, 100, i * 1000) for i in range(6)]
    assert res[:5] == ["ACCEPT"] * 5 and res[5] == "REJECT throttle"
    assert h.check("S", 1, 100, 100, 1_000_000 + 1000) == "ACCEPT"  # window slid
    h.on_fill("S", 3)
    assert h.position == -3 and h.kill() == 3 and h.check("B", 1, 100, 100, 10**9) == "REJECT kill switch"


if __name__ == "__main__":
    main()
