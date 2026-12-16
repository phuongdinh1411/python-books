# Pillar 1: SQL fundamentals & advanced SQL

> Duration: 2 weeks. Priority: critical; every later pillar builds on it.

## In 60 seconds

- Logical order: FROM/JOIN → WHERE → GROUP BY → HAVING → SELECT (window functions run here) → DISTINCT → ORDER BY → LIMIT. That is why you cannot filter a window function in WHERE: compute it in a CTE, filter outside.
- NULL means unknown: `= NULL` is never true, `COUNT(col)` skips NULLs, and `NOT IN (subquery)` returns nothing if the subquery yields a NULL.
- Window functions add a per-row value computed over a partition without collapsing rows: ranking, running totals, `LAG`/`LEAD`.
- Patterns to know cold: top-N per group, latest row per key, running totals, period-over-period with `LAG`, gaps-and-islands (date − `ROW_NUMBER()`), funnels and retention.
- A `LEFT JOIN` with a WHERE filter on the right table silently becomes an inner join; put that condition in `ON`.

### Do not confuse

| Pair | Difference |
|---|---|
| `WHERE` vs `HAVING` | Filters rows before grouping vs filters groups after aggregation. |
| `ROW_NUMBER` / `RANK` / `DENSE_RANK` | With ties: 1,2,3,4 / 1,1,3,4 / 1,1,2,3. |
| `UNION` vs `UNION ALL` | Removes duplicates (sort or hash) vs just appends. |
| `ROWS` vs `RANGE` frame | Physical rows vs peer values; the default frame with `ORDER BY` is `RANGE … CURRENT ROW`, which includes ties. |
| `NOT IN` vs `NOT EXISTS` | Breaks when the subquery returns a NULL vs NULL-safe. |

Priority: study sections 1-6 first, then 7, 9, 10, 11. Section 8 can wait.

> Say this in the interview: "I write it as CTEs: filter, rank with `ROW_NUMBER()` over the partition, then keep `rn = 1`, and I check how NULLs and ties behave."

## Learning objectives

- Write correct, idiomatic SQL for any CRUD and reporting task
- Master JOINs, GROUP BY, HAVING, subqueries, and CTEs
- Use window functions fluently (ROW_NUMBER, RANK, LAG, LEAD, running totals)
- Write recursive CTEs for hierarchical data
- Understand NULL handling and set operations
- Apply SQL to real analytics tasks (cohorts, funnels, retention)

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [SQLZoo](https://sqlzoo.net/) | Interactive | Free |
| [Mode SQL Tutorial](https://mode.com/sql-tutorial/) | Tutorial | Free |
| [pgexercises.com](https://pgexercises.com/) | Interactive | Free |
| [PostgreSQL Tutorial](https://www.postgresqltutorial.com/) | Tutorial | Free |
| [Markus Winand: Modern SQL](https://modern-sql.com/) | Site | Free |
| [use-the-index-luke.com](https://use-the-index-luke.com/) | Site | Free (same author as *SQL Performance Explained* book) |
| [W3Schools SQL Reference](https://www.w3schools.com/sql/) | Reference | Free |

> Optional paid book: *Learning SQL*, 3rd edition, by Alan Beaulieu (O'Reilly)

## Setup: practice database

```sql
-- Use PostgreSQL for all examples (install via Docker)
-- docker run -e POSTGRES_PASSWORD=pass -p 5432:5432 postgres:16

-- Sample schema we'll use throughout
CREATE TABLE customers (
    id          SERIAL PRIMARY KEY,
    email       VARCHAR(255) UNIQUE NOT NULL,
    full_name   VARCHAR(255),
    country     VARCHAR(100),
    referred_by_id INTEGER REFERENCES customers(id),
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE products (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(255) NOT NULL,
    category    VARCHAR(100),
    price       NUMERIC(10, 2),
    cost        NUMERIC(10, 2),
    stock       INTEGER DEFAULT 0
);

CREATE TABLE orders (
    id          SERIAL PRIMARY KEY,
    customer_id INTEGER REFERENCES customers(id),
    status      VARCHAR(50) DEFAULT 'pending',
    total       NUMERIC(10, 2),
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE order_items (
    id          SERIAL PRIMARY KEY,
    order_id    INTEGER REFERENCES orders(id),
    product_id  INTEGER REFERENCES products(id),
    quantity    INTEGER NOT NULL,
    unit_price  NUMERIC(10, 2) NOT NULL
);

CREATE TABLE events (
    id          BIGSERIAL PRIMARY KEY,
    user_id     INTEGER,
    event_type  VARCHAR(100),
    page        VARCHAR(255),
    occurred_at TIMESTAMPTZ DEFAULT NOW()
);
```

## Section 1: SELECT foundations

### SELECT, WHERE, ORDER BY, LIMIT

```sql
-- Basic select
SELECT id, full_name, email FROM customers;

-- All columns (avoid in production — always name columns)
SELECT * FROM customers;

-- Filtering
SELECT * FROM orders
WHERE status = 'completed'
  AND total > 100
  AND created_at >= '2024-01-01';

-- Pattern matching
SELECT * FROM customers
WHERE email LIKE '%@gmail.com'   -- % = any chars
  OR full_name ILIKE 'alice%';   -- ILIKE = case-insensitive

-- IN and BETWEEN
SELECT * FROM products
WHERE category IN ('Electronics', 'Clothing')
  AND price BETWEEN 10 AND 500;

-- Sorting
SELECT * FROM products
ORDER BY price DESC, name ASC;

-- Pagination
SELECT * FROM products
ORDER BY id
LIMIT 20 OFFSET 40;   -- page 3 of 20-row pages (rows 41 to 60)
```

### NULL handling: the most common trap

```sql
-- NULL is NOT a value — it's the absence of a value
-- NULL = NULL is UNKNOWN (not TRUE!)

SELECT * FROM customers WHERE full_name = NULL;    -- WRONG: returns nothing
SELECT * FROM customers WHERE full_name IS NULL;   -- CORRECT
SELECT * FROM customers WHERE full_name IS NOT NULL;

-- COALESCE: return first non-null value
SELECT
    id,
    COALESCE(full_name, 'Anonymous') AS display_name,
    COALESCE(country, 'Unknown') AS country
FROM customers;

-- NULLIF: return NULL if two values are equal
SELECT NULLIF(stock, 0) AS stock  -- NULL when stock=0 (avoids divide-by-zero)
FROM products;

-- NULLs in aggregates: COUNT(*) counts rows, COUNT(col) skips NULLs
SELECT
    COUNT(*)           AS total_rows,
    COUNT(full_name)   AS rows_with_name,
    COUNT(DISTINCT country) AS unique_countries
FROM customers;
```

## Section 2: JOINs

```
         INNER JOIN          LEFT JOIN           RIGHT JOIN         FULL JOIN
       ┌────┬────┐         ┌────┬────┐         ┌────┬────┐       ┌────┬────┐
  A    │ A∩B│    │ B   A   │ A  │A∩B │ B   A   │    │A∩B │ B  A  │ A  │A∩B │ B
  ─────┼────┼────┤    ─────┼────┼────┤    ─────┼────┼────┤  ─────┼────┼────┤
       │only│    │         │only│    │         │    │only│        │only│only│
       └────┴────┘         └────┴────┘         └────┴────┘       └────┴────┘
     both sides only        all of A            all of B           both sides
```

```sql
-- INNER JOIN: only matching rows from both sides
SELECT
    o.id AS order_id,
    c.full_name,
    o.total,
    o.status
FROM orders o
INNER JOIN customers c ON o.customer_id = c.id;

-- LEFT JOIN: all orders, customer info if it exists
SELECT
    o.id,
    c.full_name,  -- NULL if no customer match
    o.total
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.id;

-- Find orders with NO customer (data quality check)
SELECT o.*
FROM orders o
LEFT JOIN customers c ON o.customer_id = c.id
WHERE c.id IS NULL;

-- Multiple JOINs
SELECT
    o.id AS order_id,
    c.full_name AS customer,
    p.name AS product,
    oi.quantity,
    oi.unit_price,
    (oi.quantity * oi.unit_price) AS line_total
FROM orders o
JOIN customers c ON o.customer_id = c.id
JOIN order_items oi ON oi.order_id = o.id
JOIN products p ON oi.product_id = p.id
WHERE o.status = 'completed'
ORDER BY o.created_at DESC;

-- SELF JOIN: compare rows in same table
SELECT
    a.full_name AS customer,
    b.full_name AS referred_by
FROM customers a
LEFT JOIN customers b ON a.referred_by_id = b.id;

-- CROSS JOIN: cartesian product (every combination)
SELECT p1.name, p2.name
FROM products p1
CROSS JOIN products p2
WHERE p1.id < p2.id;   -- avoid duplicates
```

## Section 3: Aggregation

```sql
-- Basic aggregates
SELECT
    COUNT(*)                    AS total_orders,
    SUM(total)                  AS revenue,
    AVG(total)                  AS avg_order_value,
    MIN(total)                  AS min_order,
    MAX(total)                  AS max_order,
    PERCENTILE_CONT(0.5)
        WITHIN GROUP (ORDER BY total) AS median_order
FROM orders
WHERE status = 'completed';

-- GROUP BY
SELECT
    c.country,
    COUNT(o.id)      AS order_count,
    SUM(o.total)     AS total_revenue,
    AVG(o.total)     AS avg_order
FROM orders o
JOIN customers c ON o.customer_id = c.id
WHERE o.status = 'completed'
GROUP BY c.country
ORDER BY total_revenue DESC;

-- HAVING: filter on aggregated results (WHERE can't do this)
SELECT
    customer_id,
    COUNT(*) AS order_count,
    SUM(total) AS lifetime_value
FROM orders
WHERE status = 'completed'
GROUP BY customer_id
HAVING COUNT(*) >= 5           -- only customers with 5+ orders
   AND SUM(total) > 1000
ORDER BY lifetime_value DESC;

-- ROLLUP: add subtotals and grand total.
-- GROUPING(col) is 1 on subtotal rows, so it tells a subtotal apart from a real NULL.
-- COALESCE(country, 'ALL') would label customers with no country as 'ALL' too.
SELECT
    CASE WHEN GROUPING(c.country) = 1 THEN 'ALL' ELSE COALESCE(c.country, '(none)') END AS country,
    CASE WHEN GROUPING(o.status)  = 1 THEN 'ALL' ELSE o.status END                    AS status,
    COUNT(*)     AS orders,
    SUM(o.total) AS revenue
FROM orders o
JOIN customers c ON o.customer_id = c.id
GROUP BY ROLLUP (c.country, o.status);

-- CUBE: subtotals for every combination of the listed columns
SELECT
    c.country,
    o.status,
    DATE_TRUNC('month', o.created_at) AS month,
    COUNT(*) AS orders,
    GROUPING(c.country, o.status, DATE_TRUNC('month', o.created_at)) AS grouping_level  -- bitmask, 7 = grand total
FROM orders o
JOIN customers c ON o.customer_id = c.id
GROUP BY CUBE (c.country, o.status, DATE_TRUNC('month', o.created_at));
```

## Section 4: Subqueries and CTEs

### Subqueries

```sql
-- Scalar subquery (returns one value)
SELECT *
FROM orders
WHERE total > (
    SELECT AVG(total) FROM orders WHERE status = 'completed'
);

-- IN subquery
SELECT * FROM customers
WHERE id IN (
    SELECT DISTINCT customer_id
    FROM orders
    WHERE total > 500
);

-- EXISTS: PostgreSQL plans IN (subquery) and EXISTS the same way, as a semi-join.
-- The difference that matters is NOT IN vs NOT EXISTS: NOT IN returns nothing if the subquery yields a NULL.
SELECT * FROM customers c
WHERE EXISTS (
    SELECT 1
    FROM orders o
    WHERE o.customer_id = c.id
      AND o.status = 'completed'
      AND o.total > 500
);

-- Correlated subquery (references outer query — runs once per row)
SELECT
    p.name,
    p.price,
    (SELECT AVG(oi.unit_price)
     FROM order_items oi
     WHERE oi.product_id = p.id) AS avg_sold_price
FROM products p;
```

### CTEs (common table expressions)

CTEs make complex queries readable by naming intermediate results.

```sql
-- Basic CTE
WITH completed_orders AS (
    SELECT *
    FROM orders
    WHERE status = 'completed'
),
high_value_customers AS (
    SELECT customer_id, SUM(total) AS lifetime_value
    FROM completed_orders
    GROUP BY customer_id
    HAVING SUM(total) > 1000
)
SELECT
    c.full_name,
    c.email,
    hvc.lifetime_value
FROM customers c
JOIN high_value_customers hvc ON c.id = hvc.customer_id
ORDER BY hvc.lifetime_value DESC;


-- Multiple CTEs chained
WITH monthly_revenue AS (
    SELECT
        DATE_TRUNC('month', created_at) AS month,
        SUM(total) AS revenue
    FROM orders
    WHERE status = 'completed'
    GROUP BY 1
),
revenue_with_lag AS (
    SELECT
        month,
        revenue,
        LAG(revenue) OVER (ORDER BY month) AS prev_month_revenue
    FROM monthly_revenue
)
SELECT
    month,
    revenue,
    prev_month_revenue,
    ROUND(
        (revenue - prev_month_revenue) / NULLIF(prev_month_revenue, 0) * 100, 2
    ) AS mom_growth_pct
FROM revenue_with_lag
ORDER BY month;
```

### Recursive CTEs: hierarchical data

```sql
-- Employee hierarchy (manager → reports)
CREATE TABLE employees (
    id          SERIAL PRIMARY KEY,
    name        VARCHAR(100),
    manager_id  INTEGER REFERENCES employees(id)
);

WITH RECURSIVE org_chart AS (
    -- Base case: top-level (CEO, no manager)
    SELECT id, name, manager_id, 0 AS depth, name::text AS path
    FROM employees
    WHERE manager_id IS NULL

    UNION ALL

    -- Recursive case: join children to their parent
    SELECT
        e.id,
        e.name,
        e.manager_id,
        oc.depth + 1,
        oc.path || ' > ' || e.name
    FROM employees e
    JOIN org_chart oc ON e.manager_id = oc.id
)
SELECT
    REPEAT('  ', depth) || name AS org_tree,
    depth,
    path
FROM org_chart
ORDER BY path;
```

## Section 5: Window functions

Window functions compute across a "window" of related rows without collapsing them.

```sql
-- Syntax:
-- function() OVER (PARTITION BY col ORDER BY col ROWS/RANGE frame)

-- ROW_NUMBER: sequential rank, no ties
SELECT
    id,
    full_name,
    country,
    created_at,
    ROW_NUMBER() OVER (PARTITION BY country ORDER BY created_at) AS sign_up_rank
FROM customers;

-- RANK vs DENSE_RANK
SELECT
    id,
    total,
    RANK()       OVER (ORDER BY total DESC) AS rank,       -- gaps on ties: 1,2,2,4
    DENSE_RANK() OVER (ORDER BY total DESC) AS dense_rank, -- no gaps: 1,2,2,3
    ROW_NUMBER() OVER (ORDER BY total DESC) AS row_num     -- always unique: 1,2,3,4
FROM orders;

-- LAG and LEAD: access previous/next rows
SELECT
    id,
    customer_id,
    total,
    created_at,
    LAG(total)  OVER (PARTITION BY customer_id ORDER BY created_at) AS prev_order_total,
    LEAD(total) OVER (PARTITION BY customer_id ORDER BY created_at) AS next_order_total,
    total - LAG(total) OVER (PARTITION BY customer_id ORDER BY created_at) AS change_from_prev
FROM orders
ORDER BY customer_id, created_at;

-- Running total and moving average
SELECT
    created_at::date AS date,
    SUM(total) AS daily_revenue,
    SUM(SUM(total)) OVER (ORDER BY created_at::date) AS running_total,
    AVG(SUM(total)) OVER (
        ORDER BY created_at::date
        ROWS BETWEEN 6 PRECEDING AND CURRENT ROW   -- last 7 rows: 7 days only if no day is missing
    ) AS moving_avg_7_rows,
    AVG(SUM(total)) OVER (
        ORDER BY created_at::date
        RANGE BETWEEN INTERVAL '6 days' PRECEDING AND CURRENT ROW  -- true 7 calendar days
    ) AS moving_avg_7d
FROM orders
WHERE status = 'completed'
GROUP BY created_at::date
ORDER BY date;

-- FIRST_VALUE / LAST_VALUE
SELECT
    customer_id,
    id AS order_id,
    total,
    created_at,
    FIRST_VALUE(total) OVER (
        PARTITION BY customer_id ORDER BY created_at
    ) AS first_order_total,
    LAST_VALUE(total) OVER (
        PARTITION BY customer_id ORDER BY created_at
        ROWS BETWEEN UNBOUNDED PRECEDING AND UNBOUNDED FOLLOWING
    ) AS last_order_total
FROM orders;

-- NTILE: split into N buckets
SELECT
    customer_id,
    SUM(total) AS lifetime_value,
    NTILE(4) OVER (ORDER BY SUM(total)) AS quartile
FROM orders
GROUP BY customer_id;
-- quartile 4 = top 25% by LTV
```

## Section 6: Analytics SQL patterns

### Cohort analysis

```sql
-- Monthly cohort: when did each customer first purchase?
WITH cohorts AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', MIN(created_at)) AS cohort_month
    FROM orders
    WHERE status = 'completed'
    GROUP BY customer_id
),
customer_orders AS (
    SELECT
        o.customer_id,
        c.cohort_month,
        DATE_TRUNC('month', o.created_at) AS order_month,
        EXTRACT(YEAR FROM AGE(
            DATE_TRUNC('month', o.created_at),
            c.cohort_month
        )) * 12 +
        EXTRACT(MONTH FROM AGE(
            DATE_TRUNC('month', o.created_at),
            c.cohort_month
        )) AS months_since_first
    FROM orders o
    JOIN cohorts c ON o.customer_id = c.customer_id
    WHERE o.status = 'completed'
)
SELECT
    cohort_month,
    months_since_first,
    COUNT(DISTINCT customer_id) AS active_customers
FROM customer_orders
GROUP BY 1, 2
ORDER BY 1, 2;
```

### Funnel analysis

```sql
-- Conversion funnel: view → add_to_cart → checkout → purchase
WITH funnel AS (
    SELECT
        user_id,
        MAX(CASE WHEN event_type = 'page_view'    THEN 1 ELSE 0 END) AS viewed,
        MAX(CASE WHEN event_type = 'add_to_cart'  THEN 1 ELSE 0 END) AS added,
        MAX(CASE WHEN event_type = 'checkout'     THEN 1 ELSE 0 END) AS checked_out,
        MAX(CASE WHEN event_type = 'purchase'     THEN 1 ELSE 0 END) AS purchased
    FROM events
    WHERE occurred_at >= NOW() - INTERVAL '30 days'
    GROUP BY user_id
)
SELECT
    SUM(viewed)      AS step1_views,
    SUM(added)       AS step2_add_to_cart,
    SUM(checked_out) AS step3_checkout,
    SUM(purchased)   AS step4_purchase,
    ROUND(SUM(added)::numeric       / NULLIF(SUM(viewed), 0) * 100, 2) AS view_to_cart_pct,
    ROUND(SUM(checked_out)::numeric / NULLIF(SUM(added), 0) * 100, 2) AS cart_to_checkout_pct,
    ROUND(SUM(purchased)::numeric   / NULLIF(SUM(checked_out), 0) * 100, 2) AS checkout_to_purchase_pct
FROM funnel;
```

### Retention analysis (N-day retention)

```sql
-- Day-N retention: % of users active again N days after their first active day
WITH activity AS (
    SELECT DISTINCT user_id, occurred_at::date AS day
    FROM events
),
first_seen AS (
    SELECT user_id, MIN(day) AS first_day
    FROM activity
    GROUP BY user_id
),
cohort AS (
    -- only users who have had 30 days to come back; newer users would drag day 30 down
    SELECT user_id, first_day
    FROM first_seen
    WHERE first_day <= CURRENT_DATE - 30
)
SELECT
    a.day - c.first_day AS day_number,
    COUNT(*)            AS retained_users,
    ROUND(COUNT(*)::numeric / (SELECT COUNT(*) FROM cohort) * 100, 2) AS retention_pct
FROM activity a
JOIN cohort c USING (user_id)
WHERE a.day - c.first_day BETWEEN 0 AND 30
GROUP BY 1
ORDER BY 1;
-- The cohort size must be computed over the whole cohort. Counting it inside
-- GROUP BY day_number (FILTER (WHERE day_number = 0)) gives 0 for every day after 0.
```

## Section 7: Date/Time operations

```sql
-- Extract parts
SELECT
    created_at,
    EXTRACT(YEAR  FROM created_at) AS year,
    EXTRACT(MONTH FROM created_at) AS month,
    EXTRACT(DOW   FROM created_at) AS day_of_week,  -- 0=Sunday
    EXTRACT(HOUR  FROM created_at) AS hour
FROM orders;

-- Truncate
SELECT
    DATE_TRUNC('day',   created_at) AS day,
    DATE_TRUNC('week',  created_at) AS week,
    DATE_TRUNC('month', created_at) AS month,
    DATE_TRUNC('year',  created_at) AS year
FROM orders;

-- Intervals and arithmetic
SELECT
    NOW() AS now,
    NOW() - INTERVAL '7 days' AS one_week_ago,
    NOW() + INTERVAL '1 month' AS next_month,
    created_at + INTERVAL '30 days' AS expires_at
FROM orders;

-- Age and duration
SELECT
    customer_id,
    MIN(created_at) AS first_order,
    MAX(created_at) AS last_order,
    AGE(MAX(created_at), MIN(created_at)) AS customer_tenure,
    MAX(created_at)::date - MIN(created_at)::date AS tenure_days
    -- not EXTRACT(DAYS FROM AGE(...)): that is only the days part of '2 mons 14 days', i.e. 14
FROM orders
GROUP BY customer_id;

-- Time zones
SELECT
    created_at                              AS session_tz,  -- shown in the session's TimeZone setting
    created_at AT TIME ZONE 'UTC'           AS utc_explicit,
    created_at AT TIME ZONE 'America/New_York' AS eastern,
    created_at AT TIME ZONE 'Asia/Tokyo'    AS tokyo
FROM orders;
```

## Section 8: Set operations

```sql
-- UNION: combine result sets, removes duplicates
-- (assumes a newsletter_subscribers(email) table)
SELECT email FROM customers
UNION
SELECT email FROM newsletter_subscribers;

-- UNION ALL: combine without deduplication (faster)
SELECT 'customers' AS source, email FROM customers
UNION ALL
SELECT 'subscribers', email FROM newsletter_subscribers;

-- INTERSECT: rows in BOTH results
SELECT customer_id FROM orders WHERE status = 'completed'
INTERSECT
SELECT customer_id FROM orders WHERE total > 1000;

-- EXCEPT: rows in first but NOT second (no order in 90 days, including customers who never ordered)
SELECT id FROM customers
EXCEPT
SELECT DISTINCT customer_id FROM orders WHERE created_at > NOW() - INTERVAL '90 days';
```

## Section 9: LATERAL joins (row-by-row subqueries)

`LATERAL` lets a subquery reference columns from the outer query row by row.
It's the SQL equivalent of a `for` loop over rows.

```sql
-- Top 3 orders per customer (without window functions)
SELECT c.id, c.full_name, latest.order_id, latest.total
FROM customers c
LEFT JOIN LATERAL (
    SELECT id AS order_id, total
    FROM orders
    WHERE customer_id = c.id          -- references outer row!
    ORDER BY created_at DESC
    LIMIT 3
) latest ON TRUE
ORDER BY c.id, latest.total DESC;

-- LATERAL with a function (products.attributes and posts are defined in Pillar 2, section 4)
SELECT p.id, kv.key, kv.value
FROM products p,
LATERAL jsonb_each_text(p.attributes) AS kv(key, value);  -- expand JSONB per row

-- LATERAL unnest (same as the UNNEST approach, explicit form)
SELECT post_id, tag
FROM posts,
LATERAL UNNEST(tags) AS tag;
```

## Section 10: FILTER clause (conditional aggregation)

`FILTER` reads more clearly than `CASE WHEN ... END` inside an aggregate. PostgreSQL plans both the same way, so the choice is about readability. MySQL has no `FILTER`; use `SUM(CASE WHEN ... THEN 1 ELSE 0 END)` there.

```sql
-- Revenue metrics split by status — one scan of the table
SELECT
    DATE_TRUNC('month', created_at)                            AS month,
    COUNT(*)                                                   AS total_orders,
    COUNT(*) FILTER (WHERE status = 'completed')               AS completed,
    COUNT(*) FILTER (WHERE status = 'cancelled')               AS cancelled,
    SUM(total) FILTER (WHERE status = 'completed')             AS net_revenue,
    AVG(total) FILTER (WHERE status = 'completed')             AS avg_completed,
    MAX(total) FILTER (WHERE status = 'completed'
                         AND total >= 500)                     AS largest_big_order
FROM orders
GROUP BY 1
ORDER BY 1;

-- Equivalent CASE WHEN approach (verbose, old style — avoid)
-- SUM(CASE WHEN status = 'completed' THEN total END)
```

## Section 11: Reading EXPLAIN (early introduction)

You will study `EXPLAIN ANALYZE` deeply in Pillar 3, but learn to read basic plans now.

```sql
-- Always run EXPLAIN (ANALYZE, BUFFERS) on slow queries
EXPLAIN (ANALYZE, BUFFERS, FORMAT TEXT)
SELECT * FROM orders WHERE customer_id = 100;

-- What to look for:
--   Seq Scan   = reading every row (may need an index)
--   Index Scan = using an index (good)
--   cost=X..Y  = planner estimate (startup_cost..total_cost)
--   actual time=X..Y rows=N  = measured real execution
--   Buffers: hit=N read=N    = pages found in shared_buffers vs requested from the OS (page cache or disk)

-- Example output to recognise:
--   Seq Scan on orders  (cost=0.00..2500.00 rows=100000 ...)
--      Filter: (customer_id = 100)
--      Rows Removed by Filter: 99900   <- BAD: scanning 100k rows for ~100 results
-- Fix: CREATE INDEX idx_orders_customer ON orders(customer_id);
```

## Exercises

### Exercise 1: Sales report
Write a query that returns the top 10 products by revenue in the last 90 days,
including: product name, units sold, total revenue, % of total revenue.

### Exercise 2: Customer segmentation (RFM)
Segment customers by Recency (days since last order), Frequency (order count),
and Monetary (total spend). Use NTILE(5) for each dimension.

### Exercise 3: Month-over-month growth
Using window functions, compute: monthly revenue, previous month revenue, MoM growth %,
and 3-month rolling average. Flag months where growth was negative.

### Exercise 4: Identify gaps
Find all customers who made at least 2 orders with a gap of more than 60 days
between consecutive orders.

## Interview Q&A

Answer aloud first, then open the answer.

1. What is the difference between WHERE and HAVING?
   <details><summary>Answer</summary>

   WHERE filters individual rows before grouping and cannot use aggregates. HAVING filters groups after aggregation and can (`HAVING COUNT(*) > 5`).

   </details>

2. When should you use EXISTS instead of IN?
   <details><summary>Answer</summary>

   The important difference is NULL handling: use `NOT EXISTS` instead of `NOT IN` when the subquery can return NULL, because `NOT IN` then returns no rows. For performance, modern planners usually turn both `IN` and `EXISTS` into semi-joins, so they are often identical; `EXISTS` can stop at the first match in a correlated check.

   </details>

3. What is the difference between RANK, DENSE_RANK, and ROW_NUMBER?
   <details><summary>Answer</summary>

   They differ only on ties. `ROW_NUMBER` gives unique numbers 1,2,3,4 (ties broken arbitrarily unless the ORDER BY is unique). `RANK` gives 1,1,3,4 with gaps. `DENSE_RANK` gives 1,1,2,3 without gaps.

   </details>

4. What does PARTITION BY do in a window function?
   <details><summary>Answer</summary>

   It splits rows into groups, and the window function restarts for each group. Like GROUP BY, but every row is kept.

   </details>

5. Why is `COUNT(col)` different from `COUNT(*)`?
   <details><summary>Answer</summary>

   `COUNT(*)` counts rows. `COUNT(col)` counts rows where `col` is not NULL.

   </details>

6. What does a recursive CTE need to work correctly?
   <details><summary>Answer</summary>

   An anchor (non-recursive) query, `UNION ALL`, and a recursive query that references the CTE and eventually returns no rows (a termination condition). For graphs, also prevent cycles: track the path, cap the depth, or use PostgreSQL 14's `CYCLE` clause.

   </details>

7. When would you use UNION ALL instead of UNION?
   <details><summary>Answer</summary>

   When duplicates are impossible or wanted. `UNION ALL` just appends; `UNION` must deduplicate the whole result with a sort or hash.

   </details>

8. What is the ROWS BETWEEN clause in a window function?
   <details><summary>Answer</summary>

   It defines the window frame in physical rows around the current row, e.g. `ROWS BETWEEN 6 PRECEDING AND CURRENT ROW` for a 7-row moving average. Without it, an ordered window uses `RANGE UNBOUNDED PRECEDING … CURRENT ROW`, which also includes every row tied with the current one.

   </details>

9. What is a correlated subquery and when is it slow?
   <details><summary>Answer</summary>

   A subquery that references the outer query's columns, so logically it runs once per outer row. It is slow when the planner cannot turn it into a join and the inner lookup is not indexed: cost ≈ outer rows × inner cost. Rewrite it as a JOIN, `LATERAL`, or a window function.

   </details>

10. What does COALESCE do?
   <details><summary>Answer</summary>

   Returns its first non-NULL argument, e.g. `COALESCE(discount, 0)` for a default.

   </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| NULL trap: `col = NULL` silently returns no rows | Always use `IS NULL` / `IS NOT NULL`; use `COALESCE` for defaults |
| Divide-by-zero in aggregates | Wrap denominator with `NULLIF(expr, 0)` |
| Duplicate rows after JOIN on 1-to-many | Use `DISTINCT`, or aggregate before joining; understand cardinality first |
| Window function vs GROUP BY confusion | Window functions don't collapse rows: use `GROUP BY` to aggregate, window functions to annotate |
| Correlated subquery performance | Runs once per outer row (O(n)); replace with JOIN or lateral join when possible |
| OR on different columns is slow | PostgreSQL combines one index per column with a `BitmapOr`, so index both columns first; rewrite as `UNION ALL` only if the plan still scans |
| Leading wildcard `LIKE '%term%'` | Use `pg_trgm` GIN index or full-text search (`tsvector` / `tsquery`) |
| Pagination with large OFFSET is slow | Use keyset pagination (`WHERE id > last_seen_id LIMIT 20`) instead of `OFFSET` |
| Date arithmetic time-zone bugs | Store all timestamps as `TIMESTAMPTZ`; always truncate/extract in explicit time zone |
| ROLLUP/CUBE producing unexpected NULLs | Use `GROUPING(col)`, which is 1 on subtotal rows; `COALESCE(col, 'ALL')` mislabels real NULLs as subtotals |
| Recursive CTE infinite loops | Always include a termination condition and test depth limit (`WHERE depth < 100`) |
| Case-sensitive string comparison | Use `ILIKE` or `LOWER(col) = LOWER(:param)` for case-insensitive matching |
| Funnel analysis over-counting | Dedup with `MAX(CASE WHEN ...)` per user, not `COUNT(*)` per event |

## GitHub practice repos

| Repo | Stars | What to do |
|------|----|-----------|
| [danielbeach/data-engineering-practice](https://github.com/danielbeach/data-engineering-practice) | 3k | Exercises 1-5 (download files, web scraping, JSON→CSV, Postgres data modeling), all directly reinforce this pillar |
| [NUKnightLab/sql-mysteries](https://github.com/NUKnightLab/sql-mysteries) | 2.3k | Solve the SQL murder mystery after finishing this pillar: covers JOINs, subqueries, aggregation in a narrative format |
| [shiningflash/data-engineering-practice-problems](https://github.com/shiningflash/data-engineering-practice-problems) | 14 | Real-world broken-data scenarios (bad CSVs, schema drift, silent ETL skips), good stretch problems after the basics |

## Key links

- https://sqlzoo.net/
- https://pgexercises.com/
- https://mode.com/sql-tutorial/advanced-sql/
- https://modern-sql.com/
- https://www.postgresql.org/docs/current/functions-window.html
