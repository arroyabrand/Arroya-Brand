"""Read-only checkout placeholder for the Arroya test distribution."""
from flask import render_template, session, abort
from services.cart import calculate_cart_total


def checkout():
    cart = session.get("cart", [])
    total = calculate_cart_total(cart)
    return render_template("checkout.html", cart=cart, total=total)


def checkout_submit():
    # Explicitly reject legacy POSTs; do not read form fields or write an order.
    abort(503)


def checkout_save_step1():
    abort(503)


def checkout_save_shipping():
    abort(503)


def register_routes(app):
    app.add_url_rule("/checkout", endpoint="checkout", view_func=checkout, methods=["GET"])
    app.add_url_rule("/checkout/submit", endpoint="checkout_submit", view_func=checkout_submit, methods=["POST"])
    app.add_url_rule("/checkout/save-step1", endpoint="checkout_save_step1", view_func=checkout_save_step1, methods=["POST"])
    app.add_url_rule("/checkout/save-shipping", endpoint="checkout_save_shipping", view_func=checkout_save_shipping, methods=["POST"])
