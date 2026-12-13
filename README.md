# dbt Lakehouse Engineering Lab

A reproducible analytics-engineering lab that implements a **Bronze → Silver → Gold** lakehouse using dbt Core and DuckDB. It demonstrates how to turn raw ingestion batches into tested, documented analytical models with deterministic transformations, incremental processing and reconciliation checks.

> **Scope:** This is a standalone lab using synthetic data that follows the Bronze contract from [`enterprise-ai-data`](https://github.com/SriKrishna40007/enterprise-ai-data). It does not connect to that repository's live database or replace its Python/Spark pipeline. DuckDB is local and single-node; this is not a Databricks or production-scale deployment.

## Engineering capabilities

| Capability | Implementation |
|---|---|
| Source and staging contracts | CSV seeds, declared sources, schema and column tests |
| Transformation layers | Staging, intermediate, Silver fact and Gold marts |
| Data quality | `unique`, `not_null`, relationships, accepted values and custom SHA-256 format test |
| Reconciliation | Bronze-to-Silver and Silver-to-Gold singular tests |
| Incremental processing | `delete+insert` model keyed by `record_id`, filtered by ingestion timestamp |
| Unit testing | dbt unit test verifies deterministic duplicate selection |
| Documentation | Model/column descriptions, generated dbt catalog and lineage |
| Independent validation | Plain-Python expected-result calculation and a negative-test batch |

## Architecture

```mermaid
graph LR
  CSV[ Synthetic Bronze batches ] --> SRC[ dbt source ]
  SRC --> STG[ Staging models ]
  STG --> INT[ Normalise and deduplicate ]
  INT --> SILVER[ Silver fact: incremental ]
  SILVER --> MART[ Gold daily metrics ]
  SRC -. reconciliation .-> SILVER
  SILVER -. aggregation reconciliation .-> MART
```

## Quick start

Requirements: Python 3.12 or newer, Git, and an internet connection for the initial package installation.

```bash
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash
# source .venv/bin/activate    # Linux/macOS
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python scripts/validate.py
```

The validator creates synthetic batches, runs dbt builds and tests, checks incremental behaviour, injects a deliberately invalid batch to prove tests fail closed, then generates dbt documentation. It writes the latest run to `evidence/validation_evidence.json` and generated documentation artifacts under `docs-site/` / `target/`.

For an interactive dbt workflow:

```bash
python scripts/generate_bronze.py --batch 1
dbt seed --profiles-dir .
dbt run --profiles-dir .
dbt test --profiles-dir .
dbt docs generate --profiles-dir .
dbt docs serve --profiles-dir .
```

## Repository layout

```text
models/       staging, intermediate and mart models; schema and unit-test YAML
tests/        reconciliation and business-invariant SQL tests
macros/       reusable custom data tests
seeds/        source-system reference data
scripts/      deterministic synthetic-data generator and end-to-end validator
docs/         architecture and lineage documentation
docs-site/    generated static dbt documentation site
evidence/     latest recorded validation evidence
```

## Recorded validation

The supplied evidence records a Linux run on 12 December 2026 using Python 3.12.3, dbt Core 1.12.8, dbt-duckdb 1.11.1 and DuckDB 2.0.1. It records 29 passing dbt tests for each of two batches and 10 successful validation checks, including the negative-test scenario. These are **provided run artifacts**, not a claim that this checkout has been independently executed on every platform. Re-run `python scripts/validate.py` to produce fresh evidence for your environment.

## Limitations and next steps

- Synthetic data only; no production source integration or cloud deployment.
- DuckDB is single-node; performance and concurrency characteristics differ from distributed lakehouse engines.
- The lab intentionally avoids third-party dbt packages to keep the dependency surface small.
- Windows Git Bash / Python 3.13 validation is not represented by the supplied evidence.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md), [`docs/LINEAGE.md`](docs/LINEAGE.md) and [`evidence/validation_evidence.json`](evidence/validation_evidence.json).
