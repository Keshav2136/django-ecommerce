from . import cart


def cart_count(request):
    return {"cart_count": cart.cart_count(request.session)}
