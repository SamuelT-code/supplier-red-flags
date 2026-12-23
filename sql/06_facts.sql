-- one row with the numbers about the data that the README quotes
WITH single AS (SELECT * FROM links WHERE candidates = 1),
chance AS (
  -- how often a company picked at random would have been registered after the award
  SELECT first_award, (SELECT avg((r.registered > d.first_award)::INT) FROM reg26 r WHERE r.entity_type = 'Local Company') AS share
  FROM (SELECT DISTINCT first_award FROM single) d
),
officers AS (
  SELECT
    (SELECT avg(officers) FROM reg20 WHERE entity_type = 'Local Company' AND status = 'Live Company'
       AND registered <= getvariable('then_date') - INTERVAL 10 YEAR) AS old_2020,
    (SELECT avg(officers) FROM reg26 WHERE entity_type = 'Local Company' AND status = 'Live Company'
       AND registered <= getvariable('now_date') - INTERVAL 10 YEAR) AS old_2026
),
lines AS (SELECT a.*, l.uen, name_key(a.supplier_name) AS key FROM awards a LEFT JOIN links l ON l.key = name_key(a.supplier_name)),
-- what would still be found if the legal form did not count
looser AS (SELECT key, amount FROM lines WHERE uen IS NULL AND bare_name(key) IN (SELECT bare_name(key) FROM names)),
official AS (
  -- letter A as ACRA published it in January 2021
  SELECT uen, entity_type_description AS entity_type, TRY_CAST(registration_incorporation_date AS TIMESTAMP)::DATE AS registered
  FROM read_csv('data/raw/2021/acra_a_2021-01-15.csv', header = true, all_varchar = true, nullstr = 'na')
)
SELECT
  (SELECT count(*) FROM official JOIN reg20 USING (uen)) AS in_the_official_file,
  (SELECT count(*) FROM official o JOIN reg20 r USING (uen)
     WHERE o.entity_type IS DISTINCT FROM r.entity_type OR o.registered IS DISTINCT FROM r.registered) AS different_there,
  (SELECT count(*) FROM reg20) AS entities_2020,
  (SELECT count(*) FROM reg26) AS entities_2026,
  (SELECT count(*) FROM reg20 WHERE uen NOT IN (SELECT uen FROM reg26)) AS missing_in_2026,
  (SELECT count(DISTINCT name_key(supplier_name)) FROM awards) AS supplier_names,
  (SELECT count(*) FROM links) AS linked_names,
  (SELECT avg((uen IS NOT NULL)::INT) FROM lines) AS linked_lines,
  (SELECT (sum(amount) FILTER (uen IS NOT NULL) / sum(amount))::DOUBLE FROM lines) AS linked_value,
  (SELECT count(DISTINCT key) FROM looser) AS looser_names,
  (SELECT (sum(amount) / (SELECT sum(amount) FROM lines))::DOUBLE FROM looser) AS looser_value,
  (SELECT count(*) FROM single) AS single_links,
  (SELECT count(*) FROM single WHERE registered > first_award) AS impossible_links,
  (SELECT avg(share) FROM single JOIN chance USING (first_award)) AS impossible_by_chance,
  old_2020 AS officers_over_10_years_2020,
  old_2026 AS officers_over_10_years_2026,
  (SELECT avg((n.status IN ('Struck Off', 'Gazetted To Be Struck Off'))::INT) FROM companies c JOIN reg26 n USING (uen) WHERE c.closed AND NOT c.explored) AS struck_off_share
FROM officers;
