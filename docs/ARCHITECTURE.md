# Architecture

| Layer | Models | Materialisation | Purpose |
|---|---|---|---|
| Source | `bronze.bronze_records` (CSV batches) | external | Immutable Bronze records per the platform contract |
| Staging | `stg_bronze_records`, `stg_source_systems` | view | Rename, cast, eligibility flag |
| Intermediate | `int_records_normalized`, `int_records_deduplicated` | view | Normalise text, hash content, keep the earliest record per hash |
| Marts | `dim_source_systems`, `fct_silver_records`, `mart_daily_source_metrics` | table / incremental | Silver fact, source dimension, Gold daily metrics |

Design decisions
- Eligibility follows the platform: `accepted`, `changed` and `duplicate` Bronze records are eligible; `rejected` is not.
- De-duplication is deterministic: earliest `ingested_at_utc`, then `record_id`.
- The incremental model filters on `ingested_at_utc` and uses `delete+insert` on `record_id`. A late-arriving record older than the current maximum would be missed; a production design would add a look-back window.
- Reconciliation tests make count drift between layers fail the build.
