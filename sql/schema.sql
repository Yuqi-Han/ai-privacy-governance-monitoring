PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS projects (
    project TEXT PRIMARY KEY, team TEXT NOT NULL, artifact TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS batches (
    day TEXT, project TEXT REFERENCES projects, status TEXT NOT NULL
        CHECK(status IN ('Complete','Missing','Failed')),
    scanned INTEGER, PRIMARY KEY(day,project),
    CHECK((status='Complete' AND scanned IS NOT NULL AND scanned>=0)
       OR (status!='Complete' AND scanned IS NULL))
);
CREATE TABLE IF NOT EXISTS alerts (
    id TEXT PRIMARY KEY, day TEXT, project TEXT, category TEXT NOT NULL,
    priority TEXT NOT NULL, clue TEXT NOT NULL,
    FOREIGN KEY(day,project) REFERENCES batches(day,project)
);
CREATE TABLE IF NOT EXISTS events (
    seq INTEGER PRIMARY KEY, id TEXT NOT NULL REFERENCES alerts,
    day TEXT NOT NULL, actor TEXT NOT NULL, action TEXT NOT NULL,
    reason TEXT NOT NULL, state TEXT NOT NULL, owner TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS history ON events(id,seq);
CREATE TRIGGER IF NOT EXISTS keep_history BEFORE UPDATE ON events
BEGIN SELECT RAISE(ABORT,'Append a new decision instead'); END;
CREATE TRIGGER IF NOT EXISTS prevent_delete BEFORE DELETE ON events
BEGIN SELECT RAISE(ABORT,'History cannot be deleted'); END;
CREATE TABLE IF NOT EXISTS receipts (
    day TEXT, project TEXT, received TEXT NOT NULL, prior TEXT NOT NULL,
    status TEXT NOT NULL, digest TEXT NOT NULL,
    PRIMARY KEY(day,project,digest), FOREIGN KEY(day,project) REFERENCES batches
);
DROP VIEW IF EXISTS queue;
CREATE VIEW queue AS
SELECT a.*, e.state, e.owner, e.seq AS version, e.reason, e.day AS updated,
       first.day AS received,
       CAST(julianday((SELECT max(day) FROM batches)) - julianday(first.day) AS INTEGER) AS age
FROM alerts a JOIN events e ON e.seq=(SELECT max(seq) FROM events WHERE id=a.id)
JOIN events first ON first.id=a.id AND first.action='Open';
