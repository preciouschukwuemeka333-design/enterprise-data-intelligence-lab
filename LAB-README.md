# NEXUS Enterprise Data Intelligence Lab

Reference Edition 01: static zero-cost browser implementation. Run `node test.cjs` (16 deterministic tests). Serve `public` with `python -m http.server 8000 --directory public` or deploy as Render static site with publish directory `public` and build command `node test.cjs`.

Synthetic data: 10 industries, 12 months, 4 regions, 480 valid rows + 3 quarantined rows. All values are fictional. Customer counts are additive observations, not unique customers. Forecast is a simple last-three-month baseline, not validated ML. Guided analyst is deterministic, not an LLM. No external API keys or user uploads. No AWS, native Power BI/Tableau, Python SQL warehouse, or cloud persistence yet. Static browser logic uses JavaScript. No secrets. Future release: Python/SQLite and read-only SQL lab; native BI exports; authorized cloud integrations; LLM; teaching and rebuild after acceptance.

Architecture: generator -> validation/quarantine -> filter -> aggregate -> visualization/export. Unit tests cover counts, validation, filter composition, reconciliations, forecast and export. Browser and deployment verification separate.
