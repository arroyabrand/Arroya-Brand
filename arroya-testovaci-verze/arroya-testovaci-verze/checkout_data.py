from flask import session

def save_step1_data(form):
    session["checkout_data"] = session.get("checkout_data", {})
    session["checkout_data"].update({
        "customer_name": form.get("customer_name"),
        "email": form.get("email"),
        "phone": form.get("phone"),
        "billing_street": form.get("billing_street"),
        "billing_city": form.get("billing_city"),
        "billing_zip": form.get("billing_zip"),
        "billing_country": form.get("billing_country"),
    })

def save_shipping_data(form):
    session["checkout_data"] = session.get("checkout_data", {})
    session["checkout_data"].update({
        "shipping_method": form.get("shipping_method"),
        "pickup_point_name": form.get("pickup_point_name"),
        "pickup_street": form.get("pickup_street"),
        "pickup_city": form.get("pickup_city"),
        "pickup_zip": form.get("pickup_zip"),
    })
