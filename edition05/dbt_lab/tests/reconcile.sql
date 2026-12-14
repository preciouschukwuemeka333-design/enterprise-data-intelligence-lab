select 1 as failure where
(select sum(revenue) from {{ ref('stg_performance') }}) <>
(select sum(revenue) from {{ ref('mart_industry') }})
or (select sum(profit) from {{ ref('stg_performance') }}) <>
(select sum(profit) from {{ ref('mart_month') }})
or (select count(*) from {{ ref('stg_performance') }}) <> 1440
