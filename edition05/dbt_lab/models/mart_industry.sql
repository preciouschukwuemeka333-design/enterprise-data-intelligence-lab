select industry, count(*) as records, sum(revenue) as revenue, sum(profit) as profit,
100.0*sum(profit)/nullif(sum(revenue),0) as margin_pct
from {{ ref('stg_performance') }} group by industry
