-- Cohorts use arrival date and the most recent decision at the report cutoff.
-- Aggregate alerts before joining so a busy batch counts only once.
WITH counts AS (
    SELECT day, project, count(*) AS alerts,
           sum(state='Dismissed') AS dismissed,
           sum(state IN ('Confirmed','Resolved')) AS confirmed,
           sum(state IN ('Pending','Escalated')) AS pending
    FROM queue GROUP BY day, project
), totals AS (
    SELECT {period} AS period, count(*) AS expected,
           sum(status='Complete') AS complete, sum(status='Missing') AS missing,
           sum(status='Failed') AS failed,
           sum(status='Complete' AND alerts IS NULL) AS clear_batches,
           sum(scanned) AS scanned, coalesce(sum(alerts),0) AS alerts,
           coalesce(sum(dismissed),0) AS dismissed, coalesce(sum(confirmed),0) AS confirmed,
           coalesce(sum(pending),0) AS pending
    FROM batches LEFT JOIN counts USING(day,project)
    GROUP BY 1
)
SELECT *, round(100.0*dismissed/nullif(dismissed+confirmed,0),1) AS dismissed_pct
FROM totals ORDER BY period;
