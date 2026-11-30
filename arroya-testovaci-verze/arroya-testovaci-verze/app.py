"""Application entry point for the Arroya e-shop."""
import os
import secrets
import hmac

from flask import Flask, session
from flask_login import LoginManager

from config import Config
from database.models import db, AdminUser, AdminActivity, PageContent
from routes.public import register_routes as register_public_routes
from routes.cart import register_routes as register_cart_routes
from routes.auth import register_routes as register_auth_routes
from routes.admin import register_routes as register_admin_routes
from routes.checkout import register_routes as register_checkout_routes
from routes.customer_auth import register_routes as register_customer_auth_routes
from services.admin_security import migrate_admin_schema
from services.catalog_schema import migrate_catalog_schema
from flask import request, redirect, url_for, abort
from flask_login import current_user



DEFAULT_INFO_PAGES = {
    "about": (
        "O nás",
        "Vítejte v Arroya.\n\nArroya je e-shop, ve kterém najdete naši aktuální nabídku produktů.\n\nChceme, aby byl výběr i nákup přehledný a jednoduchý. U každého produktu proto najdete jeho dostupné informace a možnosti, které lze zvolit při objednávce.\n\nTento text můžete kdykoliv upravit v administraci v části O nás."
    ),
    "contact": (
        "Kontakty",
        "Máte dotaz k produktu nebo objednávce? Ozvěte se nám prostřednictvím níže uvedených kontaktů.\n\nE-mail: DOPLŇTE KONTAKTNÍ E-MAIL\nTelefon: DOPLŇTE TELEFON (nepovinné)\nAdresa: DOPLŇTE ADRESU PROVOZOVATELE, POKUD JI CHCETE ZVEŘEJNIT\n\nPřed spuštěním e-shopu nahraďte tyto řádky skutečnými kontaktními údaji. Text upravíte v administraci v části Kontakty."
    ),
    "faq": (
        "Často kladené otázky",
        "Jak vytvořím objednávku?\nVyberte si produkt, otevřete jeho detail, zvolte dostupné možnosti a přidejte ho do košíku. Poté pokračujte do pokladny a vyplňte požadované údaje.\n\nKde zjistím cenu dopravy a možnosti platby?\nAktuální možnosti dopravy a platby a případné ceny se zobrazí v pokladně před dokončením objednávky.\n\nMám dotaz ke své objednávce. Co mám dělat?\nNapište nám na kontaktní e-mail uvedený na stránce Kontakty. Do zprávy připojte číslo objednávky, pokud ho už máte k dispozici.\n\nKde najdu informace o konkrétním produktu?\nOtevřete detail produktu. Najdete tam jeho popis, cenu, dostupné velikosti a případné další informace."
    ),
}

def ensure_default_info_pages():
    """Create the three editable information pages without overwriting existing text."""
    for slug, (title, body) in DEFAULT_INFO_PAGES.items():
        existing = PageContent.query.filter_by(slug=slug).first()
        if existing is None:
            db.session.add(PageContent(slug=slug, title=title, body=body))
    db.session.commit()

def create_app(config_object=Config):
    app = Flask(__name__)
    app.config.from_object(config_object)
    app.config["UPLOAD_FOLDER"] = os.path.join(app.root_path, "static", "uploads")

    if not app.config.get("TEST_MODE", True) and app.config.get("GOOGLE_CLIENT_ID") and app.config.get("GOOGLE_CLIENT_SECRET"):
        try:
            from authlib.integrations.flask_client import OAuth
            oauth = OAuth(app)
            oauth.register(
                name="google",
                client_id=app.config["GOOGLE_CLIENT_ID"],
                client_secret=app.config["GOOGLE_CLIENT_SECRET"],
                server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
                client_kwargs={"scope": "openid email profile"},
            )
            app.extensions["google_oauth_client"] = oauth.google
        except ImportError:
            app.logger.warning("Authlib is not installed; Google sign-in is unavailable.")
            app.extensions["google_oauth_client"] = None
    else:
        app.extensions["google_oauth_client"] = None

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = "login"
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(AdminUser, int(user_id))
        except (TypeError, ValueError):
            return None

    # Register routes in separate modules while preserving existing endpoint names.
    register_public_routes(app)
    register_cart_routes(app)
    register_auth_routes(app)
    register_admin_routes(app)
    register_checkout_routes(app)
    register_customer_auth_routes(app)

    with app.app_context():
        db.create_all()
        migrate_admin_schema()
        migrate_catalog_schema()
        ensure_default_info_pages()

    @app.context_processor
    def inject_csrf_token():
        def csrf_token():
            token = session.get("_csrf_token")
            if not token:
                token = secrets.token_urlsafe(32)
                session["_csrf_token"] = token
            return token
        return {"csrf_token": csrf_token}

    @app.context_processor
    def inject_customer_account():
        # Customer accounts are deliberately unavailable in this test build.
        if app.config.get("TEST_MODE", True):
            session.pop("customer_id", None)
            return {"current_customer": None, "test_mode": True}
        from database.models import CustomerUser
        customer = None
        customer_id = session.get("customer_id")
        if customer_id:
            try:
                customer = db.session.get(CustomerUser, int(customer_id))
                if customer is not None and not customer.is_active:
                    customer = None
                    session.pop("customer_id", None)
            except (TypeError, ValueError):
                session.pop("customer_id", None)
        return {"current_customer": customer, "test_mode": False}

    @app.before_request
    def protect_admin_area():
        endpoint = request.endpoint or ""
        if request.method == "POST" and (endpoint.startswith("admin_") or endpoint in {"login", "logout", "mfa_setup", "customer_register", "customer_login", "customer_logout", "product_review_submit"}):
            expected = session.get("_csrf_token", "")
            supplied = request.form.get("_csrf_token", "")
            if not expected or not supplied or not hmac.compare_digest(expected, supplied):
                abort(400)
        if not endpoint.startswith("admin_"):
            return None
        if not current_user.is_authenticated:
            return redirect(url_for("login", next=request.full_path))
        if not current_user.is_active:
            abort(403)
        if not current_user.totp_enabled:
            return redirect(url_for("mfa_setup"))
        permission_by_endpoint = {
            "admin_products": "products_read",
            "admin_product_new": "products_write",
            "admin_product_edit": "products_write",
            "admin_product_delete": "products_write",
            "admin_product_toggle": "products_write",
            "admin_product_image_delete": "products_write",
            "admin_global_sizes": "settings_write",
            "admin_global_size_delete": "settings_write",
            "admin_extra_buttons": "settings_write",
            "admin_extra_button_delete": "settings_write",
            "admin_page_edit": "content_write",
            "admin_users": "users_manage",
            "admin_activity": "audit_read",
            "admin_user_detail": "users_manage",
            "admin_orders": "orders_read",
            "admin_order_update": "orders_write",
            "admin_user_toggle": "users_manage",
        }
        if endpoint == "admin_index":
            if not any(current_user.can(item) for item in ("products_read", "orders_read", "settings_write", "content_write", "users_manage", "audit_read")):
                abort(403)
            return None
        permission = permission_by_endpoint.get(endpoint)
        if permission is None:
            abort(403)
        if permission and not current_user.can(permission):
            abort(403)
        return None

    @app.after_request
    def record_admin_activity(response):
        endpoint = request.endpoint or ""
        is_admin_change = endpoint.startswith("admin_") and request.method == "POST"
        if not is_admin_change:
            return response
        try:
            actor = current_user if current_user.is_authenticated else None
            labels = {
                    "admin_users": "Vytvoření administrátorského účtu",
                    "admin_user_detail": "Změna role nebo oprávnění účtu",
                    "admin_user_toggle": "Aktivace nebo deaktivace účtu",
                    "admin_product_new": "Vytvoření produktu",
                    "admin_product_edit": "Úprava produktu",
                    "admin_product_delete": "Smazání produktu",
                    "admin_product_toggle": "Aktivace nebo deaktivace produktu",
                    "admin_product_image_delete": "Odstranění fotografie produktu",
                    "admin_order_update": "Změna stavu objednávky",
                    "admin_page_edit": "Úprava obsahu stránky",
                    "admin_global_sizes": "Správa velikostí",
                    "admin_global_size_delete": "Smazání velikosti",
                    "admin_extra_buttons": "Správa extra tlačítek",
                    "admin_extra_button_delete": "Smazání extra tlačítka",
            }
            action = endpoint
            description = labels.get(endpoint, "Změna v administraci")
            target_id = (request.view_args or {}).get("user_id") or (request.view_args or {}).get("product_id") or (request.view_args or {}).get("order_id") or (request.view_args or {}).get("size_id") or (request.view_args or {}).get("button_id")
            if target_id is not None:
                description += f" (ID {target_id})"
            if endpoint == "admin_users":
                target_email = (request.form.get("email") or "").strip().lower()
                if target_email:
                    description += f": {target_email}"
            elif endpoint in {"admin_product_new", "admin_product_edit"}:
                target_name = (request.form.get("name") or "").strip()
                if target_name:
                    description += f": {target_name[:100]}"
            elif endpoint == "admin_order_update":
                new_status = (request.form.get("status") or "").strip()
                if new_status:
                    description += f" – nový stav: {new_status[:80]}"
            record = AdminActivity(
                actor_id=getattr(actor, "id", None),
                actor_email=(actor.login_email if actor else ((request.form.get("email") or "").strip().lower() or "Neznámý uživatel")),
                action=action, description=description, endpoint=endpoint,
                ip_address=(request.remote_addr or "")[:64],
            )
            db.session.add(record)
            db.session.commit()
        except Exception:
            db.session.rollback()
            app.logger.exception("Nepodařilo se uložit záznam do audit logu")
        return response

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=True)
