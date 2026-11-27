# python-web — Beginner FastAPI Demo (Planner)

> **Status:** beginner practice app. It is **not** a secure or async reference, so do not use it as a portfolio project as-is.

## Known limitations

- `planner/routes/users.py` stores plaintext passwords in memory. Sign-in returns only a message; no token is issued.
- `planner/routes/events.py` allows unauthenticated create, update, and delete.
- `async def` endpoints call synchronous SQLModel sessions, which blocks the event loop. Use plain `def` endpoints (FastAPI runs them in a thread pool) or an async driver.
- `auth/` holds empty placeholder modules (`hash_password.py`, `jwt_handler.py`, `authenticate.py`).

## Upgrading it is a good exercise

To turn it into a reference app, follow [Python Mastery — Capstone](../python-mastery/09-capstone/README.md) and [Secure Communication](../network-security/03-secure-communication/README.md):

1. Hash passwords with Argon2id or bcrypt.
2. Issue short-lived access tokens and rotated refresh tokens.
3. Check ownership on every write.
4. Make database access consistently async.
5. Add integration tests.

## Run

```bash
cd planner
uv run --with sqlmodel python main.py   # http://localhost:8080/docs
```
