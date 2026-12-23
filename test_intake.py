import tempfile
import unittest
from pathlib import Path

from intake import HEADER, SCENARIOS, ingest
from monitor import ROOT, connect, metrics, record, screen, seed, today
from performance import summarize
from run import export, snapshot

DAILY = ROOT / "examples/day43.csv"
RECOVERY = ROOT / "examples/recovery.csv"


class DailyOperations(unittest.TestCase):
    def setUp(self):
        self.db = connect()
        self.addCleanup(self.db.close)
        seed(self.db)
        ingest(self.db, DAILY)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "delivery.csv"

    def send(self, body):
        self.path.write_text(",".join(HEADER) + "\n" + body, encoding="utf-8")
        return ingest(self.db, self.path)

    def test_public_baseline(self):
        m = metrics(self.db, "all")[0]
        self.assertEqual((m["alerts"], m["scanned"], m["complete"], m["expected"]), (319, 7964, 167, 172))
        self.assertEqual((m["missing"], m["failed"], m["clear_batches"]), (2, 3, 28))

    def test_replay(self):
        before = snapshot(self.db)
        self.assertEqual(ingest(self.db, DAILY), (0, 4))
        self.assertEqual(before, snapshot(self.db))

    def test_conflict_rolls_back_whole_file(self):
        before = snapshot(self.db)
        with self.assertRaises(ValueError):
            self.send("2026-12-20,Referral routing,Complete,clean\n2026-12-21,Claims summaries,Complete,email")
        self.assertEqual(before, snapshot(self.db))

    def test_recovery(self):
        self.assertEqual(ingest(self.db, RECOVERY), (2, 0))
        self.assertEqual(ingest(self.db, RECOVERY), (0, 2))
        self.assertEqual(ingest(self.db, DAILY), (0, 4))
        m = metrics(self.db, "all")[0]
        self.assertEqual((m["complete"], m["alerts"], m["scanned"]), (169, 323, 7971))

    def test_late_arrivals(self):
        old = snapshot(self.db)["backlog"]
        ingest(self.db, RECOVERY)
        s = snapshot(self.db)
        self.assertEqual(old[:-1], s["backlog"][:-1])
        late = [c for c in s["cases"] if c["day"] < c["received"]]
        self.assertEqual([c["age"] for c in late], [0, 0])
        self.assertEqual(s["backlog"][-1]["ending"], 57)

    def test_next_day_reserves_all_workflows(self):
        ingest(self.db, ROOT / "examples/day44.csv")
        last = metrics(self.db, "daily")[-1]
        self.assertEqual((last["missing"], last["complete"], last["expected"]), (1, 3, 4))

    def test_forbid_gaps(self):
        with self.assertRaises(ValueError):
            self.send("2026-12-23,Referral routing,Complete,clean")

    def test_invalid_batches(self):
        for body in ("", "2026-02-30,Appeal drafts,Complete,name", "2026-12-22,Other,Complete,email",
                     "2026-12-22,Appeal drafts,Complete,", "2026-12-22,Appeal drafts,Failed,email",
                     "2026-12-22,Appeal drafts,Complete,free text",
                     "2026-12-22,Appeal drafts,Failed,\n2026-12-22,Appeal drafts,Failed,"):
            with self.subTest(body=body), self.assertRaises(ValueError):
                self.send(body)
        self.assertEqual(today(self.db).isoformat(), "2026-12-21")

    def test_context(self):
        self.assertEqual(screen("DOB 2001-01-01"), ("Date", "High"))
        self.assertEqual(screen("Release 2001-01-01"), ("Date", "Medium"))
        self.assertIsNone(screen("Alex Example"))
        self.assertIsNone(screen("PRV-123456"))

    def test_nine_categories(self):
        self.assertEqual(len({screen(text)[0] for text, _ in SCENARIOS.values() if screen(text)}), 9)

    def test_no_sample_values_in_exports(self):
        ingest(self.db, RECOVERY)
        export(self.db, self.path.parent)
        for file in self.path.parent.iterdir():
            text = file.read_text(encoding="utf-8")
            for code, (sample, _) in SCENARIOS.items():
                if code != "clean":
                    self.assertNotIn(sample.split(": ", 1)[-1], text)

    def test_sla(self):
        overall = snapshot(self.db)["performance"][0]
        self.assertEqual((overall["decided"], overall["met"], overall["overdue"]), (279, 252, 23))
        self.assertEqual(overall["sla_pct"], 83.4)
        self.assertEqual(overall["age_0_2"] + overall["age_3_7"] + overall["age_8_plus"], 53)

    def test_no_denominator(self):
        result = summarize([])
        for key in ("sla_pct", "mean_review_days", "median_closure_days", "reopened_pct"):
            self.assertIsNone(result[key])

    def test_target_boundary(self):
        ingest(self.db, ROOT / "examples/day44.csv")
        key = "IN-20261221-1-001"
        def service():
            return next(r for r in snapshot(self.db)["service"] if r["id"] == key)
        self.assertEqual(service()["sla"], "Within target")
        for action, reason in [("Dismiss", "Template example"), ("Reopen", "New evidence")]:
            version = self.db.execute("SELECT version FROM queue WHERE id=?", (key,)).fetchone()[0]
            record(self.db, key, action, reason, version)
        self.assertEqual(service()["sla"], "Met")
        self.assertIsNone(service()["closure_days"])

    def test_backlog_identity(self):
        data = snapshot(self.db)
        balance = 0
        for row in data["backlog"]:
            self.assertEqual(row["starting"], balance)
            balance += row["arrivals"] + row["reopens"] - row["closures"]
            self.assertEqual(balance, row["ending"])
        self.assertEqual(balance, 53)
