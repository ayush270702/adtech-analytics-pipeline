# Implementation Log — Media Ads Intelligence Platform

**Document purpose:** A practical, command-by-command record of the project setup and implementation. This is the working runbook to use alongside `docs/PROJECT_DOCUMENTATION_V1.md`.

- **Repository:** `ayush270702/adtech-analytics-pipeline`
- **Working directory:** `D:\\adtech-analytics-pipeline`
- **Default branch:** `main`
- **Approach:** Build incrementally. Create folders and files only when a milestone needs them; verify each milestone before proceeding.
- **Last updated:** 2026-11-11
- **Current progress:** Phase 1 — Project Foundation; PostgreSQL is running. Five source tables have been created; clients, platforms, campaigns, and ads have verified seed data. Audience seed data is pending.

---

## How to maintain this document

After each verified milestone:

1. Add the step number, purpose, and completion date.
2. Record the exact commands or SQL that were used.
3. Explain what the commands do and what successful output looks like.
4. Record any errors and the fix that resolved them.
5. Update the progress checklist and the next planned step.
6. Commit and push the documentation update to GitHub.

Do not mark a step complete until its verification succeeds.

## Progress tracker

| Step | Milestone | Status |
|---|---|---|
| 1.1 | Verify local development tools | Complete |
| 1.2 | Clone and verify Git repository | Complete |
| 1.3 | Create PostgreSQL Docker Compose configuration | Complete |
| 1.4 | Start PostgreSQL container | Complete |
| 1.5 | Connect to PostgreSQL and verify database | Complete |
| 1.6 | Create project schemas | Complete |
| 1.7 | Create source business tables (`clients`, `platforms`) | Complete |
| 1.8.1 | Create and seed `source.campaigns` | Complete |
| 1.8.2 | Create and seed `source.ads` | Complete |
| 1.8.3 | Create `source.audiences` | Table created; seed pending |
| 1.8.4 | Create performance and budget source tables | Not started |
| 1.9 | Create operational metadata tables | Not started |
| 1.10 | Verify database structure | Not started |


---

# Phase 1 — Project Foundation

## Step 1.1 — Verify the development environment

**Purpose:** Confirm that the local machine has the tools needed for development and containerized services.

Commands run in Windows PowerShell:

```powershell
docker --version
docker compose version
wsl --status
git --version
python --version
java -version
```

Versions observed during setup:

| Tool | Observed version / configuration |
|---|---|
| Docker CLI | 29.0.1 |
| Docker Compose | v2.40.3-desktop.1 |
| WSL | Default version 2 |
| Default WSL distribution | FedoraLinux-43 |
| Git | 2.35.1.windows.2 |
| Python | 3.12.7 |
| Java | 24.0.1 |

**Notes:**

- Docker and Compose are used to run project services consistently in containers.
- Python is used for synthetic data generation, API simulation, and extraction.
- Git tracks source code and documentation.
- Java is required by the Spark runtime. Recheck Spark's supported Java versions when setting up PySpark; the machine currently reports Java 24. Do not assume this version will be used for Spark.
- WSL 2 is available. The WSL distributions observed were FedoraLinux-43, docker-desktop, Ubuntu, and podman-astro-machine.

### Docker engine verification

The first `docker info` attempt showed the Docker client but could not connect to the server:

```text
failed to connect to the docker API ... dockerDesktopLinuxEngine
```

**Resolution:** Open Docker Desktop from the Windows Start menu and wait for the engine to finish starting.

Then verify:

```powershell
docker info
docker run hello-world
wsl -l -v
```

Successful verification means:

- `docker info` displays both Client and Server sections.
- `docker run hello-world` prints `Hello from Docker!`.
- `wsl -l -v` shows Docker's WSL distribution running with version 2.

**Result:** Docker Engine and WSL were confirmed working.

## Step 1.2 — Clone and verify the Git repository

**Purpose:** Work from the project's GitHub repository so implementation and documentation can be version-controlled.

Repository URL:

`https://github.com/ayush270702/adtech-analytics-pipeline`

Clone command (run only if the repository is not already present locally):

```powershell
cd D:\
git clone https://github.com/ayush270702/adtech-analytics-pipeline.git
cd D:\adtech-analytics-pipeline
```

If the repository is already cloned, only navigate to it:

```powershell
cd D:\adtech-analytics-pipeline
```

Verify the repository:

```powershell
git status
```

Observed result:

```text
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```

**Result:** Local repository is on `main`, synchronized with `origin/main`, and had a clean working tree at verification time.

**Working convention:** We will create project directories only when a component requires them, rather than generating the entire folder tree at the beginning.

## Step 1.3 — Create the PostgreSQL Docker Compose configuration

**Purpose:** Define PostgreSQL as a containerized service. Docker Compose keeps the service configuration in a file that can be reproduced on another machine.

Create the file in the repository root:

```powershell
New-Item -ItemType File -Name "docker-compose.yml"
```

The current `docker-compose.yml` content:

```yaml
services:
  postgres:
    image: postgres:16
    container_name: media_ads_postgres
    restart: unless-stopped

    environment:
      POSTGRES_DB: media_ads
      POSTGRES_USER: ads_admin
      POSTGRES_PASSWORD: ads_password

    ports:
      - "5432:5432"

    volumes:
      - postgres_data:/var/lib/postgresql/data

    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ads_admin -d media_ads"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  postgres_data:
```

### Configuration explanation

| Configuration | Meaning |
|---|---|
| `services.postgres` | Defines the PostgreSQL service |
| `image: postgres:16` | Uses the official PostgreSQL 16 image |
| `container_name` | Gives the container a predictable name |
| `POSTGRES_DB` | Initializes the `media_ads` database on first startup |
| `POSTGRES_USER` | Initializes the `ads_admin` user |
| `POSTGRES_PASSWORD` | Sets the local development password |
| `5432:5432` | Maps Windows host port 5432 to container port 5432 |
| `postgres_data` | Persists database files outside the container lifecycle |
| `healthcheck` | Uses `pg_isready` to check PostgreSQL readiness |

**Important security note:** `ads_password` is only a temporary local-development password. Before treating this configuration as production-ready or sharing it for deployment, move credentials into an environment file or secret manager and ensure the real environment file is excluded from Git. Never commit production credentials.

### Validate the Compose file

Run from the repository root:

```powershell
docker compose config
```

**Successful result:** Compose prints the normalized configuration without a YAML or configuration error. Compose may add generated project network and volume names to the output; this is expected.

**Result:** Configuration validation succeeded.

## Step 1.4 — Start PostgreSQL

**Purpose:** Create and start the database container in the background.

```powershell
docker compose up -d
```

Verify the running container:

```powershell
docker ps
```

Expected container name:

`media_ads_postgres`

Check the health status:

```powershell
docker inspect --format='{{.State.Health.Status}}' media_ads_postgres
```

Expected output:

```text
healthy
```

If the result is initially `starting`, wait a short time and run the health-check command again.

**Result:** PostgreSQL container reported `healthy`.

## Step 1.5 — Connect to PostgreSQL and verify the database

**Purpose:** Confirm that the database accepts SQL connections and that the expected database and user exist.

Open an interactive PostgreSQL terminal inside the container:

```powershell
docker exec -it media_ads_postgres psql -U ads_admin -d media_ads
```

A successful connection displays a prompt similar to:

```text
media_ads=#
```

Run these commands inside `psql`:

### Check the database

```sql
SELECT current_database();
```

Expected value: `media_ads`.

### Check the connected user

```sql
SELECT current_user;
```

Expected value: `ads_admin`.

### Check the PostgreSQL version

```sql
SELECT version();
```

### List databases

```text
\l
```

### List schemas

```text
\dn
```

The initial schema list includes PostgreSQL's default `public` schema.

To leave the PostgreSQL terminal:

```text
\q
```

**Result:** Connection and database verification succeeded.

## Step 1.6 — Create the project schemas

**Purpose:** Organize database objects by pipeline responsibility. A schema is a namespace inside a PostgreSQL database. Tables in different schemas can share a table name without conflicting; for example, `source.campaigns` and `analytics.campaigns`.

Reconnect if needed:

```powershell
docker exec -it media_ads_postgres psql -U ads_admin -d media_ads
```

Run the following SQL inside `psql`:

```sql
CREATE SCHEMA source;
CREATE SCHEMA ops;
CREATE SCHEMA silver;
CREATE SCHEMA analytics;
```

Verify:

```text
\dn
```

The project schemas are:

| Schema | Responsibility |
|---|---|
| `source` | Structured source/business data such as clients, campaigns, ads, and performance |
| `ops` | Ingestion watermarks, batch records, pipeline logs, quality results, and rejected records |
| `silver` | Cleaned and standardized datasets published for downstream analytics |
| `analytics` | dbt dimensions, facts, reporting marts, and analytical outputs |
| `public` | PostgreSQL's default schema |

**Architecture note:** The raw Bronze layer will be stored as JSON files in the local data lake, not as a PostgreSQL schema. Silver will have Parquet files in the data lake and corresponding PostgreSQL tables for dbt consumption in this local V1 architecture.

**Result:** The four project schemas were created and verified.

---

## Step 1.7 — Create the first source business tables

**Completion date:** 2026-11-05

**Purpose:** Create the first two business reference tables in the `source` schema and insert small seed records. These tables establish the clients and advertising platforms that campaigns will reference.

### Create `source.clients`

```sql
CREATE TABLE source.clients (
    client_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_name VARCHAR(150) NOT NULL,
    industry VARCHAR(100),
    country VARCHAR(100),
    currency_code CHAR(3) NOT NULL DEFAULT 'INR',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### Create `source.platforms`

```sql
CREATE TABLE source.platforms (
    platform_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    platform_name VARCHAR(50) NOT NULL UNIQUE,
    platform_type VARCHAR(50) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### Column and constraint notes

- `BIGINT GENERATED ALWAYS AS IDENTITY` generates numeric IDs automatically. `PRIMARY KEY` guarantees each row has a unique, non-null identifier.
- `NOT NULL` marks required fields.
- `UNIQUE` on `platform_name` prevents duplicate platform names.
- `CHAR(3)` stores a three-character currency code such as INR.
- `TIMESTAMPTZ` stores timestamps with time-zone awareness.
- The `created_at` default records the insert time. `updated_at` currently defaults on insert too; it will not automatically change on updates unless we add application logic or a trigger later.

### Seed the initial records

```sql
INSERT INTO source.clients
    (client_name, industry, country, currency_code)
VALUES
    ('FreshMart India', 'Retail', 'India', 'INR'),
    ('TechNova Solutions', 'Technology', 'India', 'INR');

INSERT INTO source.platforms
    (platform_name, platform_type)
VALUES
    ('Meta', 'Social'),
    ('Google', 'Search'),
    ('YouTube', 'Video');
```

### Verification commands

Run in `psql`:

```text
\\dt source.*
\\d source.clients
\\d source.platforms
```

Then verify the seed records:

```sql
SELECT * FROM source.clients;
SELECT * FROM source.platforms;
```

**Verified result:** The user confirmed both tables and their seed records appeared correctly: 2 client rows and 3 platform rows (Meta, Google, YouTube).

**Modeling note:** YouTube is represented as its own reporting platform/channel in this portfolio model, although it belongs to Google's ecosystem. In a real cross-platform reporting implementation, clarify source/account ownership and attribution to avoid double-counting Google/YouTube performance.

## Step 1.8.1 — Create and seed `source.campaigns`

**Completion date:** 2026-11-11

**Purpose:** Store campaign-level business information and connect each campaign to an existing client and reporting platform.

### DDL

```sql
CREATE TABLE source.campaigns (
    campaign_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    client_id BIGINT NOT NULL,
    platform_id BIGINT NOT NULL,
    campaign_name VARCHAR(200) NOT NULL,
    campaign_objective VARCHAR(100),
    campaign_status VARCHAR(30) NOT NULL DEFAULT 'Draft',
    start_date DATE NOT NULL,
    end_date DATE,
    total_budget NUMERIC(14, 2) NOT NULL,
    currency_code CHAR(3) NOT NULL DEFAULT 'INR',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_campaign_client
        FOREIGN KEY (client_id) REFERENCES source.clients(client_id),
    CONSTRAINT fk_campaign_platform
        FOREIGN KEY (platform_id) REFERENCES source.platforms(platform_id),
    CONSTRAINT chk_campaign_budget CHECK (total_budget >= 0),
    CONSTRAINT chk_campaign_dates
        CHECK (end_date IS NULL OR end_date >= start_date)
);
```

### Design notes

- The foreign keys enforce that each campaign references an existing client and platform.
- `NUMERIC(14,2)` stores currency amounts without floating-point rounding behavior.
- `end_date` is nullable to support campaigns without a planned end date.
- Check constraints reject negative budgets and end dates earlier than start dates.
- PostgreSQL also reports internally generated `NOT NULL` constraints in `information_schema.table_constraints`; these are expected.

### Seed data

```sql
INSERT INTO source.campaigns (
    client_id, platform_id, campaign_name, campaign_objective,
    campaign_status, start_date, end_date, total_budget, currency_code
)
VALUES
    (1, 1, 'FreshMart Diwali Sale', 'Sales', 'Active',
     '2026-10-01', '2026-11-15', 250000.00, 'INR'),
    (1, 2, 'FreshMart Search Campaign', 'Traffic', 'Active',
     '2026-10-05', '2026-12-31', 150000.00, 'INR'),
    (2, 2, 'TechNova Lead Generation', 'Lead Generation', 'Active',
     '2026-10-10', '2026-12-10', 300000.00, 'INR'),
    (2, 3, 'TechNova Product Launch Video', 'Awareness', 'Draft',
     '2026-11-01', NULL, 200000.00, 'INR');
```

### Verification

The user verified the campaign rows and a JOIN across campaigns, clients, and platforms. Four campaigns were returned with the expected relationships:
- FreshMart Diwali Sale — FreshMart India — Meta
- FreshMart Search Campaign — FreshMart India — Google
- TechNova Lead Generation — TechNova Solutions — Google
- TechNova Product Launch Video — TechNova Solutions — YouTube

## Step 1.8.2 — Create and seed `source.ads`

**Completion date:** 2026-11-11

**Purpose:** Store individual advertisements and associate each ad with its parent campaign. One campaign can have multiple ads.

### DDL

```sql
CREATE TABLE source.ads (
    ad_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    campaign_id BIGINT NOT NULL,
    ad_name VARCHAR(200) NOT NULL,
    creative_type VARCHAR(30) NOT NULL,
    placement VARCHAR(100),
    ad_status VARCHAR(30) NOT NULL DEFAULT 'Active',
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_ad_campaign
        FOREIGN KEY (campaign_id) REFERENCES source.campaigns(campaign_id),
    CONSTRAINT chk_ad_creative_type
        CHECK (creative_type IN ('Image', 'Video', 'Carousel'))
);
```

### Seed data

```sql
INSERT INTO source.ads (
    campaign_id, ad_name, creative_type, placement, ad_status
)
VALUES
    (1, 'Diwali Sale - Festive Banner', 'Image', 'Instagram Feed', 'Active'),
    (1, 'Diwali Sale - Product Video', 'Video', 'Facebook Reels', 'Active'),
    (2, 'FreshMart Grocery Search Ad', 'Image', 'Google Search', 'Active'),
    (2, 'FreshMart Weekly Offers', 'Carousel', 'Google Display', 'Active'),
    (3, 'TechNova Lead Form Ad', 'Image', 'Google Search', 'Active'),
    (3, 'TechNova Business Solutions Video', 'Video', 'YouTube In-stream', 'Active'),
    (4, 'TechNova Product Launch Trailer', 'Video', 'YouTube Shorts', 'Active'),
    (4, 'TechNova Product Features', 'Carousel', 'YouTube Feed', 'Draft');
```

### Verification

The user verified all 8 ads and a JOIN traversing `ads → campaigns → clients → platforms`. All eight rows matched their expected campaign, client, and platform.

**Modeling note:** Ad placement and campaign reporting platform are separate attributes. For example, an ad can have a YouTube placement while belonging to a campaign modeled under Google. Keep the reporting/source ownership semantics explicit when interpreting cross-platform results.

## Step 1.8.3 — Create `source.audiences`

**Completion date:** 2026-11-11

**Purpose:** Define synthetic audience segments for later aggregate performance analysis. These are segment-level descriptors, not individual-level personal records.

### DDL

```sql
CREATE TABLE source.audiences (
    audience_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    audience_name VARCHAR(150) NOT NULL,
    age_group VARCHAR(20),
    gender VARCHAR(20),
    location VARCHAR(100),
    interest_category VARCHAR(100),
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

**Verification:** The user confirmed that the table structure was created correctly. Audience seed records have not yet been confirmed or inserted.

### PostgreSQL pager tip

When query output opens in a pager (for example, a screen ending with `(press RETURN)` and showing `~` lines), press Enter if prompted and then `q` to return to the `psql` prompt. To prevent the pager from opening in the current session, run:

```text
\\pset pager off
```

# Useful commands reference

Run these in Windows PowerShell from the repository root unless noted otherwise.

| Task | Command |
|---|---|
| Show Docker CLI version | `docker --version` |
| Show Compose version | `docker compose version` |
| Show running containers | `docker ps` |
| Show all containers | `docker ps -a` |
| Start Compose services | `docker compose up -d` |
| Stop Compose services | `docker compose down` |
| View service logs | `docker compose logs postgres` |
| Follow service logs | `docker compose logs -f postgres` |
| Check PostgreSQL health | `docker inspect --format='{{.State.Health.Status}}' media_ads_postgres` |
| Open PostgreSQL shell | `docker exec -it media_ads_postgres psql -U ads_admin -d media_ads` |
| Check Git working tree | `git status` |
| View recent commits | `git log --oneline -5` |

**Data safety:** `docker compose down` stops and removes the Compose container and network but preserves the named volume. Do not use `docker compose down -v` unless you intentionally want to delete the PostgreSQL volume and its data.

---

# Next planned milestone

## Next planned milestone

### Complete audience seed data

Insert and verify synthetic records in `source.audiences` before proceeding.

### Remaining source tables

1. `source.ad_daily_performance`
2. `source.ad_audience_performance`
3. `source.campaign_daily_budget`

For each table, document its grain, columns, data types, keys, constraints, and verification queries. After the source tables, create the operational metadata tables in `ops`.

---

## Change history

| Date | Change |
|---|---|
| 2026-10-31 | Created the implementation runbook and documented verified environment, Git, Docker Compose, PostgreSQL, and schema setup steps. |
| 2026-11-05 | Documented and verified the first two source tables and seed records (`source.clients`, `source.platforms`). |
| 2026-11-11 | Documented campaign and ad tables, seed records, relationship JOIN verification, audience table creation, and PostgreSQL pager tip. |


---

# Phase 1 continuation — verified source database implementation

**Documentation update date:** 2026-12-05  
**Working method:** Milestones are recorded as they are completed. Documentation changes are grouped and pushed when explicitly requested; do not create a commit after every small milestone.

## Step 1.8.3 — Seed audience reference data

The six synthetic audience segments used in the project are:

| Audience | Age group | Location | Interest |
|---|---|---|---|
| Young Urban Professionals | 25-34 | Maharashtra | Technology |
| College Students | 18-24 | India | Education |
| Fitness Enthusiasts | 25-34 | India | Fitness |
| Family Grocery Shoppers | 35-44 | Maharashtra | Groceries |
| Business Decision Makers | 35-44 | India | Business |
| Premium Lifestyle Buyers | 25-44 | India | Luxury |

The user confirmed the audience seed step as complete. Audience IDs are referenced by the later audience-performance fact table.

## Step 1.8.4 — Create and verify `source.ad_daily_performance`

**Grain:** One row per ad per reporting date.  
**Natural uniqueness rule:** `UNIQUE(ad_id, report_date)`.

The table stores impressions, clicks, spend, conversions, platform-attributed revenue, video views, source update time, and database audit timestamps. It has a foreign key to `source.ads`, a primary key, a unique ad/date constraint, and a non-negative metric check.

### Verification performed

The user queried `information_schema.table_constraints` and confirmed:
- `ad_daily_performance_pkey` — PRIMARY KEY
- `fk_performance_ad` — FOREIGN KEY
- `uq_ad_performance_date` — UNIQUE
- `chk_performance_metrics_nonnegative` — CHECK

PostgreSQL also returned internal `_not_null` check entries. These are expected catalog representations of NOT NULL constraints.

### Seed and row-count verification

Sixteen records were inserted: eight ads across 2026-11-09 and 2026-11-10. The user inspected the records and confirmed the expected 16-row result.

### Idempotency/uniqueness test

A second row for `(ad_id=1, report_date='2026-11-09')` was intentionally attempted inside a transaction. PostgreSQL rejected it with:

```text
ERROR: duplicate key value violates unique constraint "uq_ad_performance_date"
DETAIL: Key (ad_id, report_date)=(1, 2026-11-09) already exists.
```

The user then rolled back and confirmed that the original count remained 16. This proves the unique constraint rejects duplicate ad/date rows. In the ingestion implementation, use an explicit upsert policy for legitimate source updates rather than blindly inserting duplicates.

## Step 1.8.5 — Create `source.ad_audience_performance`

**Grain:** One row per ad + audience segment + reporting date.  
**Natural uniqueness rule:** `UNIQUE(ad_id, audience_id, report_date)`.

DDL was provided to the user, but creation and constraint verification have not yet been confirmed. Do not mark this table complete until the user verifies it or applies the repository migration.

## Step 1.8.6 — Campaign daily budget

Planned grain: one row per campaign per reporting date, uniquely identified by `(campaign_id, report_date)`. The table stores allocated budget and actual spend as non-negative NUMERIC values.

## Step 1.9 — Operational metadata

The repository migration defines:
- `ops.ingestion_batches`: one record per extraction batch, including status and record count.
- `ops.ingestion_watermarks`: last successful watermark per source/entity.
- `ops.pipeline_execution_logs`: pipeline execution status and counts.
- `ops.data_quality_results`: aggregate check results.
- `ops.rejected_records`: rejected source payload and reason.

The SQL migration is a reproducible target schema. It is not evidence that the user's already-running local database has been migrated. Existing databases must apply the migration explicitly.

## Implementation boundary and repository handoff

A first repository implementation scaffold is being assembled on a feature branch. It contains PostgreSQL DDL/reference seeds, a read-only FastAPI source API, API-to-Bronze extraction, a PySpark Bronze-to-Silver starter, starter dbt models, a sample Airflow DAG, and tests. These components must be run and validated before they are described as fully operational. The runbook calls out which services are optional or require separate setup.

**Important:** The existing manually created database is not automatically overwritten by GitHub repository changes. Apply migrations deliberately, back up valuable local data, and do not delete the Docker volume as a shortcut.

## Updated progress tracker

| Area | Status |
|---|---|
| Environment, Git, Docker, PostgreSQL connectivity | Verified complete |
| Schemas, clients, platforms, campaigns, ads | Verified complete |
| Audiences | Table and seed confirmed by user |
| Ad daily performance | Table, 16 sample rows, uniqueness test confirmed |
| Ad-audience performance | DDL supplied; user-side creation not yet verified |
| Campaign daily budget | Planned / migration supplied in repository branch |
| Ops metadata | Migration supplied in repository branch; local DB application not verified |
| API, extraction, PySpark, dbt, Airflow | Starter code scaffold; runtime validation pending |
| Metabase dashboards, anomaly detection, CI | Not yet implemented |

## Documentation maintenance policy

The implementation log is chronological and should distinguish between (a) work actually run and verified by the user, (b) code committed to the repository, and (c) planned or scaffolded work not yet executed. Keep these states separate. Batch documentation changes and push only when the user asks.
