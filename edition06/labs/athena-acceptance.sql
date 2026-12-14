-- Only after authorized S3/Glue/Athena setup and budget approval; queries consume credits or incur cost.
SELECT count(*) AS records, count(DISTINCT record_id) AS unique_records, sum(revenue) AS revenue, sum(profit) AS profit FROM nexus_curated;
SELECT industry, sum(revenue) AS revenue, sum(profit) AS profit, count(*) AS records FROM nexus_curated GROUP BY industry ORDER BY industry;
SELECT sum(revenue) AS revenue, sum(profit) AS profit, count(*) AS records FROM nexus_curated WHERE industry='Banking' AND region='North' AND year=2024;
-- Export second result and compare. Use Edition 03/05 Parquet and Athena DDL.