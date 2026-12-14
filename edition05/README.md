# NEXUS Reference Edition 05
Separate branch and Render service; previous editions remain unchanged. Real dbt Core + DuckDB transforms the Edition 03 dataset (seed, three table models, schema and reconciliation tests). Build creates the lab ZIP and JSON report. Portal displays results and provides downloads. Live provider inference is disabled by default. This is educational, not production-grade.

## Local build
Python 3.12. Create virtualenv. Install edition05/requirements.txt. From repo root:
python edition05/build_lab.py
python -m unittest discover -s edition05 -p "test_*.py" -v
python edition05/app.py
Open localhost:8000. Spark and native BI are separate labs, not Render runtime dependencies. No permanent cloud database.

## Groq secure setup (owner only, free plan)
Verify your Groq account is Free, not paid; create a dedicated API key and confirm a currently available model in the console (e.g. openai/gpt-oss-20b if available). Render dashboard > Edition 05 > Environment: set GROQ_API_KEY to the dedicated key, GROQ_MODEL to the chosen ID, NEXUS_LLM_TOKEN to a unique random 32+ character token, NEXUS_LLM_ENABLED to yes only after cost review. Generate token locally, for example python -c "import secrets; print(secrets.token_urlsafe(32))". Never commit secrets or paste them into chat. The browser accepts the owner access token only; it is cleared from the field after a request, not persisted. Provider key stays server side.
The service calls the actual Groq chat completions endpoint with verified SQL and retrieved evidence. Output is untrusted draft, never executed as SQL/tools. Mock tests verify request/response and failure behavior; live inference needs credentials and owner acceptance. A per-process daily cap of five attempted calls, 400 completion token limit and no retry are not a billing guarantee: process restarts reset the cap. Keep free-plan limits, avoid payment details, revoke key/disable service when done. Never send confidential data; user question and synthetic evidence are sent to Groq when enabled. No authentication, rate limiting or secure multi-tenant production architecture beyond owner gate and request bounds.

## Native BI and cloud
Download enterprise-labs.zip for actual curated data, dbt project including seed, expected totals, Power Query M, DAX, theme, Tableau calculations, Snowflake SQL, PySpark lab and AWS package. BI-PRACTICAL.md and CLOUD-PRACTICAL.md specify implementation and acceptance. No claim of native PBIX/TWB generation, Spark execution or cloud provider connectivity. Those need Desktop tools/authorized accounts. AWS is dry-run only, Snowflake trial can expire, Databricks Free Edition quotas apply.
