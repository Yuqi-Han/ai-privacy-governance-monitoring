import sqlite3
import tempfile
import unittest
from pathlib import Path

from monitor import ACTIONS, CUTOFF, SAMPLES, connect, metrics, record, screen, seed
from run import export, page, snapshot


class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)
        seed(self.db)
        self.key = "AG-0279"

    def current(self):
        return self.db.execute("SELECT * FROM queue WHERE id=?", (self.key,)).fetchone()

    def apply(self, action):
        record(self.db, self.key, action, ACTIONS[action][2][0], self.current()["version"])

    def test_screen_categories(self):
        self.assertEqual({screen(s)[0] for s, _ in SAMPLES}, {"Member ID", "Email", "Phone", "Date"})

    def test_no_signal(self):
        self.assertIsNone(screen("Routine request"))

    def test_same_pattern_different_context(self):
        self.assertEqual(screen(SAMPLES[0][0]), screen(SAMPLES[1][0]))
        self.assertNotEqual(SAMPLES[0][1], SAMPLES[1][1])

    def test_replay_preserves_decisions(self):
        self.apply("Dismiss")
        seed(self.db)
        self.assertEqual(self.current()["state"], "Dismissed")
        self.assertEqual(metrics(self.db, "all")[0]["alerts"], 313)

    def test_history(self):
        for action in ("Assign", "Escalate", "Confirm", "Resolve", "Reopen", "Dismiss"):
            self.apply(action)
        self.assertEqual(self.current()["state"], "Dismissed")
        self.assertEqual(self.db.execute("SELECT count(*) FROM events WHERE id=?", (self.key,)).fetchone()[0], 7)

    def test_owner(self):
        self.apply("Escalate")
        self.assertEqual(self.current()["owner"], "Privacy lead")
        self.apply("Confirm")
        self.assertEqual(self.current()["owner"], "Project owner")

    def test_skip_resolution(self):
        with self.assertRaises(ValueError):
            self.apply("Resolve")

    def test_duplicate_assignment(self):
        self.apply("Assign")
        with self.assertRaises(ValueError):
            self.apply("Assign")

    def test_invalid_reason(self):
        for reason in ("", "Unknown", "New evidence"):
            with self.assertRaises(ValueError):
                record(self.db, self.key, "Dismiss", reason, self.current()["version"])

    def test_stale_version(self):
        version = self.current()["version"]
        self.apply("Assign")
        with self.assertRaises(ValueError):
            record(self.db, self.key, "Escalate", "Context unclear", version)

    def test_backdated_event(self):
        with self.assertRaises(ValueError):
            record(self.db, self.key, "Assign", "Accepted for review",
                   self.current()["version"], CUTOFF.replace(year=2025))

    def test_read_only_history(self):
        for sql in ("UPDATE events SET reason='Changed'", "DELETE FROM events"):
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)

    def test_coverage(self):
        m = metrics(self.db, "all")[0]
        self.assertEqual((m["expected"], m["complete"], m["failed"], m["missing"]), (168, 164, 2, 2))
        self.assertEqual((m["scanned"], m["clear_batches"]), (7950, 27))

    def test_incomplete_is_unknown(self):
        for b in snapshot(self.db)["batches"]:
            if b["status"] != "Complete":
                self.assertIsNone(b["alerts"])
                self.assertIsNone(b["scanned"])

    def test_grain(self):
        for period, length in [("daily", 42), ("weekly", 6), ("monthly", 2), ("project", 4)]:
            rows = metrics(self.db, period)
            self.assertEqual(len(rows), length)
            self.assertEqual(sum(r["alerts"] for r in rows), 313)
            self.assertEqual(sum(r["scanned"] for r in rows), 7950)
            for r in rows:
                self.assertEqual(r["alerts"], r["pending"] + r["confirmed"] + r["dismissed"])

    def test_dismissed_denominator(self):
        self.assertEqual(metrics(self.db, "all")[0]["dismissed_pct"], round(100 * 146 / 279, 1))

    def test_undecided_only(self):
        self.assertIsNone(metrics(self.db, "daily")[-1]["dismissed_pct"])

    def test_reopen_changes_cohort(self):
        self.apply("Dismiss")
        self.apply("Reopen")
        self.assertEqual(metrics(self.db, "all")[0]["dismissed"], 146)

    def test_public_outputs(self):
        with tempfile.TemporaryDirectory() as folder:
            export(self.db, Path(folder))
            files = list(Path(folder).iterdir())
            self.assertEqual(len(files), 12)
            for file in files:
                content = file.read_text(encoding="utf-8")
                for sample, _ in SAMPLES:
                    self.assertNotIn(sample.split()[-1], content)

    def test_snapshot_no_session(self):
        self.assertIn(b'"token": ""', page(snapshot(self.db)))

    def test_disk_persistence(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "demo.sqlite"
            disk = connect(path)
            seed(disk)
            with disk:
                record(disk, self.key, "Dismiss", "Operational reference", self.current()["version"])
            disk.close()
            disk = connect(path)
            self.assertEqual(disk.execute("SELECT state FROM queue WHERE id=?", (self.key,)).fetchone()[0], "Dismissed")
            disk.close()
