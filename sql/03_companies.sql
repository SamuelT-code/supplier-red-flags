-- live companies per unit; without a unit number the address cannot be told apart from the whole building
CREATE OR REPLACE MACRO same_unit(postal_code, level_no, unit_no) AS
  CASE WHEN unit_no IS NOT NULL THEN concat_ws('|', postal_code, coalesce(level_no, ''), unit_no) END;

-- one row per local company that was live in the old register: what was known then, and what became of it
CREATE OR REPLACE TABLE companies AS
WITH units_now AS (
  SELECT same_unit(postal_code, level_no, unit_no) AS unit, count(*) AS n
  FROM reg26
  WHERE entity_type = 'Local Company' AND status = 'Live Company' AND unit_no IS NOT NULL
  GROUP BY unit
),
live AS (
  SELECT
    * EXCLUDE (former_names),
    len(former_names) AS former_names,
    same_unit(postal_code, level_no, unit_no) AS unit,
    CASE WHEN unit_no IS NULL THEN 1 ELSE count(*) OVER (PARTITION BY same_unit(postal_code, level_no, unit_no)) END AS at_address
  FROM reg20
  WHERE entity_type = 'Local Company' AND status = 'Live Company'
)
SELECT
  o.uen,
  o.name ILIKE 'a%' OR n.name ILIKE 'a%' AS explored,
  s.uen IS NOT NULL AS supplier,
  dense_rank() OVER (ORDER BY coalesce(o.unit, o.uen)) AS address_id,
  -- 30% of the addresses are kept for testing; it depends on the address alone, not on the other rows
  md5_number_lower(coalesce(o.unit, o.uen)) % 100 < 30 AS held_out,
  -- the old register
  o.as_of,
  date_diff('day', o.registered, o.as_of) / 365.25 AS age,
  o.capital,
  o.currency = 'SGD' AS in_sgd,
  o.charges,
  o.officers,
  date_diff('day', o.accounts_due, o.as_of) AS days_overdue,
  CASE
    WHEN o.auditor IS NULL THEN 'none'
    WHEN regexp_matches(o.auditor, '^(ERNST & YOUNG|PRICEWATERHOUSE|KPMG|DELOITTE)') THEN 'Big 4'
    ELSE 'other'
  END AS auditor,
  o.at_address,
  left(o.ssic, 2) AS division,
  o.ssic = '46900' AS general_trading,
  o.company_type,
  o.former_names,
  -- the same columns as they stand in the 2026 register
  n.officers AS officers_now,
  date_diff('day', n.accounts_due, getvariable('now_date')) AS days_overdue_now,
  CASE WHEN n.unit_no IS NULL THEN 1 ELSE coalesce(u.n, 0) + (n.status <> 'Live Company')::INT END AS at_address_now,
  left(n.ssic, 2) AS division_now,
  n.ssic = '46900' AS general_trading_now,
  len(n.former_names) AS former_names_now,
  -- November 2026
  g.outcome,
  CASE WHEN g.outcome <> 'left out' THEN g.outcome <> 'live' END AS closed,
  CASE WHEN g.outcome <> 'left out' THEN g.outcome = 'forced' END AS forced
FROM live o
JOIN reg26 n USING (uen)
JOIN status_groups g ON g.status = n.status
LEFT JOIN suppliers s ON s.uen = o.uen
LEFT JOIN units_now u ON u.unit = same_unit(n.postal_code, n.level_no, n.unit_no);
