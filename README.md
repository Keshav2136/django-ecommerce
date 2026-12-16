# E-commerce Web App (Django)

Python 3.12 / Django 5.1 storefront with server-rendered templates and
SQLite. Browse and search products by category, add to a session cart,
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
7 tests: catalog/search, inactive product 404, cart total, checkout
order + stock decrement, oversell rejection, idempotent seeding.

## Honest limits
Starter-grade: guest checkout only (no customer accounts), no payments
(order is "placed", nothing is charged), no shipping/tax/discounts,
SQLite, product images not included. Dev settings only: set
`DJANGO_SECRET_KEY`, `DJANGO_DEBUG=0`, and real `ALLOWED_HOSTS` before
any deployment. Next: user auth, payments, PostgreSQL, order emails, CI.
