"""Tests for ch04_feeds."""
import math
import random
import unittest

from ch04_feeds import (
    Event,
    FramingError,
    LengthPrefixFramer,
    SequenceTracker,
    build_fix,
    encode_frame,
    fix_checksum,
    flag_bad_ticks,
    merge_sorted_streams,
    parse_fix,
    replay_positions,
)


class FramerTests(unittest.TestCase):
    def test_any_chunking_gives_same_frames(self):
        rng = random.Random(1)
        payloads = [bytes(rng.randrange(256) for _ in range(rng.randrange(0, 40))) for _ in range(50)]
        stream = b"".join(encode_frame(p) for p in payloads)
        for _ in range(50):
            f, out, i = LengthPrefixFramer(), [], 0
            while i < len(stream):
                j = i + rng.randint(1, 30)
                out += f.feed(stream[i:j])
                i = j
            f.finish()
            self.assertEqual(out, payloads)

    def test_truncated_and_oversize(self):
        f = LengthPrefixFramer()
        f.feed(encode_frame(b"abc")[:-1])
        with self.assertRaises(FramingError):
            f.finish()
        f = LengthPrefixFramer(max_payload=4)
        with self.assertRaises(FramingError):
            f.feed(encode_frame(b"12345"))
        with self.assertRaises(FramingError):
            f.feed(b"")  # closed after failure


class FixTests(unittest.TestCase):
    def test_readme_example_is_exact(self):
        msg = build_fix([(35, "D"), (55, "XYZ"), (54, "1"), (38, "100"), (44, "50.25")])
        self.assertEqual(msg.replace(b"\x01", b"|"),
                         b"8=FIX.4.4|9=33|35=D|55=XYZ|54=1|38=100|44=50.25|10=077|")

    def test_roundtrip_and_validation(self):
        msg = build_fix([(35, "D"), (55, "XYZ"), (54, "1"), (38, "100"), (44, "50.25")])
        fields = parse_fix(msg)
        self.assertEqual(fields[2:-1], [(35, "D"), (55, "XYZ"), (54, "1"), (38, "100"), (44, "50.25")])
        self.assertEqual(fields[-1], (10, fix_checksum(msg[:msg.rindex(b"10=")])))
        corrupt = msg.replace(b"100", b"900")
        with self.assertRaisesRegex(ValueError, "CheckSum"):
            parse_fix(corrupt)
        with self.assertRaisesRegex(ValueError, "BodyLength"):
            parse_fix(msg.replace(b"XYZ", b"XYZW"))
        with self.assertRaises(ValueError):
            parse_fix(msg[:-1])

    def test_repeated_tags_preserved(self):
        msg = build_fix([(35, "W"), (268, "2"), (269, "0"), (270, "10"), (269, "1"), (270, "11")])
        tags = [t for t, _ in parse_fix(msg)]
        self.assertEqual(tags.count(269), 2)
        # Value containing '10=' and corrupt trailer '10=10=' must still parse/validate cleanly
        msg2 = build_fix([(35, "D"), (58, "note 10=foo")])
        self.assertEqual(parse_fix(msg2)[3], (58, "note 10=foo"))
        bad_trailer = msg2[:msg2.rindex(b"\x0110=") + 1] + b"10=10=\x01"
        with self.assertRaisesRegex(ValueError, "CheckSum"):
            parse_fix(bad_trailer)


class SequenceTests(unittest.TestCase):
    def test_reorder_dup_gap(self):
        t = SequenceTracker(reorder_capacity=2)
        self.assertEqual(t.on_message(1, "a"), [Event("msg", 1, "a")])
        self.assertEqual(t.on_message(3, "c"), [])
        self.assertEqual(t.on_message(2, "b"), [Event("msg", 2, "b"), Event("msg", 3, "c")])
        self.assertEqual(t.on_message(2, "b"), [Event("dup", 2, "b")])
        self.assertEqual(t.on_message(5, "e"), [])
        self.assertEqual(t.on_message(6, "f"), [])
        self.assertEqual(t.on_message(7, "g"),  # 3 held > capacity 2: 4 is lost
                         [Event("gap", 4, end=4), Event("msg", 5, "e"), Event("msg", 6, "f"),
                          Event("msg", 7, "g")])
        self.assertEqual(t.on_message(4, "late"), [Event("dup", 4, "late")])
        t.on_message(10, "j")
        self.assertEqual(t.flush(), [Event("gap", 8, end=9), Event("msg", 10, "j")])

    def test_shuffled_stream_conserves_messages(self):
        rng = random.Random(2)
        for _ in range(200):
            n = 30
            arrivals = list(range(1, n + 1))
            for i in range(n):  # local shuffles only (realistic network reordering)
                j = min(n - 1, i + rng.randrange(4))
                arrivals[i], arrivals[j] = arrivals[j], arrivals[i]
            dropped = set(rng.sample(arrivals, 3))
            dups = rng.sample([s for s in arrivals if s not in dropped], 3)
            stream = [s for s in arrivals if s not in dropped] + dups
            t, events = SequenceTracker(reorder_capacity=5), []
            for s in stream:
                events += t.on_message(s, s)
            events += t.flush()
            delivered = [e.seq for e in events if e.kind == "msg"]
            self.assertEqual(delivered, sorted(delivered))  # strictly ordered output
            self.assertEqual(len(delivered), len(set(delivered)))
            lost = {s for e in events if e.kind == "gap" for s in range(e.seq, e.end + 1)}
            self.assertEqual(set(delivered) | lost, set(range(1, max(delivered + list(lost)) + 1)))
            self.assertFalse(dropped & set(delivered))
            # a drop is detectable only if something later was received
            self.assertLessEqual({s for s in dropped if s < max(delivered)}, lost)


class TickTests(unittest.TestCase):
    def test_flags(self):
        prices = [100, 100.5, 0, 101, 1000, 100.8, math.nan, 99.9, 120]
        self.assertEqual(flag_bad_ticks(prices),
                         [False, False, True, False, True, False, True, False, True])

    def test_spike_does_not_poison_reference(self):
        self.assertEqual(flag_bad_ticks([100, 200, 200, 200, 100], window=3),
                         [False, True, True, True, False])


class ReplayTests(unittest.TestCase):
    def test_merge_is_deterministic_and_checks_order(self):
        a = [(1, "a1"), (3, "a3")]
        b = [(1, "b1"), (2, "b2")]
        out = list(merge_sorted_streams([a, b], key=lambda x: x[0]))
        self.assertEqual([x[1] for _, x in out], ["a1", "b1", "b2", "a3"])
        with self.assertRaises(ValueError):
            list(merge_sorted_streams([[(2, "x"), (1, "y")]], key=lambda x: x[0]))

    def test_replay_idempotent(self):
        f1 = {"exec_id": "e1", "symbol": "X", "side": "B", "qty": 10}
        f2 = {"exec_id": "e2", "symbol": "X", "side": "S", "qty": 4}
        self.assertEqual(replay_positions([f1, f2, f1, f2]), {"X": 6})
        with self.assertRaises(ValueError):
            replay_positions([f1, {**f1, "qty": 11}])


if __name__ == "__main__":
    unittest.main()
