select normalized_sha256, count(*) as n
from {{ ref('fct_silver_records') }}
group by 1 having count(*) > 1
