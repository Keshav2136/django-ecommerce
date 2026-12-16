from django.contrib import messages
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from . import cart as cart_module
from .forms import CheckoutForm
from .models import Category, Order, OrderItem, Product


def healthz(request):
    return JsonResponse({"status": "ok"})


def product_list(request):
    products = Product.objects.filter(active=True).select_related("category")
    query = request.GET.get("q", "").strip()
    category_slug = request.GET.get("category", "").strip()
    if query:
        products = products.filter(name__icontains=query)
    if category_slug:
        products = products.filter(category__slug=category_slug)
    return render(
        request,
        "shop/product_list.html",
        {
            "products": products,
            "categories": Category.objects.all(),
            "query": query,
            "category_slug": category_slug,
        },
    )


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, active=True)
    return render(request, "shop/product_detail.html", {"product": product})


@require_POST
def cart_add(request, product_id):
    product = get_object_or_404(Product, pk=product_id, active=True)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except ValueError:
        quantity = 1
    if not product.in_stock:
        messages.error(request, f"{product.name} is out of stock.")
        return redirect(product.get_absolute_url())
    cart_module.add(request.session, product.pk, max(1, quantity))
    messages.success(request, f"Added {product.name} to your cart.")
    return redirect("shop:cart_detail")


def cart_detail(request):
    lines, total = cart_module.cart_lines(request.session)
    return render(request, "shop/cart.html", {"lines": lines, "total": total})


@require_POST
def cart_update(request, product_id):
    try:
        quantity = int(request.POST.get("quantity", 0))
    except ValueError:
        quantity = 0
    cart_module.set_quantity(request.session, product_id, quantity)
    return redirect("shop:cart_detail")


def checkout(request):
    lines, total = cart_module.cart_lines(request.session)
    if not lines:
        messages.info(request, "Your cart is empty.")
        return redirect("shop:product_list")

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            try:
                order = _place_order(request, form.cleaned_data)
            except ValueError as exc:
                messages.error(request, str(exc))
            else:
                cart_module.clear(request.session)
                messages.success(request, "Order placed. Thank you!")
                return redirect("shop:order_detail", pk=order.pk)
    else:
        form = CheckoutForm()

    return render(
        request, "shop/checkout.html", {"form": form, "lines": lines, "total": total}
    )


@transaction.atomic
def _place_order(request, data):
    """Create the order and decrement stock, or raise ValueError.

    Rows are locked with select_for_update inside one transaction, so two
    simultaneous checkouts cannot both buy the last unit.
    """
    cart = cart_module.get_cart(request.session)
    products = {
        p.pk: p
        for p in Product.objects.select_for_update().filter(
            pk__in=cart.keys(), active=True
        )
    }
    if not products:
        raise ValueError("Your cart is empty.")

    for key, qty in cart.items():
        product = products.get(int(key))
        if product is None:
            raise ValueError("A product in your cart is no longer available.")
        if qty > product.stock:
            raise ValueError(
                f"Only {product.stock} x {product.name} left in stock."
            )

    order = Order.objects.create(**data)
    for key, qty in cart.items():
        product = products[int(key)]
        OrderItem.objects.create(
            order=order, product=product, unit_price=product.price, quantity=qty
        )
        product.stock -= qty
        product.save(update_fields=["stock"])
    return order


def order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.prefetch_related("items__product"), pk=pk
    )
    return render(request, "shop/order_detail.html", {"order": order})
