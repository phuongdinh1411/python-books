"""Tests for printer.py: single-slot Condition handshake with drain-on-stop shutdown."""
import threading
import unittest

from printer import PrimePipeline, find_prime


class PrimeHandshake(unittest.TestCase):
    def test_find_prime(self):
        self.assertEqual([find_prime(n) for n in (0, 2, 14, 97)], [2, 2, 17, 97])
        self.assertIsNone(find_prime(10, lambda: True))

    def test_primes_arrive_in_order(self):
        out = []
        done = threading.Event()

        def sink(v):
            out.append(v)
            if len(out) == 10:
                done.set()
        p = PrimePipeline(sink)
        p.start()
        self.assertTrue(done.wait(5))
        p.stop()
        p.join()
        self.assertEqual(out[:10], [2, 3, 5, 7, 11, 13, 17, 19, 23, 29])

    def test_stop_during_search_never_publishes(self):
        searching, release = threading.Event(), threading.Event()

        def slow_search(start, cancelled):
            searching.set()
            release.wait(5)
            return 2  # ignores cancellation on purpose: the finder must still drop it
        out = []
        p = PrimePipeline(out.append, search=slow_search)
        p.start()
        self.assertTrue(searching.wait(5))
        p.stop()
        release.set()
        p.join()
        self.assertEqual(out, [])
        self.assertIsNone(p.prime)

    def test_sink_failure_stops_and_reports(self):
        def bad_sink(v):
            raise OSError("disk full")
        p = PrimePipeline(bad_sink)
        p.start()
        with self.assertRaises(RuntimeError) as ctx:
            p.join()
        self.assertIsInstance(ctx.exception.__cause__, OSError)
        with self.assertRaises(RuntimeError):
            p.start()  # single use


if __name__ == "__main__":
    unittest.main()
