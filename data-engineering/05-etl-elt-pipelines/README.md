# Pillar 5: ETL / ELT pipelines

> Duration: 2 weeks. Priority: critical.

## In 60 seconds

- ELT loads raw data into the warehouse and transforms it there with SQL (dbt). ETL transforms first, which is needed when data must be masked or cleaned before it lands.
- Idempotent tasks: re-running a task for the same interval gives the same result. Write with partition overwrite or an upsert on the natural key, never a blind append.
- Airflow schedules data intervals. The run for `[start, end)` executes after `end`; tasks read `data_interval_start/end`, never `now()`. (Airflow 2 default; see the Airflow 3 note in Section 2.)
- dbt: models are SELECTs, `ref()` builds the DAG, tests guard keys and values, incremental models merge on `unique_key`, snapshots implement SCD2.
- Backfills reuse the same idempotent tasks; limit `max_active_runs` to protect the source.

### Do not confuse

| Pair | Difference |
|---|---|
| Logical date vs run time | The interval the run is *about* vs when it actually executes. |
| XCom vs data passing | Small metadata (paths, counts) vs datasets, which belong in storage. |
| Full refresh vs incremental | Rebuild everything vs merge only changed rows. |
| `catchup` vs backfill | Scheduler automatically creates missed intervals vs you run a range explicitly. |
| Airflow 2 vs 3 | Airflow 3: `catchup` defaults to False, a cron `schedule` runs at the tick with `data_interval_start == data_interval_end`, backfill is `airflow backfill create`, imports move to `airflow.sdk`. |

Priority: study sections 1, 2, 3 first, then 4, 5, 6. Section 7 can wait.

> Say this in the interview: "Every task is idempotent for its data interval, partition overwrite or upsert on a natural key, so retries and backfills are safe."

## Learning objectives

- Understand ETL vs ELT and when to use each
- Build production pipelines with Apache Airflow
- Write dbt models for in-warehouse transformations
- Implement incremental loads, idempotent pipelines, and backfills
- Handle pipeline failures: retries, alerting, dead-letter queues
- Extract data from APIs, databases, and files

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [Airflow Official Docs](https://airflow.apache.org/docs/) | Docs | Free |
| [dbt Official Docs](https://docs.getdbt.com/) | Docs | Free |
| [dbt Learn: Free courses](https://learn.getdbt.com/) | Course | Free |
| [The Data Engineering Cookbook: GitHub](https://github.com/andkret/Cookbook) | Free PDF | Free |
| [Start Data Engineering: Pipeline Patterns](https://www.startdataengineering.com/post/design-patterns-modern-data-pipelines/) | Article | Free |
| [Astronomer Airflow Guides](https://www.astronomer.io/docs/learn/) | Guides | Free |

> Optional paid book: *Fundamentals of Data Engineering* by Joe Reis and Matt Housley (O'Reilly)

## Section 1: ETL vs ELT

```
ETL (Extract → Transform → Load)   — Traditional
  Source → [Transform in pipeline code] → Data Warehouse
  When to use:
    - Transformations need external logic (ML models, complex business rules)
    - Sensitive data must be masked before loading
    - Warehouse is expensive per-query (avoid loading garbage)

ELT (Extract → Load → Transform)   — Modern (cloud DW era)
  Source → Data Warehouse (raw) → [Transform using SQL/dbt]
  When to use:
    - Cheap cloud storage (store everything raw)
    - Warehouse is powerful enough to transform at scale
    - SQL-based transformations (dbt)
    - Need to reprocess historical data with new logic
```

### Pipeline properties to always design for

```
Idempotency   → running a pipeline twice = same result as running it once
               (no duplicates, no data loss)

Incremental   → only process new/changed data (not full reload every time)

Backfillable  → can re-run a pipeline for a past time range

Observable    → logs, metrics, alerting on failures

Testable      → unit tests for transformation logic
```

## Section 2: Apache Airflow

Airflow is the most widely used open-source orchestrator for batch data pipelines. You define DAGs of tasks in Python; the scheduler creates a run per data interval and hands tasks to workers.

### Core concepts

```
DAG        — Directed Acyclic Graph; defines the pipeline structure
Task       — a single unit of work (a node in the DAG)
Operator   — a type of task (PythonOperator, BashOperator, SQLOperator...)
TaskFlow   — modern API using @task decorator
Schedule   — cron expression or timedelta for when to run
Run        — one execution of a DAG for a specific logical_date
XCom       — mechanism for tasks to pass data to each other
```

> Version note: the examples use Airflow 2. Airflow 3 (GA April 2025) maps a cron `schedule` to
> `CronTriggerTimetable`, so the `[start, end)` window below is empty. To keep interval semantics, pass
> `schedule=CronDataIntervalTimetable("0 3 * * *", timezone="UTC")` (from `airflow.timetables.interval`)
> or set `[scheduler] create_cron_data_intervals = True`. The same switch changes `logical_date`: under
> `CronTriggerTimetable` it is the trigger time, so the 03:00 run below would extract the current, unfinished
> day instead of yesterday. Tested on Airflow 3.4: both DAGs below run there with that setting, and the
> `airflow.decorators` and `airflow.models.Variable` imports still work but are deprecated in favour of
> `airflow.sdk`.

### Modern Airflow (TaskFlow API)

```python
# dags/ecommerce_etl.py
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from airflow.decorators import dag, task        # Airflow 3: from airflow.sdk import dag, task, Variable
from airflow.models import Variable
from airflow.providers.postgres.hooks.postgres import PostgresHook
import requests

RAW = Path("/data/raw/orders")   # shared storage (S3/GCS in production)

DEFAULT_ARGS = {
    "owner": "data-team",
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "max_retry_delay": timedelta(hours=1),
    "email_on_failure": True,                # needs an smtp_default connection; deprecated in
    "email": ["data-alerts@company.com"],    # Airflow 3 in favour of on_failure_callback=SmtpNotifier(...)
}


@dag(
    dag_id="ecommerce_daily_etl",
    description="Daily ETL: extract orders from API, load to DW",
    schedule="0 3 * * *",          # 3 AM UTC every day
    start_date=datetime(2024, 1, 1),
    catchup=False,                  # don't backfill past runs on deploy
    max_active_runs=1,              # only one run at a time
    default_args=DEFAULT_ARGS,
    tags=["ecommerce", "daily"],
)
def ecommerce_daily_etl():

    @task()
    def extract_orders(logical_date=None) -> dict:
        """Extract one day of orders to storage; XCom carries only the path and count."""
        date_str = logical_date.strftime("%Y-%m-%d")
        response = requests.get(
            "https://api.ecommerce.com/orders",
            params={"date": date_str, "per_page": 1000},
            # Jinja like {{ var.value.api_token }} is not rendered inside a task body
            headers={"Authorization": f"Bearer {Variable.get('api_token')}"},
            timeout=30,
        )
        response.raise_for_status()
        orders = response.json()["orders"]
        path = RAW / f"{date_str}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(orders))
        print(f"Extracted {len(orders)} orders for {date_str}")
        return {"path": str(path), "date": date_str, "count": len(orders)}

    @task()
    def validate_orders(extracted: dict) -> dict:
        """Validate extracted data quality."""
        orders = json.loads(Path(extracted["path"]).read_text())
        errors = []

        for order in orders:
            if not order.get("id"):
                errors.append(f"Missing id: {order}")
            # APIs often send decimals as strings ("10.50"); comparing a str with 0 raises TypeError
            if float(order.get("total", 0)) < 0:
                errors.append(f"Negative total: {order.get('id')}")

        if errors:
            raise ValueError(f"Validation failed: {errors[:5]}")

        # Check completeness
        if len(orders) == 0:
            raise ValueError(f"No orders extracted for {extracted['date']}")

        print(f"Validated {len(orders)} orders — all pass")
        return extracted

    @task()
    def transform_orders(validated: dict) -> str:
        """Transform and clean order data; return the path of the cleaned file."""
        orders = json.loads(Path(validated["path"]).read_text())
        transformed = []
        for order in orders:
            transformed.append({
                "id": order["id"],
                "customer_id": order["customer"]["id"],
                "status": order["status"].lower().strip(),
                "total": round(float(order["total"]), 2),
                "created_at": order["created_at"],
                "source": order.get("source", "web"),
                # Timezone-aware: a naive utcnow() string is read in the DB session's time zone,
                # which put every load time 7 hours off in a test with TimeZone = Asia/Ho_Chi_Minh
                "etl_loaded_at": datetime.now(timezone.utc).isoformat(),
            })
        out = Path(validated["path"]).with_suffix(".clean.json")
        out.write_text(json.dumps(transformed))
        return str(out)

    @task()
    def load_orders(clean_path: str) -> int:
        """Upsert orders into PostgreSQL data warehouse."""
        transformed = json.loads(Path(clean_path).read_text())
        hook = PostgresHook(postgres_conn_id="data_warehouse")
        conn = hook.get_conn()
        cursor = conn.cursor()

        # Idempotent UPSERT
        cursor.executemany("""
            INSERT INTO stg_orders (id, customer_id, status, total, created_at, source, etl_loaded_at)
            VALUES (%(id)s, %(customer_id)s, %(status)s, %(total)s, %(created_at)s, %(source)s, %(etl_loaded_at)s)
            ON CONFLICT (id) DO UPDATE
                SET status        = EXCLUDED.status,
                    total         = EXCLUDED.total,
                    etl_loaded_at = EXCLUDED.etl_loaded_at
        """, transformed)
        conn.commit()
        cursor.close()
        print(f"Upserted {len(transformed)} orders")
        return len(transformed)

    @task()
    def update_metrics(row_count: int, logical_date=None) -> None:
        """Record pipeline metrics."""
        hook = PostgresHook(postgres_conn_id="data_warehouse")
        hook.run("""
            INSERT INTO pipeline_runs (dag_id, run_date, rows_loaded, finished_at)
            VALUES ('ecommerce_daily_etl', %s, %s, NOW())
        """, parameters=(logical_date, row_count))

    # DAG dependency chain
    extracted = extract_orders()
    validated = validate_orders(extracted)
    transformed = transform_orders(validated)
    row_count = load_orders(transformed)
    update_metrics(row_count)


ecommerce_etl_dag = ecommerce_daily_etl()
```

### Incremental loads

```python
@task()
def extract_incremental(**context) -> str:
    """
    Incremental extraction: the rows changed in THIS run's data interval.
    (Not "since the last successful run": if a run fails, its interval is only
    covered when that run is retried or cleared.)
    """
    start = context["data_interval_start"]  # start of this run's window
    end   = context["data_interval_end"]    # end of this run's window

    hook = PostgresHook(postgres_conn_id="source_db")
    # get_df(..., df_type="pandas") in common-sql 1.26+; older providers call it get_pandas_df
    df = hook.get_df("""
        SELECT *
        FROM orders
        WHERE updated_at >= %(start)s
          AND updated_at <  %(end)s
    """, parameters={"start": start, "end": end}, df_type="pandas")

    print(f"Incremental window: {start} → {end}, rows: {len(df)}")
    path = f"/data/bronze/orders/{start:%Y-%m-%d}.parquet"
    df.to_parquet(path)
    return path   # XCom carries the path, not the rows (see Section 5)
```

### Backfilling

```bash
# Run pipeline for a historical date range (Airflow 2)
airflow dags backfill \
    --start-date 2024-01-01 \
    --end-date 2024-03-31 \
    ecommerce_daily_etl

# Airflow 3: the scheduler runs backfills
airflow backfill create --dag-id ecommerce_daily_etl \
    --from-date 2024-01-01 --to-date 2024-03-31

# Reset specific runs
airflow tasks clear -s 2024-01-15 -e 2024-01-15 ecommerce_daily_etl
```

### Dynamic DAGs

```python
# Generate multiple DAGs from config
PIPELINES = [
    {"name": "orders", "table": "orders", "schedule": "0 3 * * *"},
    {"name": "products", "table": "products", "schedule": "0 4 * * 0"},
    {"name": "customers", "table": "customers", "schedule": "0 5 * * *"},
]

def create_dag(config: dict):
    @dag(
        dag_id=f"sync_{config['name']}",
        schedule=config["schedule"],
        start_date=datetime(2024, 1, 1),
        catchup=False,
    )
    def pipeline():
        @task
        def extract(): ...
        @task
        def load(rows): ...      # must accept extract's output, or the DAG fails to import
        load(extract())

    return pipeline()

for cfg in PIPELINES:
    globals()[f"dag_{cfg['name']}"] = create_dag(cfg)
```

## Section 3: dbt (data build tool)

dbt runs SQL-based transformations inside your data warehouse.
It's the T in ELT.

### Project structure

```
my_dbt_project/
├── dbt_project.yml          # project config
├── profiles.yml             # connection config
├── models/
│   ├── staging/             # raw → clean (1:1 with source tables)
│   │   ├── stg_orders.sql
│   │   ├── stg_customers.sql
│   │   └── _sources.yml     # define source tables
│   ├── intermediate/        # complex joins/transformations
│   │   └── int_orders_with_customers.sql
│   └── marts/               # final analytics-ready tables
│       ├── finance/
│       │   └── fct_orders.sql
│       └── marketing/
│           └── dim_customers.sql
├── tests/
│   ├── generic/             # reusable test macros
│   └── singular/            # specific SQL tests
├── macros/                  # reusable SQL macros (Jinja)
└── seeds/                   # small CSV reference data
```

### Staging model

```sql
-- models/staging/stg_orders.sql
-- Clean and rename raw data

WITH source AS (
    SELECT * FROM {{ source('ecommerce', 'raw_orders') }}
),
renamed AS (
    SELECT
        id::INTEGER                              AS order_id,
        customer_id::INTEGER                     AS customer_id,
        LOWER(TRIM(status))                      AS status,
        total::NUMERIC(10, 2)                    AS total_amount,
        created_at::TIMESTAMPTZ                  AS created_at,
        updated_at::TIMESTAMPTZ                  AS updated_at,
        COALESCE(LOWER(source), 'unknown')       AS acquisition_source,
        -- audit columns
        CURRENT_TIMESTAMP                        AS dbt_loaded_at
    FROM source
    WHERE id IS NOT NULL
      AND total >= 0
)
SELECT * FROM renamed
```

### Incremental model

```sql
-- models/marts/finance/fct_orders.sql
-- Incremental: only process new/updated rows

{{
    config(
        materialized='incremental',
        unique_key='order_id',
        incremental_strategy='merge',
        on_schema_change='append_new_columns',
    )
}}
{# Other strategies: 'delete+insert', 'append', and 'insert_overwrite' on some warehouses.
   A SQL "--" comment inside config(...) is a Jinja syntax error. #}

WITH orders AS (
    SELECT * FROM {{ ref('stg_orders') }}
    {% if is_incremental() %}
        -- >= re-reads rows tied at the max; the unique_key merge makes that harmless
        WHERE updated_at >= (SELECT MAX(updated_at) FROM {{ this }})
    {% endif %}
),
customers AS (
    SELECT * FROM {{ ref('stg_customers') }}
),
enriched AS (
    SELECT
        o.order_id,
        o.customer_id,
        c.full_name        AS customer_name,
        c.country          AS customer_country,
        c.segment          AS customer_segment,
        o.status,
        o.total_amount,
        o.acquisition_source,
        o.created_at,
        o.updated_at,      -- the is_incremental() filter reads MAX(updated_at) from this table
        -- Caveat: only orders whose updated_at moved are re-read, so a change in
        -- stg_customers alone (a new country) never reaches existing rows here.
        -- Schedule a periodic --full-refresh, or widen the filter with a lookback.
        -- Derived metrics
        CASE
            WHEN o.total_amount >= 1000 THEN 'high_value'
            WHEN o.total_amount >= 100  THEN 'medium_value'
            ELSE 'low_value'
        END AS order_tier,
        EXTRACT(DOW FROM o.created_at) IN (0, 6) AS is_weekend_order
    FROM orders o
    LEFT JOIN customers c ON o.customer_id = c.customer_id
)
SELECT * FROM enriched
```

### dbt tests

```yaml
# models/staging/_sources.yml
version: 2

sources:
  - name: ecommerce
    database: my_database
    schema: raw
    tables:
      - name: raw_orders
        columns:
          - name: id
            tests:
              - not_null
              - unique
          - name: status
            tests:
              - not_null
          - name: total
            tests:
              - not_null
              - dbt_utils.expression_is_true:     # needs dbt_utils in packages.yml
                  arguments:                      # dbt 1.10+: test arguments go under
                    expression: ">= 0"            # arguments; older versions take them directly
      - name: customers                       # read by stg_customers and the snapshot

# models/marts/_models.yml
version: 2
models:
  - name: stg_orders
    columns:
      - name: status
        tests:
          # Test the cleaned value: raw status still has mixed case ('Completed')
          - accepted_values:
              arguments:
                values: ['pending', 'completed', 'cancelled', 'refunded']
  - name: fct_orders
    description: "One row per order with enriched customer data"
    columns:
      - name: order_id
        tests:
          - unique
          - not_null
      - name: customer_id
        tests:
          - not_null
          - relationships:
              arguments:
                to: ref('dim_customers')
                field: customer_id
```

### Macros (reusable SQL)

```sql
-- macros/generate_surrogate_key.sql
{% macro generate_surrogate_key(fields) %}
    MD5(CONCAT_WS('|',
        {% for field in fields %}
            COALESCE(CAST({{ field }} AS TEXT), '_null_')
            {% if not loop.last %}, {% endif %}
        {% endfor %}
    ))
{% endmacro %}

-- Usage in a model:
SELECT
    {{ generate_surrogate_key(['order_id', 'product_id']) }} AS order_item_key,
    order_id,
    product_id
FROM order_items
```

```bash
# dbt commands
dbt run                             # run all models
dbt run --select fct_orders         # run one model
dbt run --select staging.*          # run all staging models
dbt run --select +fct_orders        # run fct_orders + all its dependencies
dbt test                            # run all tests
dbt docs generate && dbt docs serve # generate lineage graph
dbt debug                           # test connection
```

## Section 4: Extracting from APIs with Python

```python
# extractors/api_extractor.py
import time
import logging
import requests
from dataclasses import dataclass
from typing import Iterator

logger = logging.getLogger(__name__)

@dataclass
class PaginatedExtractor:
    base_url: str
    api_key: str
    page_size: int = 100
    max_retries: int = 3
    backoff_factor: float = 2.0

    def _get_page(self, endpoint: str, params: dict) -> dict:
        url = f"{self.base_url}/{endpoint}"
        for attempt in range(self.max_retries):
            try:
                resp = requests.get(
                    url,
                    params=params,
                    headers={"X-API-Key": self.api_key},
                    timeout=30,
                )
                resp.raise_for_status()
                return resp.json()
            except requests.RequestException as e:
                status = e.response.status_code if e.response is not None else None
                retryable = status is None or status == 429 or status >= 500
                if not retryable or attempt == self.max_retries - 1:
                    raise   # a 401 or 404 will not fix itself; fail at once
                sleep_time = self.backoff_factor ** attempt
                logger.warning(f"Attempt {attempt+1} failed: {e}. Retrying in {sleep_time}s")
                time.sleep(sleep_time)

    def extract_all(self, endpoint: str, filters: dict = {}) -> Iterator[dict]:
        """Extract all pages from a paginated API."""
        page = 1
        total_records = 0

        while True:
            params = {"page": page, "per_page": self.page_size, **filters}
            data = self._get_page(endpoint, params)

            records = data.get("data", [])
            if not records:
                break

            yield from records
            total_records += len(records)

            # Check pagination
            if len(records) < self.page_size:
                break  # last page
            if data.get("pagination", {}).get("has_next") is False:
                break

            page += 1
            time.sleep(0.1)  # rate limit protection

        logger.info(f"Extracted {total_records} records from {endpoint}")
```

## Section 5: Airflow sensors and triggers

```python
# sensors/wait_for_upstream.py
from airflow.sensors.filesystem import FileSensor  # Airflow 3: airflow.providers.standard.sensors.filesystem
from airflow.providers.common.sql.sensors.sql import SqlSensor  # airflow.sensors.sql no longer exists
from airflow.providers.http.sensors.http import HttpSensor
from airflow.decorators import dag, task
from datetime import datetime, timedelta

@dag(schedule="0 3 * * *", start_date=datetime(2024, 1, 1), catchup=False)
def sensor_examples():

    # 1. Wait for a file to appear (e.g., upstream partner drops a CSV)
    wait_for_file = FileSensor(
        task_id="wait_for_csv",
        filepath="/data/incoming/orders_{{ ds }}.csv",
        poke_interval=60,          # check every 60 seconds
        timeout=3600,              # give up after 1 hour
        mode="reschedule",         # release worker slot while waiting (production pattern)
        soft_fail=False,
    )

    # 2. Wait until a SQL condition is true (e.g., upstream table refreshed)
    wait_for_data = SqlSensor(
        task_id="wait_for_upstream_load",
        conn_id="source_postgres",
        sql="""
            SELECT COUNT(*) > 0
            FROM orders
            WHERE updated_at >= '{{ ds }}'::date          -- a range, so an index on
              AND updated_at <  '{{ ds }}'::date + 1      -- updated_at can be used
              AND status = 'completed'
        """,
        poke_interval=120,
        timeout=7200,
        mode="reschedule",
    )

    # 3. Wait for an external API to become healthy
    wait_for_api = HttpSensor(
        task_id="wait_for_api",
        http_conn_id="source_api",
        endpoint="/health",
        poke_interval=30,
        timeout=600,
        mode="reschedule",
    )

    @task
    def process():
        pass

    wait_for_file >> wait_for_data >> wait_for_api >> process()
```

> XCom Size Warning: XComs are stored in the Airflow metadata database.
> Never pass large DataFrames or lists of thousands of records via XCom.
> Pass only paths, row counts, and metadata. Load data from storage instead.

```python
# BAD: passing a large list via XCom (will slow down the metadata DB)
@task
def extract() -> list[dict]:
    return [row for row in fetch_1_million_rows()]  # DON'T DO THIS

# GOOD: write to storage, pass the path
@task
def extract(**context) -> str:
    date = context["ds"]
    path = f"/data/bronze/orders/{date}/batch.parquet"
    df = fetch_orders(date)
    df.to_parquet(path)
    return path  # pass path, not data

@task
def transform(parquet_path: str) -> str:
    df = pd.read_parquet(parquet_path)
    # ... transform ...
    out_path = parquet_path.replace("bronze", "silver")
    df.to_parquet(out_path)
    return out_path
```

## Section 6: dbt snapshots (SCD type 2)

dbt has a built-in feature for Slowly Changing Dimensions.

```sql
-- snapshots/snap_customers.sql
{% snapshot snap_customers %}
{{
    config(
        target_schema = 'snapshots',
        unique_key     = 'customer_id',
        strategy       = 'timestamp',
        updated_at     = 'updated_at',
    )
}}
SELECT
    id AS customer_id,
    full_name,
    email,
    country,
    segment,
    updated_at
FROM {{ source('ecommerce', 'customers') }}
{% endsnapshot %}
```

```bash
dbt snapshot   # creates/updates the snapshot table
# strategy='timestamp' only sees changes that also bump updated_at; a row edited without
# touching updated_at is never versioned. If the source does not maintain updated_at
# reliably, use strategy='check' with check_cols=['country', 'segment'].
# dbt adds:
#   dbt_scd_id       -- unique key for this version
#   dbt_updated_at   -- the source updated_at of this version (used internally by dbt)
#   dbt_valid_from   -- when this version became active
#   dbt_valid_to     -- when this version was superseded (NULL = current)
#   dbt_is_deleted   -- only with hard_deletes='new_record' (dbt 1.9+): TRUE on the deletion row
```

```sql
-- Query: what country was customer 42 in at the start of 2024-03-01?
-- Half-open [valid_from, valid_to): on a change day exactly one version matches.
SELECT country
FROM snapshots.snap_customers
WHERE customer_id = 42
  AND dbt_valid_from <= TIMESTAMP '2024-03-01 00:00'
  AND (dbt_valid_to > TIMESTAMP '2024-03-01 00:00' OR dbt_valid_to IS NULL);
```

## Section 7: dbt seeds (small reference data)

`seeds/country_codes.csv` (CSV has no comment syntax, so the file starts with the header):

```csv
country_code,country_name,region
US,United States,Americas
UK,United Kingdom,Europe
DE,Germany,Europe
JP,Japan,Asia
SG,Singapore,Asia
```

```bash
dbt seed   # loads CSV into a table in your DW
```

```sql
-- models/staging/stg_orders_with_region.sql
-- Orders carry no country; it comes from the customer
SELECT
    o.*,
    c.country,
    cc.country_name,
    cc.region
FROM {{ ref('stg_orders') }} o
LEFT JOIN {{ ref('stg_customers') }} c ON o.customer_id = c.customer_id
LEFT JOIN {{ ref('country_codes') }} cc ON c.country = cc.country_code
```

## Exercises

### Exercise 1: Airflow DAG
Build a DAG that:
- Extracts data from [JSONPlaceholder API](https://jsonplaceholder.typicode.com/)
- Validates required fields are present
- Loads to PostgreSQL with upsert
- Runs daily, handles retries, sends email on failure

### Exercise 2: Incremental dbt model
Build a dbt project with:
- Staging models for orders + customers
- An incremental `fct_orders` model
- Schema tests: not_null, unique, accepted_values, relationships
- Docs with model descriptions

### Exercise 3: Pipeline idempotency test
Run your Airflow DAG for the same date twice.
Verify the target table has the same number of rows (upsert, not append).

## Interview Q&A

Answer aloud first, then open the answer.

1. What is the difference between ETL and ELT?
   <details><summary>Answer</summary>

   ETL transforms data in a separate engine before loading it into the target. ELT loads raw data first and transforms it inside the warehouse with SQL. ELT keeps the raw data for reprocessing and uses warehouse compute; ETL is used when data must be cleaned or masked before it lands.

   </details>

2. What does idempotency mean for a pipeline?
   <details><summary>Answer</summary>

   Running the same task for the same input or interval any number of times leaves the target exactly as one run would: no duplicates, no double counting. You get it from deterministic inputs (interval bounds, not `now()`) and overwrite-partition or upsert writes.

   </details>

3. What is Airflow's `data_interval_start`?
   <details><summary>Answer</summary>

   The inclusive start of the data interval a run covers. For a daily DAG, the run for 2024-01-15 has start 2024-01-15T00:00 and end 2024-01-16T00:00, and it executes after the end. That is the Airflow 2 default; in Airflow 3 a cron schedule gives `start == end` unless you use `CronDataIntervalTimetable`.

   </details>

4. What does `catchup=False` do?
   <details><summary>Answer</summary>

   The scheduler does not create runs for past intervals between `start_date` (or the last run) and now; only the most recent interval is scheduled. You can still backfill explicitly.

   </details>

5. What is an incremental dbt model?
   <details><summary>Answer</summary>

   A model that, after its first build, processes only new or changed rows (filtered inside `is_incremental()`, e.g. `updated_at >= max(updated_at)` in the target) and merges them into the existing table. A `unique_key` makes reruns upserts instead of duplicates.

   </details>

6. What is `{{ ref() }}` in dbt?
   <details><summary>Answer</summary>

   A reference to another model. dbt resolves it to the right schema and table for the target environment and uses it to build the dependency graph (run order and lineage).

   </details>

7. What is a dbt source test?
   <details><summary>Answer</summary>

   Tests declared in YAML on a `source`, i.e. a raw table loaded outside dbt: `not_null`, `unique`, and freshness (`loaded_at_field` with warn/error thresholds). They catch upstream problems before any model is built.

   </details>

8. How does `ON CONFLICT DO UPDATE` enable idempotent loads?
   <details><summary>Answer</summary>

   If the key already exists, the row is updated instead of failing or duplicating, so loading the same batch twice leaves the same table. It needs a unique constraint on the natural key. Add `WHERE target.updated_at < EXCLUDED.updated_at` so older data never overwrites newer data.

   </details>

9. What is XCom in Airflow?
   <details><summary>Answer</summary>

   Airflow's way to pass small values between tasks through its metadata database (TaskFlow return values use it). Use it for metadata such as paths and counts, not datasets.

   </details>

10. When would you use a full refresh vs incremental load?
   <details><summary>Answer</summary>

   Full refresh when the table is small, the logic changed (history must be recomputed), or the source cannot identify changes (hard deletes, no reliable `updated_at`). Incremental when the table is large and the source exposes reliable change markers; schedule an occasional full refresh to correct drift.

   </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| Pipeline produces duplicates on re-run | Use `INSERT ... ON CONFLICT DO UPDATE` (upsert) for every load; never plain `INSERT` for idempotent pipelines |
| XCom passes large DataFrames between tasks | Write data to S3/filesystem; pass only the file path via XCom |
| `catchup=True` triggers hundreds of back-runs on deploy | Set `catchup=False` for new DAGs; use `start_date` in the past only when you explicitly need backfill |
| Task times out waiting for upstream file/sensor | Use `mode="reschedule"` on sensors (releases worker slot); set `timeout` to alert on SLA breach rather than block indefinitely |
| dbt incremental model reprocesses all history | Ensure `is_incremental()` check uses a column that actually advances (`updated_at`); verify the column is indexed on the target table |
| dbt test `unique` passes but duplicates exist in prod | Add `unique_combination_of_columns` test for composite keys; verify `unique_key` in incremental config matches the natural PK |
| Airflow worker dies mid-task; job runs twice | Make all tasks idempotent (upsert + overwrite partition); use `ON CONFLICT DO NOTHING` for append-only sinks |
| Backfill overwrites non-idempotent downstream targets | Parameterize all writes by `data_interval_start`; use `replaceWhere` / partition-overwrite instead of full-table overwrite |
| API rate limit causes extraction failures | Add `time.sleep` between pages; implement exponential backoff with jitter; cache successful pages to avoid re-fetching |
| Schema change in source breaks staging model | Add `on_schema_change='append_new_columns'` to incremental config; use Bronze raw layer to absorb changes before staging |
| dbt `ref()` circular dependency error | Restructure models into staging → intermediate → mart layers; never have staging models reference mart models |
| Airflow metadata DB slowdown from too many task logs | Enable log rotation; use remote logging (S3/GCS); periodically run `airflow db clean` |

## GitHub practice repos

| Repo | Stars | What to do |
|------|----|-----------|
| [DataTalksClub/data-engineering-zoomcamp](https://github.com/DataTalksClub/data-engineering-zoomcamp) | 47k | Weeks 02 & 04: Airflow/Kestra orchestration homework + dbt analytics engineering module with NYC Taxi dataset |
| [dbt-labs/jaffle-shop-classic](https://github.com/dbt-labs/jaffle-shop-classic) | 543 | The official dbt "hello world" project: staging models, marts, schema tests, seeds. Compare your Pillar 5 dbt project structure against this |
| [josephmachado/data_engineering_best_practices](https://github.com/josephmachado/data_engineering_best_practices) | 228 | Sample project showing idempotency, CI/CD, data quality, alerting: the production-readiness checklist in code |
| [alanchn31/Data-Engineering-Projects](https://github.com/alanchn31/Data-Engineering-Projects) | 1.1k | Multiple self-contained pipelines (Airflow + Postgres, Spark + S3): see alternative pipeline design patterns |
| [josephmachado/socialetl](https://github.com/josephmachado/socialetl) | 54 | Pipeline design patterns: fan-out, retry, idempotency: maps to the "Pipeline Properties" section |
| [shiningflash/data-engineering-practice-problems](https://github.com/shiningflash/data-engineering-practice-problems) | 14 | "ETL Reliability" scenario: jobs that silently skip records; "Schema Drift" scenario, JSON fields added mid-release |

## Key links

- https://airflow.apache.org/docs/apache-airflow/stable/
- https://docs.getdbt.com/docs/introduction
- https://www.startdataengineering.com/post/design-patterns-modern-data-pipelines/
