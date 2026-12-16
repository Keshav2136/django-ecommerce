from decimal import Decimal

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Category, Order, Product


class ShopTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name="Books", slug="books")
        cls.book = Product.objects.create(
            category=cls.category, name="Django Book", slug="django-book",
            description="Learn Django", price=Decimal("500.00"), stock=3,
        )
        cls.hidden = Product.objects.create(
            category=cls.category, name="Hidden Book", slug="hidden-book",
            price=Decimal("100.00"), stock=5, active=False,
        )

    def checkout_data(self):
        return {
            "customer_name": "Test Buyer",
            "email": "buyer@example.com",
            "address": "1 Test Street",
        }


class CatalogTests(ShopTestCase):
    def test_healthz(self):
        response = self.client.get(reverse("shop:healthz"))
        self.assertEqual(response.json(), {"status": "ok"})

    def test_list_shows_active_only_and_search_filters(self):
        response = self.client.get(reverse("shop:product_list"))
        self.assertContains(response, "Django Book")
        self.assertNotContains(response, "Hidden Book")
        response = self.client.get(reverse("shop:product_list"), {"q": "nope"})
        self.assertNotContains(response, "Django Book")

    def test_detail_and_inactive_404(self):
        self.assertEqual(
            self.client.get(self.book.get_absolute_url()).status_code, 200
        )
        self.assertEqual(
            self.client.get(self.hidden.get_absolute_url()).status_code, 404
        )


class CartAndCheckoutTests(ShopTestCase):
    def test_add_to_cart_and_total(self):
        self.client.post(reverse("shop:cart_add", args=[self.book.pk]), {"quantity": 2})
        response = self.client.get(reverse("shop:cart_detail"))
        self.assertContains(response, "1000.00")

    def test_checkout_creates_order_and_decrements_stock(self):
        self.client.post(reverse("shop:cart_add", args=[self.book.pk]), {"quantity": 2})
        response = self.client.post(reverse("shop:checkout"), self.checkout_data())
        order = Order.objects.get()
        self.assertRedirects(response, reverse("shop:order_detail", args=[order.pk]))
        self.assertEqual(order.total, Decimal("1000.00"))
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 1)
        # Cart cleared after ordering.
        self.assertContains(
            self.client.get(reverse("shop:cart_detail")), "empty"
        )

    def test_oversell_is_rejected_without_order(self):
        self.client.post(reverse("shop:cart_add", args=[self.book.pk]), {"quantity": 99})
        response = self.client.post(reverse("shop:checkout"), self.checkout_data())
        self.assertEqual(response.status_code, 200)  # back on checkout with error
        self.assertEqual(Order.objects.count(), 0)
        self.book.refresh_from_db()
        self.assertEqual(self.book.stock, 3)

    def test_seed_demo_is_idempotent(self):
        call_command("seed_demo")
        first = Product.objects.count()
        call_command("seed_demo")
        self.assertEqual(Product.objects.count(), first)
        self.assertGreater(first, 2)
