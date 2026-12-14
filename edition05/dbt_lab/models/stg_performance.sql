select record_id, industry, region, period, cast(revenue as bigint) as revenue,
cast(cost as bigint) as cost, cast(revenue as bigint)-cast(cost as bigint) as profit
from {{ ref('curated') }}
