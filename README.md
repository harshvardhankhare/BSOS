# MSME OS

A multi-tenant operations platform foundation for small and medium businesses. The initial API covers business onboarding, authentication, catalog and stock, invoices, and staff records. The domain is organized so accounting, purchasing, payroll, and customer workflows can be added without sharing tenant data accidentally.

## Run locally

1. Copy `.env.example` to `.env` and replace `JWT_SECRET` with a unique secret (for example, `python -c "import secrets; print(secrets.token_urlsafe(48))"`).
2. Set `POSTGRES_PASSWORD` and `JWT_SECRET` in the shell environment, then run `docker compose up --build`.
3. Open `/docs` for the OpenAPI UI and `/health` for the liveness endpoint.

For local development without Docker, create a Python 3.12 environment, install `.[dev]`, start PostgreSQL, run `alembic upgrade head`, then `uvicorn app.main:app --reload`.

## API outline

- `POST /api/v1/auth/register` creates a business and its owner account.
- `POST /api/v1/auth/login` issues short-lived access and rotating refresh tokens.
- `POST /api/v1/auth/refresh` rotates a refresh token; `POST /api/v1/auth/logout` revokes it.
- `/api/v1/products` manages catalog items; stock changes are recorded through `/api/v1/products/{id}/stock-adjustments`.
- `/api/v1/invoices` creates and lists invoices. Creating an invoice reserves/decrements stock atomically and records invoice lines.
- `/api/v1/staff` manages business staff records.

Every business record is scoped to the authenticated membership. Money uses integer minor units (for example, paise) and each business has an explicit ISO currency. API errors use standard HTTP status codes. Schema changes are managed with Alembic.

## Production deployment notes

Use a managed PostgreSQL service with backups and TLS, inject secrets from a secret manager, terminate TLS at a trusted proxy, restrict CORS to the actual frontend, and run migrations as a controlled release step. Add monitoring, rate limiting at the edge, email verification/password recovery, audit retention policy, and jurisdiction-specific tax/e-invoice rules before serving real businesses. The included compose file is a convenient single-host starting point, not a substitute for a production orchestration and operations plan.

