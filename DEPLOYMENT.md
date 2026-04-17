# Deployment Guide

## Services

- `web`: Django admin + REST API served by Gunicorn
- `bot`: aiogram polling worker
- `db`: PostgreSQL
- `redis`: optional bot state storage and future async task support

## Production checklist

1. Set environment variables in a secure secret store.
2. Configure `DEBUG=False`.
3. Set real `ALLOWED_HOSTS` and `CSRF_TRUSTED_ORIGINS`.
4. Use a strong `SECRET_KEY`.
5. Provision PostgreSQL with backups and monitoring.
6. Provision Redis if you plan to move bot FSM storage from memory.
7. Terminate TLS at Nginx, Traefik, or a cloud load balancer.
8. Run `python manage.py migrate`.
9. Create at least one super admin.
10. Register masters in Django admin before inviting them to the bot.

## Suggested topology

- Nginx
- Django `web` container
- Bot `bot` container
- PostgreSQL
- Redis

## Environment variables

- `SECRET_KEY`
- `DEBUG`
- `ALLOWED_HOSTS`
- `CSRF_TRUSTED_ORIGINS`
- `POSTGRES_DB`
- `POSTGRES_USER`
- `POSTGRES_PASSWORD`
- `POSTGRES_HOST`
- `POSTGRES_PORT`
- `REDIS_URL`
- `TELEGRAM_BOT_TOKEN`

## Bot deployment notes

- For production scale, prefer webhook mode behind HTTPS instead of polling.
- Replace aiogram in-memory FSM storage with Redis-backed storage.
- Run the bot as a separate process from Django so bot restarts do not affect admin/API traffic.

## Hardening notes

- Restrict Django admin access by IP or VPN when possible.
- Add structured logging and error reporting such as Sentry.
- Add database-level backups and alerting on failed jobs.
- Add rate limiting for public HTTP endpoints if they are exposed outside a private network.
