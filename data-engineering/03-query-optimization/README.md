# Pillar 3: Query optimization

> Duration: 1 week. Priority: critical.

## In 60 seconds

- Workflow: find the expensive query (`pg_stat_statements` by total time) → `EXPLAIN (ANALYZE, BUFFERS)` → fix the node with the most actual time or the worst estimate → re-measure.
- An index helps when the predicate is selective and *sargable*: no function on the indexed column, no leading wildcard, matching types.
- Composite index order: equality columns first, then the range or sort column; `INCLUDE` extra columns to allow index-only scans.
- Bad estimates cause bad plans: run `ANALYZE`, raise the statistics target, add `CREATE STATISTICS` for correlated columns.
- Every index slows writes and takes space; drop the ones with `idx_scan = 0`.

### Do not confuse

| Pair | Difference |
|---|---|
| Nested loop / hash / merge join | Small outer + indexed inner / large equality joins via an in-memory hash / both inputs already sorted. |
| Index scan vs index-only scan | Index then table (heap) for each row vs the index alone (needs all columns in it and an up-to-date visibility map). |
| Seq scan = bad? | No: for a large fraction of a table it is the fastest plan. |
| Dead tuples vs index bloat | Unreclaimed row versions vs half-empty index pages that persist after vacuum (fix with `REINDEX CONCURRENTLY`). |

Priority: study sections 1-5 first, then 6, 7. Sections 8, 9 can wait.

> Say this in the interview: "I start from `pg_stat_statements`, read EXPLAIN ANALYZE for the node with the largest actual time or worst estimate, and design the index with equality columns first, then the range or sort column."

## Learning objectives

- Read and interpret any `EXPLAIN ANALYZE` plan
- Choose the right index type and column order
- Identify and fix slow query patterns (N+1, missing indexes, bad statistics)
- Use `pg_stat_statements` to find the top slowest queries in production
- Write optimizer-friendly SQL

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [use-the-index-luke.com](https://use-the-index-luke.com/) | Site | Free: full content of *SQL Performance Explained* |
| [explain.depesz.com](https://explain.depesz.com/) | Tool | Free |
| [PostgreSQL: Using EXPLAIN](https://www.postgresql.org/docs/current/using-explain.html) | Docs | Free |
| [pganalyze Index Advisor](https://pganalyze.com/index-advisor) | Tool | Free (account required) |
| [pganalyze blog](https://pganalyze.com/blog) | Blog | Free |

> Optional paid book: *SQL Performance Explained* by Markus Winand (all content free at use-the-index-luke.com)

## Section 1: The optimization workflow

```
1. FIND    → pg_stat_statements: which queries are slow?
2. EXPLAIN → understand the current plan
3. IDENTIFY → bottleneck: Seq Scan? Bad estimate? Sort? Join type?
4. FIX    → add index / rewrite query / update stats / tune config
5. VERIFY → re-run EXPLAIN, compare wall time
```

### Find slow queries with `pg_stat_statements`

```sql
-- Enable the extension (once)
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Top 20 slowest queries by total time
SELECT
    query,
    calls,
    ROUND(total_exec_time::numeric, 2)        AS total_ms,
    ROUND((total_exec_time / calls)::numeric, 2) AS avg_ms,
    ROUND(stddev_exec_time::numeric, 2)       AS stddev_ms,
    rows,
    ROUND(rows::numeric / calls, 2)           AS avg_rows,
    shared_blks_hit + shared_blks_read        AS total_blocks,
    ROUND(shared_blks_hit::numeric /
          NULLIF(shared_blks_hit + shared_blks_read, 0) * 100, 2) AS cache_hit_pct
FROM pg_stat_statements
ORDER BY total_exec_time DESC
LIMIT 20;

-- Reset stats
SELECT pg_stat_statements_reset();
```

## Section 2: Index internals: B-tree

A B-tree keeps keys sorted in a balanced tree of pages, with the leaf pages linked in key order. A lookup walks root to leaf in about log(n) page reads, and a range scan then follows the leaf links. Every rule below (leading prefix, equality before range, no function on the column) follows from that layout.

```
B-Tree index on orders(customer_id):

                    [500]
                  /       \
           [200, 350]     [650, 800]
           /    |   \     /    |    \
    [1..199] [200..349] [350..499] [500..649] ...

- Each node = one disk page (8KB)
- Leaf nodes: sorted values + pointer to heap row (ctid)
- Lookup: O(log n) — traverse from root to leaf
- Range scan: reach leaf, then follow linked list
```

### The three-star scoring system for indexes

```
★ One star   = narrows search space (WHERE clause matches index prefix)
★ Two stars  = rows already sorted (eliminates ORDER BY sort)
★★★ Three stars = index covers all needed columns (index-only scan)
```

```sql
-- Query:
SELECT customer_id, status, total
FROM orders
WHERE customer_id = 100
  AND status = 'completed'
ORDER BY created_at DESC;

-- ★ Index: (customer_id)             -- narrows by customer_id only
-- ★★ Index: (customer_id, created_at DESC)  -- sorted too
-- ★★★ Index: (customer_id, status, created_at DESC) INCLUDE (total)
--            -- covers everything, no heap access!

-- INCLUDE: add non-filter columns to avoid heap lookup
CREATE INDEX idx_orders_cover ON orders
    (customer_id, status, created_at DESC)
    INCLUDE (total);

EXPLAIN (ANALYZE, BUFFERS)
SELECT customer_id, status, total
FROM orders
WHERE customer_id = 100 AND status = 'completed'
ORDER BY created_at DESC;
-- Plan shows: "Index Only Scan" = fastest possible!
```

## Section 3: Fixing common slow query patterns

### Pattern 1: Function on an indexed column (index not used)

```sql
-- BAD: wrapping indexed column in a function defeats the index
SELECT * FROM orders WHERE DATE(created_at) = '2024-01-15';
-- Plan: Seq Scan (can't use index on created_at because DATE() wraps it)

-- GOOD: range on the original column
SELECT * FROM orders
WHERE created_at >= '2024-01-15' AND created_at < '2024-01-16';

-- OR: expression index. On a TIMESTAMPTZ column, DATE(created_at) depends on the session
-- time zone, so CREATE INDEX rejects it ("functions in index expression must be marked
-- IMMUTABLE"). Fix the zone in the expression, and use the same expression in the query:
CREATE INDEX idx_orders_date ON orders (((created_at AT TIME ZONE 'UTC')::date));
SELECT * FROM orders WHERE (created_at AT TIME ZONE 'UTC')::date = '2024-01-15';
-- Now uses the index. On a plain TIMESTAMP column, DATE(created_at) can be indexed directly.

-- Same trap with LOWER():
SELECT * FROM customers WHERE LOWER(email) = 'alice@example.com';  -- BAD
CREATE INDEX idx_customers_email_lower ON customers (LOWER(email)); -- functional index fix
```

### Pattern 2: Implicit type cast

```sql
-- orders.customer_id is INTEGER.

-- FINE: a quoted literal has no type yet, so PostgreSQL reads '100' as an integer
SELECT * FROM orders WHERE customer_id = '100';   -- Index Cond: (customer_id = 100)

-- BAD: a value of a wider type makes PostgreSQL cast the column instead
SELECT * FROM orders WHERE customer_id = 100.0;   -- Filter: ((customer_id)::numeric = 100.0), Seq Scan
-- The same happens when a driver binds a parameter as numeric, for example a Python
-- Decimal passed for an integer column, or a bigint parameter against a smallint column
-- in older versions.

-- GOOD: match types exactly
SELECT * FROM orders WHERE customer_id = 100;      -- integer literal

-- ALWAYS check column type with:
\d orders   -- psql
SELECT column_name, data_type FROM information_schema.columns WHERE table_name = 'orders';
```

### Pattern 3: OR conditions (may not use index)

```sql
-- (assumes customers has a phone column)
-- With an index on each column, PostgreSQL runs both and combines them in a BitmapOr:
--   Bitmap Heap Scan on customers
--     ->  BitmapOr
--           ->  Bitmap Index Scan on customers_email_key
--           ->  Bitmap Index Scan on customers_phone_idx
-- If either column lacks an index, the whole OR becomes a Seq Scan.
SELECT * FROM customers WHERE email = 'a@b.com' OR phone = '555-1234';

-- When the BitmapOr plan is still slow (for example the OR sits inside a join or
-- needs ORDER BY ... LIMIT), rewrite as UNION ALL so each branch is planned on its own:
SELECT * FROM customers WHERE email = 'a@b.com'
UNION ALL
SELECT * FROM customers WHERE phone = '555-1234'
  AND email != 'a@b.com';  -- avoid duplicates
```

### Pattern 4: Leading wildcard

```sql
-- BAD: leading % makes index unusable
SELECT * FROM products WHERE name LIKE '%phone%';  -- Seq Scan

-- GOOD options:
-- 1. Full-text search (best for natural language)
SELECT * FROM products
WHERE to_tsvector('english', name) @@ plainto_tsquery('english', 'phone');  -- same config on both sides

-- 2. pg_trgm for substring matching
CREATE EXTENSION pg_trgm;
CREATE INDEX idx_products_name_trgm ON products USING GIN (name gin_trgm_ops);
SELECT * FROM products WHERE name LIKE '%phone%';  -- now uses index!
SELECT * FROM products WHERE name ILIKE '%PHONE%'; -- also indexed
```

### Pattern 5: SELECT * when columns are large

```sql
-- BAD: SELECT * when you only need 2 columns forces heap fetch
SELECT * FROM products WHERE category = 'Electronics';

-- GOOD: only select needed columns (enables index-only scan)
SELECT id, name, price FROM products WHERE category = 'Electronics';

-- BETTER: covering index with INCLUDE
CREATE INDEX idx_products_category_cover ON products (category)
    INCLUDE (id, name, price);
-- Query now uses Index Only Scan — never touches heap!
```

### Pattern 6: N+1 in SQL (ORM-generated)

```sql
-- BAD: application runs 1 + N queries
-- SELECT * FROM customers LIMIT 100
-- Then for each customer: SELECT * FROM orders WHERE customer_id = ?

-- GOOD: single JOIN
SELECT
    c.id, c.full_name, c.email,
    COUNT(o.id) AS order_count,
    SUM(o.total) AS lifetime_value
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
GROUP BY c.id, c.full_name, c.email;
```

## Section 4: Join strategies

PostgreSQL chooses between three join algorithms:

```
Nested Loop   — good for small tables or small result sets
              — O(n*m) in worst case
              — uses index on inner table

Hash Join     — good for large unsorted tables
              — builds hash table on smaller side
              — only for equality joins

Merge Join    — good for pre-sorted data
              — requires both sides sorted on join key
              — O(n+m)
```

```sql
-- Force a join type to test alternatives
SET enable_nestloop = OFF;   -- disable nested loop
SET enable_hashjoin = OFF;   -- disable hash join
SET enable_mergejoin = OFF;  -- disable merge join

EXPLAIN SELECT * FROM orders o JOIN customers c ON o.customer_id = c.id;

-- Reset
RESET enable_nestloop;
```

## Section 5: Statistics and the planner

The planner uses statistics from `pg_statistic` to estimate row counts.
Wrong estimates → wrong plans.

```sql
-- View column statistics
SELECT
    attname AS column,
    n_distinct,       -- estimate of distinct values (-1 = all unique, e.g. PK)
    correlation,      -- 1.0 = perfectly ordered, 0 = random, -1 = reverse ordered
    most_common_vals,
    most_common_freqs,
    histogram_bounds
FROM pg_stats
WHERE tablename = 'orders' AND attname = 'status';

-- Increase statistics target for a heavily-filtered column
ALTER TABLE orders ALTER COLUMN status SET STATISTICS 500;
ANALYZE orders;

-- Check estimate accuracy
EXPLAIN (ANALYZE, FORMAT JSON)
SELECT * FROM orders WHERE status = 'pending' AND customer_id = 100;
-- Compare "Plan Rows" vs "Actual Rows"
-- If off by >10x: consider increasing statistics target
```

### Extended statistics (multi-column correlations)

```sql
-- If two columns are correlated (e.g. city & country), tell the planner
CREATE STATISTICS orders_customer_status ON customer_id, status FROM orders;
ANALYZE orders;
-- Now multi-column estimates are more accurate
```

## Section 6: `pg_stat_statements` in production

```sql
-- Set up monitoring dashboard for top queries

-- Queries consuming most I/O (disk reads)
SELECT
    LEFT(query, 80) AS query_snippet,
    calls,
    ROUND(total_exec_time::numeric / calls, 2) AS avg_ms,
    shared_blks_read AS disk_reads,
    shared_blks_hit  AS cache_hits,
    ROUND(shared_blks_hit::numeric /
          NULLIF(shared_blks_hit + shared_blks_read, 0) * 100, 2) AS hit_pct
FROM pg_stat_statements
WHERE shared_blks_read > 1000
ORDER BY shared_blks_read DESC
LIMIT 20;

-- Queries with high variability (spikes)
SELECT
    LEFT(query, 80) AS query_snippet,
    calls,
    ROUND(mean_exec_time::numeric, 2) AS mean_ms,
    ROUND(stddev_exec_time::numeric, 2) AS stddev_ms,
    ROUND(max_exec_time::numeric, 2) AS max_ms
FROM pg_stat_statements
ORDER BY stddev_exec_time DESC
LIMIT 20;
```

## Section 7: VACUUM strategy

```sql
-- Check tables that need vacuuming
SELECT
    schemaname || '.' || relname AS table_name,
    n_dead_tup,
    n_live_tup,
    ROUND(100 * n_dead_tup::numeric / NULLIF(n_live_tup + n_dead_tup, 0), 2) AS dead_pct,
    last_autovacuum,
    autovacuum_count
FROM pg_stat_user_tables
WHERE n_dead_tup > 10000
ORDER BY n_dead_tup DESC;

-- Tune autovacuum aggressively for high-write tables
ALTER TABLE orders SET (
    autovacuum_vacuum_scale_factor = 0.01,  -- trigger at 1% dead (default: 20%)
    autovacuum_analyze_scale_factor = 0.005 -- analyze at 0.5% change
);
```

## Section 8: Parallel query tuning

PostgreSQL can use multiple CPUs for a single query since version 9.6.

```sql
-- Check parallel settings
SHOW max_parallel_workers_per_gather;  -- default 2
SHOW max_parallel_workers;             -- default 8

-- Increase for analytical workloads (session-level)
SET max_parallel_workers_per_gather = 4;

-- Verify a query uses parallelism
EXPLAIN (ANALYZE, BUFFERS)
SELECT customer_id, SUM(total) FROM orders GROUP BY customer_id;
-- Look for: Gather / Gather Merge node at the top
-- "Workers Planned: 4" / "Workers Launched: 4"

-- Force/disable parallel for testing
SET parallel_tuple_cost = 0;        -- make parallel cheaper
SET min_parallel_table_scan_size = '8MB';  -- lower threshold

-- Parallel-safe functions (required for custom functions to run in workers)
CREATE FUNCTION my_func(x INT) RETURNS INT
LANGUAGE SQL PARALLEL SAFE AS $$ SELECT x * 2 $$;
```

## Section 9: Index usage, bloat, and maintenance

```sql
-- Index size and usage (pg_stat_user_indexes names its columns relname and indexrelname)
SELECT
    schemaname || '.' || relname AS table_name,
    indexrelname                 AS index_name,
    pg_size_pretty(pg_relation_size(indexrelid)) AS index_size,
    idx_scan,
    idx_tup_read,
    idx_tup_fetch,
    -- Unused indexes waste space and slow down writes. Counts reset with the statistics,
    -- and primary keys and unique indexes enforce constraints even with idx_scan = 0.
    CASE WHEN idx_scan = 0 THEN 'unused since stats reset' ELSE 'used' END AS status
FROM pg_stat_user_indexes
ORDER BY pg_relation_size(indexrelid) DESC
LIMIT 20;

-- Measure bloat in one B-tree index (reads the whole index, so run it off-peak)
CREATE EXTENSION IF NOT EXISTS pgstattuple;
SELECT avg_leaf_density, leaf_fragmentation FROM pgstatindex('idx_orders_customer');
-- A fresh B-tree is about 90% dense; well under 50% means rebuilding will shrink it

-- Find duplicate indexes (same columns, different names)
SELECT
    indrelid::regclass AS table_name,
    array_agg(indexrelid::regclass) AS indexes,
    array_agg(indkey) AS index_keys
FROM pg_index
GROUP BY indrelid, indkey
HAVING COUNT(*) > 1;

-- Rebuild a bloated index without locking the table
REINDEX INDEX CONCURRENTLY idx_orders_customer;
-- Or rebuild all indexes on a table:
REINDEX TABLE CONCURRENTLY orders;

-- Share of scans that used an index, per table. A low share on a large table that is
-- queried for few rows suggests a missing index; analytics tables scanned in full are
-- expected to be low.
SELECT
    schemaname,
    relname AS table_name,
    ROUND(
        idx_scan::numeric / NULLIF(idx_scan + seq_scan, 0) * 100, 2
    ) AS index_scan_pct,
    seq_scan,
    idx_scan
FROM pg_stat_user_tables
ORDER BY seq_scan DESC
LIMIT 20;
-- Check the queries behind a low share in pg_stat_statements before adding an index.
```

## Exercises

### Exercise 1: Query diagnosis
Run `pg_stat_statements` on a loaded database. Find the top 5 slowest queries.
For each: run `EXPLAIN (ANALYZE, BUFFERS)`, identify the bottleneck, and fix it.

### Exercise 2: Index challenge
Given a table of 5M events:
```sql
SELECT user_id, COUNT(*), MAX(occurred_at)
FROM events
WHERE event_type = 'purchase'
  AND occurred_at >= '2024-01-01' AND occurred_at < '2024-04-01'
GROUP BY user_id
ORDER BY COUNT(*) DESC
LIMIT 100;
```
Design the optimal index. Measure before/after with EXPLAIN ANALYZE.

### Exercise 3: Rewrite for the planner
Rewrite these queries to be optimizer-friendly:
1. `WHERE DATE(created_at) = CURRENT_DATE`
2. `WHERE LOWER(email) = $1`
3. `WHERE name LIKE '%search_term%'`
4. `WHERE status = 'active' OR status = 'trial'`

## Interview Q&A

Answer aloud first, then open the answer.

1. What does `Seq Scan` in an EXPLAIN plan mean?
   <details><summary>Answer</summary>

   PostgreSQL reads the whole table page by page. That is optimal when a large share of rows is needed or the table is small; on a large table with a selective filter it signals a missing or unusable index.

   </details>

2. What is an Index Only Scan and when does it happen?
   <details><summary>Answer</summary>

   The query is answered from the index alone, without visiting the table. It needs every referenced column in the index (as key or `INCLUDE`) and pages marked all-visible in the visibility map (recently vacuumed). `Heap Fetches` in EXPLAIN shows how often it still had to check the table.

   </details>

3. What is the difference between Hash Join, Merge Join, and Nested Loop?
   <details><summary>Answer</summary>

   Nested loop: for each outer row, probe the inner side; good when the outer side is small and the inner side is indexed. Hash join: build a hash table on the smaller input and probe it with the other; equality only, needs `work_mem`. Merge join: walk two inputs sorted on the join key; good for large inputs that are already sorted.

   </details>

4. Why can wrapping a column in a function defeat an index?
   <details><summary>Answer</summary>

   The index stores raw column values. `WHERE lower(email) = …` or `WHERE date(created_at) = …` asks for a computed value that is not in the index, so it cannot seek. Fix it with an expression index on the same expression (on a `timestamptz` column, fix the time zone, as in `(created_at AT TIME ZONE 'UTC')::date`, or PostgreSQL rejects the index as not immutable), or rewrite it as a range on the raw column (`created_at >= d AND created_at < d + 1`).

   </details>

5. What does `pg_stat_statements` measure?
   <details><summary>Answer</summary>

   For each normalized query: calls, total/mean/max execution time, rows, shared-buffer hits and reads, and temp I/O since the last reset. Sort by `total_exec_time` to find what costs the most overall.

   </details>

6. What is the Three-Star system for index design?
   <details><summary>Answer</summary>

   Lahdenmäki's index rating. Star 1: matching rows are adjacent in the index (equality columns first). Star 2: rows come out in ORDER BY order, so no sort is needed. Star 3: the index contains every column the query needs (index-only scan).

   </details>

7. What is the INCLUDE clause on an index?
   <details><summary>Answer</summary>

   `CREATE INDEX … (customer_id) INCLUDE (total)` stores extra non-key columns in the leaf pages. They cannot be searched, but they enable index-only scans without widening the key (PostgreSQL 11+).

   </details>

8. How do you find queries with stale statistics?
   <details><summary>Answer</summary>

   Compare estimated vs actual rows in `EXPLAIN ANALYZE` (large mismatch), and check `last_analyze`, `last_autoanalyze`, and `n_mod_since_analyze` in `pg_stat_user_tables`.

   </details>

9. What is `pg_trgm` used for?
   <details><summary>Answer</summary>

   Trigram index operator classes (GIN or GiST) that support `LIKE '%term%'`, `ILIKE`, and similarity search, which a B-tree cannot do with a leading wildcard.

   </details>

10. Why should you increase `statistics_target` on some columns?
   <details><summary>Answer</summary>

   The default sample (100) keeps a limited list of most common values and histogram buckets, so skewed or high-cardinality columns get poor estimates. Raising it per column (`ALTER TABLE … ALTER COLUMN … SET STATISTICS 1000`) improves estimates at the cost of slower ANALYZE and planning.

   </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| Row estimate vs actual rows wildly off | Run `ANALYZE`; increase `statistics_target` for skewed columns; add `CREATE STATISTICS` for correlated columns |
| Index not used despite existing | Function wrap defeats index: use functional index or rewrite query; check for a cast on the column in the plan, such as a numeric parameter against an integer column |
| OR predicate on different columns causes Seq Scan | Rewrite as `UNION ALL`; each branch uses its own index |
| Leading wildcard `LIKE '%...'` can't use B-tree | Add `pg_trgm` GIN index; or switch to full-text search |
| Sort bottleneck in EXPLAIN (Sort node high cost) | Add index with matching `ORDER BY` column(s) so planner uses index scan instead |
| Hash Join spilling to disk (`Batches > 1`) | Increase `work_mem` for the session, or `hash_mem_multiplier` (PG 13+) so hash tables get more memory than sorts; check that the planner hashed the smaller side (bad row estimates can flip it) |
| Nested Loop running N×M iterations | Ensure inner table has an index on the join column; consider Hash Join via `SET enable_nestloop = OFF` to test |
| Index created but `pg_stat_user_indexes.idx_scan = 0` | Stale or redundant index: drop it; it slows every write with zero benefit |
| Index bloat after many updates | Run `REINDEX INDEX CONCURRENTLY idx_name` to rebuild without locking |
| Parallel query not activating | Lower `min_parallel_table_scan_size`; ensure function is `PARALLEL SAFE`; check `max_parallel_workers_per_gather` |
| `EXPLAIN` estimate good but query still slow | Inspect `Buffers: read=N`: high disk reads mean data not cached; consider `pg_prewarm` or `effective_cache_size` tuning |
| `SELECT *` preventing Index Only Scan | List only required columns; add `INCLUDE` clause to covering index |

## GitHub practice repos

| Repo | Stars | What to do |
|------|----|-----------|
| [danielbeach/data-engineering-practice](https://github.com/danielbeach/data-engineering-practice) | 3k | Exercise 5: after creating the schema, use `EXPLAIN ANALYZE` on the queries you write to practice reading plans |
| [shiningflash/data-engineering-practice-problems](https://github.com/shiningflash/data-engineering-practice-problems) | 14 | The "Rolling Analytics" scenario (continuous sensor feeds) is a good stress-test for query optimization under live load |

## Key links

- https://use-the-index-luke.com/
- https://explain.depesz.com/
- https://www.postgresql.org/docs/current/using-explain.html
- https://www.postgresql.org/docs/current/pgstatstatements.html
