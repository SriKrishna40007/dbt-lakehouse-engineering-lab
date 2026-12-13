# Lineage (generated from the dbt manifest)

```mermaid
graph LR
  bronze_records --> stg_bronze_records
  dim_source_systems --> mart_daily_source_metrics
  fct_silver_records --> mart_daily_source_metrics
  int_records_deduplicated --> fct_silver_records
  int_records_normalized --> int_records_deduplicated
  source_systems --> stg_source_systems
  stg_bronze_records --> int_records_normalized
  stg_source_systems --> dim_source_systems
```
