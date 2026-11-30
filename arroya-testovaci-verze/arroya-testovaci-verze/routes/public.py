"""Public routes for the Arroya shop."""
from flask import render_template, url_for, session
from sqlalchemy import func

from database.models import (
    db, Product, ProductExtraField, ProductReview, PageContent, ProductSize,
)
from services.products import list_products


def _image_url(path):
    if not path:
        return None
    if path.startswith(("http://", "https://")):
        return path
    return url_for("static", filename="uploads/" + path)


def _gallery_for(product):
    paths = []
    if product.image_path:
        paths.append(product.image_path)
    paths.extend(image.image_path for image in product.images if image.image_path)
    # Keep order while avoiding accidental duplicate paths.
    unique_paths = list(dict.fromkeys(paths))
    return [_image_url(path) for path in unique_paths]


def _rating_stats(product_ids):
    if not product_ids:
        return {}
    rows = (db.session.query(
        ProductReview.product_id,
        func.avg(ProductReview.rating),
        func.count(ProductReview.id),
    ).filter(ProductReview.product_id.in_(product_ids))
      .group_by(ProductReview.product_id).all())
    return {product_id: {"average": float(average), "count": int(count)}
            for product_id, average, count in rows}


def index():
    products = list_products(active_only=True)
    gallery_images = {product.id: _gallery_for(product) for product in products}
    rating_stats = {}  # Reviews are disabled in test mode.
    return render_template(
        "index.html", products=products,
        gallery_images=gallery_images, rating_stats=rating_stats,
    )


def product_detail(product_id):
    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()
    sizes = ProductSize.query.filter_by(product_id=product.id).all()
    extras = ProductExtraField.query.filter_by(product_id=product.id).all()
    reviews = []
    rating = {"average": 0, "count": 0}
    my_review = None
    return render_template(
        "product_detail.html", product=product, sizes=sizes, extras=extras,
        gallery_images=_gallery_for(product), reviews=reviews, rating=rating,
        my_review=my_review,
    )


def about():
    page = PageContent.query.filter_by(slug="about").first_or_404()
    return render_template("about.html", page=page)


def contact():
    page = PageContent.query.filter_by(slug="contact").first_or_404()
    return render_template("contact.html", page=page)


def faq():
    page = PageContent.query.filter_by(slug="faq").first_or_404()
    return render_template("faq.html", page=page)


def register_routes(app):
    app.add_url_rule("/", endpoint="index", view_func=index, methods=["GET"])
    app.add_url_rule("/product/<int:product_id>", endpoint="product_detail", view_func=product_detail, methods=["GET"])
    app.add_url_rule("/about", endpoint="about", view_func=about, methods=["GET"])
    app.add_url_rule("/contact", endpoint="contact", view_func=contact, methods=["GET"])
    app.add_url_rule("/faq", endpoint="faq", view_func=faq, methods=["GET"])
