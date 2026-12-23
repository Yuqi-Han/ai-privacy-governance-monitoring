-- Use actual event dates, not scheduled delivery dates. A late file cannot rewrite yesterday's queue.
WITH changes AS (
    SELECT day, sum(action='Open') AS arrivals, sum(action='Reopen') AS reopens,
           sum(action IN ('Dismiss','Resolve')) AS closures
    FROM events GROUP BY day
), series AS (
    SELECT day, coalesce(arrivals,0) AS arrivals, coalesce(reopens,0) AS reopens,
           coalesce(closures,0) AS closures
    FROM (SELECT DISTINCT day FROM batches) LEFT JOIN changes USING(day)
), balances AS (
    SELECT *, sum(arrivals+reopens-closures) OVER (ORDER BY day) AS ending
    FROM series
)
SELECT day, ending-arrivals-reopens+closures AS starting, arrivals, reopens, closures, ending,
       round(100.0*closures/nullif(ending+closures,0),1) AS closure_pct
FROM balances ORDER BY day;
