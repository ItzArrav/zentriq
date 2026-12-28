# API tests

HTTP-level tests for `src/zentriq/api.py` using `httpx.AsyncClient` over
`ASGITransport`. The app lifespan is not started, so no background run queue,
Playwright browser, or MCP session manager runs during these tests.

## Requirements

- A PostgreSQL database with the `vector` extension, named with `test` in the
  database name (default: `zentriq_test` on the local `db`/`localhost` host).
- Test env vars set automatically in `tests/conftest.py` before any `zentriq`
  module is imported, with a hard guard that refuses non-test database names.

To create the database once:

```sh
createdb -h localhost -U zentriq zentriq_test
psql -h localhost -U zentriq -d zentriq_test -c 'CREATE EXTENSION IF NOT EXISTS vector;'
```

Override the connection string with `ZENTRIQ_TEST_DATABASE_URL` if your test
Postgres lives elsewhere (the database name must still contain `test`).

## Run

```sh
pytest -m api -q          # HTTP API suite only
pytest -q                 # full suite
ruff check tests src      # lint
```

Each test truncates all tables and clears the in-memory rate limiters and
caches. Outbound SMTP, LLM, Playwright, and queued audit execution are not
invoked; reset URLs and queued run IDs are captured by fixtures.

`.github/workflows/ci.yml` runs the whole suite against a `pgvector/pgvector:pg16`
service with `zentriq_test` as its default database.
