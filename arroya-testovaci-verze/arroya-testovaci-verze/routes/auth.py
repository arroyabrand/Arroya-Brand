"""Email/password and authenticator-app MFA routes for admin accounts."""
from urllib.parse import urlparse
import pyotp
from flask import render_template, redirect, url_for, request, flash, session
from flask_login import login_user, logout_user, current_user, login_required
from werkzeug.security import generate_password_hash
from database.models import db, AdminUser, AdminActivity
from services.admin_security import normalize_permissions


def _audit_auth(actor, action, description):
    try:
        db.session.add(AdminActivity(
            actor_id=(actor.id if actor else None),
            actor_email=(actor.login_email if actor else "Neznámý uživatel"),
            action=action, description=description,
            endpoint="login" if action.startswith("login") else action,
            ip_address=(request.remote_addr or "")[:64],
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()


def _safe_next(value):
    if not value:
        return None
    parsed = urlparse(value)
    if parsed.scheme or parsed.netloc or not value.startswith("/") or value.startswith("//"):
        return None
    return value


def login():
    if current_user.is_authenticated:
        if not current_user.totp_enabled:
            return redirect(url_for("mfa_setup"))
        return redirect(url_for("admin_index"))
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        otp = (request.form.get("otp") or "").strip().replace(" ", "")
        user = AdminUser.query.filter(db.func.lower(AdminUser.email) == email).first()
        if user is None:
            user = AdminUser.query.filter(db.func.lower(AdminUser.username) == email).first()
        if user and user.is_active and user.check_password(password):
            if user.totp_enabled:
                if not user.totp_secret or not pyotp.TOTP(user.totp_secret).verify(otp, valid_window=1):
                    _audit_auth(user, "login_failed", "Neúspěšný pokus o přihlášení – neplatný MFA kód")
                    flash("Zadej platný ověřovací kód z autentizační aplikace.")
                    return render_template("login.html")
            login_user(user, remember=False, fresh=True)
            _audit_auth(user, "login_success", "Úspěšné přihlášení do administrace")
            session.permanent = True
            if not user.totp_enabled:
                return redirect(url_for("mfa_setup"))
            return redirect(_safe_next(request.args.get("next")) or url_for("admin_index"))
        _audit_auth(user, "login_failed", "Neúspěšný pokus o přihlášení")
        flash("Neplatný e-mail nebo heslo.")
    return render_template("login.html")


def mfa_setup():
    if not current_user.is_authenticated:
        return redirect(url_for("login"))
    if current_user.totp_enabled:
        return redirect(url_for("admin_index"))
    secret = session.get("pending_totp_secret")
    if not secret:
        secret = pyotp.random_base32()
        session["pending_totp_secret"] = secret
    uri = pyotp.TOTP(secret).provisioning_uri(name=current_user.login_email, issuer_name="Arroya e-shop")
    if request.method == "POST":
        code = (request.form.get("otp") or "").strip().replace(" ", "")
        if pyotp.TOTP(secret).verify(code, valid_window=1):
            current_user.totp_secret = secret
            current_user.totp_enabled = True
            db.session.commit()
            _audit_auth(current_user, "mfa_setup", "Dokončeno nastavení dvoufázového ověření")
            session.pop("pending_totp_secret", None)
            flash("Dvoufázové ověření bylo zapnuto.")
            return redirect(url_for("admin_index"))
        flash("Kód nesouhlasí. Zkus to znovu.")
    return render_template("mfa_setup.html", secret=secret, provisioning_uri=uri)


def logout():
    actor = current_user.login_email if current_user.is_authenticated else "Neznámý uživatel"
    _audit_auth(current_user if current_user.is_authenticated else None,
                "logout", "Odhlášení z administrace")
    logout_user()
    session.clear()
    return redirect(url_for("login"))


def register_routes(app):
    app.add_url_rule('/login', endpoint="login", view_func=login, methods=['GET', 'POST'])
    app.add_url_rule('/logout', endpoint="logout", view_func=logout, methods=['POST'])
    app.add_url_rule('/admin/security/setup', endpoint="mfa_setup", view_func=mfa_setup, methods=['GET', 'POST'])
