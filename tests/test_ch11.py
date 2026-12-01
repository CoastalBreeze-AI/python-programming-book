"""Tests for tinykit.stream (Chapter 11)."""
import datetime as dt
import itertools
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from tinykit.data import stream_events
from tinykit.stream import (batched_write, only, read_events, retry, sessions,
                            take, timed, top_titles, window_counts, window_start)

T0 = dt.datetime(2025, 12, 1)


def event(seconds, customer, action, title="M0001", device="tv", position=0):
    """Build one event at T0 + seconds, for small hand-made streams."""
    return {"time": T0 + dt.timedelta(seconds=seconds), "customer_id": customer,
            "title_id": title, "device": device, "action": action,
            "position": position}


class TestStages(unittest.TestCase):
    def test_take_reads_no_more_than_n(self):
        source = iter(range(10))
        self.assertEqual(list(take(source, 3)), [0, 1, 2])
        self.assertEqual(next(source), 3)

    def test_take_on_infinite_stream(self):
        first = list(take(stream_events(), 5))
        self.assertEqual(len(first), 5)
        self.assertEqual(first[0]["action"], "play")

    def test_only_filters_on_all_fields(self):
        events = [event(0, "A", "play"), event(1, "A", "stop"),
                  event(2, "B", "stop", device="web")]
        kept = list(only(events, action="stop", device="tv"))
        self.assertEqual([e["customer_id"] for e in kept], ["A"])

    def test_only_is_lazy(self):
        stages = only(stream_events(), action="stop")
        self.assertEqual(next(stages)["action"], "stop")


class TestSessions(unittest.TestCase):
    def test_interleaved_sessions(self):
        events = [event(0, "A", "play", title="M0001"),
                  event(5, "B", "play", title="M0002", device="web"),
                  event(9, "A", "pause", position=100),
                  event(20, "B", "stop", position=50),
                  event(30, "A", "stop", position=400)]
        found = list(sessions(events))
        self.assertEqual([s["customer_id"] for s in found], ["B", "A"])
        b, a = found
        self.assertEqual((b["seconds"], b["device"], b["watched"]), (15, "web", 50))
        self.assertEqual((a["seconds"], a["events"], a["title_id"]), (30, 3, "M0001"))

    def test_open_and_orphan_events_are_ignored(self):
        events = [event(0, "A", "stop"), event(1, "A", "pause"),
                  event(2, "B", "play")]
        self.assertEqual(list(sessions(events)), [])

    def test_every_stop_closes_a_session_on_the_real_stream(self):
        events = list(take(stream_events(), 3000))
        stops = sum(1 for e in events if e["action"] == "stop")
        self.assertEqual(sum(1 for _ in sessions(events)), stops)

    def test_top_titles(self):
        found = [{"title_id": t} for t in "XYXZX"]
        self.assertEqual(top_titles(found, 1), [("X", 3)])


class TestWindows(unittest.TestCase):
    def test_window_start_is_aligned(self):
        width = dt.timedelta(minutes=5)
        when = dt.datetime(2025, 12, 1, 10, 7, 59)
        self.assertEqual(window_start(when, width), dt.datetime(2025, 12, 1, 10, 5))

    def test_counts_include_empty_windows(self):
        events = [event(10, "A", "play"), event(70, "A", "stop"),
                  event(200, "B", "play")]
        counts = list(window_counts(events, 1))
        self.assertEqual([c for _, c in counts], [1, 1, 0, 1])
        self.assertEqual(counts[0][0], T0)

    def test_counts_sum_to_input(self):
        events = list(take(stream_events(), 2000))
        self.assertEqual(sum(c for _, c in window_counts(events, 5)), 2000)

    def test_out_of_order_and_bad_width(self):
        with self.assertRaises(ValueError):
            list(window_counts([event(400, "A", "play"), event(0, "B", "play")], 5))
        with self.assertRaises(ValueError):
            list(window_counts([], 0))
        self.assertEqual(list(window_counts([], 5)), [])


class TestFiles(unittest.TestCase):
    def test_round_trip_in_batches(self):
        events = list(take(stream_events(), 25))
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "events.jsonl"
            self.assertEqual(batched_write(iter(events), path, size=10), 25)
            self.assertEqual(len(path.read_text(encoding="utf-8").splitlines()), 25)
            self.assertEqual(list(read_events(path)), events)

    def test_unknown_types_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaises(TypeError):
                batched_write([{"x": {1, 2}}], Path(folder) / "bad.jsonl")


class TestDecorators(unittest.TestCase):
    def test_timed_keeps_metadata_and_records(self):
        @timed
        def add(a, b):
            """Add two numbers."""
            return a + b

        self.assertEqual(add(2, 3), 5)
        add(1, 1)
        self.assertEqual(add.__name__, "add")
        self.assertEqual(add.__doc__, "Add two numbers.")
        self.assertEqual(len(add.seconds), 2)
        self.assertTrue(all(s >= 0 for s in add.seconds))

    def test_retry_backs_off_then_succeeds(self):
        waits, attempts = [], itertools.count(1)

        @retry(times=4, exceptions=(ConnectionError,), sleep=waits.append, delay=0.5)
        def flaky():
            if next(attempts) < 3:
                raise ConnectionError("try again")
            return "ok"

        self.assertEqual(flaky(), "ok")
        self.assertEqual(waits, [0.5, 1.0])

    def test_retry_gives_up_and_ignores_other_errors(self):
        waits = []

        @retry(times=3, exceptions=(ConnectionError,), sleep=waits.append)
        def always_down():
            raise ConnectionError("down")

        @retry(times=3, exceptions=(ConnectionError,), sleep=waits.append)
        def broken():
            raise KeyError("bug")

        with self.assertRaises(ConnectionError):
            always_down()
        self.assertEqual(len(waits), 2)
        with self.assertRaises(KeyError):
            broken()
        self.assertEqual(len(waits), 2)
        with self.assertRaises(ValueError):
            retry(times=0)


class TestPipeline(unittest.TestCase):
    def test_pipeline_matches_eager_version(self):
        lazy = Counter(s["device"] for s in sessions(take(stream_events(), 3000)))
        events = list(take(stream_events(), 3000))
        eager = Counter(s["device"] for s in sessions(events))
        self.assertEqual(lazy, eager)
        self.assertEqual(lazy.total(), sum(e["action"] == "stop" for e in events))

    def test_odd_windows_cross_midnight_without_gaps(self):
        start = dt.datetime(2025, 12, 1, 23, 50)
        events = [{"time": start + dt.timedelta(minutes=m)} for m in range(30)]
        starts = [s for s, _ in window_counts(events, 7)]
        gaps = {b - a for a, b in itertools.pairwise(starts)}
        self.assertEqual(gaps, {dt.timedelta(minutes=7)})


if __name__ == "__main__":
    unittest.main()
