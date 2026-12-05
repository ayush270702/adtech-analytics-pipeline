# Media Ads Intelligence Platform — Runbook

**Purpose:** Reproducible local setup and execution guide for the portfolio implementation. This is a development runbook, not a production deployment or security certification.

## 1. Current delivery status

The repository contains a starter vertical slice: PostgreSQL schema and reference seeds, FastAPI read-only endpoints, API-to-Bronze extraction, a first PySpark transformation, dbt starter models, an Airflow DAG example, and a small API test. These are scaffolding until run and validated in the target environment. Metabase dashboards, production-grade orchestration, full incremental watermarks/retries, quarantine workflows, and comprehensive tests are follow-on work.

## 2. Prerequisites

- Docker Desktop + WSL2 on Windows, or Docker Engine on Linux/macOS.
- Git and Python 3.12.
- Java 17 for the PySpark 3.5.x baseline.
- 8 GB RAM for database/API-only use; 16 GB recommended for Spark and BI.
- Ports 5432 and 8000 available.

## 3. Clone and configure

```powershell
git clone https://github.com/ayush270702/adtech-analytics-pipeline.git
cd adtech-analytics-pipeline
Copy-Item .env.example .env
```

Edit `.env`. Set a strong local-only `POSTGRES_PASSWORD`. Never commit `.env`; `.gitignore` excludes it. Do not reuse production credentials.

## 4. Start database and API

```powershell
docker compose up -d --build
docker compose ps
docker compose logs -f postgres
```

The SQL scripts in `sql/` are mounted into PostgreSQL's initialization directory. PostgreSQL runs them only when initializing an empty data directory/volume. Existing volumes are not migrated automatically.

Check the API:

```powershell
Invoke-RestMethod http://localhost:8000/health
Invoke-RestMethod 'http://localhost:8000/api/v1/ads?page=1&page_size=5'
```

## 5. Existing local database migration

If PostgreSQL already has a volume, initialization scripts will not rerun. Review the migration first, then apply it explicitly:

```powershell
Get-Content .\sql\001_source_schema.sql | docker exec -i media_ads_postgres psql -U ads_admin -d media_ads
Get-Content .\sql\002_seed_reference_data.sql | docker exec -i media_ads_postgres psql -U ads_admin -d media_ads
```

The DDL uses `IF NOT EXISTS`; seed rows use fixed identifiers and conflict handling. Inspect existing data and IDs before running against a database that contains unrelated records. This starter seed script does not insert ad-level daily performance samples; those were created separately in the guided implementation.

## 6. Local Python environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If script execution is restricted, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` in the current PowerShell session or invoke the venv Python executable directly.

## 7. Extract API data to Bronze

With API and database running:

```powershell
python -m scripts.extract_api
```

JSON response envelopes are written beneath `data/bronze/`, partitioned by dataset, ingestion date, and run ID. The data directory is intentionally excluded from Git. The current extractor paginates and writes each page; it is a starter implementation and does not yet persist operational watermarks or implement configurable retry/backoff.

## 8. Bronze to Silver with PySpark

Install and select a compatible JDK (Java 17 recommended for this Spark baseline), then set `JAVA_HOME` in the shell:

```powershell
$env:JAVA_HOME = 'C:\Program Files\Java\jdk-17'
$env:PATH = "$env:JAVA_HOME\bin;$env:PATH"
python -m src.processing.silver_job
```

The starter job flattens API JSON envelopes, casts key numeric fields, drops duplicate ad/date rows, filters missing keys, and writes Parquet to `data/silver/ad_daily_performance`. It currently overwrites the Silver output path; do not treat it as a historical incremental merge. Extend with schema enforcement, quarantine, reconciliation, and atomic output before production use.

## 9. dbt

Install dbt Core and the PostgreSQL adapter in the active virtual environment:

```powershell
pip install dbt-core dbt-postgres
```

Create a local dbt profile using `dbt/profiles.example.yml` (copy it to the dbt profiles directory and edit credentials), then:

```powershell
dbt debug --project-dir dbt
dbt run --project-dir dbt
```

The staging model reads `source.ad_daily_performance`. The daily mart aggregates base metrics before calculating CTR, CPC, and ROAS. This avoids the incorrect practice of averaging row-level ratios.

## 10. Airflow

The DAG source is under `airflow/dags/`. Airflow itself is not part of the lightweight Compose stack. Configure a supported Airflow environment, install the required dependencies there, mount the repository at the path used by the DAG commands, and validate connections and task paths before enabling the schedule. The DAG is a starter scaffold, not a verified production DAG.

## 11. Metabase

Metabase is not yet included in Compose. When running it separately, connect it to PostgreSQL using the correct network hostname for the deployment (for Docker Desktop, `host.docker.internal` can reach a host-published port). Use the analytics schema for dashboard sources. Do not expose PostgreSQL publicly.

## 12. Tests and verification

```powershell
pytest -q
```

Run tests with PostgreSQL and API dependencies available. Also inspect source row counts in psql:

```sql
SELECT COUNT(*) FROM source.clients;
SELECT COUNT(*) FROM source.platforms;
SELECT COUNT(*) FROM source.campaigns;
SELECT COUNT(*) FROM source.ads;
SELECT COUNT(*) FROM source.audiences;
SELECT COUNT(*) FROM source.ad_daily_performance;
SELECT COUNT(*) FROM source.ad_audience_performance;
SELECT COUNT(*) FROM source.campaign_daily_budget;
```

## 13. Troubleshooting

| Symptom | Likely cause | Response |
|---|---|---|
| Compose says password is missing | No local .env or variable | Copy .env.example and set POSTGRES_PASSWORD |
| API health returns 503 | PostgreSQL is starting, unavailable, or credentials mismatch | Check compose ps and service logs |
| SQL init did not run | Named volume already initialized | Apply migration scripts explicitly after review |
| Port binding fails | Port 5432 or 8000 already occupied | Stop conflicting service or adjust host-side port |
| Spark cannot find Java | JAVA_HOME/JDK mismatch | Install compatible JDK and set JAVA_HOME |
| dbt connection fails | Profile path, credentials, or host incorrect | Run dbt debug and inspect the active profile |
| Duplicate ad/date error | Same natural key delivered more than once | Decide update/upsert semantics; do not delete blindly |

## 14. Stop and restart

```powershell
docker compose down
docker compose up -d
```

The named volume preserves PostgreSQL data. **Do not run `docker compose down -v`** unless you intentionally want to destroy the local database volume.

## 15. Security and operational cautions

- Keep `.env` out of Git.
- Rotate any password that was previously committed or shared.
- The sample API is read-only but has no authentication; keep it local.
- Synthetic metrics are not actual platform performance.
- YouTube is represented as a separate reporting channel for learning; define attribution/source ownership before combining with Google metrics.
- The current PySpark and dbt examples are educational starters, not yet a complete governed production pipeline.
