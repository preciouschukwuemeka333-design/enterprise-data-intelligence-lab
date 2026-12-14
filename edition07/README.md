# NEXUS Reference Edition 07
Static academy: 400 unique authored-context practice questions, 80 concepts (20 per certification and 5 variations per concept), 12 guided tutorials/practical assignments, 26 interview prompts, study/review/timed 40-question mock modes, local progress, readiness indicators and progress export. The internal score is not an official exam predictor. Repeated variations share underlying answers. Readiness includes self-reported labs and does not certify independent competence.

## Run
node edition07/test_academy.cjs
python -m http.server 8070 --directory edition07/public
Render static publish: edition07/public. Build gate: node edition07/test_academy.cjs. No new runtime web service or paid resources.
CI: actual isolated PostgreSQL 16 service and browser Playwright tests (see Actions). The test password is an ephemeral local CI-only value, not a real credential. Other native vendor integrations require authorized accounts and validation; previous edition Spark and dbt actual tests remain relevant. AWS SDK tests are simulated, not cloud calls.

## Groq
Edition 05 environment audit found missing service-level key names. Linked groups may not be included. Configure only in the correct Edition 05 service and deploy. See public/groq-owner-check.py for a local owner-run smoke test. Do not put keys in the static site, repository or chat. It requests an owner access token locally, prints nonsecret result checks and does not retry. Run only after confirming free plan and limits. Real inference remains unverified until an actual provider response is established.
