"""Atomic daily intake for synthetic scenario codes. No raw notes are accepted."""
import csv
import hashlib
from datetime import date, timedelta
from pathlib import Path

from monitor import PROJECTS, screen, today

# Scenario codes are the entire input vocabulary. The second string is safe to display.
SCENARIOS = {
    "clean": ("Routine question about coverage", "No signal"),
    "mrn": ("MRN: SIM-349102", "Record number in a referral"),
    "name": ("Patient: Alex Example", "Two name tokens after a patient label"),
    "address": ("Home: 101 Sample Street", "Street address after a home label"),
    "policy": ("Policy: POL-301020", "Insurance reference in an appeal"),
    "provider": ("Provider: PRV-765432", "Provider reference needs context"),
    "ticket": ("Ticket DEMO-442210", "Number appears in a support ticket"),
    "dob": ("DOB: 2001-01-01", "Date follows a birth date label"),
    "release": ("Release 2026-11-01", "Date appears in release notes"),
    "email": ("Email: user@example.invalid", "Address in a reply"),
    "phone": ("Call 202-555-0102", "Callback request"),
}
HEADER = ["day", "project", "status", "scenario_codes"]
TEAMS = [row[0] for row in PROJECTS]


def parse(path):
    if Path(path).stat().st_size > 65536:
        raise ValueError("Use a single demo file under 64 KiB.")
    with open(path, newline="", encoding="utf-8-sig") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, None) != HEADER:
            raise ValueError("Expected day,project,status,scenario_codes.")
        seen = set()
        for line, fields in enumerate(reader, 2):
            if len(fields) != 4:
                raise ValueError(f"Invalid column count on row {line}.")
            day, project, status, values = fields
            try:
                valid = date.fromisoformat(day).isoformat() == day
            except ValueError:
                valid = False
            codes = values.split("|") if values else []
            if (not valid or project not in TEAMS or (day, project) in seen
                    or status not in ("Complete", "Failed")
                    or bool(codes) != (status == "Complete") or len(codes) > 500
                    or any(code not in SCENARIOS for code in codes)):
                raise ValueError(f"Invalid date, duplicate key, status or scenario on row {line}.")
            seen.add((day, project))
            yield day, project, status, codes
        if not seen:
            raise ValueError("Empty delivery.")


def ingest(db, path):
    batches = sorted(parse(path))
    imported = skipped = 0
    with db:
        db.execute("BEGIN IMMEDIATE")
        clock = today(db)
        if any(day > (clock + timedelta(days=1)).isoformat() for day, *_ in batches):
            raise ValueError("Process the next calendar day first.")
        if batches[-1][0] > clock.isoformat():
            clock += timedelta(days=1)
            db.executemany("INSERT INTO batches VALUES(?,?,'Missing',NULL)",
                           [(clock.isoformat(), team) for team in TEAMS])
        received = clock.isoformat()
        for day, project, status, codes in batches:
            previous = db.execute("SELECT status FROM batches WHERE day=? AND project=?",
                                  (day, project)).fetchone()
            digest = hashlib.sha256("|".join([status, *codes]).encode()).hexdigest()
            if db.execute("SELECT 1 FROM receipts WHERE day=? AND project=? AND digest=?",
                          (day, project, digest)).fetchone():
                skipped += 1
                continue
            if not previous or previous[0] == "Complete" or previous[0] == status:
                raise ValueError("Unknown or conflicting batch. Existing records were preserved.")
            size = len(codes) if status == "Complete" else None
            db.execute("UPDATE batches SET status=?, scanned=? WHERE day=? AND project=?",
                       (status, size, day, project))
            db.execute("INSERT INTO receipts VALUES(?,?,?,?,?,?)",
                       (day, project, received, previous[0], status, digest))
            imported += 1
            for pos, code in enumerate(codes, 1):
                sample, clue = SCENARIOS[code]
                hit = screen(sample)
                if hit:
                    key = f"IN-{day.replace('-', '')}-{TEAMS.index(project)+1}-{pos:03d}"
                    db.execute("INSERT INTO alerts VALUES(?,?,?,?,?,?)",
                               (key, day, project, *hit, clue))
                    db.execute("INSERT INTO events VALUES(NULL,?,?,?,?,?,?,?)",
                               (key, received, "Intake", "Open", "Pattern match", "Pending", "Unassigned"))
    return imported, skipped
