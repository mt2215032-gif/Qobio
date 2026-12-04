# Deployment

Nothing has been deployed. This describes how to run the stack.

## Docker Compose (local or a single host)

```bash
docker compose up --build
```

- `db`: PostgreSQL 16 with a named volume.
- `backend`: runs `alembic upgrade head` (the SQL files), then uvicorn on port 8000. The port is not published.
- `web`: Next.js standalone server on port 3000. `/api/*` is proxied to `http://backend:8000`
  (this address is fixed at build time through the `BACKEND_URL` build argument).
- Uploaded files are kept in the `uploads` volume.

The compose file uses development settings: plain HTTP, `COOKIE_SECURE=false`, reset links written
to the log, and AI turned off. To enable AI, export `LLM_PROVIDER=anthropic` and `ANTHROPIC_API_KEY` in
your shell before `docker compose up`. Never put keys in the file.

## Production checklist

- Serve over HTTPS behind a reverse proxy; set `APP_ENV=production` and `COOKIE_SECURE=true`.
- Set `EMAIL_BACKEND=disabled`: there is no SMTP sender yet, so password reset by email is off.
- Set a strong `POSTGRES_PASSWORD` and `DATABASE_URL`; back up the database and the uploads volume.
- Set `METRICS_TOKEN` if `/api/v1/ops/metrics` should be reachable.
- Rate limits are per process. With more than one API replica, put a shared limiter in front.
- `LLM_PROVIDER=mock` is refused in production.
