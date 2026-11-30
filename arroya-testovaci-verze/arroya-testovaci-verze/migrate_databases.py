"""One-time, non-destructive split of the legacy main.db database.

Run from the project directory: python migrate_databases.py
The original instance/main.db is never modified or deleted.
"""
from pathlib import Path
import shutil
import sqlite3
import sys

INSTANCE = Path(__file__).resolve().parent / "instance"
LEGACY = INSTANCE / "main.db"
CATALOG = INSTANCE / "catalog.db"
CONTENT = INSTANCE / "content.db"

if not LEGACY.exists():
    raise SystemExit(f"Chybí zdrojová databáze: {LEGACY}")
if CATALOG.exists() or CONTENT.exists():
    raise SystemExit("Cílová databáze už existuje. Migrace se zastavila, aby nic nepřepsala.")

INSTANCE.mkdir(parents=True, exist_ok=True)

# Copy the source file byte-for-byte first; all changes happen only in the copies.
shutil.copy2(LEGACY, CATALOG)
shutil.copy2(LEGACY, CONTENT)

try:
    with sqlite3.connect(CATALOG) as con:
        con.execute("PRAGMA foreign_keys=OFF")
        con.execute("DROP TABLE IF EXISTS page_content")
        con.commit()
        result = con.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise RuntimeError(f"Kontrola catalog.db selhala: {result}")

    with sqlite3.connect(CONTENT) as con:
        con.execute("PRAGMA foreign_keys=OFF")
        # Content DB keeps only the page-content table; other catalog tables
        # are removed from this copy, not from the legacy source.
        for table in ("product_extra_fields", "product_sizes", "products", "global_sizes", "extra_buttons"):
            con.execute(f'DROP TABLE IF EXISTS "{table}"')
        con.commit()
        result = con.execute("PRAGMA integrity_check").fetchone()[0]
        if result != "ok":
            raise RuntimeError(f"Kontrola content.db selhala: {result}")

except Exception:
    # Keep the original untouched and remove only incomplete target copies.
    CATALOG.unlink(missing_ok=True)
    CONTENT.unlink(missing_ok=True)
    raise

print("Migrace dokončena. Původní main.db zůstal zachován.")
for path in (CATALOG, CONTENT):
    with sqlite3.connect(path) as con:
        tables = con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name").fetchall()
        print(f"{path.name}: {[row[0] for row in tables]}")
