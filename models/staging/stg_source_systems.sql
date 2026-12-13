select
    source_id::varchar          as source_id,
    source_name::varchar        as source_name,
    owner_team::varchar         as owner_team,
    data_classification::varchar as data_classification
from {{ ref('source_systems') }}
