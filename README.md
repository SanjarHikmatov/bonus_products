# Bonus Products Bot

Production-ready Django + DRF + aiogram starter for a construction materials store bonus system.

## Stack

- Django
- Django REST Framework
- PostgreSQL
- Redis
- aiogram
- Docker / Docker Compose

## Core capabilities

- Role-based back office for `super_admin` and `admin`
- Telegram login for approved masters by phone number
- Automatic bonus accrual from sales
- Wallet tracking: total earned, withdrawn, current balance
- Withdrawal request and approval workflow
- Django admin and REST API

## Project layout

- `config/` Django settings, urls, ASGI/WSGI
- `apps/accounts/` users, masters, auth/admin logic
- `apps/bonuses/` sales, wallet ledger, withdrawals, services
- `apps/api/` DRF endpoints and permissions
- `bot/` aiogram bot, keyboards, handlers, services
- `docker/` container entrypoints

## Quick start

1. Copy `.env.example` to `.env`
2. Fill database, redis, and Telegram credentials
3. Start services:

```bash
docker compose up --build
```

4. Apply migrations:

```bash
docker compose exec web python manage.py migrate
```

5. Create a superuser:

```bash
docker compose exec web python manage.py createsuperuser
```

6. Open admin at `http://localhost:8000/admin/`

## Bot flow

1. Admin creates a `MasterProfile` with a valid phone number.
2. Master opens the Telegram bot and shares the same phone number.
3. The bot links the Telegram account and opens the profile dashboard.
4. The master can view balance stats and request a withdrawal.
5. Super admin approves or rejects requests in Django admin or API.

## Deployment notes

- Run Django behind Nginx or another reverse proxy.
- Use managed PostgreSQL and Redis in production.
- Store secrets in a secret manager, not in source control.
- Set `DEBUG=False`, `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, and secure cookie flags.
- Run the bot as a dedicated process using the same codebase and environment.

