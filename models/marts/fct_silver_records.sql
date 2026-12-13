{{ config(
    materialized='incremental',
    unique_key='record_id',
    incremental_strategy='delete+insert'
) }}
-- Silver: typed, normalised, de-duplicated records. Incremental on ingestion time.
select
    record_id, source_id, original_filename, content_sha256, normalized_sha256,
    ingested_at_utc, ingestion_date, parser_version, contract_version, status,
    word_count
from {{ ref('int_records_deduplicated') }}
{% if is_incremental() %}
where ingested_at_utc > (select max(ingested_at_utc) from {{ this }})
{% endif %}
