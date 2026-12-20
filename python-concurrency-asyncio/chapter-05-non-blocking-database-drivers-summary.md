# Chapter 5: Non-blocking database drivers

## Core idea
The chapter applies the patterns of Chapter 4 to PostgreSQL with `asyncpg`, an asyncio-native driver. It adds three ideas: connection pools, so several queries run at once; asynchronous generators, so large result sets stream instead of loading into memory; and transactions, including nested ones backed by savepoints.

## Why asyncpg

`psycopg2`, the long-standing PostgreSQL driver, is synchronous: each query blocks the thread. `asyncpg` is written for asyncio and speaks PostgreSQL's binary protocol, which makes it one of the fastest Python drivers.

```python
import asyncio
import asyncpg

async def main():
    conn = await asyncpg.connect(
        host='127.0.0.1', port=5432,
        user='postgres', password='password', database='products',
    )
    version = await conn.fetchval('SELECT version()')
    print(version)
    await conn.close()

asyncio.run(main())
```

Since the book, psycopg 3 has gained an async API (`psycopg.AsyncConnection`, and `AsyncConnectionPool` in `psycopg_pool`). It is a reasonable choice when you want one driver for both sync and async code. SQLAlchemy 2.0's asyncio extension runs on either driver.

## Schema and queries

```python
# fragment
CREATE_TABLE = """
    CREATE TABLE IF NOT EXISTS product (
        product_id   SERIAL PRIMARY KEY,
        product_name TEXT NOT NULL,
        brand_id     INT NOT NULL
    )
"""

await conn.execute(CREATE_TABLE)

# $1, $2 ... are server-side parameters: the values never become SQL text
products = await conn.fetch(
    'SELECT product_id, product_name FROM product WHERE brand_id = $1',
    brand_id,
)
for row in products:
    print(row['product_name'])
```

| Method | Returns |
|---|---|
| `conn.fetch(sql, *args)` | List of `Record` objects |
| `conn.fetchrow(sql, *args)` | One `Record`, or `None` |
| `conn.fetchval(sql, *args)` | The first column of the first row |
| `conn.execute(sql, *args)` | The status string, such as `'INSERT 0 1'` |
| `conn.executemany(sql, args_list)` | Runs one statement for each tuple of arguments |

The book loads its sample data with `executemany`, which sends one prepared statement with many argument sets:

```python
# fragment
await conn.executemany(
    'INSERT INTO product (product_name, brand_id) VALUES ($1, $2)',
    [('shirt', 1), ('shoes', 2), ('hat', 1)],
)
```

For bulk loads of many thousands of rows, `conn.copy_records_to_table` uses PostgreSQL's `COPY` and is much faster still.

## Connection pools

A connection runs one query at a time. Running two queries on the same connection concurrently raises `InterfaceError: another operation is in progress`. To run queries in parallel you need a pool, a set of open connections that tasks borrow and return.

```python
import asyncio
import asyncpg

async def query(pool: asyncpg.Pool, product_id: int):
    async with pool.acquire() as conn:          # waits if all connections are busy
        return await conn.fetchrow(
            'SELECT * FROM product WHERE product_id = $1', product_id
        )

async def main():
    async with asyncpg.create_pool(
        host='127.0.0.1', user='postgres',
        password='password', database='products',
        min_size=6, max_size=6,                 # at most 6 queries at once
    ) as pool:
        results = await asyncio.gather(*(query(pool, i) for i in range(1, 101)))
        print(len(results))

asyncio.run(main())
```

All 100 tasks start, but only 6 hold a connection at any moment. The rest wait in `acquire()`.

Pool size limits load on the database as well as concurrency in the application. Every connection is a PostgreSQL backend process, and the server's `max_connections` applies to all application instances together. Work out the total first: the PostgreSQL wiki's starting formula is about `(cores × 2) + effective spindle count` for the whole server. Divide that among the instances, then adjust with load testing. A larger pool mostly moves the queue from the application into the database.

## Streaming large results with async generators

`fetch` loads every row into memory. A cursor streams rows in batches, and `async for` reads them one at a time.

```python
# fragment
async def main():
    conn = await asyncpg.connect(...)
    async with conn.transaction():              # asyncpg cursors need a transaction
        async for row in conn.cursor('SELECT * FROM large_table', prefetch=1000):
            process(row)
```

You can wrap a cursor in your own async generator, a function with both `async def` and `yield`:

```python
# fragment
async def products_for_brand(conn, brand_id: int):
    async with conn.transaction():
        async for row in conn.cursor(
            'SELECT * FROM product WHERE brand_id = $1', brand_id
        ):
            yield row

async def main():
    conn = await asyncpg.connect(...)
    async for product in products_for_brand(conn, brand_id=1):
        print(product['product_name'])
```

The transaction and the connection stay open for as long as the caller keeps iterating. Process rows quickly, and do not hold a pooled connection across slow work such as an HTTP call per row.

## Transactions

```python
# fragment
async with conn.transaction():
    await conn.execute('INSERT INTO product ...')
    await conn.execute('INSERT INTO inventory ...')
# committed when the block exits; rolled back if it raises
```

A `transaction()` block inside another one becomes a savepoint. An exception in the inner block rolls back to the savepoint and then propagates. Catch it between the two blocks, or it also rolls back the outer transaction:

```python
# fragment
async with conn.transaction():              # outer: BEGIN
    await conn.execute('INSERT ...')
    try:
        async with conn.transaction():      # inner: SAVEPOINT
            await conn.execute('INSERT ...')
            raise ValueError('oops')
    except ValueError:
        pass                                # only the savepoint was rolled back
    await conn.execute('INSERT ...')        # the outer transaction continues
# outer: COMMIT
```

You can also control a transaction by hand:

```python
# fragment
transaction = conn.transaction()
await transaction.start()
try:
    await conn.execute('UPDATE ...')
except Exception:
    await transaction.rollback()
    raise
else:
    await transaction.commit()
```

## Takeaways
- A connection runs one query at a time. A pool, `pool.acquire()` inside each task, and `gather` give you concurrent queries, the same shape as the web-request code in Chapter 4.
- Size the pool for what the database can serve across all instances: every connection costs a server process.
- Use cursors and async generators for large result sets, and keep the iteration short because it holds a connection and a transaction.
- Nested `transaction()` blocks are savepoints. They isolate a partial failure only if you catch the exception between the blocks.

## Interview questions

1. Why can't you `gather` ten queries on one asyncpg connection?
   <details><summary>Answer</summary>

   The PostgreSQL protocol handles one query at a time per connection, so asyncpg raises `InterfaceError: another operation is in progress`. Concurrency needs several connections, which a pool provides. The pool's `max_size` is then the limit on concurrent queries.

   </details>

2. Your service has 20 replicas with a pool of 50 each, and PostgreSQL is struggling. What would you change?
   <details><summary>Answer</summary>

   That is up to 1,000 backend processes, far beyond what the server's cores can run, so queries queue inside PostgreSQL and memory grows. Shrink the per-instance pools so the total fits the database, or put PgBouncer in transaction mode in front of it. Then let excess requests wait in the application's pool, where you can time them out.

   </details>

3. How do you export a 50-million-row table from an async service without running out of memory?
   <details><summary>Answer</summary>

   Stream it with a server-side cursor (`conn.cursor(..., prefetch=N)` inside a transaction) or `COPY ... TO` with `copy_from_query`, and write each batch out as it arrives. Do it on a dedicated connection, not one borrowed from the request pool, because it stays busy for the whole export.

   </details>
