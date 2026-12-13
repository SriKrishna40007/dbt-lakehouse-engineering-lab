-- Keep the earliest record per normalised content hash (deterministic tie-break on record_id).
with ranked as (
    select
        *,
        row_number() over (
            partition by normalized_sha256
            order by ingested_at_utc, record_id
        ) as content_rank
    from {{ ref('int_records_normalized') }}
)
select * exclude (content_rank) from ranked where content_rank = 1
