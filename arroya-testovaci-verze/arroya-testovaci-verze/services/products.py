"""Database operations for catalogue products."""
from database.models import db, Product, ProductSize, ProductExtraField, GlobalSize, ExtraButton


def list_products(*, active_only=False):
    query = Product.query
    if active_only:
        query = query.filter_by(is_active=True)
    return query.order_by(Product.id.desc()).all()


def get_product(product_id):
    return db.session.get(Product, product_id)


def get_product_or_404(product_id):
    return Product.query.get_or_404(product_id)


def product_form_options(product=None):
    copy_sources = {}
    for button in ExtraButton.query.order_by(ExtraButton.id.asc()).all():
        query = (ProductExtraField.query
                 .join(Product, Product.id == ProductExtraField.product_id)
                 .filter(ProductExtraField.button_id == button.id))
        if product:
            query = query.filter(Product.id != product.id)
        copy_sources[button.id] = [
            {"product_name": source_product.name, "product_id": source_product.id,
             "content": extra.content or ""}
            for extra, source_product in query.order_by(Product.name.asc()).all()
        ]
    return {
        "global_sizes": GlobalSize.query.order_by(GlobalSize.id.asc()).all(),
        "current_sizes": {item.size_id for item in product.sizes} if product else set(),
        "extra_buttons": ExtraButton.query.order_by(ExtraButton.id.asc()).all(),
        "current_extra_buttons": {item.button_id for item in product.extras} if product else set(),
        "extra_contents": {item.button_id: item.content for item in product.extras} if product else {},
        "extra_copy_sources": copy_sources,
    }


def _replace_options(product, form):
    ProductSize.query.filter_by(product_id=product.id).delete(synchronize_session=False)
    ProductExtraField.query.filter_by(product_id=product.id).delete(synchronize_session=False)

    valid_size_ids = {row.id for row in GlobalSize.query.all()}
    for raw_id in form.getlist("sizes"):
        try:
            size_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        if size_id in valid_size_ids:
            db.session.add(ProductSize(product_id=product.id, size_id=size_id))

    valid_button_ids = {row.id for row in ExtraButton.query.all()}
    for raw_id in form.getlist("extra_buttons"):
        try:
            button_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        content = (form.get(f"extra_content_{button_id}") or "").strip()
        if button_id in valid_button_ids:
            db.session.add(ProductExtraField(product_id=product.id, button_id=button_id, content=content))


def create_product(*, name, price, description, image_path, form):
    product = Product(name=name, price=price, description=description, image_path=image_path)
    try:
        db.session.add(product)
        db.session.flush()
        _replace_options(product, form)
        db.session.commit()
        return product
    except Exception:
        db.session.rollback()
        raise


def update_product(product, *, name, price, description, image_path, form):
    try:
        product.name = name
        product.price = price
        product.description = description
        product.image_path = image_path
        _replace_options(product, form)
        db.session.commit()
        return product
    except Exception:
        db.session.rollback()
        raise


def delete_product(product):
    try:
        ProductExtraField.query.filter_by(product_id=product.id).delete(synchronize_session=False)
        ProductSize.query.filter_by(product_id=product.id).delete(synchronize_session=False)
        db.session.delete(product)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
