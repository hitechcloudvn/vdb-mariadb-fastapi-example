> **English** | [Tiếng Việt](README.vi.md)

# vdb-mariadb-fastapi-example

[![CI](https://github.com/hitechcloudvn/vdb-mariadb-fastapi-example/actions/workflows/ci.yml/badge.svg)](https://github.com/hitechcloudvn/vdb-mariadb-fastapi-example/actions/workflows/ci.yml)

A FastAPI notes API on [vDB MariaDB](https://hitechcloud.vn/en/vdb-mariadb/) with
**SQLAlchemy 2 async** (`aiomysql`) and **Alembic**:

* **TLS with verification**: an `ssl.SSLContext` that trusts only the vDB CA and checks the host name.
* **Read-replica routing**: a `RoutingSession` sends reads to `VDB_REPLICA_HOST` and writes to the
  primary; after the first write in a session every later statement uses the primary
  (read-your-own-writes). Read-modify-write endpoints opt in to the primary explicitly.
* **Pool hygiene**: `pool_pre_ping`, `pool_recycle` and a connect timeout, so the pool recovers after
  a failover.
* **Vietnamese full-text search** with `utf8mb4_uca1400_vietnamese_ai_ci`, `GET /health`, Pydantic v2
  validation.

> Independent project by HiTechCloud. Not an official product of, and not endorsed by, the MariaDB
> Foundation or MariaDB plc. MariaDB is a trademark of MariaDB plc / MariaDB Foundation.

CI runs ruff, `mypy --strict` and unit tests, then Alembic migrations and integration tests against a
**TLS-only primary + GTID read replica on MariaDB 10.11, 11.4 and 11.8** (the LTS versions vDB MariaDB
offers).

## Quick start

Requires Python 3.11+, Docker and OpenSSL for the local database.

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
scripts/gen-certs.sh certs                    # throwaway CA, valid 2 days
export VDB_PASSWORD=<local-password> DB_ROOT_PASSWORD=<local-root-password>
scripts/start-mariadb.sh 11.4                 # primary :3306 + replica :3307 (10.11 / 11.4 / 11.8)
export VDB_HOST=127.0.0.1 VDB_REPLICA_HOST=127.0.0.1 VDB_REPLICA_PORT=3307 \
       VDB_USER=app VDB_DATABASE=appdb VDB_SSL_CA=$PWD/certs/ca.pem
alembic upgrade head
uvicorn vdb_notes.api:app --reload            # http://127.0.0.1:8000/docs
pytest                                        # unit + integration
```

## Connect to vDB MariaDB

Copy host, port, user and the CA certificate from the [customer portal](https://my.hitechcloud.vn)
into `.env` (see [`.env.example`](.env.example)):

```dotenv
VDB_HOST=<your-vdb-host>
VDB_USER=<user>
VDB_PASSWORD=<password>
VDB_DATABASE=notes
VDB_SSL_CA=/path/to/vdb-ca.pem
VDB_REPLICA_HOST=<your-vdb-replica-host>   # optional
```

## API

| Route | |
|---|---|
| `GET /health` | `{"status":"ok","version","tls","replica"}` or `503 {"status":"error"}` |
| `GET /notes?q=` | list or full-text search (replica) |
| `POST /notes` | `{"title","body"}` → `201` (primary) |
| `PATCH /notes/{id}` | `{"done": true}` (primary, `SELECT … FOR UPDATE`) |

## How the routing works

[`src/vdb_notes/db.py`](src/vdb_notes/db.py) follows SQLAlchemy's documented "custom vertical
partitioning" pattern: `AsyncSession(sync_session_class=RoutingSession)`, where
`RoutingSession.get_bind()` returns the primary engine when the session is flushing, the statement is
`INSERT`/`UPDATE`/`DELETE`, a write already happened, or `session.info["use_primary"]` is set;
otherwise the replica engine. Without `VDB_REPLICA_HOST` both names point at one engine.

Replicas are asynchronous: a list right after a write in **another** request may not show the new row
yet. Route such reads to the primary if they must be fresh.

## Vietnamese search: what the collation does

`utf8mb4_uca1400_vietnamese_ai_ci` ignores tone marks and case but keeps `ă â đ ê ô ơ ư` as separate
letters: `ha nôi` finds `Hà Nội`, `NGUYÊN THI HĂNG` finds `Nguyễn Thị Hằng`, `pho` does **not** find
`phở`. For fully mark-free search use `utf8mb4_uca1400_ai_ci` on that column. Two-letter syllables
need `innodb_ft_min_token_size=2` (on vDB MariaDB, ask support to set it). The integration tests pin
these rules down.

## Related

* [vdb-mariadb-snippets](https://github.com/hitechcloudvn/vdb-mariadb-snippets): connection code in eight languages
* [vdb-mariadb-vector-rag-vi](https://github.com/hitechcloudvn/vdb-mariadb-vector-rag-vi): Vietnamese RAG on MariaDB Vector
* Official MariaDB AI tooling (MCP and agent plugins): [mariadb/ai-plugins](https://github.com/mariadb/ai-plugins)

## License

[Apache-2.0](LICENSE) © 2026 HiTechCloud
