# Native BI projects — same source, two engines
Extract the lab ZIP. Use curated.csv. Data is synthetic only.
## Power BI Desktop
1. Open Power BI Desktop (Windows). New report, Get Data -> Text/CSV or Blank Query -> Advanced Editor and paste powerquery.m after changing the file path.
2. Rename query curated, Close & Apply. Create measures in measures.dax individually. Import powerbi-theme.json through View -> Themes -> Browse.
3. Build Executive Performance: three cards Total Revenue, Total Profit, Margin %; line chart Calendar[Date] by Total Revenue; bar chart Industry by Total Revenue; slicers industry, region, year. Create Calendar and mark it as date table; set date relationship.
4. Create Industry Detail: table industry, revenue, profit, margin; add drill-through by industry and validate filters.
5. Compare totals to expected.json and save NexusExecutive.pbix or as a PBIP project. Do not publish to a paid workspace without approval.
## Tableau Desktop Public Edition
1. Connect Text File to curated.csv. Ensure date is Date and revenue/cost/profit numeric.
2. Use tableau-calculations.txt. Sheet Revenue Trend: continuous MONTH(date) on Columns, SUM(revenue) on Rows. Sheet Industry Profit: industry on Rows, SUM(profit) on Columns. Sheet Margin KPI: text mark with Margin.
3. New dashboard, place sheets and show industry, region, year filters; apply to all worksheets using this data source.
4. Compare totals to expected.json. Save local TWB/TWBX or publish synthetic data only to Tableau Public.
## Acceptance
1440 rows, 10 industries, 4 regions, 36 months. Aggregate margin is ratio of sums. Check Banking/North/2024 has 12 rows and clear filters restores totals. Native Desktop workbooks are not generated or validated by this build. M/DAX/theme/calculations are native-tool source assets, not a substitute for running the applications.
