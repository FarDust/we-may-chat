# Changelog

This project follows [Semantic Versioning](https://semver.org/).

## 2.0.0

### Changed

- The backend needs Python 3.12 or newer. It was Python 3.7.
- uv manages the backend dependencies, with `pyproject.toml` and `uv.lock`. `Pipfile` and `Pipfile.lock` are gone.
- Django 5.2 LTS replaces Django 3.2.
- The server uses the gunicorn gevent worker. Gunicorn 26 removed the eventlet worker.
- psycopg 3 replaces psycopg2.
- The app chooses the Socket.IO async mode when `ASYNC_MODE` is not set. `ASYNC_MODE=eventlet` no longer works.

### Added

- `CSRF_TRUSTED_ORIGINS` environment variable. The admin login needs it when a proxy ends TLS and gunicorn does not trust the `X-Forwarded-Proto` header of that proxy.
- Tests for the HTTP endpoint and the chat, including a real server with PostgreSQL.

### Fixed

- The server closes its database connection after it saves a message, also when `DATABASE_URL` sets `conn_max_age`.
