"""A fixed simulation clock keeps the case history and cohort reports reproducible."""
import re
import sqlite3
from datetime import date, timedelta
from pathlib import Path
from random import Random

ROOT = Path(__file__).resolve().parent
CUTOFF = date(2026, 12, 20)
PROJECTS = [
    ("Claims summaries", "Payment integrity", "Summary"),
    ("Benefit answers", "Member services", "Prompt"),
    ("Referral routing", "Care coordination", "Transcript"),
    ("Appeal drafts", "Appeals", "Response"),
]
# Only controlled descriptions reach the reporting layer.
SAMPLES = [
    ("Member ID: DEMO-123456", "Value follows a member ID label"),
    ("Ticket DEMO-998811", "Number appears in a support ticket"),
    ("Callback: demo@example.invalid", "Email follows a callback request"),
    ("Template: contact@example.invalid", "Address appears in a template"),
    ("DOB 2001-01-01", "Date appears beside a birth date label"),
    ("Release 2026-11-01", "Date appears in release notes"),
    ("Call 202-555-0102", "Phone appears in a callback field"),
    ("Example 202-555-0112", "Number appears in an example"),
]
RULES = [
    (r"\bMRN:\s*SIM-\d{6}\b", "Medical record", "High"),
    (r"\bPatient:\s*[A-Z][a-z]+ [A-Z][a-z]+\b", "Patient name", "High"),
    (r"\bHome:\s*\d+ [A-Za-z]+ (?:Street|Road|Lane)\b", "Address", "High"),
    (r"\bPolicy:\s*POL-\d{6}\b", "Policy ID", "High"),
    (r"\bProvider:\s*PRV-\d{6}\b", "Provider ID", "Medium"),
    (r"\bDOB:?\s*\d{4}-\d{2}-\d{2}\b", "Date", "High"),
    (r"\bDEMO-\d{6}\b", "Member ID", "High"),
    (r"\b[\w.]+@[\w.]+\.invalid\b", "Email", "Medium"),
    (r"\b\d{4}-\d{2}-\d{2}\b", "Date", "Medium"),
    (r"\b\d{3}-555-01\d{2}\b", "Phone", "Medium"),
]
# action -> allowed states, next state, acceptable reasons
ACTIONS = {
    "Assign": (["Pending"], "Pending", ["Accepted for review"]),
    "Escalate": (["Pending"], "Escalated", ["Context unclear", "Second review required"]),
    "Confirm": (["Pending", "Escalated"], "Confirmed", ["Identifier in context", "Owner verified"]),
    "Dismiss": (["Pending", "Escalated"], "Dismissed", ["Template example", "Operational reference"]),
    "Resolve": (["Confirmed"], "Resolved", ["Removal verified", "Replacement verified"]),
    "Reopen": (["Dismissed", "Resolved"], "Pending", ["New evidence", "Quality review"]),
}


def connect(path=":memory:"):
    db = sqlite3.connect(path)
    db.row_factory = sqlite3.Row
    db.executescript((ROOT / "sql/schema.sql").read_text())
    return db


def screen(text):
    for pattern, category, priority in RULES:
        if re.search(pattern, text):
            return category, priority
    return None


def today(db):
    value = db.execute("SELECT max(day) FROM batches").fetchone()[0]
    return date.fromisoformat(value) if value else CUTOFF


def record(db, key, action, reason, version, day=None):
    cutoff = max(CUTOFF, today(db))
    day = day or cutoff
    row = db.execute("SELECT * FROM queue WHERE id=?", (key,)).fetchone()
    if not row or row["version"] != version:
        raise ValueError("Case unavailable or changed. Refresh and retry.")
    allowed, state, reasons = ACTIONS.get(action, ([], "", []))
    if row["state"] not in allowed or reason not in reasons:
        raise ValueError("Choose a valid action and reason.")
    if action == "Assign" and row["owner"] != "Unassigned":
        raise ValueError("Already assigned.")
    if not row["updated"] <= day.isoformat() <= cutoff.isoformat():
        raise ValueError("Invalid event date.")
    actor = "Privacy lead" if row["state"] == "Escalated" or action == "Resolve" else "Analyst"
    owner = {"Escalated": "Privacy lead", "Confirmed": "Project owner",
             "Pending": "Analyst"}.get(state, "Closed")
    db.execute("INSERT INTO events VALUES(NULL,?,?,?,?,?,?,?)",
               (key, day.isoformat(), actor, action, reason, state, owner))


def seed(db):
    """Load the complete fixture once. Replaying it preserves manual decisions."""
    if db.execute("SELECT count(*) FROM batches").fetchone()[0]:
        return
    rng = Random(241)
    with db:
        db.executemany("INSERT INTO projects VALUES(?,?,?)", PROJECTS)
        number = 0
        for age in reversed(range(42)):
            day = CUTOFF - timedelta(days=age)
            for idx, (project, _, _) in enumerate(PROJECTS):
                status = {(0, 2): "Missing", (2, 1): "Failed", (19, 3): "Missing",
                          (34, 0): "Failed"}.get((age, idx), "Complete")
                size = rng.randint(28, 68) if status == "Complete" else None
                db.execute("INSERT INTO batches VALUES(?,?,?,?)",
                           (day.isoformat(), project, status, size))
                for _ in range(size or 0):
                    sample = rng.randrange(len(SAMPLES)) if rng.random() < .036 else None
                    text, clue = SAMPLES[sample] if sample is not None else ("Routine request", "")
                    hit = screen(text)
                    if not hit:
                        continue
                    number += 1
                    key = f"AG-{number:04d}"
                    db.execute("INSERT INTO alerts VALUES(?,?,?,?,?,?)",
                               (key, day.isoformat(), project, *hit, clue))
                    db.execute("INSERT INTO events VALUES(NULL,?,?,?,?,?,?,?)",
                               (key, day.isoformat(), "Intake", "Open", "Pattern match",
                                "Pending", "Unassigned"))
                    if age < 2 or (age < 9 and rng.random() < .35):
                        continue
                    steps = ["Assign"]
                    if number % 4 == 0:
                        steps.append("Escalate")
                    if age > 4 or number % 3:
                        steps.append("Dismiss" if sample % 2 else "Confirm")
                        if steps[-1] == "Confirm" and age > 5:
                            steps.append("Resolve")
                        if age > 7 and number % 19 == 0:
                            steps.extend(["Reopen", "Escalate", "Dismiss" if sample % 2 else "Confirm"])
                    for offset, action in enumerate(steps):
                        version = db.execute("SELECT max(seq) FROM events WHERE id=?", (key,)).fetchone()[0]
                        reason = ACTIONS[action][2][-1 if sample in (1, 5) else 0]
                        record(db, key, action, reason, version, day + timedelta(days=min(offset, age)))


def metrics(db, period):
    group = {"daily": "day", "weekly": "date(day,'-6 days','weekday 1')",
             "monthly": "substr(day,1,7)", "project": "project", "all": "'All'"}[period]
    sql = (ROOT / "sql/metrics.sql").read_text().format(period=group)
    return [dict(row) for row in db.execute(sql)]
