"""Safe, additive migrations for the catalogue database."""
from database.models import db


def migrate_catalog_schema():
    """Add columns required by newer catalogue features without replacing data."""
    engine = db.engines[None]
    with engine.begin() as connection:
        product_columns = {
            row[1]
            for row in connection.exec_driver_sql("PRAGMA table_info(products)").fetchall()
        }
        if "is_active" not in product_columns:
            connection.exec_driver_sql(
                'ALTER TABLE products ADD COLUMN is_active BOOLEAN NOT NULL DEFAULT 1'
            )
        # Tables for customer accounts, gallery images and reviews are created by db.create_all().
