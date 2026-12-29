# Backend runtime

Status: accepted, December 2026

## Context

The backend ran on Python 3.7 and Django 3.2, which no longer get security fixes. It used the gunicorn eventlet worker. Gunicorn 26 removed that worker, and the eventlet project asks its users to move away.

## Decision

- Python 3.12 or newer, with 3.13 in `.python-version`. uv manages the environment and the lockfile.
- Django 5.2 LTS, supported until April 2028.
- The gunicorn gevent worker with one process.
- psycopg 3 with its binary package.
- The app picks the Socket.IO async mode: `gevent` when gevent patched the standard library, as the gunicorn worker does, and `threading` otherwise, as in `manage.py runserver`. `ASYNC_MODE` overrides it.
- Each Socket.IO handler that uses the database closes its connection. Django closes connections at the end of an HTTP request, and these handlers run outside one, each in its own greenlet. The handler calls `connection.close()`, because `close_old_connections()` keeps a connection open until `CONN_MAX_AGE` has passed, and no later message would use it again.
- `DEFAULT_AUTO_FIELD` stays `AutoField`, so existing tables need no migration.

## Alternatives

- **gunicorn gthread worker.** It needs no extra library, but each open WebSocket holds one thread, so the thread count limits how many people can be connected. gevent keeps the model that eventlet had.
- **ASGI with uvicorn.** It would turn the synchronous Socket.IO handlers and database calls into async code. The upgrade does not need that.
- **Django 6.1.** Its support ends in December 2027, before 5.2 LTS.
- **psycopg2.** It blocks the whole gevent worker during a query unless psycogreen is added. psycopg 3 works with gevent directly.

## Consequences

- One gunicorn process holds every Socket.IO client. More processes would need a message queue and sticky sessions.
- `ASYNC_MODE=eventlet` stops the server at startup. Remove that value from existing deployments.
- The `gevent` extra of gunicorn is required: the worker imports `packaging`, which only that extra installs.

## Libraries

| Library | GitHub stars (December 2026) | License |
| --- | --- | --- |
| gunicorn | 10,740 | MIT |
| gevent | 6,446 | MIT |
| python-socketio | 4,368 | MIT |
| psycopg 3 | 2,559 | LGPL-3.0 |

## Verification

`app/message/test_server.py` starts the `web` command of the `Procfile` against PostgreSQL. It exchanges a message over WebSocket, over polling and after an upgrade, and checks that no database connection stays open. `app/message/tests.py` checks that the handler also closes a connection when `CONN_MAX_AGE` is set.
