-- Gold record_count must sum to the Silver row count.
select 1 as failure
from (
    select (select sum(record_count) from {{ ref('mart_daily_source_metrics') }}) as gold_total,
           (select count(*) from {{ ref('fct_silver_records') }}) as silver_total
)
where gold_total is distinct from silver_total
