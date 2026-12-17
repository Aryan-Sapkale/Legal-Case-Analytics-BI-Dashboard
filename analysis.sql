-- SQLite. One source row per case. Dates use YYYY-MM-DD.
CREATE VIEW by_category AS
SELECT category, COUNT(*) AS total,
       SUM(status='Completed') AS completed,
       SUM(status='Pending') AS pending,
       ROUND(100.0 * SUM(status='Completed') / COUNT(*), 1) AS completion_pct,
       ROUND(AVG(resolution_days), 1) AS avg_resolution_days
FROM cases GROUP BY category ORDER BY pending DESC, category;

CREATE VIEW outcomes AS
SELECT outcome, COUNT(*) AS completed,
       ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) AS share_pct
FROM cases WHERE status='Completed'
GROUP BY outcome ORDER BY completed DESC;

-- A case can be filed and closed in different periods. Count each event on its own date.
CREATE VIEW events AS
SELECT filed AS event_date, 1 AS filed_count, 0 AS closed_count FROM cases
UNION ALL
SELECT closed, 0, 1 FROM cases WHERE closed IS NOT NULL;

-- Include quiet months. No case is open before the first filing in this register.
CREATE VIEW monthly AS
WITH RECURSIVE calendar(month) AS (
    SELECT date(MIN(filed),'start of month') FROM cases
    UNION ALL
    SELECT date(month,'+1 month') FROM calendar
    WHERE month < (SELECT date(as_of,'start of month') FROM cases LIMIT 1)
), totals AS (
    SELECT strftime('%Y-%m',month) AS period,
           COALESCE(SUM(filed_count),0) AS filings,
           COALESCE(SUM(closed_count),0) AS closures
    FROM calendar LEFT JOIN events ON date(event_date,'start of month')=month
    GROUP BY month
)
SELECT *, SUM(filings-closures) OVER (ORDER BY period) AS pending_at_end
FROM totals ORDER BY period;

CREATE VIEW yearly AS
SELECT substr(period,1,4) AS year, SUM(filings) AS filings, SUM(closures) AS closures,
       SUM(SUM(filings-closures)) OVER (ORDER BY substr(period,1,4)) AS pending_at_end
FROM monthly GROUP BY substr(period,1,4) ORDER BY year;

CREATE VIEW aged_pending AS
SELECT case_id, city, category, filed, age_days FROM cases
WHERE status='Pending' AND age_days > 365 ORDER BY age_days DESC, case_id;
