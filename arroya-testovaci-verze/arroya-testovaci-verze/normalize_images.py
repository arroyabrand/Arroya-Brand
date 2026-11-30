# normalize_images.py
import os
from app import app, db
from models import Product

def normalize_image_paths(dry_run=False):
    """
    Projde všechny produkty a normalizuje product.image_path:
      - externí URL (http/https) nechá beze změny
      - pokud obsahuje 'static/' nebo cestu, extrahuje jen jméno souboru
      - pokud je absolutní cesta, vezme basename
    Pokud dry_run=True, nic necommitne, pouze vypíše změny.
    """
    with app.app_context():
        products = Product.query.all()
        changed = 0
        for p in products:
            original = (p.image_path or "").strip()
            if not original:
                continue

            # externí URL necháme
            if original.startswith("http://") or original.startswith("https://"):
                continue

            # pokud je to relativní cesta obsahující 'static/' nebo 'uploads/' nebo obsahuje lomítko, vezmeme basename
            if "static/" in original or "/" in original or "\\" in original or os.path.isabs(original):
                filename = os.path.basename(original)
                # pokud basename je prázdné nebo stejné jako původní, nic nedělej
                if filename and filename != original:
                    print(f"[CHANGE] Product id={p.id} name='{p.name}': '{original}' -> '{filename}'")
                    p.image_path = filename
                    changed += 1
            # jinak už je to pravděpodobně jen jméno souboru — necháme
        if changed:
            if dry_run:
                print(f"Dry run: {changed} záznamů by bylo normalizováno (commit vypnut).")
            else:
                db.session.commit()
                print(f"Hotovo: normalizováno {changed} záznamů.")
        else:
            print("Hotovo: žádné změny nebyly potřeba.")

if __name__ == "__main__":
    # Doporučení: před spuštěním udělej zálohu DB (kopie souboru .db)
    print("Spouštím normalizaci image_path v DB...")
    normalize_image_paths(dry_run=False)
