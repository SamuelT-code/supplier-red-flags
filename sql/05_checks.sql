-- 1. Rows and companies per source
SELECT 'Old register' AS source, count(*) AS rows, count(DISTINCT uen) AS entities, max(registered) AS last_registration FROM reg20
UNION ALL SELECT 'Register, November 2026', count(*), count(DISTINCT uen), max(registered) FROM reg26
UNION ALL SELECT 'GeBIZ award lines with a supplier', count(*), count(DISTINCT supplier_name), NULL FROM awards;

-- 2. Rows left behind by companies that changed their name
SELECT count(*) AS rows_in_the_files, count(DISTINCT uen) AS entities, count(*) - count(DISTINCT uen) AS old_rows_dropped
FROM read_csv('data/raw/2020-02/*.csv', header = true, all_varchar = true, union_by_name = true, nullstr = 'na');

-- 3. Is the 2020 copy genuine? Letter A next to the official files of 2021, in percent of the entities in both
WITH official AS (
  SELECT regexp_extract(filename, '\d{4}-\d{2}-\d{2}', 0) AS official_file, uen, entity_name, entity_type_description AS entity_type,
         TRY_CAST(registration_incorporation_date AS TIMESTAMP)::DATE AS registered, TRY_CAST(paid_up_capital1_ordinary AS DOUBLE) AS ordinary
  FROM read_csv('data/raw/2021/acra_a_*.csv', header = true, all_varchar = true, union_by_name = true, nullstr = 'na', filename = true)
)
SELECT
  official_file,
  count(*) AS in_both,
  round(100 * avg((o.registered = r.registered)::INT), 2) AS same_registration_date,
  round(100 * avg((o.entity_type = r.entity_type)::INT), 2) AS same_type,
  round(100 * avg((o.entity_name = r.name)::INT), 2) AS same_name,
  round(100 * avg((o.ordinary = r.capital)::INT) FILTER (r.capital IS NOT NULL AND r.entity_type = 'Local Company'), 2) AS same_capital
FROM official o JOIN reg20 r USING (uen)
GROUP BY official_file ORDER BY official_file;

-- 4. Entities of 2020 that are missing from the 2026 register
SELECT count(*) AS in_2020, count(*) FILTER (uen NOT IN (SELECT uen FROM reg26)) AS missing_in_2026 FROM reg20;

-- 5. Companies in the study
SELECT
  count(*) AS live_companies_2020,
  count(*) FILTER (explored) AS starting_with_a,
  count(*) FILTER (supplier) AS suppliers,
  count(*) FILTER (capital IS NULL) AS no_share_capital,
  count(*) FILTER (NOT in_sgd) AS capital_not_in_sgd
FROM companies;

-- 6. Supplier names linked to the register
WITH a AS (SELECT *, name_key(supplier_name) AS key FROM awards)
SELECT
  CASE WHEN l.key IS NULL THEN 'not linked' WHEN l.is_current THEN 'current name' ELSE 'former name' END AS link,
  count(DISTINCT key) AS names,
  count(*) AS award_lines,
  round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct_of_lines,
  round(100.0 * sum(amount) / sum(sum(amount)) OVER (), 1) AS pct_of_value
FROM a LEFT JOIN links l USING (key)
GROUP BY link ORDER BY names DESC;

-- 7. Links that cannot be right, because the company was registered after the award
SELECT count(*) AS links_with_one_candidate, count(*) FILTER (registered > first_award) AS impossible FROM links WHERE candidates = 1;

-- 8. Values that changed between the two registers
SELECT
  round(100 * avg((division <> division_now)::INT), 1) AS pct_other_industry,
  round(100 * avg((officers <> officers_now)::INT), 1) AS pct_other_officers,
  round(100 * avg((former_names <> former_names_now)::INT), 1) AS pct_renamed
FROM companies;

-- 9. Dates that cannot be right
SELECT
  count(*) FILTER (accounts_due > DATE '2023-01-01') AS accounts_due_after_2022,
  count(*) FILTER (registered > as_of) AS registered_later,
  count(*) FILTER (registered IS NULL) AS no_registration_date
FROM reg20 WHERE entity_type = 'Local Company' AND status = 'Live Company';

-- 10. How common each red flag is, in percent of live companies
SELECT
  round(100 * avg((age < 3)::INT), 1) AS new,
  round(100 * avg((coalesce(capital <= 1000, false))::INT), 1) AS low_capital,
  round(100 * avg((days_overdue > 30)::INT), 1) AS overdue,
  round(100 * avg((officers < 2)::INT), 1) AS one_officer,
  round(100 * avg((charges > 0)::INT), 1) AS secured_debt,
  round(100 * avg((auditor = 'none')::INT), 1) AS no_auditor,
  round(100 * avg((at_address >= 50)::INT), 1) AS shared_address,
  round(100 * avg(general_trading::INT), 1) AS general_trading,
  round(100 * avg((former_names > 0)::INT), 1) AS renamed
FROM companies;

-- 11. Officers per live company, by age: the 2026 column keeps growing, so it no longer counts current officers only
SELECT
  bands.label AS age,
  round((SELECT avg(officers) FROM reg20 WHERE entity_type = 'Local Company' AND status = 'Live Company'
    AND date_diff('day', registered, as_of) / 365.25 BETWEEN bands.low AND bands.high), 1) AS old_register,
  round((SELECT avg(officers) FROM reg26 WHERE entity_type = 'Local Company' AND status = 'Live Company'
    AND date_diff('day', registered, getvariable('now_date')) / 365.25 BETWEEN bands.low AND bands.high), 1) AS november_2026
FROM (VALUES (1, 'under 1 year', 0, 1), (2, '1 to 3 years', 1, 3), (3, '3 to 10 years', 3, 10), (4, 'over 10 years', 10, 500)) bands(i, label, low, high)
ORDER BY bands.i;

-- 12. How the companies closed, in percent of all closings in the study
SELECT n.status, count(*) AS companies, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS pct
FROM companies c JOIN reg26 n USING (uen) WHERE c.closed AND NOT c.explored GROUP BY n.status ORDER BY companies DESC;

-- 13. Supplier names that would also match if the legal form did not count
WITH a AS (SELECT name_key(supplier_name) AS key, amount FROM awards)
SELECT count(DISTINCT key) AS names, round(100.0 * sum(amount) / (SELECT sum(amount) FROM awards), 2) AS pct_of_value
FROM a WHERE key NOT IN (SELECT key FROM links) AND bare_name(key) IN (SELECT bare_name(key) FROM names);

-- 14. Closings over time for letter A, in percent, next to what a constant yearly rate would give
SELECT
  day,
  round(100.0 * closed / companies, 2) AS closed,
  round(100 * (1 - (1 - last(closed / companies) OVER w) ** share), 2) AS closed_at_a_constant_rate,
  round(100.0 * forced / companies, 2) AS forced,
  round(100 * (1 - (1 - last(forced / companies) OVER w) ** share), 2) AS forced_at_a_constant_rate
FROM (SELECT *, date_diff('day', getvariable('then_date'), day) / date_diff('day', getvariable('then_date'), getvariable('now_date')) AS share FROM timing)
WINDOW w AS (ORDER BY day ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING)
ORDER BY day;

-- 15. Live local companies with an auditor on record
SELECT 'Old' AS register, count(*) AS companies, count(auditor) AS with_auditor, round(100.0 * count(auditor) / count(*), 2) AS pct
FROM reg20 WHERE entity_type = 'Local Company' AND status = 'Live Company'
UNION ALL
SELECT 'November 2026', count(*), count(name_of_audit_firm1), round(100.0 * count(name_of_audit_firm1) / count(*), 2)
FROM read_csv('data/raw/2026-12/*.csv', header = true, all_varchar = true, union_by_name = true, nullstr = 'na')
WHERE entity_type_description = 'Local Company' AND entity_status_description IN ('Live', 'Live Company');

-- 16. The files of the old register, by their last registration
WITH f AS (
  SELECT upper(regexp_extract(filename, 'acra_(\w+)', 1)) AS letter, count(*) AS n,
         max(TRY_CAST(registration_incorporation_date AS TIMESTAMP)::DATE) AS last_registration
  FROM read_csv('data/raw/2020-02/*.csv', header = true, all_varchar = true, union_by_name = true, nullstr = 'na', filename = true)
  GROUP BY filename
)
SELECT last_registration, string_agg(letter, ' ' ORDER BY letter) AS files, sum(n)::BIGINT AS rows FROM f GROUP BY last_registration ORDER BY last_registration;

-- 17. Links that cannot be right, because the company had already closed in the old register
SELECT
  count(*) AS links_with_one_candidate,
  count(*) FILTER (o.status <> 'Live Company') AS impossible,
  round(100 * (SELECT avg((status <> 'Live Company')::INT) FROM reg20 WHERE entity_type = 'Local Company'), 1) AS pct_closed_among_all
FROM links JOIN reg20 o USING (uen) WHERE candidates = 1 AND o.entity_type = 'Local Company';
