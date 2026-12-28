# Changelog

All notable changes to this project are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

### Added
- FastAPI notes API on vDB MariaDB: SQLAlchemy 2 async (aiomysql), Alembic migrations, TLS
  verification, read-replica `RoutingSession`, Vietnamese full-text search, `/health`.
- ruff, mypy --strict, unit tests, integration tests against a TLS primary + GTID replica on
  MariaDB 10.11, 11.4 and 11.8.
