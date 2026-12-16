"""Session cart helpers. The cart lives in the session as {product_id: qty}.

Prices and stock are always re-read from the database; the session only
stores ids and quantities, so a tampered session cannot change prices.
"""
from decimal import Decimal

from .models import Product

SESSION_KEY = "cart"


def get_cart(session):
    return session.setdefault(SESSION_KEY, {})


def add(session, product_id, quantity=1):
    cart = get_cart(session)
    key = str(product_id)
    cart[key] = max(1, cart.get(key, 0) + quantity)
    session.modified = True


def set_quantity(session, product_id, quantity):
    cart = get_cart(session)
    key = str(product_id)
    if quantity <= 0:
        cart.pop(key, None)
    else:
        cart[key] = quantity
    session.modified = True


def clear(session):
    session[SESSION_KEY] = {}
    session.modified = True


def cart_lines(session):
    """Return ([(product, qty, line_total)], grand_total) for active products."""
    cart = get_cart(session)
    products = Product.objects.filter(pk__in=cart.keys(), active=True).select_related("category")
    by_id = {str(p.pk): p for p in products}
    lines = []
    total = Decimal("0.00")
    for key, qty in cart.items():
        product = by_id.get(key)
        if product is None:
            continue
        line_total = product.price * qty
        lines.append((product, qty, line_total))
        total += line_total
    return lines, total


def cart_count(session):
    return sum(get_cart(session).values())
