-- =====================================================================
-- Analysis queries (SQLite). Each block answers one business question.
-- Run and check everything:  python src/run_checks.py --show
-- =====================================================================

-- @setup ---------------------------------------------------------------
CREATE TEMP TABLE official (province TEXT PRIMARY KEY);
INSERT INTO official VALUES ('Phnom Penh'), ('Kandal'), ('Siem Reap'), ('Battambang'), ('Kampong Cham'), ('Preah Sihanouk'),
    ('Takeo'), ('Banteay Meanchey'), ('Kampong Speu'), ('Prey Veng'), ('Svay Rieng'), ('Kampot'), ('Kampong Chhnang'),
    ('Kampong Thom'), ('Pursat'), ('Tboung Khmum'), ('Kratie'), ('Koh Kong'), ('Kep'), ('Pailin'), ('Oddar Meanchey'),
    ('Preah Vihear'), ('Stung Treng'), ('Ratanakiri'), ('Mondulkiri');

-- All three systems in one shape. Only the columns the questions need.
CREATE TEMP VIEW everyone AS
SELECT 'CBS' AS system, cif_no AS source_id, full_name AS name, date_of_birth AS dob, national_id, phone, email, province FROM cbs_customers
UNION ALL
SELECT 'LOS', borrower_id, last_name || ' ' || first_name, dob, id_card_no, mobile, email_address, province_name FROM los_borrowers
UNION ALL
SELECT 'MOB', user_id, name, birth_date, national_id, phone_number, email, province FROM mob_users;

-- National ID with spaces and dashes removed, so '123-456-789' and '123456789' compare as equal.
-- A table, not a view, so it can have an index: Q08 and Q10 join it to itself.
CREATE TEMP TABLE ids AS
SELECT system, source_id, name, REPLACE(REPLACE(national_id, '-', ''), ' ', '') AS nid FROM everyone WHERE national_id <> '';
CREATE INDEX temp.ix_ids_nid ON ids (nid);

-- @Q01 Completeness by system --------------------------------------------
-- Why: an empty field cannot be checked or used for matching. Read it per system: each was built for a different job.
SELECT system, COUNT(*) AS records,
       ROUND(100.0 * AVG(dob = ''), 1) AS dob_empty_pct,
       ROUND(100.0 * AVG(national_id = ''), 1) AS id_empty_pct,
       ROUND(100.0 * AVG(phone = ''), 1) AS phone_empty_pct,
       ROUND(100.0 * AVG(email = ''), 1) AS email_empty_pct
FROM everyone GROUP BY system;

-- @Q02 Phone formats ---------------------------------------------------------
-- Why: replacing digits with 9 turns thousands of numbers into a handful of patterns you can read.
SELECT system,
       REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(REPLACE(phone,
           '0','9'),'1','9'),'2','9'),'3','9'),'4','9'),'5','9'),'6','9'),'7','9'),'8','9'),'9','9') AS pattern,
       COUNT(*) AS records
FROM everyone GROUP BY system, pattern ORDER BY system, records DESC;

-- @Q03 Invalid emails ----------------------------------------------------------
SELECT system,
       SUM(email <> '') AS filled,
       SUM(email <> '' AND email NOT LIKE '%@%') AS no_at,
       SUM(email LIKE '%@') AS nothing_after_at,
       SUM(email LIKE '%@%' AND email NOT LIKE '%@%._%') AS no_dot_in_domain,
       SUM(email LIKE '% %' OR email LIKE '%,%') AS space_or_comma
FROM everyone GROUP BY system;

-- @Q04 Birth dates that cannot be right (core banking) -----------------------------
-- Why: SQLite quietly turns 30 February into 2 March, so a date that changes when passed through date() does not exist.
SELECT CASE WHEN date_of_birth < '1920' THEN 'placeholder or too old'
            WHEN date(date_of_birth) IS NOT date_of_birth THEN 'impossible day'
            WHEN date_of_birth > '2026-06-30' THEN 'in the future'
            ELSE 'under 18' END AS problem,
       COUNT(*) AS records, MIN(date_of_birth) AS example
FROM cbs_customers
WHERE date_of_birth <> ''
  AND (date_of_birth < '1920' OR date(date_of_birth) IS NOT date_of_birth OR date_of_birth > date('2026-06-30', '-18 years'))
GROUP BY problem ORDER BY records DESC;

-- @Q05 Province values that are not official names --------------------------------------
SELECT '"' || province || '"' AS value_received, COUNT(*) AS records
FROM everyone WHERE province NOT IN (SELECT province FROM official)
GROUP BY province ORDER BY records DESC;

-- @Q06 Birth date formats -------------------------------------------------------------------
SELECT system,
       CASE WHEN dob = '' THEN 'empty'
            WHEN dob GLOB '[0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9]' THEN 'YYYY-MM-DD'
            WHEN dob GLOB '[0-9][0-9]/[0-9][0-9]/[0-9][0-9][0-9][0-9]' THEN 'DD/MM/YYYY'
            WHEN dob GLOB '[0-9][0-9][0-9][0-9]/[0-9][0-9]/[0-9][0-9]' THEN 'YYYY/MM/DD'
            WHEN dob GLOB '[0-9][0-9]-[A-Z][a-z][a-z]-[0-9][0-9][0-9][0-9]' THEN 'DD-Mon-YYYY'
            ELSE 'DD Month YYYY' END AS format,
       COUNT(*) AS records
FROM everyone GROUP BY 1, 2 ORDER BY 1, 3 DESC;

-- @Q07 Name formatting problems ------------------------------------------------------------
SELECT system,
       SUM(name <> TRIM(name)) AS spaces_at_ends,
       SUM(name LIKE '%  %') AS double_spaces,
       SUM(name = UPPER(name)) AS all_capitals
FROM everyone GROUP BY system;

-- @Q08 Repeated national IDs -----------------------------------------------------------------
-- Why: inside one system a repeat means a duplicate customer. Across systems it is expected: that is how we link them.
WITH per_system AS (SELECT system, nid, COUNT(*) AS n FROM ids GROUP BY system, nid)
SELECT system, SUM(n > 1) AS ids_repeated_in_system, SUM(n) - COUNT(*) AS extra_records
FROM per_system GROUP BY system
UNION ALL
SELECT 'Across systems', COUNT(*), NULL FROM (SELECT nid FROM ids GROUP BY nid HAVING COUNT(DISTINCT system) > 1);

-- @Q09 Conflicting birth dates between core banking and loans ---------------------------------
-- Why: the same person should have one birth date. Disagreements show which system needs checking.
WITH c AS (SELECT national_id AS nid, date_of_birth AS dob FROM cbs_customers WHERE national_id <> ''),
     l AS (SELECT REPLACE(REPLACE(id_card_no, '-', ''), ' ', '') AS nid,
                  substr(dob, 7, 4) || '-' || substr(dob, 4, 2) || '-' || substr(dob, 1, 2) AS dob
           FROM los_borrowers WHERE id_card_no <> '' AND dob <> '')
SELECT COUNT(*) AS pairs, SUM(c.dob <> l.dob) AS different_dob,
       ROUND(100.0 * AVG(c.dob <> l.dob), 1) AS different_pct
FROM c JOIN l USING (nid) WHERE c.dob <> '';

-- @Q10 One national ID, different surnames ------------------------------------------------------
-- Why: a spelling variant (Chea / Chia) is normal, but a completely different surname suggests a wrong ID.
-- Matching on ID alone would merge two different people.
-- Only core banking and loans store the surname first, so only they are compared. Both the surname and the
-- given name must start differently: variants such as Chea / Chia or Sokha / Sok Ha are not counted.
WITH n AS (
    SELECT nid, system, source_id, name, UPPER(substr(TRIM(name), 1, 1)) AS s1,
           UPPER(substr(LTRIM(substr(TRIM(name), instr(TRIM(name), ' '))), 1, 2)) AS g2
    FROM ids WHERE system IN ('CBS', 'LOS'))
SELECT a.nid, a.system AS system_a, a.name AS name_a, b.system AS system_b, b.name AS name_b
FROM n a JOIN n b ON a.nid = b.nid AND a.source_id < b.source_id AND a.s1 <> b.s1 AND a.g2 <> b.g2
ORDER BY a.nid;
