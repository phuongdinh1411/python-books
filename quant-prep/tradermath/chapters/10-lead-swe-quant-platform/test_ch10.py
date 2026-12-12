"""Tests for ch10_lead_swe: ReactiveDAG, BitemporalStore, ConflatingMailbox."""
import random
import unittest

from ch10_lead_swe import BitemporalStore, ConflatingMailbox, CycleError, ReactiveDAG


class ReactiveDAGTests(unittest.TestCase):
    def test_diamond_is_glitch_free_and_evaluates_once(self):
        # spot -> (call_px, put_px) -> parity_diff
        dag = ReactiveDAG()
        seen_inputs = []
        dag.add_input("spot", 100.0)
        dag.add_input("strike", 100.0)
        dag.add_input("unrelated", 1.0)
        dag.add_node("intrinsic_call", ["spot", "strike"], lambda s, k: max(s - k, 0.0))
        dag.add_node("intrinsic_put", ["spot", "strike"], lambda s, k: max(k - s, 0.0))

        def parity(c, p):
            seen_inputs.append((c, p))
            return c - p

        dag.add_node("parity", ["intrinsic_call", "intrinsic_put"], parity)
        dag.add_node("unrelated_out", ["unrelated"], lambda x: x * 2)

        self.assertEqual(dag.get("parity"), 0.0)
        self.assertEqual(dag.eval_counts["parity"], 1)

        updated = dag.set_input("spot", 110.0)
        self.assertEqual(updated, {"intrinsic_call": 10.0, "intrinsic_put": 0.0, "parity": 10.0})
        # Diamond node evaluated ONCE per update, never seeing a half-updated (10, old_put) state
        self.assertEqual(dag.eval_counts["parity"], 2)
        self.assertEqual(seen_inputs[-1], (10.0, 0.0))
        # Unrelated branch was untouched
        self.assertEqual(dag.eval_counts["unrelated_out"], 1)

        # Updating spot and strike together in one batch still evaluates parity only once
        dag.set_inputs({"spot": 95.0, "strike": 100.0})
        self.assertEqual(dag.get("parity"), -5.0)
        self.assertEqual(dag.eval_counts["parity"], 3)
        self.assertEqual(seen_inputs[-1], (0.0, 5.0))

    def test_noop_update_does_not_recompute(self):
        dag = ReactiveDAG()
        dag.add_input("x", 5)
        dag.add_node("y", ["x"], lambda v: v + 1)
        self.assertEqual(dag.set_input("x", 5), {})
        self.assertEqual(dag.eval_counts["y"], 1)

    def test_failing_add_node_leaves_no_trace(self):
        dag = ReactiveDAG()
        dag.add_input("a", 1)
        with self.assertRaises(ZeroDivisionError):
            dag.add_node("b", ["a"], lambda a: 1 / 0)
        self.assertEqual(dag.set_input("a", 2), {})        # no orphan downstream of a
        self.assertEqual(dag.add_node("b", ["a"], lambda a: a * 10), 20)  # name is free

    def test_failing_update_rolls_back_atomically(self):
        dag = ReactiveDAG()
        dag.add_input("spot", 100)
        dag.add_node("left", ["spot"], lambda s: s + 1)
        dag.add_node("right", ["spot"], lambda s: 1 / (s - 50))  # raises at spot == 50
        dag.add_node("out", ["left", "right"], lambda a, b: a + b)
        before = {n: dag.get(n) for n in ("spot", "left", "right", "out")}
        with self.assertRaises(ZeroDivisionError):
            dag.set_input("spot", 50)
        self.assertEqual({n: dag.get(n) for n in before}, before)   # nothing half-updated
        self.assertIn("out", dag.set_input("spot", 60))             # still usable

        old = dag.get("out")
        with self.assertRaises(ZeroDivisionError):
            dag.rewire("out", ["left"], lambda a: a / 0)
        self.assertEqual(dag.get("out"), old)
        self.assertIn("out", dag.set_input("spot", 70))             # old wiring restored
        self.assertEqual(dag.get("out"), 71 + 1 / 20)

    def test_numpy_inputs_do_not_crash_change_detection(self):
        import numpy as np
        dag = ReactiveDAG()
        dag.add_input("x", np.array([1.0, 2.0]))
        dag.add_node("s", ["x"], lambda v: float(v.sum()))
        self.assertEqual(dag.set_input("x", np.array([1.0, 3.0])), {"s": 4.0})
        strict = ReactiveDAG(equals=lambda a, b: bool(np.array_equal(a, b)))
        strict.add_input("x", np.array([1.0]))
        strict.add_node("s", ["x"], lambda v: float(v.sum()))
        self.assertEqual(strict.set_input("x", np.array([1.0])), {})  # custom equality skips no-ops

    def test_cycle_detection_and_removal_guards(self):
        dag = ReactiveDAG()
        dag.add_input("a", 1)
        dag.add_node("b", ["a"], lambda x: x + 1)
        dag.add_node("c", ["b"], lambda x: x * 2)
        with self.assertRaises(CycleError):
            dag.rewire("b", ["c"], lambda x: x)
        # Graph remained intact after failed rewire
        self.assertEqual(dag.get("c"), 4)
        with self.assertRaises(ValueError):
            dag.remove_node("b")  # c still depends on b
        dag.remove_node("c")
        dag.remove_node("b")
        with self.assertRaises(KeyError):
            dag.get("b")

    def test_randomized_dag_matches_full_recomputation(self):
        rng = random.Random(10)
        dag = ReactiveDAG()
        inputs = [f"in{i}" for i in range(5)]
        specs: dict[str, tuple[list[str], int]] = {}
        state = {k: rng.randint(-10, 10) for k in inputs}
        for k, v in state.items():
            dag.add_input(k, v)
        nodes = list(inputs)
        for i in range(15):
            name = f"n{i}"
            deps = rng.sample(nodes, k=rng.randint(1, min(3, len(nodes))))
            bias = rng.randint(-5, 5)
            specs[name] = (deps, bias)
            dag.add_node(name, deps, lambda *xs, b=bias: sum(xs) + b)
            nodes.append(name)

        def oracle():
            vals = dict(state)
            for name, (deps, bias) in specs.items():
                vals[name] = sum(vals[d] for d in deps) + bias
            return vals

        for _ in range(100):
            batch = {k: rng.randint(-10, 10) for k in rng.sample(inputs, k=rng.randint(1, 3))}
            state.update(batch)
            dag.set_inputs(batch)
            expected = oracle()
            for name, val in expected.items():
                self.assertEqual(dag.get(name), val)


class BitemporalStoreTests(unittest.TestCase):
    def test_point_in_time_and_restatement_without_lookahead(self):
        store = BitemporalStore()
        # Day 1: ticker XYZ initially recorded as sector "Tech" effective Day 1
        store.put("XYZ", valid_from=1, known_at=1, value="Tech")
        # Day 5: vendor announces merger effective Day 5 -> "Comm"
        store.put("XYZ", valid_from=5, known_at=5, value="Comm")
        # Day 10: vendor restates Day 1 history retroactively -> "Hardware"
        store.put("XYZ", valid_from=1, known_at=10, value="Hardware")

        # Reproducing a Day 3 backtest (as_of=3) must NOT see the Day 10 restatement
        self.assertEqual(store.get("XYZ", valid_at=3, as_of=3), "Tech")
        # Querying Day 3 with today's knowledge (as_of=10) sees the restated value
        self.assertEqual(store.get("XYZ", valid_at=3, as_of=10), "Hardware")
        # Day 6 was unaffected by the Day 1 restatement
        self.assertEqual(store.get("XYZ", valid_at=6, as_of=10), "Comm")
        # Before effective date returns default
        self.assertIsNone(store.get("XYZ", valid_at=0, as_of=10))
        self.assertEqual(store.history("XYZ", as_of=10), [(1, "Hardware"), (5, "Comm")])

    def test_backwards_known_at_rejected(self):
        store = BitemporalStore()
        store.put("A", valid_from=1, known_at=10, value="v1")
        with self.assertRaises(ValueError):
            store.put("A", valid_from=2, known_at=9, value="v2")

    def test_retraction_is_not_a_delisting(self):
        store = BitemporalStore()
        store.put("XYZ", valid_from=1, known_at=1, value="Tech")
        store.put("XYZ", valid_from=5, known_at=5, value="Comm")   # bogus reclassification
        store.retract("XYZ", valid_from=5, known_at=8)             # vendor cancels it

        # Backtest as of day 6 still reproduces what was known then.
        self.assertEqual(store.get("XYZ", valid_at=6, as_of=6), "Comm")
        # After the cancel, day 6 falls back to the previous fact, not to "nothing".
        self.assertEqual(store.get("XYZ", valid_at=6, as_of=8), "Tech")
        self.assertEqual(store.history("XYZ", as_of=8), [(1, "Tech")])

        # A delisting is a new fact with its own effective date.
        store.put("XYZ", valid_from=9, known_at=9, value="DELISTED")
        self.assertEqual(store.get("XYZ", valid_at=10, as_of=10), "DELISTED")
        self.assertEqual(store.get("XYZ", valid_at=7, as_of=10), "Tech")

        # Re-asserting after a retraction revives the point.
        store.put("XYZ", valid_from=5, known_at=11, value="Comm")
        self.assertEqual(store.get("XYZ", valid_at=6, as_of=11), "Comm")

    def test_retracting_nothing_is_an_error(self):
        store = BitemporalStore()
        store.put("A", valid_from=1, known_at=1, value="v1")
        with self.assertRaises(KeyError):
            store.retract("A", valid_from=2, known_at=2)   # wrong valid_from
        store.retract("A", valid_from=1, known_at=3)
        with self.assertRaises(KeyError):
            store.retract("A", valid_from=1, known_at=4)   # already retracted
        self.assertIsNone(store.get("A", valid_at=5, as_of=5))

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(200):
            store = BitemporalStore()
            log = []  # (known_at, seq, valid_from, value or None for retraction)
            known = 0
            for seq in range(rng.randint(1, 25)):
                known += rng.randint(0, 2)
                vf = rng.randint(0, 6)
                live = {}
                for k, _, v, val in log:
                    if k <= known:
                        live[v] = val
                if live.get(vf) is not None and rng.random() < 0.3:
                    store.retract("K", vf, known)
                    log.append((known, seq, vf, None))
                else:
                    val = rng.randint(0, 99)
                    store.put("K", vf, known, val)
                    log.append((known, seq, vf, val))
            for as_of in range(known + 2):
                latest = {}
                for k, _, v, val in sorted(log):
                    if k <= as_of:
                        latest[v] = val
                for valid_at in range(8):
                    points = [v for v, val in latest.items() if val is not None and v <= valid_at]
                    expected = latest[max(points)] if points else None
                    self.assertEqual(store.get("K", valid_at, as_of), expected)


class ConflatingMailboxTests(unittest.TestCase):
    def test_conflates_updates_and_preserves_fifo_key_order(self):
        mb = ConflatingMailbox()
        mb.publish("AAPL", 100)
        mb.publish("MSFT", 200)
        mb.publish("AAPL", 101)
        mb.publish("AAPL", 102)
        self.assertEqual(len(mb), 2)
        self.assertEqual(mb.conflated_count, 2)
        self.assertEqual(mb.drain(1), [("AAPL", 102)])
        self.assertEqual(mb.drain(), [("MSFT", 200)])
        self.assertEqual(mb.drain(), [])

    def test_overflow_policies(self):
        rej = ConflatingMailbox(max_keys=2, on_overflow="reject")
        self.assertTrue(rej.publish("A", 1))
        self.assertTrue(rej.publish("B", 2))
        self.assertTrue(rej.publish("A", 3))     # updating existing key always succeeds
        self.assertFalse(rej.publish("C", 4))    # new key rejected
        self.assertEqual(rej.dropped_count, 1)
        self.assertEqual(rej.drain(), [("A", 3), ("B", 2)])

        drop = ConflatingMailbox(max_keys=2, on_overflow="drop_oldest")
        drop.publish("A", 1)
        drop.publish("B", 2)
        self.assertTrue(drop.publish("C", 3))    # evicts A
        self.assertEqual(drop.dropped_count, 1)
        self.assertEqual(drop.drain(), [("B", 2), ("C", 3)])


if __name__ == "__main__":
    unittest.main()
