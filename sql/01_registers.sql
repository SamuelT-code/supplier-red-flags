-- the last registration in the newest files of each register
SET VARIABLE then_date = DATE '2020-02-08';
SET VARIABLE now_date = DATE '2026-11-30';

-- one key per legal name: 'Abc & Co. (Private) Limited' and 'ABC AND CO PTE LTD' are the same company
CREATE OR REPLACE MACRO name_key(s) AS
  regexp_replace(regexp_replace(regexp_replace(
    trim(regexp_replace(replace(replace(replace(upper(s), '&', ' AND '), '.', ''), '''', ''), '[^A-Z0-9]+', ' ', 'g')),
    ' LIMITED LIABILITY PARTNERSHIP$', ' LLP'),
    ' (PRIVATE|PTE) ?(LIMITED|LTD)$', ' PTE LTD'),
    ' LIMITED$', ' LTD');

-- the same key without its legal form
CREATE OR REPLACE MACRO bare_name(key) AS regexp_replace(key, '( (PTE|LTD|LLP|INC|CO|COMPANY))+$', '');

CREATE OR REPLACE MACRO share_capital(ordinary, preference, others) AS
  coalesce(TRY_CAST(ordinary AS DOUBLE), 0) + coalesce(TRY_CAST(preference AS DOUBLE), 0) + coalesce(TRY_CAST(others AS DOUBLE), 0);

CREATE OR REPLACE TABLE reg20 AS
SELECT
  uen,
  entity_name AS name,
  entity_type_description AS entity_type,
  company_type_description AS company_type,
  -- the old copy holds files of different months, so each one is dated by its own last registration
  max(TRY_CAST(registration_incorporation_date AS TIMESTAMP)::DATE) OVER (PARTITION BY filename) AS as_of,
  entity_status_description AS status,
  TRY_CAST(registration_incorporation_date AS TIMESTAMP)::DATE AS registered,
  TRY_CAST(account_due_date AS TIMESTAMP)::DATE AS accounts_due,
  TRY_CAST(no_of_officers AS INT) AS officers,
  TRY_CAST(no_of_charges AS INT) AS charges,
  primary_ssic_code AS ssic,
  -- some companies have capital in two currencies, the larger one counts
  share_capital(paid_up_capital1_ordinary, paid_up_capital1_preference, paid_up_capital1_others) AS capital1,
  share_capital(paid_up_capital2_ordinary, paid_up_capital2_preference, paid_up_capital2_others) AS capital2,
  CASE WHEN capital2 > capital1 THEN paid_up_capital2_currency ELSE paid_up_capital1_currency END AS currency,
  CASE WHEN paid_up_capital1_ordinary IS NOT NULL THEN greatest(capital1, capital2) END AS capital,
  name_of_audit_firm1 AS auditor,
  postal_code, level_no, unit_no,
  list_filter([
    former_entity_name1, former_entity_name2, former_entity_name3, former_entity_name4, former_entity_name5,
    former_entity_name6, former_entity_name7, former_entity_name8, former_entity_name9, former_entity_name10,
    former_entity_name11, former_entity_name12, former_entity_name13, former_entity_name14, former_entity_name15
  ], lambda x: x IS NOT NULL) AS former_names
FROM read_csv('data/raw/2020-02/*.csv', header = true, all_varchar = true, union_by_name = true, nullstr = 'na', filename = true)
-- a renamed company can leave an old row behind in the file of its old letter
QUALIFY row_number() OVER (PARTITION BY uen ORDER BY len(former_names) DESC, accounts_due DESC NULLS LAST, name) = 1;

CREATE OR REPLACE TABLE reg26 AS
SELECT
  uen,
  entity_name AS name,
  entity_type_description AS entity_type,
  entity_status_description AS status,
  TRY_CAST(registration_incorporation_date AS TIMESTAMP)::DATE AS registered,
  TRY_CAST(account_due_date AS TIMESTAMP)::DATE AS accounts_due,
  TRY_CAST(no_of_officers AS INT) AS officers,
  primary_ssic_code AS ssic,
  postal_code, level_no, unit_no,
  list_filter([
    former_entity_name1, former_entity_name2, former_entity_name3, former_entity_name4, former_entity_name5,
    former_entity_name6, former_entity_name7, former_entity_name8, former_entity_name9, former_entity_name10,
    former_entity_name11, former_entity_name12, former_entity_name13, former_entity_name14, former_entity_name15
  ], lambda x: x IS NOT NULL) AS former_names
FROM read_csv('data/raw/2026-12/*.csv', header = true, all_varchar = true, union_by_name = true, nullstr = 'na')
QUALIFY row_number() OVER (PARTITION BY uen ORDER BY len(former_names) DESC, accounts_due DESC NULLS LAST, name) = 1;

-- one row per award to a named supplier
CREATE OR REPLACE TABLE awards AS
SELECT
  tender_no,
  agency,
  supplier_name,
  -- day/month/year
  TRY_STRPTIME(award_date, '%d/%m/%Y')::DATE AS award_date,
  -- decimal, because the order of a parallel sum changes the last digits of a float
  TRY_CAST(awarded_amt AS DECIMAL(18, 2)) AS amount
FROM read_csv('data/raw/gebiz.csv', header = true, all_varchar = true)
WHERE supplier_name <> 'Unknown';

CREATE OR REPLACE TABLE status_groups AS
SELECT * FROM read_csv('sql/status_groups.csv', header = true, all_varchar = true);
