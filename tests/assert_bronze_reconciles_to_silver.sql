-- Every eligible Bronze record is either in Silver or dropped as duplicate content.
with counts as (
    select
        (select count(*) from {{ ref('int_records_normalized') }}) as eligible,
        (select count(*) from {{ ref('fct_silver_records') }}) as kept,
        (select count(*) from {{ ref('int_records_normalized') }}) -
        (select count(*) from {{ ref('int_records_deduplicated') }}) as dropped
)
select * from counts where eligible != kept + dropped
