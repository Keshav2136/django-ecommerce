"""Seed demo categories/products. Safe to run repeatedly (get_or_create)."""
from decimal import Decimal

from django.core.management.base import BaseCommand

from shop.models import Category, Product

DEMO = [
    ("Books", "books", [
        ("Django for Beginners", "django-for-beginners", "Build web apps with Django, step by step.", "1499.00", 12),
        ("Python Crash Course", "python-crash-course", "A hands-on Python introduction.", "1199.00", 20),
    ]),
    ("Gadgets", "gadgets", [
        ("Mechanical Keyboard", "mechanical-keyboard", "Hot-swappable switches, aluminium frame.", "3499.00", 8),
        ("USB-C Hub", "usb-c-hub", "7-in-1 hub with HDMI and card reader.", "1999.00", 15),
    ]),
    ("Home", "home", [
        ("Ceramic Mug", "ceramic-mug", "350 ml stoneware mug.", "399.00", 40),
    ]),
]


class Command(BaseCommand):
    help = "Create demo categories and products (idempotent)."

    def handle(self, *args, **options):
        created = 0
        for cat_name, cat_slug, products in DEMO:
            category, _ = Category.objects.get_or_create(
                slug=cat_slug, defaults={"name": cat_name}
            )
            for name, slug, description, price, stock in products:
                _, was_created = Product.objects.get_or_create(
                    slug=slug,
                    defaults={
                        "category": category,
                        "name": name,
                        "description": description,
                        "price": Decimal(price),
                        "stock": stock,
                    },
                )
                created += was_created
        self.stdout.write(self.style.SUCCESS(f"Seed done. {created} new product(s)."))
