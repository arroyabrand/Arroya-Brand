"""Cart routes for the Arroya shop."""

from flask import render_template, redirect, url_for, request, flash, session, current_app
from flask_login import login_user, logout_user, login_required
from database.models import (
    db, AdminUser, Product, ProductExtraField, PageContent,
    ProductSize, GlobalSize, ExtraButton, Order, OrderItem
)


import uuid
from services.cart import get_cart as _get_cart, save_cart as _save_cart, calculate_cart_total


def cart():
    cart_items = _get_cart(session)
    total = calculate_cart_total(cart_items)
    return render_template("cart.html", cart=cart_items, total=total)

def add_to_cart(product_id):
    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()

    qty = int(request.form.get("quantity", 1))
    size = request.form.get("size", None)

    cart = _get_cart(session)

    cart.append({
        "cart_item_id": str(uuid.uuid4()),   # ← unikátní ID položky
        "id": product.id,
        "name": product.name,
        "price": float(product.price),
        "quantity": qty,
        "size": size,
        "image": product.image_path
    })

    _save_cart(session, cart)

    flash(f"Produkt '{product.name}' přidán do košíku ({qty}×).")
    return redirect(url_for("product_detail", product_id=product_id))

def remove_from_cart(cart_item_id):
    cart = _get_cart(session)
    cart = [item for item in cart if item["cart_item_id"] != cart_item_id]
    _save_cart(session, cart)
    flash("Položka byla odstraněna z košíku.")
    return redirect(url_for("cart"))

def update_cart():
    cart = _get_cart(session)
    for item in cart:
        key = f"quantity_{item['id']}"
        if key in request.form:
            qty = int(request.form[key])
            item["quantity"] = max(1, qty)
    _save_cart(session, cart)
    flash("Košík aktualizován.")
    return redirect(url_for("cart"))


def register_routes(app):

    app.add_url_rule('/cart', endpoint="cart", view_func=cart, methods=['GET'])

    app.add_url_rule('/cart/add/<int:product_id>', endpoint="add_to_cart", view_func=add_to_cart, methods=['POST'])

    app.add_url_rule('/cart/remove/<string:cart_item_id>', endpoint="remove_from_cart", view_func=remove_from_cart, methods=['POST'])

    app.add_url_rule('/cart/update', endpoint="update_cart", view_func=update_cart, methods=['POST'])
