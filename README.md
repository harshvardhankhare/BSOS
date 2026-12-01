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
- `/api/v1/products` manages catalog items with cost price, selling price, unit, on-hand quantity, and reorder level; stock changes are recorded through `/api/v1/products/{id}/stock-adjustments`.
- `/api/v1/invoices` creates and lists bills/invoices. Creating one uses each product's selling price by default, decrements stock atomically, and records invoice lines. Quantities support up to three decimal places for units such as kg and litres.
- `/api/v1/dashboard/sales?period=today` returns sales and gross profit by item plus the five most-sold items. Periods are `today`, `7d`, `15d`, and `1m` (the trailing 30 local calendar days). Dates use the business timezone.
- `/api/v1/staff` manages business staff records.

Every business record is scoped to the authenticated membership. Money uses integer minor units (for example, paise) and each business has an explicit ISO currency. API errors use standard HTTP status codes. Schema changes are managed with Alembic.

Product units currently accept `piece`, `kg`, `g`, `tonne`, `litre`, `ml`, `metre`, `cm`, `dozen`, `pack`, and `box`. Stock and bill quantities support up to three decimal places. Product cost and selling prices are stored per selected unit in the business currency's minor unit (for INR, paise). A bill line can omit `unit_price` to use the product's current selling price; the price and product name are copied onto the bill line so later catalog edits do not change an existing bill.

Dashboard profit is gross item profit (line sales less the cost snapshot), before operating expenses and tax. Existing bill lines created before cost snapshots were added have unknown historical cost; their item profit is returned as `null` and `profit_complete` is `false` until those periods no longer include such lines.

## Production deployment notes

Use a managed PostgreSQL service with backups and TLS, inject secrets from a secret manager, terminate TLS at a trusted proxy, restrict CORS to the actual frontend, and run migrations as a controlled release step. Add monitoring, rate limiting at the edge, email verification/password recovery, audit retention policy, and jurisdiction-specific tax/e-invoice rules before serving real businesses. The included compose file is a convenient single-host starting point, not a substitute for a production orchestration and operations plan.

