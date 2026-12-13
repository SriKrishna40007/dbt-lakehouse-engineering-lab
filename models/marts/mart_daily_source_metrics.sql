-- Gold: deterministic source/date-level analytics (mirrors the platform's Spark gold frame).
select
    s.ingestion_date,
    s.source_id,
    d.source_name,
    count(distinct s.record_id)                 as record_count,
    sum(s.word_count)                           as total_word_count,
    avg(s.word_count)                           as average_word_count,
    count(distinct s.normalized_sha256)         as distinct_content_count
from {{ ref('fct_silver_records') }} s
left join {{ ref('dim_source_systems') }} d using (source_id)
group by 1, 2, 3
