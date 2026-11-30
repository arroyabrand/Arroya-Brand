"""Order creation and persistence helpers."""
from database.models import db, Order, OrderItem
from services.cart import calculate_cart_total


def create_order(*, form, cart):
    if not cart:
        raise ValueError("Košík je prázdný.")

    shipping_method = form.get("shipping_method")
    if shipping_method not in {"PRAHA_OSOBNE", "ZASILKOVNA_BALIKOVNA"}:
        raise ValueError("Vybraný způsob dopravy není platný.")

    delivery_price = 40 if shipping_method == "PRAHA_OSOBNE" else 100
    total_price = round(calculate_cart_total(cart) + delivery_price)
    order = Order(
        customer_name=form.get("customer_name"),
        email=form.get("email"),
        phone=form.get("phone"),
        billing_street=form.get("billing_street"),
        billing_city=form.get("billing_city"),
        billing_zip=form.get("billing_zip"),
        billing_country=form.get("billing_country"),
        shipping_method=shipping_method,
        pickup_point_name=form.get("pickup_point_name"),
        pickup_street=form.get("pickup_street"),
        pickup_city=form.get("pickup_city"),
        pickup_zip=form.get("pickup_zip"),
        delivery_price=delivery_price,
        total_price=total_price,
        status="ČEKÁ NA PLATBU",
    )

    try:
        db.session.add(order)
        db.session.flush()
        for item in cart:
            quantity = int(item.get("quantity", 0))
            price = round(float(item.get("price", 0)))
            if quantity < 1 or price < 0:
                raise ValueError("Položka košíku není platná.")
            db.session.add(OrderItem(
                order_id=order.id,
                product_name=str(item.get("name", ""))[:255],
                size=item.get("size"),
                quantity=quantity,
                price=price,
            ))
        db.session.commit()
        return order
    except Exception:
        db.session.rollback()
        raise
