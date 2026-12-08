"""Tests for ch08_systems."""
import math
import random
import unittest

from ch08_systems import (
    Command,
    GapError,
    LatencyHistogram,
    MatchingEngine,
    PreTradeRisk,
    RiskLimits,
    Sequenced,
    Sequencer,
    TokenBucket,
    reconcile,
    replay,
)


def random_commands(rng: random.Random, n: int) -> list[Command]:
    cmds, next_id, live = [], 1, []
    for _ in range(n):
        r = rng.random()
        if r < 0.65 or not live:
            side = rng.choice("BS")
            price = rng.randint(95, 105)
            tif = rng.choice(["GTC", "GTC", "GTC", "IOC", "FOK"])
            cmds.append(Command("submit", next_id, side, rng.randint(1, 10), price, tif))
            live.append(next_id)
            next_id += 1
        elif r < 0.9:
            cmds.append(Command("cancel", rng.choice(live)))       # may be gone: reject
        else:
            cmds.append(Command("cancel", 10_000 + rng.randint(0, 5)))  # always unknown
    return cmds


class SequencedLogTests(unittest.TestCase):
    def setUp(self):
        self.rng = random.Random(8)
        seq = Sequencer()
        for c in random_commands(self.rng, 400):
            seq.append(c)
        self.log = seq.log

    def test_replay_is_deterministic(self):
        e1, out1 = replay(self.log)
        e2, out2 = replay(self.log)
        self.assertEqual(out1, out2)
        self.assertEqual(e1.state(), e2.state())
        e1.book.check_invariants()

    def test_snapshot_plus_tail_equals_full_replay(self):
        full, full_out = replay(self.log)
        for k in (0, 1, 57, 200, 399, 400):
            prefix, prefix_out = replay(self.log[:k])
            snap = prefix.snapshot()
            restored, tail_out = replay(self.log, snapshot=snap)    # whole log; prefix skipped
            self.assertEqual(restored.state(), full.state(), k)
            self.assertEqual(prefix_out + tail_out, full_out, k)

    def test_snapshot_is_isolated_from_later_mutation(self):
        e, _ = replay(self.log[:100])
        snap = e.snapshot()
        before = MatchingEngine.restore(snap).state()
        for ev in self.log[100:]:
            e.apply(ev)
        self.assertEqual(MatchingEngine.restore(snap).state(), before)

    def test_duplicate_delivery_is_ignored(self):
        e = MatchingEngine()
        doubled = [ev for ev in self.log[:50] for _ in (0, 1)]
        outs = [o for ev in doubled for o in e.apply(ev)]
        _, clean = replay(self.log[:50])
        self.assertEqual(outs, clean)

    def test_gap_raises_instead_of_guessing(self):
        e = MatchingEngine()
        e.apply(self.log[0])
        with self.assertRaises(GapError):
            e.apply(self.log[2])
        self.assertEqual(e.last_seq, 1)

    def test_bad_command_is_a_deterministic_reject(self):
        e = MatchingEngine()
        out = e.apply(Sequenced(1, Command("cancel", 42)))
        self.assertEqual([o.kind for o in out], ["reject"])
        out = e.apply(Sequenced(2, Command("submit", 1, "B", 0, 100)))   # qty 0
        self.assertEqual(out[0].kind, "reject")
        self.assertEqual(e.last_seq, 2)          # rejects still consume their seq


class TokenBucketTests(unittest.TestCase):
    def test_burst_then_refill(self):
        b = TokenBucket(rate=10, burst=3)
        self.assertEqual([b.try_take(0.0) for _ in range(4)], [True, True, True, False])
        self.assertFalse(b.try_take(0.05))       # 0.5 token
        self.assertTrue(b.try_take(0.1))         # 1 token accrued
        self.assertTrue(all(b.try_take(100.0) for _ in range(3)))   # capped at burst
        self.assertFalse(b.try_take(100.0))

    def test_never_exceeds_rate_over_long_run(self):
        rng, b, t, ok = random.Random(1), TokenBucket(rate=5, burst=2), 0.0, 0
        for _ in range(10_000):
            t += rng.random() * 0.02
            ok += b.try_take(t)
        self.assertLessEqual(ok, 5 * t + 2)

    def test_clock_backwards_rejected(self):
        b = TokenBucket(1, 1, now=5.0)
        with self.assertRaises(ValueError):
            b.try_take(4.0)


class PreTradeRiskTests(unittest.TestCase):
    def risk(self, **kw):
        return PreTradeRisk(RiskLimits(orders_per_sec=1e9, order_burst=10**9, **kw))

    def test_per_order_checks(self):
        r = self.risk(max_order_qty=100, max_order_notional=5_000, price_band_bps=500)
        self.assertEqual(r.check(1, "B", 101, 10, 10, 0)[1], "max_qty")
        self.assertEqual(r.check(2, "B", 60, 100, 100, 0)[1], "max_notional")
        self.assertEqual(r.check(3, "B", 1, 106, 100, 0)[1], "price_band")
        self.assertEqual(r.check(4, "B", 1, 105, 100, 0), (True, "ok"))   # exactly 5% allowed
        self.assertEqual(r.check(4, "B", 1, 100, 100, 0)[1], "duplicate_id")
        self.assertEqual(r.check(5, "BUY", 1, 100, 100, 0)[1], "invalid")  # bad side must not pass
        self.assertEqual(r.check(6, "B", 1, 100, 0, 0)[1], "invalid")      # bad reference price

    def test_idempotent_fill_and_consecutive_reject_reset(self):
        r = self.risk(max_order_qty=10, max_rejects_before_kill=3)
        self.assertEqual(r.check(1, "B", 999, 100, 100, 0)[1], "max_qty")
        self.assertEqual(r.check(2, "B", 999, 100, 100, 0)[1], "max_qty")
        self.assertEqual(r.check(3, "B", 5, 100, 100, 0), (True, "ok"))    # resets reject streak
        self.assertEqual(r.check(4, "B", 999, 100, 100, 0)[1], "max_qty")
        self.assertFalse(r.killed)
        self.assertTrue(r.on_fill(3, 5, exec_id="e1"))
        self.assertFalse(r.on_fill(3, 5, exec_id="e1"))                    # duplicate fill ignored
        self.assertEqual(r.position, 5)

    def test_worst_case_position_counts_open_orders(self):
        r = self.risk(max_position=100, max_order_qty=1_000)
        self.assertTrue(r.check(1, "B", 60, 100, 100, 0)[0])
        self.assertEqual(r.check(2, "B", 50, 100, 100, 0)[1], "max_position")   # 60 + 50 open
        r.on_cancelled(1)
        self.assertTrue(r.check(3, "B", 50, 100, 100, 0)[0])
        r.on_fill(3, 50)
        self.assertEqual(r.position, 50)
        self.assertTrue(r.check(4, "S", 150, 100, 100, 0)[0])    # 50 - 150 = -100: at limit
        self.assertEqual(r.check(5, "S", 1, 100, 100, 0)[1], "max_position")

    def test_overfill_raises(self):
        r = self.risk()
        r.check(1, "B", 10, 100, 100, 0)
        with self.assertRaises(ValueError):
            r.on_fill(1, 11)
        r.on_fill(1, 10)
        with self.assertRaises(ValueError):                      # already fully filled
            r.on_fill(1, 1)

    def test_late_fill_after_cancel_moves_position(self):
        r = self.risk()
        r.check(1, "B", 10, 100, 100, 0)
        r.on_fill(1, 4, exec_id="e1")
        r.on_cancelled(1)                                        # cancel ack: 6 leaves released
        self.assertNotIn(1, r.open_orders)
        self.assertTrue(r.on_fill(1, 5, exec_id="e2"))           # crossed the cancel on the wire
        self.assertEqual(r.position, 9)
        self.assertFalse(r.on_fill(1, 5, exec_id="e2"))          # still idempotent
        with self.assertRaises(ValueError):                      # only 1 lot was left at cancel
            r.on_fill(1, 2, exec_id="e3")
        with self.assertRaises(KeyError):                        # never-seen id is still an error
            r.on_fill(99, 1)
        self.assertEqual(r.check(1, "B", 1, 100, 100, 0)[1], "duplicate_id")  # ids never reused

    def test_rate_limit(self):
        r = PreTradeRisk(RiskLimits(orders_per_sec=1, order_burst=2))
        res = [r.check(i, "B", 1, 100, 100, now=0.0)[1] for i in range(3)]
        self.assertEqual(res, ["ok", "ok", "rate_limit"])

    def test_runaway_rejects_trip_kill_switch(self):
        r = self.risk(max_order_qty=10, max_rejects_before_kill=3)
        r.check(100, "B", 1, 100, 100, 0)                       # one live order
        for i in range(3):
            r.check(i, "B", 999, 100, 100, 0)
        self.assertTrue(r.killed)
        self.assertEqual(r.check(50, "B", 1, 100, 100, 0), (False, "killed"))
        self.assertEqual(r.kill("manual"), [100])                # ids to cancel
        with self.assertRaises(ValueError):
            r.reset("")
        r.reset("alice")
        self.assertTrue(r.check(51, "B", 1, 100, 100, 0)[0])


class LatencyHistogramTests(unittest.TestCase):
    def test_percentiles_within_relative_error(self):
        rng = random.Random(3)
        values = [int(rng.lognormvariate(9, 1.2)) for _ in range(20_000)]   # ~8 µs median, fat tail
        h = LatencyHistogram(sub_buckets=64)
        for v in values:
            h.record(v)
        values.sort()
        for p in (50, 90, 99, 99.9, 100):
            exact = values[max(1, math.ceil(p / 100 * len(values))) - 1]   # nearest-rank
            self.assertAlmostEqual(h.percentile(p), exact, delta=exact / 128 + 1, msg=p)

    def test_small_values_exact_and_merge(self):
        with self.assertRaises(ValueError):
            LatencyHistogram().percentile(101)
        a, b, both = LatencyHistogram(8), LatencyHistogram(8), LatencyHistogram(8)
        for v in range(8):
            a.record(v)
            both.record(v)
        for v in (1_000, 5_000, 70_000):
            b.record(v)
            both.record(v)
        self.assertEqual(a.percentile(50), 3)
        a.merge(b)
        self.assertEqual(a.counts, both.counts)
        self.assertEqual(a.percentile(100), 70_000)

    def test_mean_hides_the_tail(self):
        h = LatencyHistogram()
        for _ in range(990):
            h.record(10_000)
        for _ in range(10):
            h.record(5_000_000)                    # 1% of requests stall for 5 ms
        self.assertLess(abs(h.percentile(50) - 10_000), 100)
        self.assertGreater(h.percentile(99.5), 4_900_000)


class ReconcileTests(unittest.TestCase):
    def test_breaks_include_one_sided_keys(self):
        ours = {("A", "XYZ"): 100, ("A", "ABC"): -50, ("B", "XYZ"): 10}
        theirs = {("A", "XYZ"): 100, ("A", "ABC"): -40, ("B", "QQQ"): 7}
        breaks = reconcile(ours, theirs)
        self.assertEqual([(b.account, b.symbol, b.diff) for b in breaks],
                         [("A", "ABC", -10), ("B", "QQQ", -7), ("B", "XYZ", 10)])
        self.assertEqual(reconcile(ours, ours), [])


if __name__ == "__main__":
    unittest.main()
