<p align="center"><img src="images/banner-en.png" alt="FastAPI notes API on vDB MariaDB"></p>

# FastAPI notes API on vDB MariaDB: showcase

**English** · [Tiếng Việt](SHOWCASE.vi.md) · [Back to README](../../README.md)

Async SQLAlchemy 2 with verified TLS and automatic read-replica routing, in a small notes API.

Download: [PowerPoint](vdb-mariadb-fastapi-example-en.pptx) · [PDF](vdb-mariadb-fastapi-example-en.pdf)

## What usually goes wrong with replicas

| Before | With this project |
| --- | --- |
| Every query goes to the primary, the replica sits idle | Reads go to VDB_REPLICA_HOST, writes to the primary, in one session class |
| A user saves a note and does not see it | After the first write in a session, later statements use the primary |
| After a failover the pool holds dead connections | pool_pre_ping, pool_recycle and a connect timeout |

## What the example shows

<img src="images/features-en.png" alt="Verified TLS; Read-replica routing; Pool recovery; Vietnamese full-text search; Alembic migrations; Tests on real servers">

## Screenshots

**The API in FastAPI's own docs page, local run**

<img src="../../docs/presentation/images/shot-docs.png" alt="The API in FastAPI's own docs page, local run">

## How one request picks a server

<img src="images/flow-en.png" alt="Request → Choose engine → Query over TLS → Read back">

## Where to look in the code

| Part | What it does |
| --- | --- |
| src/vdb_notes/db.py | Engines, RoutingSession and session scope |
| src/vdb_notes/api.py | Routes: /health, /notes, /notes/{id} |
| src/vdb_notes/repository.py | Queries, including full-text search |
| src/vdb_notes/settings.py | VDB_* settings and the TLS context |
| migrations/ | Alembic environment and first migration |
| tests/integration | API tests against a primary and a replica |

## Run it locally

1. Create certificates and start the local primary and replica
2. Set the VDB_* variables and run alembic upgrade head
3. Start uvicorn and open http://127.0.0.1:8000/docs

```bash
pip install -e ".[dev]"
scripts/gen-certs.sh certs
export VDB_PASSWORD=<local> DB_ROOT_PASSWORD=<local-root>
scripts/start-mariadb.sh 11.4      # primary + replica

export VDB_HOST=127.0.0.1 VDB_REPLICA_HOST=127.0.0.1
export VDB_REPLICA_PORT=3307 VDB_USER=app
export VDB_DATABASE=appdb VDB_SSL_CA=$PWD/certs/ca.pem
alembic upgrade head
uvicorn vdb_notes.api:app --reload
```

## Know these limits

- **Replicas lag.** A list right after a write in another request can miss the new row. Send such reads to the primary
- **No authentication.** This is a database example. Add login before you expose it
- **Short syllables.** Two-letter words need innodb_ft_min_token_size=2. On vDB, ask support to set it

## Deck preview

[<img src="images/deck-en.png" alt="Deck preview">](vdb-mariadb-fastapi-example-en.pdf)
