"""One-time interactive bootstrap for the first Arroya owner account.

Run: python create_owner.py
The script never writes a default password or exposes credentials in source code.
"""
import getpass
import re
import sys
import pyotp
from werkzeug.security import generate_password_hash
from app import app
from database.models import db, AdminUser
from services.admin_security import migrate_admin_schema


def main():
    with app.app_context():
        db.create_all()
        migrate_admin_schema()
        if AdminUser.query.filter_by(is_owner=True).first():
            print("Hlavní účet Owner už existuje. Další bootstrap není povolen.")
            return 1

        email = input("E-mail hlavního vlastníka: ").strip().lower()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
            print("Neplatná e-mailová adresa.")
            return 1
        if AdminUser.query.filter(db.func.lower(AdminUser.email) == email).first():
            print("Tento e-mail už má administrátorský účet.")
            return 1

        password = getpass.getpass("Silné heslo (min. 14 znaků): ")
        confirm = getpass.getpass("Zopakuj heslo: ")
        if len(password) < 14 or password != confirm:
            print("Hesla nesouhlasí nebo nemají alespoň 14 znaků.")
            return 1

        secret = pyotp.random_base32()
        totp = pyotp.TOTP(secret)
        print("\nPřidej si účet do Google Authenticatoru ručně:")
        print("Tajný klíč:", secret)
        print("Název účtu:", email)
        print("Vydavatel: Arroya e-shop")
        code = input("Zadej aktuální šestimístný kód z aplikace: ").strip()
        if not totp.verify(code, valid_window=1):
            print("Kód není platný. Účet nebyl vytvořen.")
            return 1

        owner = AdminUser(
            username=email,
            email=email,
            password_hash=generate_password_hash(password),
            role="web_owner",
            permissions_json='[]',
            totp_secret=secret,
            totp_enabled=True,
            is_owner=True,
            is_active=True,
        )
        db.session.add(owner)
        db.session.commit()
        print("\nHlavní účet Vlastník webu byl vytvořen.")
        print("Přihlas se na /login e-mailem, heslem a kódem z Authenticatoru.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
