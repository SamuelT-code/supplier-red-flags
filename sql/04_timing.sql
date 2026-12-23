-- how many companies had closed by each date, for names that start with A in every file
CREATE OR REPLACE TABLE timing AS
WITH official AS (
  -- one label has a question mark where its dash was
  SELECT uen, lower(replace(replace(entity_status_description, '''', ''), ' ? ', ' - ')) AS status, regexp_extract(filename, '\d{4}-\d{2}-\d{2}', 0)::DATE AS day
  FROM read_csv('data/raw/2021/acra_a_*.csv', header = true, all_varchar = true, union_by_name = true, nullstr = 'na', filename = true)
),
days AS (SELECT DISTINCT day FROM official),
cohort AS (
  SELECT c.uen, c.outcome
  FROM companies c JOIN reg20 r USING (uen) JOIN reg26 n USING (uen)
  WHERE c.closed IS NOT NULL AND r.name ILIKE 'a%' AND n.name ILIKE 'a%'
    AND (SELECT count(DISTINCT day) FROM official o WHERE o.uen = c.uen) = (SELECT count(*) FROM days)
),
seen AS (
  SELECT DISTINCT o.day, uen, coalesce(g.outcome, error('add this to sql/status_groups.csv: ' || o.status)) AS outcome
  FROM cohort JOIN official o USING (uen) LEFT JOIN status_groups g ON lower(g.status) = o.status
  UNION ALL SELECT getvariable('now_date'), uen, outcome FROM cohort
)
SELECT day, count(*) AS companies, count(*) FILTER (outcome IN ('closed', 'forced')) AS closed, count(*) FILTER (outcome = 'forced') AS forced
FROM seen GROUP BY day ORDER BY day;
