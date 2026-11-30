"""Admin routes for the Arroya shop."""

from flask import render_template, redirect, url_for, request, flash, session, current_app
from werkzeug.security import generate_password_hash
import json
from flask_login import login_user, logout_user, login_required
from database.models import (
    db, AdminUser, Product, ProductExtraField, PageContent,
    ProductSize, GlobalSize, ExtraButton, Order, OrderItem, AdminActivity, ProductImage
)
from services import products as product_service
from services.images import save_image, delete_image
from services.admin_security import normalize_permissions, PERMISSION_LABELS, ROLE_LABELS, BUSINESS_OWNER_PERMISSIONS


def save_uploaded_file(file_storage):
    return save_image(file_storage, current_app.config["UPLOAD_FOLDER"])

def remove_uploaded_file(filename):
    return delete_image(filename, current_app.config["UPLOAD_FOLDER"])



def admin_index():
    from flask_login import current_user
    from sqlalchemy import func
    can_orders = current_user.can("orders_read")
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(6).all() if can_orders else []
    recent_activities = []
    if current_user.can("audit_read"):
        recent_activities = AdminActivity.query.order_by(AdminActivity.created_at.desc()).limit(8).all()
    stats = {
        "products": Product.query.count() if current_user.can("products_read") else None,
        "orders": Order.query.count() if can_orders else None,
        "users": AdminUser.query.count() if current_user.can("users_manage") else None,
        "pending_orders": Order.query.filter(Order.status.in_(["ČEKÁ NA PLATBU", "ZPRACOVÁVÁ SE"])).count() if can_orders else None,
        "revenue": (db.session.query(func.coalesce(func.sum(Order.total_price), 0)).filter(Order.status != "STORNO").scalar() or 0) if can_orders else None,
    }
    if not can_orders:
        recent_orders = []
    return render_template("admin_dashboard.html", stats=stats, recent_orders=recent_orders, recent_activities=recent_activities)


def admin_activity():
    actor = (request.args.get("user") or "").strip()
    action = (request.args.get("action") or "").strip()
    query = AdminActivity.query
    if actor:
        query = query.filter(AdminActivity.actor_email.ilike(f"%{actor}%"))
    if action:
        query = query.filter(AdminActivity.action == action)
    activities = query.order_by(AdminActivity.created_at.desc()).limit(250).all()
    actors = [row[0] for row in db.session.query(AdminActivity.actor_email).filter(
        AdminActivity.actor_email.isnot(None)
    ).distinct().order_by(AdminActivity.actor_email).all()]
    actions = [row[0] for row in db.session.query(AdminActivity.action).distinct().order_by(AdminActivity.action).all()]
    return render_template("admin_activity.html", activities=activities, actors=actors, actions=actions,
                           selected_user=actor, selected_action=action)


def admin_products():
    products = product_service.list_products()
    return render_template("admin.html", section="products", products=products)

def admin_global_sizes():
    if request.method == "POST":
        size = request.form.get("size")
        if size:
            db.session.add(GlobalSize(size=size.strip()))
            db.session.commit()
            flash("Velikost přidána.")
    sizes = GlobalSize.query.all()
    return render_template("admin_global_sizes.html", sizes=sizes)

def admin_global_size_delete(size_id):
    size = GlobalSize.query.get_or_404(size_id)
    db.session.delete(size)
    db.session.commit()
    flash("Velikost smazána.")
    return redirect(url_for("admin_global_sizes"))

def admin_extra_buttons():
    if request.method == "POST":
        label = request.form.get("label")
        if label:
            db.session.add(ExtraButton(label=label.strip()))
            db.session.commit()
            flash("Extra tlačítko přidáno.")
    buttons = ExtraButton.query.all()
    return render_template("admin_extra_buttons.html", buttons=buttons)

def admin_extra_button_delete(button_id):
    b = ExtraButton.query.get_or_404(button_id)
    db.session.delete(b)
    db.session.commit()
    flash("Extra tlačítko smazáno.")
    return redirect(url_for("admin_extra_buttons"))

def _save_product_gallery_uploads(product):
    files = request.files.getlist("gallery_files")
    next_order = max((image.sort_order for image in product.images), default=0) + 1
    added = 0
    for file_storage in files:
        if not file_storage or not (file_storage.filename or "").strip():
            continue
        filename = save_uploaded_file(file_storage)
        if filename is None:
            flash(f"Soubor {file_storage.filename!r} nemá podporovaný formát obrázku.", "error")
            continue
        db.session.add(ProductImage(product_id=product.id, image_path=filename, sort_order=next_order))
        next_order += 1
        added += 1
    if added:
        db.session.commit()
        flash(f"Přidáno {added} dalších fotografií.")


def admin_product_new():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        try:
            price = float(request.form.get("price", ""))
            if not name or price < 0:
                raise ValueError
        except (TypeError, ValueError):
            flash("Zkontroluj název a cenu produktu.")
            options = product_service.product_form_options()
            return render_template("admin.html", section="product_form", product=None, **options)

        uploaded = request.files.get("image_file")
        image_url = (request.form.get("image_url") or "").strip()
        if uploaded and uploaded.filename.strip():
            image_value = save_uploaded_file(uploaded)
            if image_value is None:
                flash("Formát obrázku není podporovaný.")
                options = product_service.product_form_options()
                return render_template("admin.html", section="product_form", product=None, **options)
        elif image_url.startswith(("http://", "https://")):
            image_value = image_url
        else:
            image_value = None

        product = product_service.create_product(name=name, price=price, description=request.form.get("description"), image_path=image_value, form=request.form)
        _save_product_gallery_uploads(product)
        flash("Produkt vytvořen.")
        return redirect(url_for("admin_products"))

    return render_template("admin.html", section="product_form", product=None, **product_service.product_form_options())


def admin_product_edit(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        try:
            price = float(request.form.get("price", ""))
            if not name or price < 0:
                raise ValueError
        except (TypeError, ValueError):
            flash("Zkontroluj název a cenu produktu.")
            return render_template("admin.html", section="product_form", product=product, **product_service.product_form_options(product))

        uploaded = request.files.get("image_file")
        image_url = (request.form.get("image_url") or "").strip()
        new_image = product.image_path
        if uploaded and uploaded.filename.strip():
            new_image = save_uploaded_file(uploaded)
            if new_image is None:
                flash("Formát obrázku není podporovaný.")
                return render_template("admin.html", section="product_form", product=product, **product_service.product_form_options(product))
        elif image_url.startswith(("http://", "https://")):
            new_image = image_url

        old_image = product.image_path
        product_service.update_product(product, name=name, price=price, description=request.form.get("description"), image_path=new_image, form=request.form)
        _save_product_gallery_uploads(product)
        if new_image != old_image:
            remove_uploaded_file(old_image)
        flash("Produkt upraven.")
        return redirect(url_for("admin_products"))

    return render_template("admin.html", section="product_form", product=product, **product_service.product_form_options(product))


def admin_product_image_delete(image_id):
    image = ProductImage.query.get_or_404(image_id)
    product_id = image.product_id
    filename = image.image_path
    db.session.delete(image)
    db.session.commit()
    remove_uploaded_file(filename)
    flash("Fotografie byla odstraněna.")
    return redirect(url_for("admin_product_edit", product_id=product_id))


def admin_product_toggle(product_id):
    product = Product.query.get_or_404(product_id)
    product.is_active = not product.is_active
    db.session.commit()
    flash(f"Produkt {'aktivován' if product.is_active else 'deaktivován' }.")
    return redirect(url_for("admin_products"))


def admin_product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    old_image = product.image_path
    gallery_files = [image.image_path for image in product.images]
    product_service.delete_product(product)
    remove_uploaded_file(old_image)
    for filename in gallery_files:
        remove_uploaded_file(filename)
    flash("Produkt smazán.")
    return redirect(url_for("admin_products"))

def admin_page_edit(slug):
    page = PageContent.query.filter_by(slug=slug).first_or_404()

    if request.method == "POST":
        page.title = request.form.get("title")
        page.body = request.form.get("body")
        db.session.commit()
        flash("Stránka upravena.")
        return redirect(url_for("admin_page_edit", slug=slug))

    return render_template("admin.html", section="page_form", page=page)


def admin_users():
    from flask_login import current_user
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        role = (request.form.get("role") or "manager").strip()
        if role not in {"business_owner", "manager"} or (role == "business_owner" and not current_user.is_owner):
            flash("Tuto roli nelze přiřadit.")
        elif "@" not in email or len(email) > 255:
            flash("Zadej platnou e-mailovou adresu.")
        elif len(password) < 12:
            flash("Počáteční heslo musí mít alespoň 12 znaků.")
        elif AdminUser.query.filter(db.func.lower(AdminUser.email) == email).first():
            flash("Účet s tímto e-mailem už existuje.")
        else:
            permissions = normalize_permissions(request.form.getlist("permissions"))
            if not current_user.is_owner:
                permissions = [permission for permission in permissions if permission != "users_manage"]
            if role == "business_owner":
                permissions = sorted(BUSINESS_OWNER_PERMISSIONS | (set(permissions) & {"users_manage"}))
            user = AdminUser(
                username=email, email=email, password_hash=generate_password_hash(password),
                role=role, permissions_json=json.dumps(permissions), is_owner=False,
                is_active=True, totp_enabled=False,
            )
            db.session.add(user)
            db.session.commit()
            flash("Účet byl vytvořen. Při prvním přihlášení si uživatel nastaví MFA.")
            return redirect(url_for("admin_users"))
    users = AdminUser.query.order_by(AdminUser.id.asc()).all()
    return render_template("admin_users.html", users=users, role_labels=ROLE_LABELS, permission_labels=PERMISSION_LABELS)


def admin_user_detail(user_id):
    from flask_login import current_user
    user = AdminUser.query.get_or_404(user_id)
    if request.method == "POST":
        if user.is_owner:
            flash("Účet vlastníka webu je chráněný a nelze jej upravovat.")
            return redirect(url_for("admin_user_detail", user_id=user.id))
        if user.id == current_user.id:
            flash("Vlastní oprávnění si nemůžeš měnit z tohoto profilu.")
            return redirect(url_for("admin_user_detail", user_id=user.id))
        role = (request.form.get("role") or user.role).strip()
        if role not in {"business_owner", "manager"} or (role == "business_owner" and not current_user.is_owner):
            flash("Tuto roli může přiřadit pouze vlastník webu.")
            return redirect(url_for("admin_user_detail", user_id=user.id))
        permissions = normalize_permissions(request.form.getlist("permissions"))
        # Only the website owner may delegate permission administration.
        if not current_user.is_owner:
            if "users_manage" in user.permissions:
                permissions.append("users_manage")
            else:
                permissions = [p for p in permissions if p != "users_manage"]
        if role == "business_owner":
            permissions = sorted(BUSINESS_OWNER_PERMISSIONS | (set(permissions) & {"users_manage"}))
        user.role = role
        user.permissions_json = json.dumps(permissions)
        db.session.commit()
        flash("Role a oprávnění byly uloženy.")
        return redirect(url_for("admin_user_detail", user_id=user.id))
    return render_template(
        "admin_user_detail.html", user=user, role_labels=ROLE_LABELS,
        permission_labels=PERMISSION_LABELS,
    )


def admin_user_toggle(user_id):
    from flask_login import current_user
    user = AdminUser.query.get_or_404(user_id)
    if user.is_owner:
        flash("Účet vlastníka webu nelze deaktivovat.")
    elif user.id == current_user.id:
        flash("Svůj vlastní účet nemůžeš deaktivovat.")
    else:
        user.is_active = not user.is_active
        db.session.commit()
        flash("Účet byl aktualizován.")
    return redirect(url_for("admin_user_detail", user_id=user.id))

def admin_orders():
    orders = Order.query.order_by(Order.created_at.desc()).all()
    return render_template("admin_orders.html", orders=orders)


def admin_order_update(order_id):
    order = Order.query.get_or_404(order_id)
    allowed_statuses = {"ČEKÁ NA PLATBU", "ZAPLACENO", "ZPRACOVÁVÁ SE", "ODESLÁNO", "DOKONČENO", "STORNO"}
    status = (request.form.get("status") or "").strip()
    if status not in allowed_statuses:
        flash("Neplatný stav objednávky.")
    else:
        order.status = status
        db.session.commit()
        flash("Stav objednávky byl změněn.")
    return redirect(url_for("admin_orders"))


def register_routes(app):

    app.add_url_rule('/admin', endpoint="admin_index", view_func=admin_index, methods=['GET'])
    app.add_url_rule("/admin/activity", endpoint="admin_activity", view_func=admin_activity, methods=["GET"])
    app.add_url_rule('/admin/users', endpoint="admin_users", view_func=admin_users, methods=['GET', 'POST'])
    app.add_url_rule('/admin/users/<int:user_id>', endpoint="admin_user_detail", view_func=admin_user_detail, methods=['GET', 'POST'])
    app.add_url_rule('/admin/users/<int:user_id>/toggle', endpoint="admin_user_toggle", view_func=admin_user_toggle, methods=['POST'])
    app.add_url_rule('/admin/orders', endpoint="admin_orders", view_func=admin_orders, methods=['GET'])
    app.add_url_rule('/admin/orders/<int:order_id>/update', endpoint="admin_order_update", view_func=admin_order_update, methods=['POST'])

    app.add_url_rule('/admin/products', endpoint="admin_products", view_func=admin_products, methods=['GET'])

    app.add_url_rule('/admin/sizes', endpoint="admin_global_sizes", view_func=admin_global_sizes, methods=['GET', 'POST'])

    app.add_url_rule('/admin/sizes/<int:size_id>/delete', endpoint="admin_global_size_delete", view_func=admin_global_size_delete, methods=['POST'])

    app.add_url_rule('/admin/extrabuttons', endpoint="admin_extra_buttons", view_func=admin_extra_buttons, methods=['GET', 'POST'])

    app.add_url_rule('/admin/extrabuttons/<int:button_id>/delete', endpoint="admin_extra_button_delete", view_func=admin_extra_button_delete, methods=['POST'])

    app.add_url_rule('/admin/product/new', endpoint="admin_product_new", view_func=admin_product_new, methods=['GET', 'POST'])

    app.add_url_rule('/admin/product/<int:product_id>/edit', endpoint="admin_product_edit", view_func=admin_product_edit, methods=['GET', 'POST'])

    app.add_url_rule('/admin/product/<int:product_id>/delete', endpoint="admin_product_delete", view_func=admin_product_delete, methods=['POST'])

    app.add_url_rule('/admin/product/<int:product_id>/toggle', endpoint="admin_product_toggle", view_func=admin_product_toggle, methods=['POST'])

    app.add_url_rule('/admin/product-image/<int:image_id>/delete', endpoint="admin_product_image_delete", view_func=admin_product_image_delete, methods=['POST'])

    app.add_url_rule('/admin/page/<slug>', endpoint="admin_page_edit", view_func=admin_page_edit, methods=['GET', 'POST'])
