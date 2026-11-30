"""Session cart helpers shared by cart and checkout routes."""


def get_cart(session):
    cart = session.get("cart")
    return cart if isinstance(cart, list) else []


def save_cart(session, cart):
    session["cart"] = cart
    session.modified = True


def calculate_cart_total(cart):
    return sum(item["price"] * item["quantity"] for item in cart)
