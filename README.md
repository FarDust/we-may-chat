[![Conventional Commits](https://img.shields.io/badge/Conventional%20Commits-1.0.0-yellow.svg)](https://conventionalcommits.org)

[![Maintainability](https://api.codeclimate.com/v1/badges/f1a635f6ddbfbf7ea19b/maintainability)](https://codeclimate.com/github/FarDust/we-may-chat/maintainability)

[![Total alerts](https://img.shields.io/lgtm/alerts/g/FarDust/we-may-chat.svg?logo=lgtm&logoWidth=18)](https://lgtm.com/projects/g/FarDust/we-may-chat/alerts/)
[![Language grade: JavaScript](https://img.shields.io/lgtm/grade/javascript/g/FarDust/we-may-chat.svg?logo=lgtm&logoWidth=18)](https://lgtm.com/projects/g/FarDust/we-may-chat/context:javascript)
[![Language grade: Python](https://img.shields.io/lgtm/grade/python/g/FarDust/we-may-chat.svg?logo=lgtm&logoWidth=18)](https://lgtm.com/projects/g/FarDust/we-may-chat/context:python)

# We May Chat

A simple anonymous chat

## App Summary

This is a small app that simply works using Django as API, [socket.io](https://socket.io) as comunication protocol and Angular as frontend single page web app.
I'm using sqlite as database for local development and PostgreSQL when `DEBUG` is not set.

Most of the comunication is over /socket.io/ endpoint.

## Development instructions

The backend needs Python 3.12 or newer and [uv](https://docs.astral.sh/uv/), which installs Python if it is missing.

- Install dependencies: `uv sync`
- Install [angular cli](https://angular.io/cli): `npm install -g @angular/cli`
- Change directory `frontend/chat-room`
- Run `npm install`
- Run `npm run build-local`
- Change directory to project root
- Create a `.env` file:

  ```
  DEBUG=1
  DJANGO_SECRET=any-text-for-local-use
  ALLOWED_HOSTS=localhost
  ```

- Create the database: `uv run python manage.py migrate`
- Run app: `uv run python manage.py runserver`
- Open `localhost:8000` in web browser

`runserver` cannot serve WebSocket. The chat works there over HTTP polling, and the log shows `Cannot obtain socket from WSGI environment` when a browser tries to upgrade. To use WebSocket, set `DATABASE_URL` to a PostgreSQL database and start gunicorn. The empty `DEBUG` overrides the value in `.env`, so that the commands use PostgreSQL and not sqlite:

```
DEBUG= uv run python manage.py migrate
DEBUG= uv run python manage.py collectstatic
DEBUG= uv run gunicorn --worker-class gevent -w 1 chat.wsgi
```

### Environment variables

| Name | Use |
| --- | --- |
| `DJANGO_SECRET` | Django secret key. Required. |
| `DEBUG` | Any text turns on debug mode and sqlite. Leave it unset in production. |
| `DATABASE_URL` | Database address, for example `postgres://chat@localhost:5432/chat`. Required when `DEBUG` is not set. PostgreSQL 14 or newer. |
| `ALLOWED_HOSTS` | Host name that the app answers to. |
| `CSRF_TRUSTED_ORIGINS` | Public origins with their scheme, separated by commas, for example `https://chat.example.com`. The admin login needs it when a proxy ends TLS and gunicorn does not trust that proxy; see below. |
| `ASYNC_MODE` | Socket.IO async mode. Leave it unset to let the app choose. `eventlet` no longer works. |

Gunicorn accepts the `X-Forwarded-Proto` header only from the addresses in `FORWARDED_ALLOW_IPS`, which are the loopback addresses by default. If the proxy has another address, the app sees `http` and refuses an `https` origin: the chat does not connect and the admin login answers 403. Add the address of the proxy to `FORWARDED_ALLOW_IPS`. `CSRF_TRUSTED_ORIGINS` repairs only the admin login, not the chat. The Heroku Python buildpack sets `FORWARDED_ALLOW_IPS=*`, so neither is needed there.

### Tests

Use a PostgreSQL server where the user can create databases. The empty `DEBUG` overrides the value in `.env`:

```
DEBUG= DJANGO_SECRET=test DATABASE_URL=postgres://chat@localhost:5432/chat uv run python manage.py test
```

These tests start gunicorn as the `Procfile` does and exchange messages over Socket.IO. With `DEBUG=1` the tests use sqlite and skip the ones that need the server.

More documentation: [docs/README.md](docs/README.md).

## Disclaimer

this app is not meant to be production ready
