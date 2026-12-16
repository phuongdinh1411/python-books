# PostgreSQL internals

> Duration: 1 week. Read after [Pillar 2](../02-postgresql-deep-dive/README.md) and [Pillar 3](../03-query-optimization/README.md). Every example below was run on PostgreSQL 18.6, and the outputs are copied from those runs.

Pillar 2 explains what PostgreSQL offers and Pillar 3 how to make queries fast. This chapter explains the machinery underneath: where a page comes from, what an UPDATE writes, why writes spike every few minutes, what can stop a database from accepting writes at all, how locks queue, why a query is fast in `psql` and slow from the application, and how to get data back after someone drops a table. Those are the questions that come up in production incidents and in senior interviews.

## In 60 seconds

- Each connection is a backend process. They share one pool of 8 KB pages, `shared_buffers`, which sits on top of the operating system's page cache, so a "read" in `EXPLAIN (BUFFERS)` may still come from RAM.
- An UPDATE writes a new row version. If no indexed column changed and the page has room, it is a HOT update and no index is touched. `fillfactor` leaves that room.
- Every change goes to the write-ahead log first. The first change to a page after a checkpoint logs the whole 8 KB page, so frequent checkpoints multiply WAL volume.
- Transaction IDs are 32 bits. VACUUM must freeze old rows before the counter wraps, and anything that holds the oldest snapshot back (an idle transaction, a stale replication slot, a forgotten prepared transaction) blocks it.
- A lock that waits also blocks everyone queued behind it. One `ALTER TABLE` waiting on a long report stops every later query on that table.
- Prepared statements switch to a generic plan after five executions if it looks no more expensive than the custom ones. On skewed data that plan can be wrong for the values that matter.
- `pg_dump` is a logical copy of one database. Point-in-time recovery needs a base backup plus archived WAL.

### Do not confuse

| Pair | Difference |
|---|---|
| `shared hit` vs `shared read` in EXPLAIN | Page found in PostgreSQL's buffer pool vs requested from the OS, which may serve it from its page cache or from disk |
| `shared_buffers` vs `effective_cache_size` | Memory PostgreSQL allocates vs a planner hint about how much the OS is likely caching; the second allocates nothing |
| HOT update vs normal update | New version on the same page, indexes untouched vs new index entries in every index |
| Timed vs requested checkpoint | Triggered by `checkpoint_timeout` vs forced because WAL reached `max_wal_size`; many requested ones mean `max_wal_size` is too small |
| `xmin` of a row vs `backend_xmin` of a session | Transaction that created the row version vs oldest transaction the session's snapshot still needs |
| Custom vs generic plan | Planned for the actual parameter values vs planned once for any value, shown as `$1` in the plan |
| `pg_dump` vs `pg_basebackup` | Logical SQL or archive of one database vs physical copy of the whole cluster, the starting point for WAL replay |
| RPO vs RTO | How much data you can lose vs how long recovery may take |

> Say this in the interview: "A write goes to WAL first, and the first touch of a page after a checkpoint logs the full page. I keep updates HOT with fillfactor where it helps, watch for anything holding back the xmin horizon, and set `lock_timeout` on migrations."

## Learning objectives

- Trace a read from `shared_buffers` through the page cache to disk, and read `EXPLAIN (BUFFERS)` with that in mind
- Explain heap tuples, `ctid`, HOT chains, and when `fillfactor` pays off
- Size `max_wal_size` from checkpoint statistics, and explain full-page writes
- Monitor transaction ID age and find what blocks freezing
- Predict when autovacuum runs on a table and tune it per table
- Read lock queues and deadlock reports, and prevent both
- Recognize a bad generic plan and choose a fix
- Choose between `pg_dump`, base backups, and point-in-time recovery, and run a restore

## Resources

| Resource | Type | Free? |
|----------|------|-------|
| [The Internals of PostgreSQL](https://www.interdb.jp/pg/) (Hironobu Suzuki) | Book, online | Free |
| [PostgreSQL 14 Internals](https://postgrespro.com/community/books/internals) (Egor Rogov) | Book, PDF | Free |
| [Docs: Database physical storage](https://www.postgresql.org/docs/current/storage.html) | Docs | Free |
| [Docs: Reliability and the write-ahead log](https://www.postgresql.org/docs/current/wal.html) | Docs | Free |
| [Docs: Routine vacuuming](https://www.postgresql.org/docs/current/routine-vacuuming.html) | Docs | Free |
| [Docs: Explicit locking](https://www.postgresql.org/docs/current/explicit-locking.html) | Docs | Free |
| [Docs: Continuous archiving and PITR](https://www.postgresql.org/docs/current/continuous-archiving.html) | Docs | Free |

## A cluster to experiment on

Run the examples on a throwaway cluster, never on a shared database. This one lives in `/tmp` and listens on port 55432:

```bash
export PGDATA=/tmp/pgint
initdb -D $PGDATA -U postgres
pg_ctl -D $PGDATA -o "-p 55432 -k /tmp" -l /tmp/pgint.log start
psql -h /tmp -p 55432 -U postgres

# when you are done
pg_ctl -D $PGDATA stop && rm -rf $PGDATA
```

With Docker instead: `docker run -d --name pgint -e POSTGRES_PASSWORD=pg -p 55432:5432 postgres:18`. The server log is then `docker logs pgint`.

## Section 1: Where a page comes from

PostgreSQL starts one backend process per connection. All of them share a buffer pool of 8 KB pages, sized by `shared_buffers`, which defaults to 128 MB and is commonly set to about a quarter of RAM. Below that sits the operating system's page cache, which holds file data PostgreSQL has read before. A page can therefore be cached twice, and the planner setting `effective_cache_size` tells the planner how much of the OS cache to expect. It allocates nothing.

`EXPLAIN (ANALYZE, BUFFERS)` counts pages. `hit` means the page was in `shared_buffers`. `read` means PostgreSQL asked the OS for it, which took either a page cache hit or a real disk read. Run the same scan twice after a restart:

```sql
EXPLAIN (ANALYZE, BUFFERS, COSTS OFF, TIMING OFF) SELECT sum(qty) FROM positions;
```

```text
-- first run, just after a restart
 Aggregate (actual rows=1.00 loops=1)
   Buffers: shared read=809 dirtied=809
   ->  Seq Scan on positions (actual rows=100000.00 loops=1)
 Execution Time: 31.536 ms

-- second run
 Aggregate (actual rows=1.00 loops=1)
   Buffers: shared hit=809
   ->  Seq Scan on positions (actual rows=100000.00 loops=1)
 Execution Time: 4.678 ms
```

The first run read 809 pages and also dirtied all 809, although it was a SELECT. The table had just been updated, and the first reader of each new row version checks whether the transaction that wrote it committed, then saves the answer in the row header as hint bits. Those pages must be written back later. So the first scan after a large load or update costs extra writes, and a benchmark should say whether it ran cold or warm.

To see what occupies the buffer pool, use the `pg_buffercache` extension:

```sql
CREATE EXTENSION pg_buffercache;

SELECT c.relname, count(*) AS buffers, pg_size_pretty(count(*) * 8192) AS cached
FROM pg_buffercache b
JOIN pg_class c ON b.relfilenode = pg_relation_filenode(c.oid)
WHERE b.reldatabase = (SELECT oid FROM pg_database WHERE datname = current_database())
GROUP BY c.relname ORDER BY buffers DESC LIMIT 5;
```

```text
      relname      | buffers | cached
-------------------+---------+---------
 positions         |     809 | 6472 kB
 pg_attribute      |      57 | 456 kB
 pg_proc           |      26 | 208 kB
```

Two memory settings work per operation rather than per server. `work_mem`, 4 MB by default, is the budget for each sort or hash node in each query, so one query with three sorts running in 20 sessions can use 60 times the setting, and hash nodes may use twice that (`hash_mem_multiplier`, 2.0 by default). A node that needs more spills to temporary files, which `EXPLAIN` reports and `log_temp_files = 0` logs. `maintenance_work_mem` is the budget for VACUUM and CREATE INDEX. Turn on `track_io_timing` to see how long reads took, which tells a page cache hit (microseconds) from a disk read (milliseconds).

## Section 2: The life of an UPDATE

A table is a heap: a file of 8 KB pages, each holding row versions called tuples. A tuple's address is its `ctid`, a page number and a slot number. Each tuple header records `xmin`, the transaction that created it, and `xmax`, the transaction that deleted or replaced it. An UPDATE never changes a tuple in place. It writes a new version and sets `xmax` on the old one.

The `pageinspect` extension shows this directly. Insert one row and update it twice:

```sql
CREATE EXTENSION pageinspect;
CREATE TABLE t (id int PRIMARY KEY, qty int);
INSERT INTO t VALUES (1, 100);
UPDATE t SET qty = 200 WHERE id = 1;
UPDATE t SET qty = 300 WHERE id = 1;

SELECT lp, t_xmin, t_xmax, t_ctid,
       (t_infomask2 & 16384) > 0 AS hot_updated,
       (t_infomask2 & 32768) > 0 AS heap_only
FROM heap_page_items(get_raw_page('t', 0));
```

```text
 lp | t_xmin | t_xmax | t_ctid | hot_updated | heap_only
----+--------+--------+--------+-------------+-----------
  1 |    764 |    765 | (0,2)  | t           | f
  2 |    765 |    766 | (0,3)  | t           | t
  3 |    766 |      0 | (0,3)  | f           | t
```

Slot 1 is the original row, replaced by transaction 765, and its `t_ctid` points to the next version in slot 2, which points to slot 3, the live one. The primary key index still holds a single entry pointing at slot 1. A lookup follows the chain on the page. This is a heap-only tuple (HOT) chain, and it saved two index inserts.

An update is HOT when two conditions hold: no indexed column changed, and the new version fits on the same page. From PostgreSQL 16, changes to columns covered only by summarizing indexes such as BRIN do not count against the first condition. When an update is not HOT, the new version goes to another page and every index on the table gets a new entry, even indexes on columns that did not change. A table with eight indexes pays eight index inserts per update, and leaves eight dead index entries for VACUUM.

The second condition is where `fillfactor` comes in. By default PostgreSQL fills heap pages completely, so a freshly loaded table has no room for new versions. Here two copies of a 100,000-row table were updated in the same way, changing only the unindexed `qty` column on 10% of rows. One copy was created with `fillfactor = 80`:

```sql
CREATE TABLE positions_ff (LIKE positions INCLUDING ALL) WITH (fillfactor = 80);

SELECT relname, n_tup_upd, n_tup_hot_upd FROM pg_stat_user_tables
WHERE relname LIKE 'positions%';
```

```text
   relname    | n_tup_upd | n_tup_hot_upd
--------------+-----------+---------------
 positions    |     10000 |             0
 positions_ff |     10000 |         10000
```

None of the updates on the full table were HOT, and all of them were on the table with 20% free space, at the cost of a heap about 15% larger (7.4 MB against 6.5 MB). A second round that changed the indexed `updated_at` column added 10,000 updates and no HOT ones, whatever the fillfactor.

So for tables with frequent updates, such as positions, job status, or a last-seen timestamp: keep frequently updated columns out of indexes where you can, set `fillfactor` to 70 to 90, and watch the HOT ratio, `n_tup_hot_upd / n_tup_upd`. For append-only tables such as fills or ticks, leave fillfactor at 100, because the free space would never be used. Changing fillfactor with `ALTER TABLE` affects only pages written afterwards; existing pages keep their layout until the table is rewritten.

VACUUM later removes dead tuples and their index entries. Within a page, a simpler cleanup called pruning also happens during normal reads when the page is short of space, which is why HOT chains rarely grow long.

## Section 3: WAL, checkpoints, and full-page writes

Before PostgreSQL changes a page in `shared_buffers`, it writes a record of the change to the write-ahead log, and a commit returns once its WAL record is flushed. The changed data pages, called dirty pages, stay in memory and are written later. A checkpoint writes all dirty pages to the data files and records a point in the WAL from which recovery would start. After a crash, PostgreSQL replays WAL from the last checkpoint.

A page write can be torn: a crash halfway through writing 8 KB can leave half old and half new data on disk, and a small WAL record cannot repair that. So the first time a page changes after a checkpoint, PostgreSQL logs a full image of the page. Later changes to the same page before the next checkpoint log only the change. Measure it by comparing WAL positions:

```sql
CHECKPOINT;
SELECT pg_current_wal_lsn() AS a \gset
UPDATE positions_ff SET qty = qty + 1 WHERE instrument_id % 10 = 2;
SELECT pg_current_wal_lsn() AS b \gset
UPDATE positions_ff SET qty = qty + 1 WHERE instrument_id % 10 = 2;
SELECT pg_current_wal_lsn() AS c \gset

SELECT pg_size_pretty(pg_wal_lsn_diff(:'b', :'a')) AS first_pass,
       pg_size_pretty(pg_wal_lsn_diff(:'c', :'b')) AS second_pass;
```

```text
 first_pass | second_pass
------------+-------------
 7360 kB    | 798 kB
```

The same 10,000 updates produced nine times more WAL right after a checkpoint. That is why checkpoint frequency matters: more checkpoints mean more full-page images, more WAL to archive and replicate, and more write I/O.

Two settings trigger a checkpoint. `checkpoint_timeout`, 5 minutes by default, starts one on a timer. `max_wal_size`, 1 GB by default, starts one early when that much WAL has accumulated. A busy loader can fill 1 GB in under a minute and force checkpoints far more often than the timer would. Check which kind you get:

```sql
-- PostgreSQL 17 and later; older versions have checkpoints_timed and
-- checkpoints_req in pg_stat_bgwriter
SELECT num_timed, num_requested, write_time, sync_time FROM pg_stat_checkpointer;

SELECT wal_records, wal_fpi, pg_size_pretty(wal_bytes) FROM pg_stat_wal;
```

If `num_requested` is a large share of the total, raise `max_wal_size` until most checkpoints are timed. `log_checkpoints`, on by default since PostgreSQL 15, prints a line per checkpoint with its cause and duration. `checkpoint_completion_target`, 0.9 by default, spreads the writes over 90% of the interval, so a checkpoint is a steady background load rather than a burst. Longer intervals cost something too: crash recovery has more WAL to replay. `wal_compression` (`lz4` or `zstd` where the build supports them) shrinks full-page images at some CPU cost, and helps most on write-heavy systems that replicate across a network.

`synchronous_commit = off` lets a commit return before its WAL is flushed. A crash can lose the last fraction of a second of commits, but it cannot corrupt the database. You can set it per transaction, for example for a bulk load you can rerun, while keeping it on for orders and fills.

## Section 4: Transaction IDs, freezing, and wraparound

Every transaction that writes gets a 32-bit transaction ID. Visibility checks compare IDs modulo 2^32, so from any transaction's point of view about 2.1 billion IDs are in the past and 2.1 billion in the future. A row whose `xmin` is more than about 2.1 billion transactions old would suddenly appear to be in the future, and vanish. To prevent that, VACUUM freezes old tuples, marking them as visible to everyone regardless of their `xmin`.

`autovacuum_freeze_max_age`, 200 million by default, is the age at which autovacuum forces a freezing vacuum on a table, even when autovacuum is turned off. If freezing still falls behind, PostgreSQL logs warnings as the counter gets close, and with a few million IDs left it refuses to assign new transaction IDs. At that point the database stops accepting writes until someone vacuums it. `vacuum_failsafe_age`, 1.6 billion by default, makes VACUUM skip index cleanup and cost delays to finish freezing faster when the age gets that high.

Watch the age per database and per table:

```sql
SELECT datname, age(datfrozenxid) AS xid_age FROM pg_database ORDER BY 2 DESC;

SELECT relname, age(relfrozenxid) AS xid_age
FROM pg_class WHERE relkind = 'r' ORDER BY 2 DESC LIMIT 10;
```

Alert when the database age passes about 1 billion, well before the limit and well after the 200 million at which autovacuum normally steps in.

A freezing vacuum can only freeze rows that no snapshot still needs. The oldest needed transaction is called the xmin horizon, and four things hold it back:

```sql
-- 1. long or idle transactions
SELECT pid, state, age(backend_xmin) AS xmin_age, now() - xact_start AS open_for, left(query, 40)
FROM pg_stat_activity WHERE backend_xmin IS NOT NULL ORDER BY age(backend_xmin) DESC;

-- 2. replication slots whose consumer stopped
SELECT slot_name, active, xmin, catalog_xmin FROM pg_replication_slots;

-- 3. forgotten two-phase transactions
SELECT gid, prepared, owner FROM pg_prepared_xacts;

-- 4. replicas with hot_standby_feedback = on running long queries
SELECT application_name, backend_xmin FROM pg_stat_replication;
```

The same horizon decides which dead tuples VACUUM may remove, so a session left `idle in transaction` overnight causes bloat and blocks freezing at once. `idle_in_transaction_session_timeout` ends such sessions. A replication slot for a CDC tool that was switched off holds back both the horizon and WAL removal, and can fill the disk; drop slots you no longer use.

Multixact IDs, used when several transactions lock the same row with `SELECT ... FOR SHARE` or foreign key checks, have their own counter and their own wraparound limit, `autovacuum_multixact_freeze_max_age`. Check them with `mxid_age(datminmxid)`.

## Section 5: When autovacuum runs, and why it falls behind

Autovacuum vacuums a table when its dead tuples pass a threshold:

```text
vacuum when  n_dead_tup  > autovacuum_vacuum_threshold (50)
                         + autovacuum_vacuum_scale_factor (0.2) × reltuples
             capped at autovacuum_vacuum_max_threshold (100 million, PostgreSQL 18)

vacuum when  n_ins_since_vacuum > autovacuum_vacuum_insert_threshold (1000)
                         + autovacuum_vacuum_insert_scale_factor (0.2) × reltuples
             (PostgreSQL 13 and later; keeps append-only tables frozen and their visibility map current)

analyze when changes since last analyze > 50 + 0.1 × reltuples
```

On a 1-million-row table, vacuum starts after about 200,000 dead tuples. On a 500-million-row table it waits for 100 million, which can mean days of bloat and stale planner statistics. That is why large tables get their own settings:

```sql
ALTER TABLE fills SET (
    autovacuum_vacuum_scale_factor = 0.01,
    autovacuum_analyze_scale_factor = 0.005
);

SELECT relname, n_dead_tup, n_ins_since_vacuum, last_autovacuum, last_autoanalyze
FROM pg_stat_user_tables ORDER BY n_dead_tup DESC LIMIT 10;
```

Autovacuum also limits its own speed so it does not starve queries. Each worker accumulates cost points for page reads and writes, and sleeps `autovacuum_vacuum_cost_delay`, 2 ms, each time it reaches `autovacuum_vacuum_cost_limit`. With only `autovacuum_max_workers` (3 by default) sharing that budget, a database with many busy tables can fall behind for good. Raise the cost limit on fast storage before you raise the worker count, because workers split the same budget.

`pg_stat_progress_vacuum` shows a running vacuum's phase and how far it has got. A vacuum that keeps restarting in the "vacuuming indexes" phase on a huge table needs more `maintenance_work_mem`, so it can remember more dead tuples per pass.

## Section 6: Locks, the queue, and deadlocks

Table-level locks come in eight modes. Most work uses five of them:

| Mode | Taken by | Conflicts with |
|---|---|---|
| ACCESS SHARE | `SELECT` | ACCESS EXCLUSIVE only |
| ROW EXCLUSIVE | `INSERT`, `UPDATE`, `DELETE` | SHARE and stronger |
| SHARE UPDATE EXCLUSIVE | `VACUUM`, `ANALYZE`, `CREATE INDEX CONCURRENTLY`, `VALIDATE CONSTRAINT` | itself and stronger, so two of these never run together on one table |
| SHARE | `CREATE INDEX` without CONCURRENTLY | writes, so the table is read-only while it builds |
| ACCESS EXCLUSIVE | most `ALTER TABLE`, `DROP`, `TRUNCATE`, `VACUUM FULL`, `REFRESH MATERIALIZED VIEW` without CONCURRENTLY | everything, including `SELECT` |

Lock requests queue in arrival order. A request that conflicts with a request already waiting also waits, even if it would be compatible with the locks currently held. Here a report holds ACCESS SHARE, an `ALTER TABLE` waits for ACCESS EXCLUSIVE, and then a plain SELECT arrives:

```sql
SELECT pid, pg_blocking_pids(pid) AS blocked_by, wait_event_type, left(query, 40) AS query
FROM pg_stat_activity WHERE backend_type = 'client backend' AND pid <> pg_backend_pid();
```

```text
  pid  | blocked_by | wait_event_type |                  query
-------+------------+-----------------+------------------------------------------
 69475 | {}         | Timeout         | BEGIN; SELECT count(*) FROM acct; SELECT
 69484 | {69475}    | Lock            | ALTER TABLE acct ADD COLUMN note text;
 69494 | {69484}    | Lock            | SELECT * FROM acct;
```

The SELECT is blocked by the ALTER, not by the report, and every new query on the table joins the same queue until the report finishes. `pg_blocking_pids()` gives the chain, and `pg_locks` shows the modes:

```text
  pid  |        mode         | granted
-------+---------------------+---------
 69475 | AccessShareLock     | t
 69484 | AccessExclusiveLock | f
 69494 | AccessShareLock     | f
```

Run DDL with `SET lock_timeout = '2s'` and retry on failure, so a migration that cannot get its lock gives up instead of stopping the table.

Row locks work differently. PostgreSQL does not keep them in the shared lock table. A row lock is recorded in the tuple itself, in `xmax`, so locking a million rows costs no shared memory and locks never escalate to the table. A session waiting for a row lock waits for the transaction that holds it to end, and that is how it appears in `pg_locks` and in error messages.

A deadlock is two transactions each waiting for a lock the other holds. When a session has waited `deadlock_timeout`, 1 second by default, PostgreSQL checks for a cycle, and if it finds one it aborts one of the transactions. Two transfers that update the same two accounts in opposite order produce one:

```text
ERROR:  deadlock detected
DETAIL:  Process 69368 waits for ShareLock on transaction 795; blocked by process 69377.
         Process 69377 waits for ShareLock on transaction 794; blocked by process 69368.
         Process 69368: BEGIN; UPDATE acct SET bal=bal-10 WHERE id=1; ... UPDATE acct SET bal=bal+10 WHERE id=2; COMMIT;
         Process 69377: BEGIN; UPDATE acct SET bal=bal-5 WHERE id=2; ... UPDATE acct SET bal=bal+5 WHERE id=1; COMMIT;
CONTEXT:  while updating tuple (0,2) in relation "acct"
```

"ShareLock on transaction 795" is a row lock wait, shown as waiting for the other transaction to finish. The client sees only the first lines; the server log has the statements from both sides, so read the log. The fix is to take locks in one order everywhere, for example by updating rows sorted by primary key, or to lock all the rows up front with `SELECT ... ORDER BY id FOR UPDATE`. Code must still retry a transaction aborted by a deadlock, because it can always happen under load.

Set `log_lock_waits = on` (off by default in PostgreSQL 18). Any wait longer than `deadlock_timeout` is then logged with the blocking process, which catches lock contention before it becomes an incident.

## Section 7: Prepared statements and plan caching

A prepared statement is parsed once and run many times with different parameters. For the first five executions, PostgreSQL plans each one for its actual values, a custom plan. From the sixth, it also builds a generic plan that works for any value and uses it if its estimated cost is not higher than the average cost of the custom plans so far. The generic plan saves planning time, and it has no idea which value it will get.

Take an orders table where 99% of rows are `done` and 1% are `open`, with an index on `status`:

```sql
PREPARE q(text) AS SELECT max(payload) FROM orders WHERE status = $1;
EXECUTE q('done');  -- five times
EXPLAIN EXECUTE q('done');
```

The custom plan for `done` is a sequential scan with an estimated cost of 18,603. The generic plan, forced with `SET plan_cache_mode = force_generic_plan`, assumes each status matches half the rows, picks an index scan, and estimates 16,430. It is cheaper than the custom average, so from the sixth execution it is used for every value:

```text
 generic_plans | custom_plans
---------------+--------------
             1 |            5

   ->  Index Scan using orders_status on orders (actual rows=990000.00 loops=1)
         Index Cond: (status = $1)
```

`$1` in the plan is how you recognize a generic plan. Here it happened to run as fast as the sequential scan, because entries with equal keys in a B-tree are stored in heap order, so the scan read pages in sequence.

Skew makes the cost visible. In a 2-million-row fills table where one account holds 60% of the rows, five executions for small accounts made PostgreSQL switch to a generic plan for `WHERE account = $1 AND event_time >= $2`. Run for the large account, that plan did a bitmap scan over 1.2 million rows in 247 ms, against 157 ms for the sequential scan a custom plan chose. The gap grows when the generic plan feeds a join: a nested loop planned for a few thousand rows that meets a million is where the large slowdowns come from. Either way, the query is fast when you paste it into `psql` with literal values and slow from the application, which sends parameters.

Applications use prepared statements more often than people realize. psycopg 3 prepares a query on the server after it runs five times on one connection (`prepare_threshold`, default 5). asyncpg prepares every query and caches it. JDBC switches to server-side preparation after five executions too.

The fixes, from narrowest to widest:

```sql
-- per statement or per session: always plan for the real values
SET plan_cache_mode = force_custom_plan;

-- per role, for a reporting user whose queries are few and heavy
ALTER ROLE reporting SET plan_cache_mode = force_custom_plan;
```

In psycopg 3, `prepare_threshold=None` on the connection turns server-side preparation off. Better statistics also help the generic plan: raising the statistics target on the skewed column, or extended statistics for correlated columns.

PgBouncer in transaction mode adds one more problem. Consecutive transactions from one client can run on different server connections, and a statement prepared on one connection does not exist on another. PgBouncer 1.21 and later track protocol-level prepared statements when `max_prepared_statements` is set above zero. With older versions, disable preparation in the driver, for asyncpg with `statement_cache_size=0`.

## Section 8: Backup and recovery

`pg_dump` writes a logical copy of one database: the schema and the rows, read inside one consistent snapshot, so it does not block writers. It is the right tool for copying a database between versions or machines, for a single table, or for a small database. Use the custom or directory format so `pg_restore` can restore selectively and in parallel:

```bash
pg_dump -Fd -j 4 -f /backups/research_2024-06-03 research      # directory format, 4 jobs
pg_restore -j 8 -d research_restore /backups/research_2024-06-03
pg_dumpall --globals-only > roles.sql                             # roles and tablespaces are not in pg_dump
```

A logical dump has two limits. Restoring means inserting every row and rebuilding every index, which takes hours for a large database. And it can only bring you back to the moment the dump started, so a nightly dump means losing up to a day of data.

Physical backup with WAL archiving fixes both. `archive_command` copies each finished WAL segment, 16 MB by default, to backup storage. `pg_basebackup` copies the data directory while the server runs. To recover, you restore the base backup and replay archived WAL up to any moment you choose. This was run end to end on PostgreSQL 18:

```bash
# server settings: archive every WAL segment
#   archive_mode = on
#   archive_command = 'test ! -f /backup/wal/%f && cp %p /backup/wal/%f'

pg_basebackup -D /backup/base -Ft -z -Xs -c fast    # tar, compressed, with the WAL it needs

# ... 500 more fills are inserted, then at 13:16:23 someone runs DROP TABLE fills ...

mkdir /restore && chmod 700 /restore && tar -xzf /backup/base/base.tar.gz -C /restore
cat >> /restore/postgresql.auto.conf <<EOF
restore_command = 'cp /backup/wal/%f %p'
recovery_target_time = '2026-12-16 13:16:22.838806+07'
recovery_target_action = 'promote'
EOF
touch /restore/recovery.signal
pg_ctl -D /restore -o "-p 55433" start
```

```text
LOG:  starting point-in-time recovery to 2026-12-16 13:16:22.838806+07
LOG:  recovery stopping before commit of transaction 799, time 2026-12-16 13:16:23.888301+07
LOG:  selected new timeline ID: 2
```

Transaction 799 was the DROP, and the restored cluster had all 1,500 rows, including the 500 inserted after the base backup. The new timeline ID keeps the recovered history separate from the WAL of the original server, so you can recover again to a different point if the first target was wrong.

In production, use a tool that manages this for you, such as pgBackRest, Barman, or WAL-G. They handle retention, parallel and incremental backups, compression, and verifying archives. PostgreSQL 17 added native incremental backups (`pg_basebackup --incremental`, combined with `pg_combinebackup`), which need `summarize_wal = on`.

Plan backups from two numbers. The recovery point objective (RPO) is how much data you can lose: WAL archiving loses at most the current unarchived segment, and `archive_timeout` bounds that in time on quiet systems. The recovery time objective (RTO) is how long recovery may take: restore time plus WAL replay time, which grows with the time since the last base backup. A replica is not a backup, because it replays a `DROP TABLE` within milliseconds. A backup you have never restored is not a backup either; schedule a restore test and time it.

## Exercises

### Exercise 1: Make updates HOT
Create a 1-million-row `positions` table with an index on `(account, instrument_id)` and another on `updated_at`. Run 100,000 updates that change `qty` and `updated_at`, and record the HOT ratio. Then drop the `updated_at` index, set `fillfactor = 85`, rewrite the table with `VACUUM FULL`, and repeat. Report both ratios, the table sizes, and the WAL generated by each run.

### Exercise 2: Size max_wal_size
Load 5 million rows into a table with three indexes using `INSERT ... SELECT` in one transaction. Read `pg_stat_checkpointer` and the checkpoint lines in the log before and after. Raise `max_wal_size` to 8 GB and repeat. Explain the difference in checkpoint count and total WAL.

### Exercise 3: Hold back the horizon
In one session run `BEGIN; SELECT 1;` and leave it open. In another, update 100,000 rows and run `VACUUM VERBOSE` on the table. Find the line saying how many dead tuples could not be removed yet, find the blocking session with the queries from Section 4, end it, and vacuum again.

### Exercise 4: Lock queue and deadlock
Reproduce the lock queue from Section 6 with three sessions, then rerun the ALTER with `SET lock_timeout = '1s'` and confirm the SELECT is no longer blocked. Then reproduce the deadlock, fix it by ordering the updates by id, and show that 100 concurrent runs of the fixed version never deadlock.

### Exercise 5: Bad generic plan
Build a 2-million-row `fills` table where one account holds 60% of the rows and 999 accounts share the rest, with an index on `(account, event_time)`. Prepare `SELECT count(*), sum(qty) FROM fills WHERE account = $1 AND event_time >= $2`, execute it five times for small accounts, then `EXPLAIN (ANALYZE, BUFFERS) EXECUTE` it for the large account and compare with `force_custom_plan`. Expect a generic bitmap scan against a custom sequential scan. Then add a join to an `accounts` table and see whether the gap widens.

### Exercise 6: Restore drill
Set up WAL archiving, take a base backup, run inserts for two minutes while noting timestamps, drop a table, and restore to one second before the drop. Time each step and write down your RPO and RTO.

## Interview Q&A

Answer aloud first, then open the answer.

1. What is a HOT update, and how do you get more of them?
   <details><summary>Answer</summary>

   A heap-only tuple update puts the new row version on the same page as the old one and adds no index entries, because the indexes still point to the start of the chain. It needs two things: no indexed column changed, and free space on the page. Get more by keeping frequently updated columns out of indexes and setting fillfactor to 70 to 90 on update-heavy tables. Measure with `n_tup_hot_upd / n_tup_upd` in `pg_stat_user_tables`.

   </details>

2. Why does a SELECT sometimes write to disk?
   <details><summary>Answer</summary>

   The first reader of a recently written row checks whether its transaction committed and stores the result as hint bits in the tuple header, which dirties the page. The page is written back later. A scan right after a large load or update can therefore cause as many writes as reads. Pruning of dead tuples within a page during reads also dirties pages. A large sort or hash that exceeds `work_mem` writes temporary files too.

   </details>

3. What are full-page writes, and how do they affect checkpoint tuning?
   <details><summary>Answer</summary>

   After each checkpoint, the first change to a page writes the full 8 KB page image to WAL, so a crash during a torn page write can be repaired. More frequent checkpoints mean more pages are "first touched" and more WAL. In a test, the same 10,000 updates produced 7.4 MB of WAL right after a checkpoint and 0.8 MB on the second pass. Raise `max_wal_size` so checkpoints are timed rather than requested, keep `checkpoint_completion_target` near 0.9, and consider `wal_compression`.

   </details>

4. What is transaction ID wraparound, and what prevents it?
   <details><summary>Answer</summary>

   Transaction IDs are 32 bits, compared modulo 2^32, so rows older than about 2.1 billion transactions would appear to be in the future. VACUUM freezes old rows so their age no longer matters, and autovacuum forces a freezing vacuum on any table older than `autovacuum_freeze_max_age` (200 million). If freezing cannot keep up, PostgreSQL warns, then stops assigning transaction IDs, which stops writes. Monitor `age(datfrozenxid)` and alert near 1 billion.

   </details>

5. Autovacuum is running but dead tuples keep growing on one table. What do you check?
   <details><summary>Answer</summary>

   First, whether something holds back the xmin horizon: a long or `idle in transaction` session in `pg_stat_activity`, an inactive replication slot, a prepared transaction, or a replica with `hot_standby_feedback`. VACUUM cannot remove tuples those snapshots may need, and `VACUUM VERBOSE` reports them as "not yet removable". If the horizon is fine, autovacuum is too slow or starts too late: lower the table's scale factor, raise `autovacuum_vacuum_cost_limit`, and check that the workers are not all busy elsewhere.

   </details>

6. An `ALTER TABLE ... ADD COLUMN` that should be instant took the site down. Explain.
   <details><summary>Answer</summary>

   It needs an ACCESS EXCLUSIVE lock, and a long-running query held ACCESS SHARE on the table. The ALTER queued, and every later query, even plain SELECTs, queued behind it, because lock requests are granted in order. `pg_blocking_pids()` shows the chain. Prevent it with `SET lock_timeout` on migrations plus retries, a `statement_timeout` on long-running roles, and a check of `pg_stat_activity` before running DDL.

   </details>

7. How does PostgreSQL detect deadlocks, and how do you prevent them?
   <details><summary>Answer</summary>

   A session that has waited `deadlock_timeout` (1 s) runs a check for a cycle in the wait graph and, if it finds one, aborts one transaction with "deadlock detected". The server log names both processes and their statements. Prevent them by acquiring locks in one consistent order, such as by primary key, by locking all needed rows up front with `SELECT ... ORDER BY id FOR UPDATE`, and by keeping transactions short. Always retry on deadlock errors.

   </details>

8. Why are row locks in PostgreSQL cheap, and what is the catch?
   <details><summary>Answer</summary>

   They are stored in the tuple's `xmax` field, not in shared memory, so locking millions of rows uses no lock table space and never escalates to a table lock. The catch is that taking a row lock writes to the page, which dirties it and generates WAL, and waits show up as waiting for a transaction ID rather than for a row, which makes them harder to read in `pg_locks`. Shared row locks held by several transactions also consume multixact IDs, which have their own wraparound limit.

   </details>

9. A query is fast in `psql` and slow from the application. What might be going on?
   <details><summary>Answer</summary>

   The application sends parameters, often through a prepared statement, and after five executions PostgreSQL may switch to a generic plan built for an average value. On skewed data that plan can be wrong for the largest account or symbol. Confirm with `EXPLAIN EXECUTE` and look for `$1` in the plan, or with `auto_explain`. Fix with `plan_cache_mode = force_custom_plan` for that statement or role, by disabling server-side preparation in the driver, or with better statistics. Also rule out other differences: session settings, a different role's `search_path`, or a cold cache.

   </details>

10. What does `shared hit` versus `shared read` in EXPLAIN tell you?
    <details><summary>Answer</summary>

    Hit means the page was in `shared_buffers`. Read means PostgreSQL asked the operating system, which may have served it from the page cache in microseconds or from disk in milliseconds. To tell them apart, enable `track_io_timing` and look at the I/O times. A query that is slow only on its first run is reading from disk; a query whose read count is huge every run needs a better plan or more memory.

    </details>

11. How would you back up a 2 TB PostgreSQL database with at most one minute of data loss?
    <details><summary>Answer</summary>

    Physical backups with continuous WAL archiving, managed by a tool such as pgBackRest or WAL-G: weekly full and daily incremental base backups to object storage, plus every WAL segment archived as it completes, with `archive_timeout = 60s` so a quiet system still archives at least once a minute. That gives an RPO of about a minute and allows recovery to any point. A synchronous standby reduces RPO to zero for server loss but does not protect against a bad `DELETE`. Test restores on a schedule and time them for the RTO.

    </details>

12. What is the difference between `pg_dump` and `pg_basebackup`?
    <details><summary>Answer</summary>

    `pg_dump` is logical: it reads one database inside a snapshot and writes SQL or an archive, works across major versions, can restore single tables, but restores slowly and only to the moment of the dump. `pg_basebackup` copies the whole cluster's files, must be restored to the same major version, and combined with archived WAL supports point-in-time recovery. Roles live outside any database, so use `pg_dumpall --globals-only` alongside `pg_dump`.

    </details>

13. How do `shared_buffers`, `work_mem`, and `effective_cache_size` differ?
    <details><summary>Answer</summary>

    `shared_buffers` is memory allocated once at startup for the shared page pool, typically about 25% of RAM. `work_mem` is a per-operation budget for each sort or hash node, so its real use is the setting times the nodes times the sessions, and it is safer to raise it per session for heavy reports. `effective_cache_size` allocates nothing; it tells the planner how much data the OS is likely caching, which makes index scans look cheaper.

    </details>

## Common challenges & approaches

| Challenge | Approach |
|-----------|----------|
| HOT ratio near zero on an update-heavy table | Remove indexes on frequently changed columns; set `fillfactor` 70 to 90 and rewrite the table once |
| WAL volume spikes, replicas lag after checkpoints | Raise `max_wal_size` until checkpoints are timed; enable `wal_compression` |
| `num_requested` checkpoints dominate | `max_wal_size` is too small for the write rate |
| `VACUUM VERBOSE` says dead tuples "are not yet removable" | Find what holds the xmin horizon: idle transactions, replication slots, prepared transactions, standby feedback |
| `age(datfrozenxid)` climbing past 1 billion | Same horizon checks, then run a manual `VACUUM (FREEZE, VERBOSE)` on the oldest tables; consider raising autovacuum cost limit |
| Huge table rarely autovacuumed | Lower per-table `autovacuum_vacuum_scale_factor` to 0.01 or less |
| All queries on one table waiting | `pg_blocking_pids()` to find the head of the queue; often DDL waiting behind a long query |
| Intermittent "deadlock detected" | Read both statements in the server log; order updates by key; retry |
| Query slow only from the application | Look for a generic plan (`$1` in the plan); `plan_cache_mode = force_custom_plan` |
| "prepared statement does not exist" behind PgBouncer | Set `max_prepared_statements` on PgBouncer 1.21+, or disable driver-side preparation |
| Disk filling with WAL | Inactive replication slot or failing `archive_command`; check `pg_replication_slots` and `pg_stat_archiver` |
| Nightly `pg_dump` takes all night, restore even longer | Move to physical backups with WAL archiving; keep `pg_dump` for logical copies |

## Key links

- https://www.postgresql.org/docs/current/storage-page-layout.html
- https://www.postgresql.org/docs/current/storage-hot.html
- https://www.postgresql.org/docs/current/wal-configuration.html
- https://www.postgresql.org/docs/current/routine-vacuuming.html
- https://www.postgresql.org/docs/current/explicit-locking.html
- https://www.postgresql.org/docs/current/sql-prepare.html
- https://www.postgresql.org/docs/current/continuous-archiving.html
- https://www.postgresql.org/docs/current/pageinspect.html
- https://www.interdb.jp/pg/
