# NEXUS Reference Edition 06
Static zero-cost-first command center. Prior editions unchanged. Native tool lab outputs can be compared locally in browser; matching a CSV is not evidence of which vendor produced it. Certification academy includes 40 original educational questions, ten per track, with study/exam modes, explanations, local history, official exam and study-guide links and suggested seven-day sprint. Not official examination content or a readiness guarantee.

## Build and test
From repo root: python -m unittest discover -s edition06 -p "test_*.py" -v && node edition06/test_ui.cjs. This creates the download assets. Serve edition06/public via python -m http.server 8000 --directory edition06/public. Static Render publish directory edition06/public.
## Native integrations
Download enterprise-acceptance.zip. Use Power BI TMDL or previous M/DAX assets, Tableau calculated fields, Snowflake/Athena SQL, PySpark lab. Native vendor executions require user environments. AWS Stubber tests are contract simulations only. Local Spark is actual JVM Spark; no Databricks execution claim.
## Groq
Use Edition 05 service srv-dcfpr0bl550s73a0dam0. Check Environment for GROQ_API_KEY, GROQ_MODEL, NEXUS_LLM_TOKEN and NEXUS_LLM_ENABLED=yes, then Save, rebuild and deploy. Never share values. Open Edition 05, use owner token, run Generate explanation. Verify provider draft against evidence. No live inference claim until tested.
