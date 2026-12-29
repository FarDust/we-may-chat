# Documentation

- [Changelog](../CHANGELOG.md)

## Decisions

- [Backend runtime](adr/backend_runtime_adr.md): Python, Django, gunicorn worker and PostgreSQL driver. Implemented in `pyproject.toml`, `Procfile`, `chat/settings.py` and `app/message/views.py`. Tested in `app/message/tests.py` and `app/message/test_server.py`.
