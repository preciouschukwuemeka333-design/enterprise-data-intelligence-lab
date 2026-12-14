# NEXUS Reference Edition 03

Edition 01 and 02 services and branches are intentionally untouched. Edition 03 is a separate public demo on a Render free web service. It uses 36 months of newly generated synthetic observations across ten industries and four regions (not a continuation of the exact Edition 02 values).

## Local reproducibility
Python 3.12 recommended. From repo root:
- python -m venv .venv
- activate virtual environment
- python -m pip install -r edition03/requirements.txt
- python -m unittest discover -s edition03 -p "test_*.py" -v
- python edition03/pipeline.py --out nexus-output
- python edition03/app.py
Open http://localhost:8000. Pipeline runs at startup; use the CLI for manual reruns. No scheduler or durable cloud storage.

## Architecture
CSV extraction -> Pandas schema/numeric/duplicate checks -> quality gate -> groupby BI transformations -> chronological model training and evaluation -> CSV/Parquet/manifest packages -> read-only WSGI API.
The local orchestrator checks dependencies, retries OSError once and logs stage timings; it is not Airflow. Every release builds a new immutable in-memory snapshot. CLI writes individual output files atomically, not an atomic directory transaction.

## ML evaluation
36 aggregate monthly observations. Ridge regression uses period and sine/cosine month features. Train 1–24, validate 25–30 against fixed-origin persistence baseline; select by validation MAE only. Refit on 1–30 and evaluate both on untouched months 31–36. Finally refit on 1–36 for periods 37–39. MAE and RMSE in USD. No causal or production forecast claim; synthetic patterned data makes prediction easy. More genuine multi-year data and rolling backtesting are necessary before business use.

## AWS integration pathway (not deployed)
The ZIP contains nexus/raw/source.csv, nexus/curated/data.parquet, nexus/quarantine/rejects.csv, nexus/audit/manifest.json, and athena.sql. Inspect with unzip. Parquet roundtrip is tested locally by the build suite.
After separate authorization and cost review, use an existing sandbox bucket and restricted IAM role. Example (dry-run only): aws s3 sync ./nexus s3://YOUR_BUCKET/nexus/ --dryrun
Do not remove --dryrun or execute the Athena DDL until the bucket, region, security controls, budgets and query costs are approved. Block public access, enable encryption, scope permissions to the chosen prefix, and configure lifecycle cleanup. Athena needs a query-results location; Glue Catalog and Athena can incur charges. No credentials in GitHub. AWS services are not called by this application; the S3 layout and DDL are integration artifacts, not a deployed lake.

## BI integration
Use curated.csv in Power BI Desktop or Tableau. Add a continuous date axis and industry/region filters. DAX Total Revenue = SUM(curated[revenue]); Total Profit = SUM(curated[profit]); Margin % = DIVIDE([Total Profit],[Total Revenue]). Tableau uses SUM([profit])/SUM([revenue]), guarding zero. Export forecast.csv and holdout.csv separately at portfolio-month grain; never join them to every industry/region fact and inflate totals. Power BI/Tableau report creation and validation still pending. No native workbook or live AWS connection.

## Security and hosting
Only synthetic data, no user-supplied SQL or uploads, GET/HEAD only, fixed export allowlist, CSP, no secrets. The standard library WSGI server is educational, not production-grade. Free Render instances can sleep and share account quotas. No paid infrastructure or cloud AWS resources requested.
