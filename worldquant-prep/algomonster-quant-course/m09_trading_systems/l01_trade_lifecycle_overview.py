"""Trade Lifecycle Overview.

Source: https://algo.monster/courses/quant/quant_trade_lifecycle_overview
Status: RECONSTRUCTED from the lesson title (the lesson is paywalled). This is
my own principal-engineer write-up, not AlgoMonster's text.

Interview prompt
----------------
"Walk me through the life of a trade, from the market-data tick that
triggers it to the moment the shares are settled. Which parts are on the
latency-critical path?"

Model: the pipeline
-------------------
    exchange market data -> feed handler -> book -> strategy (signal, decision)
      -> pre-trade risk -> order gateway -> exchange matching engine
      -> ack / reject -> fills (executions) -> position + PnL update
      -> drop copy / post-trade -> clearing (CCP) -> settlement (T+1 for US equities)

* **Hot path (microseconds)**: tick -> decision -> risk -> wire. This is
  "tick-to-trade", and every earlier module in this course is about it.
* **Warm path (milliseconds)**: acks, fills, position and PnL updates, risk
  limits recomputed, and order state (`p01_order_lifecycle.py`: New ->
  Ack -> PartiallyFilled -> Filled/Cancelled/Rejected).
* **Cold path (seconds to days)**: drop-copy reconciliation (an independent
  exchange copy of all executions, used to catch your own bugs), trade
  reporting, clearing through a CCP (novation, margin), and settlement (US
  equities moved to **T+1** in May 2024; most futures settle variation margin
  daily).
* Concepts to use precisely:
    - **order** (intent) vs **execution/fill** (a trade happened; partial
      fills are common) vs **position** (net signed quantity);
    - **ack** (the exchange accepted the order onto the book) vs **fill**;
    - **cancel/replace** races: a fill can arrive *after* you sent a cancel.
      The order state machine must handle "fill after cancel sent"
      (`PendingCancel`);
    - **PnL**: realized (closed quantity) + unrealized (open position marked
      to market). Average-cost accounting below;
    - **fees/rebates** (maker/taker) are often bigger than the edge;
    - **self-trade prevention**, kill switches, and regulatory controls
      (SEC 15c3-5 market access rule) sit in pre-trade risk.

C++ -> Python
-------------
* Python owns most of the warm and cold paths in many firms: post-trade
  reconciliation, PnL attribution, TCA, and risk reporting. `Position` below
  is the average-cost position and PnL engine, applied to a fill stream
  including a direction flip, the classic edge case.
* Always use integer ticks and quantities (Module 10). Floats in PnL
  accumulate error and break reconciliation.

Say it out loud
---------------
"Tick, book, signal, pre-trade risk, gateway and exchange is the microsecond
path. Acks and fills update order state, position and PnL in milliseconds.
Drop copy, clearing and T+1 settlement are post-trade. The tricky parts are
partial fills, fills racing cancels, and keeping PnL in integer ticks."

Checkpoint
----------
Q: You're long 100 at 10.00, then sell 150 at 10.50. Position and realized
   PnL?
A: Short 50 (new average price 10.50 for the short). Realized PnL =
   100 x 0.50 = +50.00. The extra 50 opened a new position and realizes
   nothing yet.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Position:
    """Average-cost position in integer ticks; realized PnL in ticks x qty."""

    qty: int = 0
    avg_px: float = 0.0  # average entry price of the open position
    realized: float = 0.0
    fees: float = 0.0

    def on_fill(self, side: str, qty: int, px: int, fee_per_share: float = 0.0) -> None:
        signed = qty if side == "B" else -qty
        self.fees += fee_per_share * qty
        if self.qty == 0 or (self.qty > 0) == (signed > 0):  # opening / adding
            total = self.qty + signed
            self.avg_px = (self.avg_px * abs(self.qty) + px * qty) / abs(total)
            self.qty = total
            return
        closing = min(abs(signed), abs(self.qty))  # reducing / flipping
        direction = 1 if self.qty > 0 else -1
        self.realized += closing * (px - self.avg_px) * direction
        remaining = abs(signed) - closing
        self.qty += signed
        if self.qty == 0:
            self.avg_px = 0.0
        elif remaining:  # flipped: the remainder opens at px
            self.avg_px = float(px)

    def unrealized(self, mark: int) -> float:
        return self.qty * (mark - self.avg_px)


LIFECYCLE = ["signal", "pre-trade risk", "gateway send", "exchange ack", "partial fill",
             "fill", "position/PnL update", "drop-copy reconcile", "clearing", "settlement (T+1)"]


def main() -> None:
    p = Position()
    for side, q, px in (("B", 100, 1000), ("B", 100, 1010), ("S", 150, 1050), ("S", 100, 1040)):
        p.on_fill(side, q, px, fee_per_share=0.003)
        print(f"{side} {q}@{px}: qty {p.qty:5} avg {p.avg_px:8.2f} realized {p.realized:8.2f}")
    print(f"unrealized at 1030: {p.unrealized(1030):.2f} | fees {p.fees:.2f}")
    print(" -> ".join(LIFECYCLE))


def check() -> None:
    p = Position()
    p.on_fill("B", 100, 1000)
    p.on_fill("S", 150, 1050)
    assert p.qty == -50 and p.avg_px == 1050 and p.realized == 100 * 50
    p.on_fill("B", 50, 1040)
    assert p.qty == 0 and p.realized == 5000 + 50 * 10
    q = Position()
    q.on_fill("B", 100, 1000)
    q.on_fill("B", 100, 1010)
    assert q.avg_px == 1005 and q.unrealized(1015) == 2000


if __name__ == "__main__":
    main()
