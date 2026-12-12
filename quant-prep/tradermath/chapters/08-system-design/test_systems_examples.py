"""Tests for systems_examples.py: TLB, false sharing, NUMA cost and market-data bus."""
import unittest

from systems_examples import (
    MarketDataBus,
    count_false_sharing,
    numa_placement_cost,
    simulate_tlb,
)


class Systems(unittest.TestCase):
    def test_tlb_false_sharing_numa(self):
        self.assertEqual(simulate_tlb([0, 4096, 4, 8192, 4096], {0: 10, 1: 11, 2: 12}, 2),
                         ([40960, 45056, 40964, 49152, 45056], 1, 4))
        self.assertEqual(simulate_tlb([0, 0], {0: 1}, 0)[1:], (0, 2))
        with self.assertRaises(KeyError):
            simulate_tlb([4096], {0: 1}, 1)
        self.assertEqual(count_false_sharing([(0, 0), (1, 8), (0, 8), (1, 64), (0, 72)]), 2)
        self.assertEqual(count_false_sharing([(0, 0), (1, 0), (1, 8)]), 0)  # true sharing, then same thread
        self.assertEqual(numa_placement_cost([(0, 7), (1, 7), (1, 8)], {7: 0, 8: 1}), 5)

    def test_bus_snapshot_and_reentrancy(self):
        bus, seen = MarketDataBus(), []
        bus.subscribe("a", lambda e: (seen.append(("a", e)), bus.subscribe("b", lambda e: seen.append(("b", e)))))
        bus.publish(1)
        self.assertEqual(seen, [("a", 1)])  # 'b' joins from the next publish
        bus.unsubscribe("a")
        bus.publish(2)
        self.assertEqual(seen[-1], ("b", 2))
        bus.subscribe("r", lambda e: bus.publish(e))
        with self.assertRaises(RuntimeError):
            bus.publish(3)



if __name__ == "__main__":
    unittest.main()
