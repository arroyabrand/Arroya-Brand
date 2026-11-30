"""Admin account schema migration and permission helpers."""
import json
from functools import wraps
from flask import abort
from flask_login import current_user, login_required
from database.models import db

ADMIN_COLUMNS = {
    "email": "VARCHAR(255)",
    "role": "VARCHAR(30) NOT NULL DEFAULT 'staff'",
    "permissions_json": "TEXT NOT NULL DEFAULT '[]'",
    "totp_secret": "VARCHAR(64)",
    "totp_enabled": "BOOLEAN NOT NULL DEFAULT 0",
    "is_owner": "BOOLEAN NOT NULL DEFAULT 0",
    "is_active": "BOOLEAN NOT NULL DEFAULT 1",
    "created_at": "DATETIME",
}


def migrate_admin_schema():
    """Add new account columns without deleting existing admin records."""
    engine = db.engines["admin"]
    with engine.begin() as connection:
        columns = {row[1] for row in connection.exec_driver_sql("PRAGMA table_info(admin_users)").fetchall()}
        for name, sql_type in ADMIN_COLUMNS.items():
            if name not in columns:
                connection.exec_driver_sql(f'ALTER TABLE admin_users ADD COLUMN "{name}" {sql_type}')
        connection.exec_driver_sql(
            "CREATE UNIQUE INDEX IF NOT EXISTS uq_admin_users_email ON admin_users(email) WHERE email IS NOT NULL"
        )
        # Legacy accounts can still sign in using their username/email, then must enroll MFA.
        connection.exec_driver_sql(
            "UPDATE admin_users SET email = username WHERE email IS NULL AND instr(username, '@') > 0"
        )
        # Preserve the existing owner account while assigning the new explicit role names.
        connection.exec_driver_sql("UPDATE admin_users SET role = 'web_owner' WHERE is_owner = 1")
        connection.exec_driver_sql("UPDATE admin_users SET role = 'manager' WHERE role = 'staff' AND is_owner = 0")


def require_permission(permission):
    def decorator(view):
        @wraps(view)
        @login_required
        def wrapped(*args, **kwargs):
            if not current_user.is_active or not current_user.can(permission):
                abort(403)
            return view(*args, **kwargs)
        return wrapped
    return decorator


PERMISSION_LABELS = {
    "products_read": "Zobrazovat produkty",
    "products_write": "Přidávat a upravovat produkty",
    "orders_read": "Zobrazovat objednávky",
    "orders_write": "Měnit objednávky",
    "content_write": "Upravovat obsah stránek",
    "settings_write": "Spravovat velikosti a doplňky",
    "users_manage": "Spravovat uživatele a jejich oprávnění",
    "audit_read": "Zobrazovat historii aktivit",
}

ROLE_LABELS = {
    "web_owner": "Vlastník webu",
    "business_owner": "Vlastník firmy",
    "manager": "Správce",
}

BUSINESS_OWNER_PERMISSIONS = {
    "products_read", "products_write", "orders_read", "orders_write",
    "content_write", "settings_write",
}

def normalize_permissions(values):
    selected = set(values) & set(PERMISSION_LABELS)
    if "products_write" in selected:
        selected.add("products_read")
    if "orders_write" in selected:
        selected.add("orders_read")
    return sorted(selected)
