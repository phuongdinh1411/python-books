# MySQL vs PostgreSQL: deep comparison

> Who this is for: Data engineers who need to choose between the two, migrate from one to the other, or explain the differences in a technical interview.
> Companion to: [Pillar 2: PostgreSQL Deep Dive](../02-postgresql-deep-dive/README.md)

## Table of contents

1. [The 30-second summary](#1-the-30-second-summary)
2. [Architecture](#2-architecture)
3. [Data types](#3-data-types)
4. [SQL conformance & syntax differences](#4-sql-conformance--syntax-differences)
5. [Indexes](#5-indexes)
6. [Transactions & concurrency (MVCC)](#6-transactions--concurrency-mvcc)
7. [JSON support](#7-json-support)
8. [Full-text search](#8-full-text-search)
9. [Partitioning](#9-partitioning)
10. [Replication & high availability](#10-replication--high-availability)
11. [Performance & query optimization](#11-performance--query-optimization)
12. [Schema & object model](#12-schema--object-model)
13. [Extensions & ecosystem](#13-extensions--ecosystem)
14. [Security](#14-security)
15. [Operational differences](#15-operational-differences)
16. [When to choose which](#16-when-to-choose-which)
17. [Migration guide: MySQL → PostgreSQL](#17-migration-guide-mysql--postgresql)
18. [Interview cheat sheet](#18-interview-cheat-sheet)

## 1. The 30-second summary

```
MySQL:
  - Originated 1995 (Sun → Oracle); world's most deployed open-source DB
  - Optimized for fast reads, web workloads (LAMP stack)
  - Simpler to operate; broad hosting support
  - Historically weak on standards compliance and advanced features
  - MySQL 8.0 closed many gaps (window functions, CTEs, roles)

PostgreSQL:
  - Originated 1986 (UC Berkeley); "world's most advanced open-source RDBMS"
  - Full SQL standards compliance; richest feature set
  - Superior for complex queries, analytics, geospatial, JSON documents
  - More complex to tune; steeper learning curve
  - First choice for data engineering workloads

Rule of thumb:
  Simple web app / read-heavy / need cheapest hosting → MySQL
  Complex queries / analytics / extensibility / correctness → PostgreSQL
```

## 2. Architecture

### Storage engines

```
MySQL has PLUGGABLE storage engines — the same SQL layer sits on top of
multiple physical storage implementations:

  InnoDB   (default since 5.5) — ACID, foreign keys, row-level locking
  MyISAM   (legacy)            — no transactions, table-level locking, faster reads
  Memory                       — in-memory only, lost on restart
  Archive                      — compressed, INSERT only, no UPDATE/DELETE
  NDB      (MySQL Cluster)     — distributed in-memory

PostgreSQL has ONE storage engine — the heap — but it's highly configurable:
  - All tables are heap files
  - WAL (Write-Ahead Log) for crash recovery
  - MVCC built into the core storage layer (not bolted on)
  - Table Access Methods API (PG 12+) allows custom storage, e.g. columnar extensions
```

### Process model

```
MySQL:
  - Thread-per-connection model
  - Connection = OS thread
  - Thread pool available (MySQL Enterprise / MariaDB)
  - Lower per-connection memory overhead

PostgreSQL:
  - Process-per-connection model
  - Connection = forked OS process (~5-10 MB each)
  - Shared memory (shared_buffers) accessed by all processes
  - Requires PgBouncer for connection pooling at scale
  - Higher per-connection overhead → pooling is not optional for >100 connections
```

### Memory architecture

```
MySQL:
  innodb_buffer_pool_size    — cache for InnoDB data + indexes (set to 70-80% RAM)
  key_buffer_size            — MyISAM index cache (legacy)
  query_cache                — deprecated in 8.0 (caused contention, removed)
  sort_buffer_size           — per-connection sort memory
  join_buffer_size           — per-connection join memory

PostgreSQL:
  shared_buffers             — shared page cache (25% of RAM)
  work_mem                   — per-operation sort/hash memory (multiply by connections!)
  effective_cache_size       — planner hint for OS page cache (75% of RAM)
  maintenance_work_mem       — VACUUM, CREATE INDEX, ALTER TABLE
  wal_buffers                — WAL write-ahead buffer
```

## 3. Data types

### Comparison table

| Category | MySQL | PostgreSQL | Winner |
|----------|-------|-----------|--------|
| Integer | TINYINT, SMALLINT, MEDIUMINT, INT, BIGINT | SMALLINT, INTEGER, BIGINT | PG (cleaner, standard) |
| Auto-increment | `INT AUTO_INCREMENT` | `SERIAL` / `BIGSERIAL` / `IDENTITY` | PG (IDENTITY is SQL standard) |
| Floating point | FLOAT, DOUBLE, DECIMAL | REAL, DOUBLE PRECISION, NUMERIC | Tie |
| String | CHAR, VARCHAR, TEXT, TINYTEXT, MEDIUMTEXT, LONGTEXT | CHAR, VARCHAR, TEXT | PG (TEXT is unlimited, no size variants) |
| Binary | BINARY, VARBINARY, BLOB variants | BYTEA | MySQL (BLOB variants useful) |
| Date/Time | DATE, TIME, DATETIME, TIMESTAMP, YEAR | DATE, TIME, TIMETZ, TIMESTAMP, TIMESTAMPTZ, INTERVAL | PG (TIMESTAMPTZ and INTERVAL) |
| Boolean | TINYINT(1) (no native BOOL) | BOOLEAN (true native) | PG |
| JSON | JSON (validated, binary storage) | `json` (text) + `jsonb` (binary, GIN-indexable) | PG |
| Arrays | ❌ No native arrays | ✅ `INTEGER[]`, `TEXT[]`, any type | PG |
| UUID | VARCHAR(36) or BINARY(16) | `UUID` native type | PG |
| Enum | `ENUM('a','b','c')` (fast, stored as int) | `ENUM` type or CHECK constraint | MySQL (simpler ENUM) |
| Geometric/Spatial | Geometry types (limited) | PostGIS extension (industry standard) | PG + PostGIS |
| Range types | ❌ No | `INT4RANGE`, `TSTZRANGE`, `DATERANGE`, etc. | PG |
| Network | VARCHAR | `INET`, `CIDR`, `MACADDR` | PG |
| Custom types | Limited | `CREATE TYPE` (composite, enum, domain, range) | PG |

### Critical datetime difference

```sql
-- MySQL DATETIME has NO time zone awareness
-- Stores and returns exactly what you put in — no conversion
INSERT INTO events (created_at) VALUES ('2024-01-15 10:00:00');
-- Retrieved as '2024-01-15 10:00:00' regardless of server timezone

-- MySQL TIMESTAMP converts TO/FROM UTC based on session timezone
-- Max value: 2038-01-19 (Unix timestamp limit!) ← CRITICAL BUG risk
INSERT INTO events (created_at) VALUES (NOW());
-- Stored as UTC, returned in session timezone

-- PostgreSQL TIMESTAMPTZ always stores UTC, displays in session timezone
-- No 2038 problem. Use this for EVERYTHING.
INSERT INTO events (created_at) VALUES (NOW());
-- Stored as UTC, converted on retrieval — always consistent

-- PostgreSQL INTERVAL — no equivalent in MySQL
SELECT NOW() - INTERVAL '7 days';          -- PG
SELECT DATE_SUB(NOW(), INTERVAL 7 DAY);    -- MySQL (different syntax)
SELECT AGE('2024-01-15', '2023-06-01');    -- PG: returns '7 months 14 days'
```

## 4. SQL conformance & syntax differences

### Window functions

```sql
-- Both support window functions (MySQL 8.0+, PostgreSQL since 8.4)

-- MySQL 8.0+
SELECT
    id,
    total,
    ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at) AS rn,
    SUM(total) OVER (PARTITION BY customer_id) AS customer_total
FROM orders;

-- PostgreSQL (identical syntax — PG was first)
SELECT
    id,
    total,
    ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY created_at) AS rn,
    SUM(total) OVER (PARTITION BY customer_id) AS customer_total
FROM orders;

-- PostgreSQL-only: FILTER clause (much cleaner than CASE WHEN)
SELECT
    COUNT(*) FILTER (WHERE status = 'completed') AS completed,
    COUNT(*) FILTER (WHERE status = 'cancelled') AS cancelled
FROM orders;
-- MySQL equivalent (verbose):
SELECT
    SUM(CASE WHEN status = 'completed' THEN 1 ELSE 0 END) AS completed,
    SUM(CASE WHEN status = 'cancelled' THEN 1 ELSE 0 END) AS cancelled
FROM orders;
```

### CTEs

```sql
-- Both support CTEs (MySQL 8.0+)

-- Recursive CTE — both support
WITH RECURSIVE org AS (
    SELECT id, name, manager_id, 0 AS depth FROM employees WHERE manager_id IS NULL
    UNION ALL
    SELECT e.id, e.name, e.manager_id, o.depth + 1
    FROM employees e JOIN org o ON e.manager_id = o.id
)
SELECT * FROM org;

-- PostgreSQL-ONLY: Writable CTEs (INSERT/UPDATE/DELETE in CTE)
WITH deleted AS (
    DELETE FROM orders WHERE status = 'cancelled' AND created_at < NOW() - INTERVAL '1 year'
    RETURNING *
)
INSERT INTO orders_archive SELECT * FROM deleted;
-- MySQL cannot do DML in CTEs
```

### UPSERT

```sql
-- MySQL: ON DUPLICATE KEY UPDATE
INSERT INTO products (id, name, price, stock)
VALUES (1, 'Laptop', 999.99, 100)
ON DUPLICATE KEY UPDATE
    price = VALUES(price),
    stock = VALUES(stock);

-- PostgreSQL: ON CONFLICT (cleaner, more explicit)
INSERT INTO products (id, name, price, stock)
VALUES (1, 'Laptop', 999.99, 100)
ON CONFLICT (id) DO UPDATE
    SET price = EXCLUDED.price,
        stock = EXCLUDED.stock;

-- PostgreSQL: ON CONFLICT DO NOTHING
INSERT INTO customers (email, name)
VALUES ('alice@example.com', 'Alice')
ON CONFLICT (email) DO NOTHING;

-- MySQL equivalent (using IGNORE — less explicit)
INSERT IGNORE INTO customers (email, name)
VALUES ('alice@example.com', 'Alice');
```

### String comparison

```sql
-- MySQL: case-INSENSITIVE by default (depends on collation)
SELECT * FROM customers WHERE name = 'alice';   -- matches 'Alice', 'ALICE'

-- PostgreSQL: case-SENSITIVE by default
SELECT * FROM customers WHERE name = 'alice';   -- only matches 'alice'
SELECT * FROM customers WHERE name ILIKE 'alice'; -- case-insensitive in PG

-- MySQL: use BINARY for case-sensitive
SELECT * FROM customers WHERE BINARY name = 'alice';

-- Collation in MySQL (affects sort order AND comparison)
-- utf8mb4_general_ci  → case-insensitive (default)
-- utf8mb4_bin         → binary/case-sensitive
-- utf8mb4_unicode_ci  → case-insensitive, unicode-correct
```

### LIMIT / OFFSET

```sql
-- MySQL
SELECT * FROM orders ORDER BY id LIMIT 20 OFFSET 40;
-- MySQL also supports: LIMIT offset, count
SELECT * FROM orders ORDER BY id LIMIT 40, 20;  -- offset=40, count=20

-- PostgreSQL
SELECT * FROM orders ORDER BY id LIMIT 20 OFFSET 40;
-- PostgreSQL also supports FETCH (SQL standard)
SELECT * FROM orders ORDER BY id FETCH FIRST 20 ROWS ONLY;
SELECT * FROM orders ORDER BY id OFFSET 40 ROWS FETCH NEXT 20 ROWS ONLY;
```

### GROUP BY strictness

```sql
-- MySQL (non-strict mode default): allows selecting non-aggregated columns
-- not in GROUP BY — returns arbitrary values (a bug in disguise)
SELECT customer_id, name, SUM(total)   -- 'name' not in GROUP BY
FROM orders
GROUP BY customer_id;   -- MySQL allows this! Returns random 'name' value

-- PostgreSQL: strictly enforces SQL standard
SELECT customer_id, name, SUM(total)   -- ERROR: 'name' must appear in GROUP BY
FROM orders
GROUP BY customer_id;
-- Fix:
SELECT customer_id, MAX(name), SUM(total)
FROM orders
GROUP BY customer_id;

-- MySQL strict mode (enable in production!):
SET sql_mode = 'STRICT_ALL_TABLES,ONLY_FULL_GROUP_BY';
```

### Other syntax differences

```sql
-- Auto-increment
-- MySQL:
CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY);
-- PostgreSQL:
CREATE TABLE users (id SERIAL PRIMARY KEY);           -- legacy
CREATE TABLE users (id INT GENERATED ALWAYS AS IDENTITY PRIMARY KEY);  -- SQL standard

-- String concatenation
-- MySQL: CONCAT() function only (|| is OR in MySQL!)
SELECT CONCAT(first_name, ' ', last_name) FROM users;
-- PostgreSQL: both || operator AND CONCAT()
SELECT first_name || ' ' || last_name FROM users;
SELECT CONCAT(first_name, ' ', last_name) FROM users;

-- Backtick vs double-quote identifiers
-- MySQL: uses backticks `table_name`
SELECT `order` FROM `orders`;
-- PostgreSQL: uses double quotes "table_name" (SQL standard)
SELECT "order" FROM "orders";

-- IFNULL vs COALESCE
-- MySQL: IFNULL(col, default) — only 2 args
SELECT IFNULL(phone, 'N/A') FROM customers;
-- PostgreSQL: COALESCE(col1, col2, ...) — any number of args (also works in MySQL 8)
SELECT COALESCE(phone, mobile, 'N/A') FROM customers;

-- IF() function
-- MySQL: IF(condition, true_val, false_val)
SELECT IF(total > 100, 'high', 'low') FROM orders;
-- PostgreSQL: no IF() — use CASE WHEN
SELECT CASE WHEN total > 100 THEN 'high' ELSE 'low' END FROM orders;
```

## 5. Indexes

### Index types comparison

| Index Type | MySQL (InnoDB) | PostgreSQL | Notes |
|------------|---------------|-----------|-------|
| B-Tree | ✅ Default | ✅ Default | Equivalent |
| Hash | ✅ (adaptive, auto) | ✅ (explicit, equality only) | MySQL auto-creates in memory; PG explicit |
| Full-Text | ✅ FULLTEXT index | ✅ GIN on tsvector | PG has stemming, ranking, and per-language dictionaries |
| Spatial | ✅ SPATIAL index (R-tree) | ✅ GiST (PostGIS) | PostGIS has far more spatial functions and types |
| GIN | ❌ No | ✅ Arrays, JSONB, full-text | PG unique |
| GiST | ❌ No | ✅ Ranges, geometry, fuzzy | PG unique |
| BRIN | ❌ No | ✅ Time-series, huge sorted tables | PG unique |
| Partial index | ❌ No | ✅ `WHERE` clause on index | PG unique: small focused indexes |
| Expression index | Limited | ✅ Index on `LOWER(col)`, functions | MySQL 8.0.13+ supports functional key parts; PG has had expression indexes much longer and allows partial ones too |
| Covering index | ✅ Composite index; every secondary index also carries the PK | ✅ `INCLUDE` clause (PG 11+) or composite index | Both support |
| Invisible index | ✅ (MySQL 8.0) | ❌ No | MySQL unique: test without dropping |
| Descending index | ✅ | ✅ | Both support |

### Clustered vs heap

```
MySQL InnoDB:
  - PRIMARY KEY = CLUSTERED index (table IS the B-tree, ordered by PK)
  - Data rows physically stored in PK order
  - Secondary indexes store the PK value as the row pointer
  - UUID as PK causes random I/O + fragmentation (use INT or ordered UUID)
  - Very fast range scans on PK

PostgreSQL:
  - ALL tables are HEAP (unordered, row-oriented pages)
  - ALL indexes are separate structures pointing to heap (ctid = page+slot)
  - No clustered index by default
  - CLUSTER command physically reorders heap by an index (one-time, not maintained)
  - Secondary indexes scan the index then fetch heap pages (slower for range scans)
  - Index-Only Scans avoid heap fetch when all needed columns are in index
```

```sql
-- PostgreSQL: partial index (MySQL cannot do this)
-- Only indexes pending orders — tiny, fast index for a common filter
CREATE INDEX idx_orders_pending ON orders (created_at)
WHERE status = 'pending';

-- PostgreSQL: expression index (MySQL limited support)
CREATE INDEX idx_customers_email_lower ON customers (LOWER(email));
-- Now this uses the index:
SELECT * FROM customers WHERE LOWER(email) = 'alice@example.com';

-- MySQL: closest equivalent
ALTER TABLE customers ADD INDEX idx_email ((LOWER(email)));  -- MySQL 8.0 functional index
```

## 6. Transactions & concurrency (MVCC)

### MVCC implementation

```
Both MySQL InnoDB and PostgreSQL use MVCC (Multi-Version Concurrency Control)
but implement it very differently:

MySQL InnoDB MVCC:
  - Undo log: old row versions stored in a separate undo log segment
  - Each row has hidden fields: DB_TRX_ID, DB_ROLL_PTR
  - Read view: snapshot created at first read of a transaction
  - Purge thread: background process cleans up old undo log entries
  - MVCC only for READ COMMITTED and REPEATABLE READ isolation levels

PostgreSQL MVCC:
  - In-heap versioning: ALL versions of a row stored in the heap itself
  - Each row version has xmin (created by txn) and xmax (deleted by txn)
  - Visibility: each query checks xmin/xmax against its snapshot
  - VACUUM: reclaims dead tuples (freed space stays in heap, doesn't return to OS)
  - VACUUM FULL: rewrites table to new file (locks table — use sparingly)

Key difference:
  MySQL: old versions go to undo log → purge eventually reclaims space
  PostgreSQL: old versions stay in heap → VACUUM reclaims space within heap
  PostgreSQL can suffer table bloat on high-UPDATE tables without proper VACUUM
```

### Isolation levels

```sql
-- Both support 4 isolation levels, but defaults differ:
-- MySQL default:    REPEATABLE READ
-- PostgreSQL default: READ COMMITTED

-- READ UNCOMMITTED — dirty reads possible (MySQL only; PG treats as READ COMMITTED)
-- READ COMMITTED   — no dirty reads; non-repeatable reads possible
-- REPEATABLE READ  — no dirty/non-repeatable reads; phantom reads possible (MySQL)
--                    PostgreSQL REPEATABLE READ actually provides SNAPSHOT isolation
--                    (stronger than SQL standard — phantoms prevented too)
-- SERIALIZABLE     — full isolation; PostgreSQL uses SSI (Serializable Snapshot Isolation)
--                    MySQL uses traditional locking for SERIALIZABLE

-- Set in MySQL:
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
SET SESSION TRANSACTION ISOLATION LEVEL REPEATABLE READ;

-- Set in PostgreSQL:
SET TRANSACTION ISOLATION LEVEL READ COMMITTED;
BEGIN ISOLATION LEVEL SERIALIZABLE;
```

### Locking

```sql
-- MySQL: SELECT ... FOR UPDATE
SELECT * FROM orders WHERE id = 1 FOR UPDATE;        -- exclusive row lock
SELECT * FROM orders WHERE id = 1 FOR SHARE;         -- shared lock (8.0)
SELECT * FROM orders WHERE id = 1 LOCK IN SHARE MODE; -- shared lock (pre-8.0)

-- PostgreSQL: SELECT ... FOR UPDATE
SELECT * FROM orders WHERE id = 1 FOR UPDATE;        -- exclusive row lock
SELECT * FROM orders WHERE id = 1 FOR SHARE;         -- shared lock
SELECT * FROM orders WHERE id = 1 FOR NO KEY UPDATE; -- weaker exclusive (allows FK checks)
SELECT * FROM orders WHERE id = 1 FOR KEY SHARE;     -- weakest (FK checks only)

-- PostgreSQL advisory locks (no MySQL equivalent)
-- Application-level distributed locks using the DB as coordinator
SELECT pg_advisory_lock(123456789);     -- session-level exclusive lock
SELECT pg_try_advisory_lock(123456789); -- non-blocking attempt
SELECT pg_advisory_unlock(123456789);
```

### Deadlock handling

```sql
-- Both detect deadlocks automatically and kill one transaction

-- MySQL: check InnoDB status
SHOW ENGINE INNODB STATUS;
-- Look for: LATEST DETECTED DEADLOCK section

-- PostgreSQL: check log
-- log_lock_waits = on  (logs waits > deadlock_timeout, default 1s)
-- deadlock_timeout = 1s
-- Check pg_locks for current waits:
SELECT
    blocked.pid,
    blocked.query AS blocked_query,
    blocking.pid AS blocking_pid,
    blocking.query AS blocking_query
FROM pg_locks bl
JOIN pg_stat_activity blocked ON bl.pid = blocked.pid
JOIN pg_locks kl ON kl.transactionid = bl.transactionid AND kl.pid != bl.pid
JOIN pg_stat_activity blocking ON kl.pid = blocking.pid
WHERE NOT bl.granted;
```

## 7. JSON support

Both engines store JSON in a parsed binary form. PostgreSQL's advantage is indexing and operators: one GIN index on a `jsonb` column serves containment and key-existence queries on any path, while MySQL indexes one extracted path (or one array) at a time.

### MySQL JSON

```sql
-- MySQL: JSON type (validated at insert, stored in a binary format since 5.7)
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    attributes JSON
);

INSERT INTO products (attributes) VALUES
    ('{"brand": "Apple", "ram": 16, "colors": ["silver", "gray"]}');

-- Access: JSON_EXTRACT or -> shorthand
SELECT
    JSON_EXTRACT(attributes, '$.brand')    AS brand,     -- returns "Apple" (with quotes)
    attributes->>'$.brand'                 AS brand_text, -- returns Apple (without quotes)
    JSON_EXTRACT(attributes, '$.colors[0]') AS first_color
FROM products;

-- Filter
SELECT * FROM products
WHERE JSON_EXTRACT(attributes, '$.brand') = 'Apple';
-- or:
WHERE attributes->>'$.brand' = 'Apple';

-- Modify
UPDATE products
SET attributes = JSON_SET(attributes, '$.on_sale', true, '$.price', 999.99)
WHERE id = 1;

-- Index JSON: MySQL requires generated column for JSON indexing
ALTER TABLE products
    ADD COLUMN brand VARCHAR(100) GENERATED ALWAYS AS (attributes->>'$.brand') STORED;
CREATE INDEX idx_products_brand ON products (brand);

-- MySQL 8.0.13+ also allows a functional index on the expression directly:
-- CREATE INDEX idx_brand ON products ((CAST(attributes->>'$.brand' AS CHAR(100))));
-- MySQL 8.0.17+ multi-valued index for JSON arrays (used by MEMBER OF / JSON_CONTAINS):
-- CREATE INDEX idx_colors ON products ((CAST(attributes->'$.colors' AS CHAR(32) ARRAY)));
-- There is no single index covering every path, the way a GIN index does in PostgreSQL
```

### PostgreSQL JSONB

```sql
-- PostgreSQL: JSONB (binary JSON — decomposed, stored efficiently, fully indexable)
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    attributes JSONB
);

INSERT INTO products (attributes) VALUES
    ('{"brand": "Apple", "ram": 16, "colors": ["silver", "gray"], "specs": {"cpu": "M3"}}');

-- Access operators (much cleaner than MySQL)
SELECT
    attributes -> 'brand'            AS brand_json,     -- returns "Apple" (JSON)
    attributes ->> 'brand'           AS brand_text,     -- returns Apple (text)
    attributes -> 'specs' ->> 'cpu'  AS cpu,            -- nested: M3
    attributes -> 'colors' -> 0      AS first_color,    -- array index
    attributes #>> '{specs,cpu}'     AS cpu_path        -- path operator
FROM products;

-- Filter with @> (containment — uses GIN index!)
SELECT * FROM products WHERE attributes @> '{"brand": "Apple"}';
SELECT * FROM products WHERE attributes ? 'discount';  -- has key?
SELECT * FROM products WHERE attributes @> '{"colors": ["silver"]}';  -- array contains

-- GIN index — indexes ALL paths in JSONB (no generated columns needed!)
CREATE INDEX idx_products_attrs ON products USING GIN (attributes);
-- Now ALL @> and ? queries use the index automatically

-- Specific path index (smaller, faster for one path)
CREATE INDEX idx_products_brand ON products ((attributes ->> 'brand'));

-- Modify
UPDATE products
SET attributes = attributes
    || '{"on_sale": true}'         -- merge (add/overwrite keys)
    - 'discontinued'               -- remove key
WHERE id = 1;

-- Expand JSONB to rows
SELECT id, key, value FROM products, LATERAL jsonb_each_text(attributes);
```

### JSON feature comparison

| Feature | MySQL | PostgreSQL |
|---------|-------|-----------|
| JSON validation on insert | ✅ | ✅ |
| Binary storage | ✅ Binary since 5.7 | ✅ `jsonb` (`json` keeps the raw text) |
| One index covering all paths | ❌ One path or array per index | ✅ GIN on `jsonb` |
| Containment | ✅ `JSON_CONTAINS()` function | ✅ `@>` operator, GIN-indexable |
| Key existence | ✅ `JSON_CONTAINS_PATH()` | ✅ `?`, `?|`, `?&` operators |
| In-place JSON modification | ✅ JSON_SET | ✅ `\|\|` and `-` operators |
| Expand to rows | ✅ JSON_TABLE | ✅ jsonb_each, jsonb_array_elements |
| Path queries | ✅ JSON_PATH (8.0) | ✅ `#>`, `#>>`, jsonb_path_query |
| JSON Schema validation | ✅ `CHECK (JSON_SCHEMA_VALID(...))` (8.0.17+) | ⚠️ Only through an extension such as `pg_jsonschema` |

## 8. Full-text search

```sql
-- MySQL Full-Text Search
-- Requires FULLTEXT index; only on CHAR, VARCHAR, TEXT columns
ALTER TABLE products ADD FULLTEXT INDEX ft_name_desc (name, description);

-- Natural language mode (default)
SELECT *, MATCH(name, description) AGAINST('laptop apple') AS score
FROM products
WHERE MATCH(name, description) AGAINST('laptop apple');

-- Boolean mode (supports +, -, *, "phrases")
SELECT * FROM products
WHERE MATCH(name, description) AGAINST('+laptop -refurbished "apple macbook"' IN BOOLEAN MODE);

-- Limitations:
-- Min word length 3 chars (ft_min_word_len)
-- Stop words filter ('the', 'a', 'is', etc.)
-- No stemming (searches exact words, not stems)
-- No ranking customization
-- English-centric

-- PostgreSQL Full-Text Search
-- Uses tsvector (processed document) and tsquery (search query)
-- Language-aware: stemming, stop words, ranking per language

-- Index
CREATE INDEX idx_products_fts ON products
    USING GIN (to_tsvector('english', name || ' ' || COALESCE(description, '')));

-- Search with ranking
SELECT
    id,
    name,
    ts_rank(to_tsvector('english', name || ' ' || description),
            to_tsquery('english', 'laptop & apple')) AS rank,
    ts_headline('english', name || ' ' || description,
                to_tsquery('english', 'laptop & apple')) AS snippet
FROM products
WHERE to_tsvector('english', name || ' ' || description)
      @@ to_tsquery('english', 'laptop & apple')
ORDER BY rank DESC;

-- Phrase search
WHERE search_vector @@ phraseto_tsquery('english', 'apple macbook pro');

-- Proximity search (within N positions)
WHERE search_vector @@ to_tsquery('english', 'laptop <2> apple');

-- Multilingual (just change the language)
to_tsvector('french', text_column)
to_tsvector('german', text_column)
```

## 9. Partitioning

```sql
-- MySQL Partitioning
-- Partitions are defined at CREATE TABLE time, stored as separate files
-- Query must include partition column for pruning to work

CREATE TABLE orders (
    id INT NOT NULL,
    customer_id INT,
    total DECIMAL(10,2),
    created_at DATE NOT NULL
)
PARTITION BY RANGE (YEAR(created_at)) (
    PARTITION p2022 VALUES LESS THAN (2023),
    PARTITION p2023 VALUES LESS THAN (2024),
    PARTITION p2024 VALUES LESS THAN (2025),
    PARTITION pmax  VALUES LESS THAN MAXVALUE
);

-- MySQL limitations:
-- Foreign keys NOT supported on partitioned tables
-- Unique key MUST include partition column
-- Max 8192 partitions per table
-- Only RANGE, LIST, HASH, KEY partition types
-- No sub-partitions on RANGE/LIST with HASH

-- PostgreSQL Partitioning (declarative, since PG 10)
-- Much more powerful and flexible
CREATE TABLE orders (
    id BIGSERIAL,
    customer_id INTEGER,
    total NUMERIC(10,2),
    created_at TIMESTAMPTZ NOT NULL
) PARTITION BY RANGE (created_at);

-- Create partitions (each is a full table with its own indexes)
CREATE TABLE orders_2024_q1 PARTITION OF orders
    FOR VALUES FROM ('2024-01-01') TO ('2024-04-01');
CREATE TABLE orders_2024_q2 PARTITION OF orders
    FOR VALUES FROM ('2024-04-01') TO ('2024-07-01');

-- Index each partition independently
CREATE INDEX ON orders_2024_q1 (customer_id);
CREATE INDEX ON orders_2024_q2 (customer_id);

-- Attach/detach partitions without locking entire table
ALTER TABLE orders DETACH PARTITION orders_2024_q1;  -- instant!
ALTER TABLE orders ATTACH PARTITION old_orders
    FOR VALUES FROM ('2020-01-01') TO ('2021-01-01');

-- Default partition (catches everything not matched)
CREATE TABLE orders_default PARTITION OF orders DEFAULT;

-- List partitioning
CREATE TABLE orders_by_region (...) PARTITION BY LIST (region);
CREATE TABLE orders_us PARTITION OF orders_by_region FOR VALUES IN ('US', 'CA');

-- Hash partitioning
CREATE TABLE orders_hash (...) PARTITION BY HASH (id);
CREATE TABLE orders_p0 PARTITION OF orders_hash
    FOR VALUES WITH (MODULUS 4, REMAINDER 0);

-- Sub-partitioning (partition of a partition)
CREATE TABLE orders_2024 PARTITION OF orders
    FOR VALUES FROM ('2024-01-01') TO ('2025-01-01')
    PARTITION BY RANGE (customer_id);
```

### Partitioning comparison

| Feature | MySQL | PostgreSQL |
|---------|-------|-----------|
| RANGE partitioning | ✅ | ✅ |
| LIST partitioning | ✅ | ✅ |
| HASH partitioning | ✅ | ✅ |
| Sub-partitioning | Limited | ✅ Full support |
| Foreign keys on partitioned tables | ❌ | ✅ (PG 12+) |
| Attach/detach without full lock | ❌ | ✅ |
| Default partition | ✅ MAXVALUE | ✅ DEFAULT keyword |
| Index scope | Local to each partition; no global indexes, and every unique key must include all partition columns | Local to each partition; no global indexes, and a unique index must include the partition key |
| Partition pruning | ✅ | ✅ |
| Online partition management | Limited | ✅ |

## 10. Replication & high availability

### MySQL replication

```
MySQL Replication types:

1. Async Statement-Based Replication (SBR) — legacy
   Primary executes SQL → logs SQL statement → Replica re-executes
   Risk: non-deterministic functions (UUID(), NOW()) produce different values

2. Async Row-Based Replication (RBR) — recommended
   Primary logs actual row changes → Replica applies row changes
   Safer, predictable, handles triggers correctly

3. Mixed Replication — auto-switches between SBR and RBR

4. Semi-Sync Replication
   Primary waits for at least ONE replica to acknowledge before committing
   Prevents data loss on failover (not full sync)

5. Group Replication / InnoDB Cluster (MySQL 8.0)
   Multi-primary or single-primary with automatic failover
   Built on Paxos consensus protocol

6. MySQL InnoDB ClusterSet — multi-cluster HA

Binlog formats:
  STATEMENT  — logs SQL text
  ROW        — logs row changes (default MySQL 8.0)
  MIXED      — auto-detect

GTID (Global Transaction Identifiers):
  Each transaction has a unique ID across the cluster
  Makes failover and replication topology changes much easier
  gtid_mode = ON (required for Group Replication)
```

### PostgreSQL replication

```
PostgreSQL Replication types:

1. Streaming Replication (Physical) — most common
   Primary streams WAL bytes → Standby applies WAL
   Bit-for-bit copy of primary — entire cluster replicated
   Synchronous or asynchronous
   Hot Standby: replicas can serve read-only queries

2. Logical Replication (PG 10+)
   Primary decodes WAL → publishes row-level changes → Subscriber applies
   Selective: replicate specific tables, not entire cluster
   Cross-version replication possible (10 → 16)
   Basis for CDC tools like Debezium

3. Synchronous Replication
   primary_sync_standby = 'standby1'
   COMMIT waits for WAL flush on standby before returning
   Zero data loss but higher latency

4. Cascading Replication
   Primary → Standby 1 → Standby 2 (reduces load on primary)

HA solutions:
  Patroni     — industry standard HA with etcd/Consul/ZooKeeper
  Repmgr      — simpler HA management
  Stolon      — Kubernetes-native PG HA
  pgEdge      — multi-active distributed PG
  AWS RDS     — managed PG with auto-failover
  Aurora PG   — PostgreSQL-compatible with shared storage layer
```

### Replication comparison

| Feature | MySQL | PostgreSQL |
|---------|-------|-----------|
| Physical (WAL/binlog) replication | ✅ | ✅ |
| Logical replication | ✅ (binlog-based) | ✅ (PG 10+ native) |
| Cross-version replication | Limited | ✅ Logical replication |
| Read replicas | ✅ | ✅ Hot Standby |
| Multi-primary write | ✅ Group Replication | ❌ (BDR commercial) |
| Synchronous replication | ✅ Semi-sync | ✅ Full sync |
| GTID-equivalent | ✅ GTID | ✅ LSN / pg_lsn |
| Automatic failover (built-in) | ✅ InnoDB Cluster | ❌ Needs Patroni/etc. |
| Selective table replication | ✅ | ✅ Logical replication |

## 11. Performance & query optimization

### EXPLAIN output

```sql
-- MySQL EXPLAIN
EXPLAIN SELECT o.*, c.name
FROM orders o JOIN customers c ON o.customer_id = c.id
WHERE o.status = 'completed';

-- Output columns:
-- id, select_type, table, partitions, type, possible_keys, key,
-- key_len, ref, rows, filtered, Extra

-- type column (best to worst):
-- system → const → eq_ref → ref → range → index → ALL (full scan!)

-- MySQL EXPLAIN FORMAT=JSON (more detail)
EXPLAIN FORMAT=JSON SELECT ...;

-- MySQL EXPLAIN ANALYZE (MySQL 8.0.18+ — actually executes)
EXPLAIN ANALYZE SELECT ...;

-- PostgreSQL EXPLAIN
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT o.*, c.full_name
FROM orders o JOIN customers c ON o.customer_id = c.id
WHERE o.status = 'completed';

-- PostgreSQL output includes:
-- Node type, cost estimate, actual time, rows, loops
-- Buffers: hit (cache) vs read (disk)
-- Planning time + Execution time

-- Key nodes to recognize:
-- Seq Scan          → full table scan (may need index)
-- Index Scan        → using index + heap fetch
-- Index Only Scan   → using index without heap fetch (fastest)
-- Bitmap Heap Scan  → multiple index entries, then heap fetch
-- Hash Join         → large unsorted tables
-- Nested Loop       → small inner table with index
-- Merge Join        → pre-sorted inputs
```

### Query cache

```sql
-- MySQL had Query Cache (deprecated 5.7, removed 8.0)
-- It was a global mutex on every write — caused severe contention
-- DO NOT use MySQL query cache

-- PostgreSQL has no built-in query cache
-- Use application-level caching (Redis, Memcached) or pgBouncer statement cache
-- PG's planner caches execution plans for prepared statements

-- Plan caching in PostgreSQL:
PREPARE my_query (integer) AS
    SELECT * FROM orders WHERE customer_id = $1;
EXECUTE my_query(42);
-- Plan cached after 5 executions (then uses generic plan)
```

### Key performance differences

```sql
-- MySQL: clustered PK = fast range scans on PK
-- Bad: UUID as PK causes random writes (use BINARY(16) or ordered UUID)
-- Good: INT/BIGINT PK with AUTO_INCREMENT = sequential writes

-- PostgreSQL: heap = random writes regardless of PK type
-- UUID as PK is acceptable (no clustering penalty)
-- But: index bloat on UUID PKs is higher

-- MySQL: covering index includes PK automatically
-- All secondary indexes include PK as leaf-level pointer
-- A query selecting only indexed columns + PK = no heap fetch

-- PostgreSQL: covering index requires explicit INCLUDE
CREATE INDEX idx_orders_cover ON orders (customer_id, status)
    INCLUDE (total, created_at);  -- include non-filter columns
-- Now: SELECT customer_id, status, total, created_at WHERE customer_id=1
-- → Index Only Scan (never touches heap)

-- MySQL: optimizer hints
SELECT /*+ NO_INDEX_MERGE(orders) */ * FROM orders;
SELECT /*+ MAX_EXECUTION_TIME(1000) */ * FROM orders;  -- timeout in ms

-- PostgreSQL: planner configuration parameters
SET enable_seqscan = OFF;      -- disable seq scan for testing
SET enable_hashjoin = OFF;     -- force nested loop
SET work_mem = '256MB';        -- more memory for this sort/hash
```

### Parallel query

```sql
-- MySQL: limited parallel query support
-- InnoDB parallel read for full table scans (8.0.14+)
-- No parallel aggregation or parallel joins

-- PostgreSQL: full parallel query support (9.6+)
-- Parallel Seq Scan, Parallel Index Scan, Parallel Hash Join
-- Parallel Aggregate, Parallel Bitmap Heap Scan

SET max_parallel_workers_per_gather = 4;
EXPLAIN SELECT COUNT(*), SUM(total) FROM orders WHERE status = 'completed';
-- Shows: Gather node with Workers Launched: 4
```

## 12. Schema & object model

### Schema namespacing

```sql
-- MySQL: "schema" = "database" (they are synonyms)
CREATE SCHEMA myapp;    -- same as CREATE DATABASE myapp
USE myapp;
CREATE TABLE orders (...);  -- myapp.orders

-- Cross-database join in MySQL:
SELECT o.*, c.name
FROM myapp_prod.orders o
JOIN myapp_prod.customers c ON o.customer_id = c.id;

-- PostgreSQL: schema is a NAMESPACE within a database
-- database → schema → table  (3 levels)
CREATE DATABASE myapp;
\c myapp  -- connect to database
CREATE SCHEMA sales;
CREATE SCHEMA reporting;
CREATE TABLE sales.orders (...);
CREATE TABLE reporting.revenue_summary (...);

-- search_path controls which schema is searched first
SET search_path = sales, public;

-- Cross-schema join in PostgreSQL (within same database):
SELECT o.*, c.name
FROM sales.orders o
JOIN sales.customers c ON o.customer_id = c.id
JOIN reporting.revenue_summary r ON r.month = DATE_TRUNC('month', o.created_at);
```

### Stored procedures & functions

```sql
-- MySQL stored procedure
DELIMITER //
CREATE PROCEDURE get_customer_orders(IN p_customer_id INT)
BEGIN
    SELECT o.id, o.total, o.status
    FROM orders o
    WHERE o.customer_id = p_customer_id
    ORDER BY o.created_at DESC;
END //
DELIMITER ;

CALL get_customer_orders(42);

-- PostgreSQL function (more powerful — returns sets, table types)
CREATE OR REPLACE FUNCTION get_customer_orders(p_customer_id INTEGER)
RETURNS TABLE(id INTEGER, total NUMERIC, status VARCHAR)
LANGUAGE plpgsql AS $$
BEGIN
    RETURN QUERY
    SELECT o.id, o.total, o.status
    FROM orders o
    WHERE o.customer_id = p_customer_id
    ORDER BY o.created_at DESC;
END;
$$;

SELECT * FROM get_customer_orders(42);  -- called as a table!

-- PostgreSQL procedural languages (MySQL only has SQL/PSM):
-- PL/pgSQL  — default, like Oracle PL/SQL
-- PL/Python — full Python in the database
-- PL/Perl
-- PL/R      — R statistical computing
-- PL/Java
-- PL/Rust   — via extension
```

### Triggers

```sql
-- MySQL trigger
DELIMITER //
CREATE TRIGGER before_order_insert
BEFORE INSERT ON orders
FOR EACH ROW
BEGIN
    SET NEW.created_at = NOW();
    SET NEW.updated_at = NOW();
END //
DELIMITER ;

-- MySQL trigger limitations:
-- Cannot fire other triggers (no cascading)
-- No INSTEAD OF triggers
-- Only BEFORE/AFTER, not INSTEAD OF
-- Cannot return result sets

-- PostgreSQL trigger (much more powerful)
CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at := NOW();
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trig_orders_updated
    BEFORE INSERT OR UPDATE ON orders
    FOR EACH ROW EXECUTE FUNCTION set_updated_at();

-- PostgreSQL: INSTEAD OF triggers on views
CREATE VIEW active_orders AS SELECT * FROM orders WHERE status != 'cancelled';

CREATE OR REPLACE FUNCTION instead_of_insert_active_order()
RETURNS TRIGGER AS $$
BEGIN
    INSERT INTO orders VALUES (NEW.*) ON CONFLICT (id) DO UPDATE SET status = NEW.status;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER trig_active_orders_insert
    INSTEAD OF INSERT ON active_orders
    FOR EACH ROW EXECUTE FUNCTION instead_of_insert_active_order();
```

### Generated columns

```sql
-- MySQL generated columns (5.7+)
CREATE TABLE products (
    id INT AUTO_INCREMENT PRIMARY KEY,
    price DECIMAL(10,2),
    tax_rate DECIMAL(5,4) DEFAULT 0.2,
    -- VIRTUAL: computed on read, not stored
    price_with_tax DECIMAL(10,2) GENERATED ALWAYS AS (price * (1 + tax_rate)) VIRTUAL,
    -- STORED: persisted on write, can be indexed
    price_category VARCHAR(10) GENERATED ALWAYS AS (
        CASE WHEN price < 50 THEN 'budget' WHEN price < 500 THEN 'mid' ELSE 'premium' END
    ) STORED
);

-- PostgreSQL generated columns (12+)
CREATE TABLE products (
    id SERIAL PRIMARY KEY,
    price NUMERIC(10,2),
    tax_rate NUMERIC(5,4) DEFAULT 0.2,
    -- PostgreSQL only supports STORED generated columns
    price_with_tax NUMERIC(10,2) GENERATED ALWAYS AS (price * (1 + tax_rate)) STORED
);
-- Note: PostgreSQL does not support VIRTUAL generated columns
-- Use views or functional indexes as alternatives
```

## 13. Extensions & ecosystem

### PostgreSQL extensions (no MySQL equivalent)

```sql
-- PostGIS — geospatial queries (industry standard for GIS)
CREATE EXTENSION postgis;
SELECT ST_Distance(
    ST_GeographyFromText('POINT(-73.9857 40.7484)'),  -- NYC
    ST_GeographyFromText('POINT(-0.1278 51.5074)')    -- London
) / 1000 AS distance_km;

-- TimescaleDB — time-series data at scale
CREATE EXTENSION timescaledb;
CREATE TABLE sensor_data (time TIMESTAMPTZ NOT NULL, sensor_id INT, value FLOAT);
SELECT create_hypertable('sensor_data', 'time');  -- automatic time-based chunking

-- pgvector — vector similarity search (AI/ML embeddings)
CREATE EXTENSION vector;
CREATE TABLE items (id SERIAL, embedding VECTOR(1536));
CREATE INDEX ON items USING ivfflat (embedding vector_cosine_ops);
SELECT id FROM items ORDER BY embedding <=> '[0.1,0.2,...]' LIMIT 10;

-- pg_trgm — trigram similarity for fuzzy text search
CREATE EXTENSION pg_trgm;
CREATE INDEX idx_products_trgm ON products USING GIN (name gin_trgm_ops);
SELECT * FROM products WHERE name % 'labtop';  -- fuzzy match (typo tolerance)
SELECT * FROM products WHERE name LIKE '%phone%';  -- uses GIN index now!

-- uuid-ossp / gen_random_uuid()
CREATE EXTENSION "uuid-ossp";
INSERT INTO users (id) VALUES (uuid_generate_v4());
-- PG 13+: built-in
INSERT INTO users (id) VALUES (gen_random_uuid());

-- pg_stat_statements — query performance monitoring
CREATE EXTENSION pg_stat_statements;
SELECT query, calls, total_exec_time/calls AS avg_ms FROM pg_stat_statements
ORDER BY total_exec_time DESC LIMIT 20;

-- Others: hstore, ltree, citext, tablefunc, pg_cron, pg_partman, pgroonga
```

### MySQL ecosystem

```
MySQL:
  - Universal hosting support (every cloud, every shared host)
  - MySQL Workbench — official GUI
  - ProxySQL — advanced query routing + connection pooling
  - Percona Server — MySQL fork with extra features
  - MariaDB — MySQL fork, more features, fully open source
  - PlanetScale — MySQL-compatible serverless DB (Vitess)
  - TiDB — MySQL-compatible distributed NewSQL

PostgreSQL:
  - pgAdmin — official GUI
  - DBeaver — universal GUI (supports both)
  - PgBouncer — connection pooler (required at scale)
  - Citus — distributed PostgreSQL (sharding)
  - Supabase — PostgreSQL-based Firebase alternative
  - Neon — serverless PostgreSQL
  - Timescale — time-series PostgreSQL
  - Amazon Aurora PostgreSQL — cloud-native fork
  - Google AlloyDB — PostgreSQL-compatible with columnar engine
```

## 14. Security

### Authentication

```sql
-- MySQL authentication methods
-- mysql_native_password  (SHA1-based, legacy, disable in 8.0+)
-- caching_sha2_password  (default MySQL 8.0, SHA-256)
-- auth_socket            (OS user = DB user, local only)
-- LDAP, PAM, Kerberos (MySQL Enterprise)

-- Create user in MySQL:
CREATE USER 'analyst'@'%' IDENTIFIED BY 'strong_password';
GRANT SELECT ON mydb.* TO 'analyst'@'%';
GRANT SELECT ON mydb.orders TO 'analyst'@'192.168.1.%';  -- IP restriction
FLUSH PRIVILEGES;

-- PostgreSQL authentication (pg_hba.conf)
-- trust    — no password (local dev only)
-- md5      — MD5 hash (legacy)
-- scram-sha-256 — default PG 14+ (secure)
-- peer     — OS user = DB user (local only)
-- ldap, radius, gss, pam, cert (client SSL certificate)

-- pg_hba.conf example:
-- local   all  all                 peer
-- host    all  all  127.0.0.1/32   scram-sha-256
-- host    all  all  0.0.0.0/0      scram-sha-256

-- Create user in PostgreSQL:
CREATE ROLE analyst WITH LOGIN PASSWORD 'strong_password';
GRANT CONNECT ON DATABASE mydb TO analyst;
GRANT USAGE ON SCHEMA public TO analyst;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO analyst;
-- Future tables:
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO analyst;
```

### Row-level security

```sql
-- MySQL: No native row-level security
-- Must be implemented in application layer or views

-- PostgreSQL: Native Row-Level Security (RLS) since PG 9.5
ALTER TABLE orders ENABLE ROW LEVEL SECURITY;

-- Policy: users can only see their own orders
CREATE POLICY user_orders_policy ON orders
    FOR ALL
    USING (customer_id = current_setting('app.current_user_id')::INTEGER);

-- Policy: managers see all orders in their region
CREATE POLICY manager_orders_policy ON orders
    FOR SELECT
    TO manager_role
    USING (region = current_setting('app.current_region'));

-- Bypass RLS (for admin roles)
ALTER TABLE orders FORCE ROW LEVEL SECURITY;  -- even table owner respects RLS
CREATE ROLE admin_role BYPASSRLS;
```

### Column-level permissions

```sql
-- MySQL: column-level GRANT
GRANT SELECT (id, name, email) ON customers TO analyst;
-- analyst can only SELECT those 3 columns

-- PostgreSQL: column-level GRANT
GRANT SELECT (id, full_name, email) ON customers TO analyst;
-- analyst can only SELECT those 3 columns

-- PostgreSQL also: column masking via views
CREATE VIEW customers_masked AS
SELECT
    id,
    full_name,
    regexp_replace(email, '(.).*@', '\1***@') AS email  -- mask email
FROM customers;
GRANT SELECT ON customers_masked TO analyst;
```

## 15. Operational differences

### Monitoring

```sql
-- MySQL monitoring queries
SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool%';    -- buffer pool hit rate
SHOW GLOBAL STATUS LIKE 'Threads_connected';       -- connections
SHOW PROCESSLIST;                                   -- running queries
SHOW ENGINE INNODB STATUS;                          -- InnoDB internals
SELECT * FROM information_schema.PROCESSLIST;
SELECT * FROM performance_schema.events_statements_summary_by_digest
ORDER BY sum_timer_wait DESC LIMIT 20;             -- slow queries

-- PostgreSQL monitoring queries
SELECT * FROM pg_stat_activity WHERE state = 'active';    -- running queries
SELECT * FROM pg_stat_user_tables ORDER BY n_dead_tup DESC;  -- bloat
SELECT * FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 20;
SELECT * FROM pg_stat_bgwriter;                     -- background writer stats
SELECT * FROM pg_stat_replication;                  -- replication lag

-- Check buffer cache hit rate (should be > 99%)
SELECT
    sum(heap_blks_hit) / (sum(heap_blks_hit) + sum(heap_blks_read)) AS hit_rate
FROM pg_statio_user_tables;
```

### Maintenance

```sql
-- MySQL maintenance
OPTIMIZE TABLE orders;      -- defragment + rebuild (like VACUUM FULL)
ANALYZE TABLE orders;       -- update statistics
REPAIR TABLE orders;        -- fix corrupted MyISAM table
CHECK TABLE orders;         -- check for errors

-- MySQL auto-commit is ON by default
-- MySQL InnoDB has automatic background purge for MVCC cleanup

-- PostgreSQL maintenance
VACUUM orders;              -- reclaim dead tuples (non-blocking)
VACUUM ANALYZE orders;      -- reclaim + update statistics
VACUUM FULL orders;         -- full rewrite — locks table! use rarely
ANALYZE orders;             -- update statistics only
REINDEX INDEX CONCURRENTLY idx_orders_customer;  -- rebuild index online

-- autovacuum — automatic VACUUM (runs continuously in background)
-- Must be ON in production! Never disable.
-- Tune per-table:
ALTER TABLE orders SET (
    autovacuum_vacuum_scale_factor = 0.01,   -- trigger at 1% dead tuples
    autovacuum_analyze_scale_factor = 0.005  -- analyze at 0.5% change
);
```

### Backup

```sql
-- MySQL backup tools
mysqldump --single-transaction --all-databases > backup.sql  -- logical backup
mysqlpump                                                       -- parallel mysqldump
xtrabackup (Percona)                                           -- hot physical backup
MySQL Enterprise Backup                                         -- official hot backup

-- mysqldump options:
--single-transaction   -- consistent snapshot (InnoDB only, no table locks)
--master-data=2        -- include binlog position (for replication setup)
--triggers             -- include triggers
--routines             -- include stored procedures/functions

-- PostgreSQL backup tools
pg_dump -Fc mydb > mydb.dump           -- custom format (compressed, parallel restore)
pg_dump -Fd mydb -f mydb_dir/          -- directory format (parallel dump with -j)
pg_dumpall > all_databases.sql         -- dump all databases including roles
pg_basebackup -D /backup/base -Fp -Xs  -- physical backup (streaming WAL)

-- Point-in-Time Recovery (PITR):
-- pg_basebackup + continuous WAL archiving = restore to any point in time
-- configure in postgresql.conf:
archive_mode = on
archive_command = 'cp %p /wal_archive/%f'
-- Restore: restore base backup + replay WAL to target time

-- MySQL PITR:
-- mysqldump + binlog replay
-- mysqlbinlog --start-datetime="2024-01-15 10:00:00" binlog.000001 | mysql
```

## 16. When to choose which

### Choose MySQL when:

```
✅ Simple web application (LAMP/LEMP stack)
✅ Maximum hosting compatibility (every shared host has MySQL)
✅ Team expertise is primarily MySQL
✅ Need PlanetScale / Vitess for horizontal scaling
✅ Application is read-heavy with simple queries
✅ Budget constraints (MySQL hosting is cheaper)
✅ Migrating from legacy MySQL application
✅ Need Group Replication / InnoDB Cluster for multi-primary writes
✅ WordPress, Drupal, Magento (MySQL-native)
```

### Choose PostgreSQL when:

```
✅ Complex analytical queries (window functions, CTEs, recursive queries)
✅ JSONB document storage with indexable queries
✅ Geospatial data (PostGIS)
✅ Time-series data (TimescaleDB extension)
✅ AI/ML vector similarity search (pgvector)
✅ Strict data integrity (strong type system, CHECK constraints, domains)
✅ Full SQL standards compliance required
✅ Need Row-Level Security for multi-tenant apps
✅ Data engineering / ETL pipelines (Airflow, dbt prefer PostgreSQL)
✅ Advanced replication / CDC (Debezium works better with PG logical replication)
✅ Need custom extensions or procedural languages (PL/Python, PL/R)
✅ Supabase, Neon, Citus, TimescaleDB ecosystem
✅ Financial / audit systems (write-once, immutable records)
```

### Decision matrix

| Use Case | MySQL | PostgreSQL |
|----------|-------|-----------|
| WordPress / traditional CMS | ✅ | ⚠️ |
| REST API backend (simple CRUD) | ✅ | ✅ |
| Analytics / reporting queries | ⚠️ | ✅ |
| Data warehouse (small-medium) | ⚠️ | ✅ |
| JSON/document store | ⚠️ | ✅ |
| Geospatial / GIS | ⚠️ | ✅ PostGIS |
| Time-series | ⚠️ | ✅ TimescaleDB |
| Multi-tenant SaaS (RLS) | ❌ | ✅ |
| CDC / Debezium pipelines | ⚠️ | ✅ |
| dbt transformations | ✅ | ✅ |
| Kubernetes / cloud-native | ✅ | ✅ |
| Maximum scalability (sharding) | ✅ Vitess | ✅ Citus |
| Serverless | ✅ PlanetScale | ✅ Neon |

## 17. Migration guide: MySQL → PostgreSQL

### Step 1: Schema conversion

```sql
-- AUTO_INCREMENT → SERIAL or IDENTITY
-- MySQL:
CREATE TABLE users (id INT AUTO_INCREMENT PRIMARY KEY);
-- PostgreSQL:
CREATE TABLE users (id SERIAL PRIMARY KEY);
-- or SQL standard:
CREATE TABLE users (id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY);

-- TINYINT(1) → BOOLEAN
-- MySQL:
is_active TINYINT(1) DEFAULT 1
-- PostgreSQL:
is_active BOOLEAN DEFAULT TRUE

-- DATETIME → TIMESTAMPTZ
-- MySQL:
created_at DATETIME DEFAULT CURRENT_TIMESTAMP
-- PostgreSQL:
created_at TIMESTAMPTZ DEFAULT NOW()

-- ENUM → PostgreSQL ENUM or CHECK constraint
-- MySQL:
status ENUM('pending','completed','cancelled')
-- PostgreSQL option 1 (custom type):
CREATE TYPE order_status AS ENUM ('pending','completed','cancelled');
ALTER TABLE orders ADD COLUMN status order_status;
-- PostgreSQL option 2 (more flexible):
status VARCHAR(20) CHECK (status IN ('pending','completed','cancelled'))

-- TEXT size variants → TEXT (unlimited in PostgreSQL)
-- MySQL: TINYTEXT (255), TEXT (65535), MEDIUMTEXT (16MB), LONGTEXT (4GB)
-- PostgreSQL: TEXT (unlimited)

-- UNSIGNED integers → use larger type or CHECK
-- MySQL: INT UNSIGNED (0 to 4B)
-- PostgreSQL: BIGINT or INT with CHECK (col >= 0)

-- Zero dates → NULL
-- MySQL allows '0000-00-00' as a date
-- PostgreSQL does not — must be NULL or a real date
```

### Step 2: SQL syntax changes

```sql
-- Backticks → double quotes (or no quotes for lowercase identifiers)
-- MySQL:  SELECT `order`, `group` FROM `orders`
-- PG:     SELECT "order", "group" FROM orders

-- IFNULL → COALESCE
-- MySQL:  IFNULL(col, 'default')
-- PG:     COALESCE(col, 'default')

-- IF() → CASE WHEN
-- MySQL:  IF(total > 100, 'high', 'low')
-- PG:     CASE WHEN total > 100 THEN 'high' ELSE 'low' END

-- GROUP_CONCAT → STRING_AGG or ARRAY_AGG
-- MySQL:  GROUP_CONCAT(name ORDER BY name SEPARATOR ', ')
-- PG:     STRING_AGG(name, ', ' ORDER BY name)

-- CONCAT with NULL → CONCAT in PostgreSQL returns NULL if any arg is NULL
-- MySQL:  CONCAT('Hello', NULL) → 'Hello' (ignores NULL)
-- PG:     CONCAT('Hello', NULL) → 'Hello' (same behavior in PG 9.1+)
-- But:    'Hello' || NULL → NULL in PG (use CONCAT or COALESCE)

-- LIMIT syntax with two args
-- MySQL:  LIMIT 40, 20  (offset, count)
-- PG:     LIMIT 20 OFFSET 40  (count, then offset)

-- ON DUPLICATE KEY UPDATE → ON CONFLICT DO UPDATE
-- MySQL:
INSERT INTO t (id, val) VALUES (1, 'x')
ON DUPLICATE KEY UPDATE val = VALUES(val);
-- PG:
INSERT INTO t (id, val) VALUES (1, 'x')
ON CONFLICT (id) DO UPDATE SET val = EXCLUDED.val;

-- SHOW TABLES → information_schema
-- MySQL:  SHOW TABLES;
-- PG:     SELECT tablename FROM pg_tables WHERE schemaname = 'public';
-- or:     \dt (psql)

-- SHOW CREATE TABLE → pg_dump or information_schema
-- MySQL:  SHOW CREATE TABLE orders;
-- PG:     \d orders (psql) or use pg_dump -t orders --schema-only
```

### Step 3: Tools for migration

```
pgloader — most popular MySQL → PostgreSQL migration tool
  - Handles schema conversion automatically
  - Migrates data with type conversion
  - Can do live migration (minimal downtime)

Usage:
  pgloader mysql://user:pass@localhost/mydb postgresql://user:pass@localhost/mydb

AWS Database Migration Service (DMS)
  - Managed service for cloud migrations
  - Supports ongoing replication during migration
  - Schema Conversion Tool (SCT) for schema conversion

Ora2Pg (also works for MySQL)
Flyway / Liquibase — manage schema changes after migration

Checklist:
  □ Convert schema (types, constraints, indexes)
  □ Update application SQL (syntax differences)
  □ Update connection strings and drivers
  □ Test: run both DBs in parallel, compare results
  □ Migrate data (pgloader or DMS)
  □ Validate row counts and spot-check data
  □ Performance test (indexes may need adjustment)
  □ Switch application connection string
  □ Monitor for N+1 queries and missing indexes
```

## 18. Interview cheat sheet

### Most commonly asked differences

| Topic | MySQL | PostgreSQL |
|-------|-------|-----------|
| Default isolation level | REPEATABLE READ | READ COMMITTED |
| Storage engine | Pluggable (InnoDB default) | Single (heap) |
| MVCC implementation | Undo log | In-heap versioning |
| Dead tuples | Auto-purged by purge thread | Requires VACUUM |
| Clustered index | Yes (PK = clustered) | No (heap always) |
| JSON indexing | One extracted path or array per index | GIN on `jsonb` covers all paths |
| Arrays | No | Yes (any type) |
| Row-Level Security | No | Yes (native) |
| Full-Text Search | FULLTEXT index | tsvector + GIN |
| Extensions | Limited | Rich ecosystem |
| Connection model | Thread-per-connection | Process-per-connection |
| Case sensitivity | Insensitive by default | Sensitive by default |
| Schemas | Schema = Database | Namespace within DB |
| Partial indexes | No | Yes |
| Writable CTEs | No | Yes (DML in CTE) |
| TIMESTAMPTZ | No (use DATETIME) | Yes (always use this) |
| Boolean type | TINYINT(1) | Native BOOLEAN |
| UPSERT syntax | ON DUPLICATE KEY UPDATE | ON CONFLICT DO UPDATE |
| Group By strictness | Strict by default since 5.7 (`ONLY_FULL_GROUP_BY`); loose if that mode is turned off | Strict (SQL standard) |
| `\|\|` operator | OR (!) | String concatenation |

### Key interview answers

Q: When would you use MySQL over PostgreSQL for a data engineering project?
> Rarely. PostgreSQL is almost always the better choice for DE work because of JSONB, logical replication (Debezium), window functions, CTEs with DML, and better analytics support. MySQL is better when: you're forced by existing infrastructure, need PlanetScale/Vitess for massive sharding, or the team has deep MySQL expertise.

Q: What is MVCC and how do MySQL and PostgreSQL implement it differently?
> MVCC lets readers see a consistent snapshot without blocking writers. InnoDB updates the row in place and keeps the previous versions in the undo log; readers that need an older version rebuild it from there, and a background purge thread discards undo records once no transaction needs them. PostgreSQL writes a new row version into the heap and leaves the old one as a dead tuple for VACUUM to reclaim. PostgreSQL's rollback is instant and needs no undo, but update-heavy tables bloat without healthy autovacuum. InnoDB keeps tables compact, but a long-running transaction stops purge, so the undo history (history list length) grows and reads slow down.

Q: Why does PostgreSQL require VACUUM but MySQL doesn't?
> PostgreSQL leaves dead row versions in the table itself, so something has to walk the heap and mark that space reusable; that is VACUUM, usually run by autovacuum. VACUUM also freezes old transaction IDs, which prevents transaction-ID wraparound. InnoDB keeps old versions in the undo log instead, and its purge thread cleans them up in the background. MySQL still needs maintenance, just different maintenance: watch the history list length and kill long-running transactions.

Q: What is the difference between JSONB and MySQL's JSON type?
> Both store parsed binary JSON (MySQL since 5.7), so neither re-parses text on every read. The difference is querying and indexing. `jsonb` has operators (`@>`, `?`, `#>>`, `jsonb_path_query`) and one GIN index serves containment and key-existence queries on every path. MySQL uses functions (`JSON_CONTAINS`, `JSON_EXTRACT`) and indexes one extracted path per index, through a generated column, a functional index, or a multi-valued index for arrays. Note that PostgreSQL's plain `json` type keeps the original text and has no GIN support.

## Common pitfalls

| Pitfall | MySQL Behaviour | PostgreSQL Behaviour | Fix |
|---------|----------------|---------------------|-----|
| `\|\|` operator | Logical OR | String concatenation | Use `CONCAT()` in both, or `+` for numbers |
| Case-sensitive string match | Returns insensitive results | Returns case-sensitive results | Use `ILIKE` or `LOWER()` in PG |
| `GROUP BY` without aggregating all columns | ERROR by default; returns an arbitrary value from the group if `ONLY_FULL_GROUP_BY` is off (common on old servers) | ERROR | Add all non-aggregated columns to GROUP BY, or use `ANY_VALUE()` in MySQL |
| `DATETIME` vs `TIMESTAMPTZ` | No TZ conversion | Always stores UTC | Use `TIMESTAMPTZ` in PG always |
| `0000-00-00` date | Valid (zero date) | ERROR | Migrate to NULL or real dates |
| `AUTO_INCREMENT` gaps after rollback | Gaps possible (normal) | SERIAL/SEQUENCE gaps (normal) | Both: gaps are expected, design around them |
| Boolean | 0/1 from TINYINT(1) | TRUE/FALSE | Update application code |
| Connection exhaustion | Less severe (threads) | Severe (processes ~5-10MB each) | Use PgBouncer for PG |
| Dead tuple bloat | Auto-managed | Requires VACUUM | Configure autovacuum properly |

## Key links

- [PostgreSQL vs MySQL: official feature comparison](https://www.postgresql.org/about/)
- [pgloader: MySQL to PostgreSQL migration](https://pgloader.io/)
- [MySQL 8.0 Release Notes](https://dev.mysql.com/doc/relnotes/mysql/8.0/en/)
- [PostgreSQL Release Notes](https://www.postgresql.org/docs/release/)
- [use-the-index-luke.com](https://use-the-index-luke.com/): covers both MySQL and PostgreSQL
- [Percona Blog](https://www.percona.com/blog/): deep MySQL/PostgreSQL operational posts
- [pganalyze Blog](https://pganalyze.com/blog): PostgreSQL performance posts
