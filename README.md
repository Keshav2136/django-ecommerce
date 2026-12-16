# E-commerce Web App (Django)

Python 3.12 / Django 5.1 storefront with server-rendered templates,
SQLite by default and Postgres/Supabase via `DATABASE_URL` (see
below). Browse and search products by category, add to a session cart,
check out, and get an order confirmation. Prices are `Decimal` (never
float), order items snapshot the purchase price, and checkout locks rows
inside one transaction so stock cannot be oversold.

## Pages
- `GET /` product list, with `?q=keyboard&category=gadgets` search/filter
- `GET /product/<slug>/` product detail + add to cart
- `GET /cart/` cart with quantity update (0 removes an item)
- `GET|POST /checkout/` checkout form, creates the order
- `GET /order/<id>/` order confirmation
- `GET /healthz` health check, `GET /admin/` Django admin

## Run
```sh
cd django-ecommerce
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py seed_demo
.venv/bin/python manage.py runserver 127.0.0.1:8002
```
Then open http://127.0.0.1:8002/ in a browser.
Optional admin user: `.venv/bin/python manage.py createsuperuser`,
then manage products and orders at http://127.0.0.1:8002/admin/

## Test
```sh
.venv/bin/python manage.py test
```
15 tests: catalog/search, inactive product 404, cart total, checkout
order + stock decrement, oversell rejection, idempotent seeding,
plus `DATABASE_URL` parsing (incl. Supabase pooler flags) and the
optional auth gate. `manage.py test` always runs on SQLite with the
gate off, so it passes with no Postgres server even if
`DATABASE_URL` is set in your shell -- and never touches that
database.

## Postgres / Supabase (optional)

SQLite is the default and needs no server. Set `DATABASE_URL` to a
`postgresql://` URL to use Postgres instead (the `psycopg` driver in
`requirements.txt` is only imported then; see `.env.example`).
Run `.venv/bin/python manage.py migrate` (and optionally
`seed_demo`) once with the same `DATABASE_URL` before starting.

Local Postgres via Docker (database only; the app runs on the host):
```sh
docker compose up -d db
DATABASE_URL=postgresql://app:devpassword@localhost:5436/shop .venv/bin/python manage.py runserver 127.0.0.1:8002
```

Supabase: create a project, open **Connect** in the dashboard, copy
the **Transaction pooler** connection string, and use it as
`DATABASE_URL` (URL-encode the password if it has special characters):
```sh
DATABASE_URL='postgresql://postgres.<project-ref>:<password>@aws-<region>.pooler.supabase.com:6543/postgres?sslmode=require' .venv/bin/python manage.py runserver 127.0.0.1:8002
```
Use the pooler (port 6543, transaction mode) rather than the direct
connection (port 5432, which needs IPv6 or a paid IPv4 add-on on many
networks); the session pooler on 5432 also works. Settings detect pooler endpoints and set
`DISABLE_SERVER_SIDE_CURSORS=True` with `CONN_MAX_AGE=0`, as
Django requires behind a transaction pooler.
`DATABASE_URL` is a server-side secret: never ship it to a browser.
This app connects directly to Postgres as the table owner, so
Supabase Row Level Security does not protect these tables and the
anon/service API keys are not used -- keep the URL private.

## Optional auth (API key / JWT)

Off by default. Set `API_KEY` and/or `JWT_SECRET` to require auth on
everything except `GET /healthz` (`/admin/` keeps Django's own auth):
```sh
API_KEY=<choose-a-long-random-string> .venv/bin/python manage.py runserver 127.0.0.1:8002
curl -H 'X-API-Key: <key>' localhost:<port>/...
```
Browsers get a login form at `/auth/login` (paste the key/JWT; sets
an HttpOnly cookie). With `JWT_SECRET` set, `Authorization: Bearer
<jwt>` is accepted when the HS256 signature and `exp`/`nbf` check
out; optionally pin `JWT_AUDIENCE` / `JWT_ISSUER`. That covers
Supabase Auth tokens signed with the legacy JWT secret (audience
`authenticated`, issuer `https://<project-ref>.supabase.co/auth/v1`);
asymmetric signing keys (RS256/ES256) are not supported. This is a
starter-grade shared-key gate, not user accounts: no sign-up,
per-user identity or revocation. Serve over HTTPS in deployment.

## Honest limits
Starter-grade: guest checkout only (no customer accounts; optional
shared-key/JWT gate only), no payments (order is "placed", nothing
is charged), no shipping/tax/discounts, product images not
included. Dev settings only: set `DJANGO_SECRET_KEY`,
`DJANGO_DEBUG=0`, and `DJANGO_ALLOWED_HOSTS` before any deployment.
Next: customer auth, payments, order emails, CI.
