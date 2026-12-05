# Media Ads Intelligence Platform

An end-to-end advertising analytics engineering portfolio project using PostgreSQL, FastAPI, Python extraction, a Bronze/Silver data lake, PySpark, dbt, Airflow and Metabase.

## Documentation
- [Architecture and project design](docs/PROJECT_DOCUMENTATION_V1.md)
- [Detailed implementation log](docs/IMPLEMENTATION_LOG.md)
- [Runbook: install, run, validate and troubleshoot](docs/PROJECT_RUNBOOK.md)

## Current status
This repository is being delivered incrementally. The current feature branch includes a starter runnable vertical slice and documentation. Run and validate each component using the runbook; Airflow and Metabase require separate setup and are not yet part of the Compose stack.

## Quick start
```powershell
Copy-Item .env.example .env
# Edit .env and set POSTGRES_PASSWORD
docker compose up -d --build
Invoke-RestMethod http://localhost:8000/health
```

See the [runbook](docs/PROJECT_RUNBOOK.md) for migrations, extraction, PySpark, dbt, tests and troubleshooting.
