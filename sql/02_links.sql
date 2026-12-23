-- every name a company has now or has had before
CREATE OR REPLACE TABLE names AS
SELECT uen, key, bool_or(is_current) AS is_current, any_value(registered) AS registered
FROM (
  SELECT uen, name_key(name) AS key, true AS is_current, registered FROM reg26 WHERE name IS NOT NULL
  UNION ALL
  -- the 2026 register writes former names without 'PTE. LTD.' or 'LIMITED'
  SELECT uen, name_key(former || form), false, registered
  FROM (SELECT uen, entity_type, registered, unnest(former_names) AS former FROM reg26)
  JOIN (VALUES (''), (' PTE LTD'), (' LTD')) f(form) ON form = '' OR entity_type = 'Local Company'
)
GROUP BY uen, key;

-- one row per supplier name that matches a company exactly
CREATE OR REPLACE TABLE links AS
WITH supplier_names AS (
  SELECT name_key(supplier_name) AS key, min(supplier_name) AS supplier_name, min(award_date) AS first_award
  FROM awards
  GROUP BY key
)
SELECT s.*, n.uen, n.is_current, n.registered, count(*) OVER (PARTITION BY s.key) AS candidates
FROM supplier_names s JOIN names n USING (key) JOIN reg26 r ON r.uen = n.uen LEFT JOIN reg20 o ON o.uen = n.uen
-- a few names fit several companies: take one that existed at the award, had not closed before it and is spelled the same
QUALIFY row_number() OVER (
  PARTITION BY s.key ORDER BY (n.registered <= s.first_award) DESC NULLS LAST, coalesce(o.status IN ('Live Company', 'Live'), true) DESC,
    (r.name = s.supplier_name) DESC, n.is_current DESC, n.registered DESC, n.uen
) = 1;

-- one row per company that won something
CREATE OR REPLACE TABLE suppliers AS
WITH won AS (
  SELECT l.uen, a.tender_no, min(a.agency) AS agency, min(a.award_date) AS award_date, sum(a.amount) AS amount
  FROM awards a JOIN links l ON l.key = name_key(a.supplier_name)
  GROUP BY l.uen, a.tender_no
)
SELECT
  uen,
  min(award_date) AS first_award,
  max(award_date) AS last_award,
  count(*) AS tenders,
  count(DISTINCT agency) AS agencies,
  sum(amount)::DOUBLE AS awarded,
  arg_min(amount, (award_date, tender_no))::DOUBLE AS first_amount
FROM won
GROUP BY uen;
