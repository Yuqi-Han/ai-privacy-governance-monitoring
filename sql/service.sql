-- First decisions and final closures have different clocks. Reopening preserves the first decision.
WITH milestones AS (
  SELECT id, min(CASE WHEN action IN ('Confirm','Dismiss') THEN day END) AS decided,
         max(action='Escalate') AS escalated, max(action='Reopen') AS reopened,
         max(action IN ('Dismiss','Resolve')) AS ever_closed
  FROM events GROUP BY id
), elapsed AS (
  SELECT q.id, q.project, q.state, q.age, q.received, q.priority,
         CASE WHEN priority='High' THEN 1 ELSE 3 END AS target,
         CAST(julianday(decided)-julianday(received) AS INTEGER) AS review_days,
         CASE WHEN state IN ('Resolved','Dismissed') THEN
           CAST(julianday(updated)-julianday(received) AS INTEGER) END AS closure_days,
         escalated, reopened, ever_closed
  FROM queue q JOIN milestones USING(id)
)
SELECT *, CASE WHEN review_days IS NOT NULL AND review_days<=target THEN 'Met'
               WHEN review_days IS NOT NULL THEN 'Late'
               WHEN age>target THEN 'Overdue' ELSE 'Within target' END AS sla
FROM elapsed ORDER BY id;
