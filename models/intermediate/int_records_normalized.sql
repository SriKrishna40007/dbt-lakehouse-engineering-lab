-- Normalise text the way the Python transformation does: trim, collapse whitespace, lowercase.
with eligible as (
    select * from {{ ref('stg_bronze_records') }} where is_eligible
),
normalised as (
    select
        *,
        lower(regexp_replace(trim(extracted_text), '\s+', ' ', 'g')) as normalized_text
    from eligible
)
select
    record_id, source_id, original_filename, content_sha256, ingested_at_utc,
    parser_version, contract_version, status, normalized_text,
    sha256(normalized_text)                                        as normalized_sha256,
    case when normalized_text = '' then 0
         else len(string_split(normalized_text, ' ')) end          as word_count,
    cast(ingested_at_utc as date)                                  as ingestion_date
from normalised
