"""Read-only health check for the Arroya SQLite databases.

Run from the project directory with: python verify_databases.py
This script never changes or creates database records.
"""
from pathlib import Path
import sqlite3
import sys

INSTANCE = Path(__file__).resolve().parent / "instance"
EXPECTED = {
    "catalog.db": {"products", "product_sizes", "global_sizes", "extra_buttons", "product_extra_fields"},
    "content.db": {"page_content"},
    "admin.db": {"admin_users"},
    "orders.db": {"orders", "order_items"},
}


def inspect_database(filename: str, expected_tables: set[str]) -> bool:
    path = INSTANCE / filename
    if not path.is_file():
        print(f"CHYBA  {filename}: soubor neexistuje")
        return False

    try:
        with sqlite3.connect(f"file:{path.as_posix()}?mode=ro", uri=True) as connection:
            integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'"
                )
            }
            foreign_key_errors = connection.execute("PRAGMA foreign_key_check").fetchall()
            missing = expected_tables - tables
            unexpected = tables - expected_tables
            counts = {
                table: connection.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                for table in sorted(tables)
            }
    except sqlite3.Error as error:
        print(f"CHYBA  {filename}: {error}")
        return False

    ok = integrity == "ok" and not missing and not foreign_key_errors
    print(f"{'OK    ' if ok else 'CHYBA '} {filename}")
    print(f"       integrita: {integrity}")
    print(f"       tabulky: {', '.join(sorted(tables)) or '(žádné)'}")
    print(f"       záznamy: {counts}")
    if missing:
        print(f"       chybějící tabulky: {', '.join(sorted(missing))}")
    if unexpected:
        print(f"       další tabulky: {', '.join(sorted(unexpected))}")
    if foreign_key_errors:
        print(f"       porušené vazby: {foreign_key_errors}")
    return ok


def main() -> int:
    print("Kontrola databází Arroya (pouze pro čtení)\n")
    results = [inspect_database(name, tables) for name, tables in EXPECTED.items()]
    print("\nVýsledek:", "VŠE V POŘÁDKU" if all(results) else "BYLY NALEZENY PROBLÉMY")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
