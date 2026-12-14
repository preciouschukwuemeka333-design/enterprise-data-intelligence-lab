-- ONLY run in your own authorized trial or sandbox after checking credits.
-- Select an existing sandbox database/schema/warehouse in Snowsight.
-- No account/warehouse creation; no billing or sharing settings changed.
-- Create a new lab table; deliberately fail rather than overwrite an existing table.
CREATE TABLE NEXUS_ED05_CURATED (
 RECORD_ID VARCHAR, INDUSTRY VARCHAR, REGION VARCHAR, PERIOD NUMBER,
 REVENUE NUMBER, COST NUMBER, CUSTOMERS NUMBER, INCIDENTS NUMBER,
 DATE TIMESTAMP_NTZ, YEAR NUMBER, MONTH NUMBER, PROFIT NUMBER, MARGIN_PCT FLOAT
);
-- Use Snowsight Load Data to upload curated.csv (header, comma, match by order).
-- Verify before building your native report:
SELECT COUNT(*) AS RECORDS, COUNT(DISTINCT RECORD_ID) AS UNIQUE_RECORDS,
 SUM(REVENUE) AS REVENUE, SUM(PROFIT) AS PROFIT FROM NEXUS_ED05_CURATED;
SELECT INDUSTRY, SUM(REVENUE) AS REVENUE, SUM(PROFIT) AS PROFIT,
 100*SUM(PROFIT)/NULLIF(SUM(REVENUE),0) AS MARGIN_PCT
 FROM NEXUS_ED05_CURATED GROUP BY INDUSTRY ORDER BY REVENUE DESC;
-- After export, review your own sandbox objects and suspend compute in Snowsight.
