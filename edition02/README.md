# NEXUS Enterprise Data Intelligence Lab — Reference Edition 02

Preserves Edition 01 on main and its existing static service. This branch deploys a separate Python web service. No external packages, database subscriptions, paid APIs or secrets.

## Run locally
From repository root: python -m unittest discover -s edition02 -p "test_*.py" -v
Then: python edition02/app.py
Open http://localhost:8000. Python 3.10+ recommended.
To create a reusable local database: python edition02/warehouse.py --db warehouse.sqlite
Optional --source path/to/source.csv must use the exact documented column header.

## Architecture
Synthetic CSV extraction -> Python parsing/validation -> rejected records -> transactionally load SQLite star schema -> read-only query API -> browser dashboard / BI CSV exports.
Grain: one industry, region, month record. Fact and dimensions keyed by integers. Monetary values represent whole USD. Customer counts are observations, not distinct people. Profit = revenue - cost; margin = total profit / total revenue. Dataset has no real personal data. SQLite database is rebuilt into temporary storage at startup, not durable cloud storage.

## SQL security
SQLite read-only connection, query_only, allowlisted table reads and scalar/window functions, no mutation/DDL/PRAGMA/ATTACH/recursive CTE, single statement, length, VM instruction/time and result limits. Public synthetic demo only; no authentication, tenant isolation or production concurrency guarantee. A production service requires rate limiting, authentication, robust server and observability. No claim of full penetration test.

## BI
GET /bi/analytics.csv is flattened; /bi/fact_performance.csv plus /bi/dim_industry.csv, /bi/dim_region.csv, /bi/dim_month.csv are star-schema tables. GET /bi/source.csv and /bi/etl_rejects.csv illustrate quality.
Power BI Desktop: Get Data -> Web or Text/CSV; load analytics. DAX: Total Revenue = SUM(analytics[revenue]); Total Profit = SUM(analytics[profit]); Margin % = DIVIDE([Total Profit], [Total Revenue]).
Tableau: download analytics.csv, connect Text File, build month-by-revenue chart and industry/region filters. Calculated profit SUM([revenue])-SUM([cost]); margin divide profit by SUM([revenue]) when nonzero.
These are real BI-ready exports, not native PBIX/TWB reports or authenticated service integrations. Native tool validation pending.

## Deploy
Render Python free web service, build: python -m unittest discover -s edition02 -p "test_*.py" -v
Start: python edition02/app.py. Health: /health. Free services may sleep and share account quotas. No paid plan approved.
