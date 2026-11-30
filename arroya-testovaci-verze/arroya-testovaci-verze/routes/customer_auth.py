"""Customer-facing account and review routes disabled in the test distribution."""
from flask import render_template


def _unavailable():
    return render_template("test_mode_unavailable.html"), 503


def customer_register():
    return _unavailable()


def customer_login():
    return _unavailable()


def customer_logout():
    return _unavailable()


def customer_account():
    return _unavailable()


def customer_google_login():
    return _unavailable()


def customer_google_callback():
    return _unavailable()


def product_review_submit(product_id):
    return _unavailable()


def privacy_policy():
    return render_template("privacy.html")


def register_routes(app):
    app.add_url_rule("/ucet/registrace", endpoint="customer_register", view_func=customer_register, methods=["GET", "POST"])
    app.add_url_rule("/ucet/prihlaseni", endpoint="customer_login", view_func=customer_login, methods=["GET", "POST"])
    app.add_url_rule("/ucet/odhlaseni", endpoint="customer_logout", view_func=customer_logout, methods=["POST"])
    app.add_url_rule("/ucet", endpoint="customer_account", view_func=customer_account, methods=["GET"])
    app.add_url_rule("/ucet/google", endpoint="customer_google_login", view_func=customer_google_login, methods=["GET"])
    app.add_url_rule("/ucet/google/callback", endpoint="customer_google_callback", view_func=customer_google_callback, methods=["GET"])
    app.add_url_rule("/product/<int:product_id>/review", endpoint="product_review_submit", view_func=product_review_submit, methods=["POST"])
    app.add_url_rule("/ochrana-osobnich-udaju", endpoint="privacy_policy", view_func=privacy_policy, methods=["GET"])
