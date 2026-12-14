-- Use authorized existing sandbox after reviewing trial credits. Compute may consume credits.
-- Load curated.csv using edition05/snowflake.sql first.
SELECT COUNT(*) AS records, COUNT(DISTINCT record_id) AS unique_records, SUM(revenue) AS revenue, SUM(profit) AS profit FROM NEXUS_ED05_CURATED;
SELECT industry, SUM(revenue) AS revenue, SUM(profit) AS profit, COUNT(*) AS records FROM NEXUS_ED05_CURATED GROUP BY industry ORDER BY industry;
SELECT SUM(revenue) AS revenue, SUM(profit) AS profit, COUNT(*) AS records FROM NEXUS_ED05_CURATED WHERE industry='Banking' AND region='North' AND year=2024;
-- Export second result and compare. Suspend compute when done.