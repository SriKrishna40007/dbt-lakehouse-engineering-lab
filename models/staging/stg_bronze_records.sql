-- Staging: rename, cast and flag eligibility. No business logic beyond typing.
with source as (
    select * from {{ source('bronze', 'bronze_records') }}
)
select
    record_id::varchar                               as record_id,
    source_id::varchar                               as source_id,
    original_filename::varchar                       as original_filename,
    lower(content_sha256::varchar)                   as content_sha256,
    cast(ingested_at_utc as timestamp)               as ingested_at_utc,
    parser_version::varchar                          as parser_version,
    contract_version::varchar                        as contract_version,
    lower(trim(status::varchar))                     as status,
    extracted_text::varchar                          as extracted_text,
    lower(trim(status::varchar)) in (
        {% for s in var('eligible_statuses') %}'{{ s }}'{{ ',' if not loop.last }}{% endfor %}
    )                                                as is_eligible
from source
