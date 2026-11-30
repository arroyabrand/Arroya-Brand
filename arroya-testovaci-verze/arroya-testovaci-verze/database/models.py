from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import check_password_hash
import json
from datetime import datetime

db = SQLAlchemy()

# ---------------------------------------------------------
# ADMIN USER
# ---------------------------------------------------------

class AdminUser(UserMixin, db.Model):
    __bind_key__ = "admin"
    __tablename__ = "admin_users"

    id = db.Column(db.Integer, primary_key=True)
    # username remains for compatibility with the original admin database.
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=True, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="staff")
    permissions_json = db.Column(db.Text, nullable=False, default="[]")
    totp_secret = db.Column(db.String(64), nullable=True)
    totp_enabled = db.Column(db.Boolean, nullable=False, default=False)
    is_owner = db.Column(db.Boolean, nullable=False, default=False)
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    @property
    def login_email(self):
        return self.email or self.username

    @property
    def permissions(self):
        try:
            value = json.loads(self.permissions_json or "[]")
            return set(value) if isinstance(value, list) else set()
        except (TypeError, ValueError):
            return set()

    def can(self, permission):
        return bool(self.is_owner or permission in self.permissions)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)



class AdminActivity(db.Model):
    """Append-only audit trail for administrative and authentication events."""
    __bind_key__ = "admin"
    __tablename__ = "admin_activities"
    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, nullable=True, index=True)
    actor_email = db.Column(db.String(255), nullable=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    description = db.Column(db.String(500), nullable=False)
    endpoint = db.Column(db.String(120), nullable=True)
    ip_address = db.Column(db.String(64), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)


# ---------------------------------------------------------
# PRODUCT
# ---------------------------------------------------------

class Product(db.Model):
    __tablename__ = "products"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    price = db.Column(db.Float, nullable=False)
    description = db.Column(db.Text, nullable=True)
    image_path = db.Column(db.String(255), nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default="1")

    sizes = db.relationship("ProductSize", backref="product", cascade="all, delete-orphan")
    extras = db.relationship("ProductExtraField", backref="product", cascade="all, delete-orphan")
    images = db.relationship(
        "ProductImage", backref="product", cascade="all, delete-orphan",
        order_by="(ProductImage.sort_order, ProductImage.id)"
    )
    reviews = db.relationship(
        "ProductReview", backref="product", cascade="all, delete-orphan",
        order_by="ProductReview.created_at.desc()"
    )




# ---------------------------------------------------------
# PRODUCT SIZE
# ---------------------------------------------------------

class ProductSize(db.Model):
    __tablename__ = "product_sizes"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    size_id = db.Column(db.Integer, db.ForeignKey("global_sizes.id"), nullable=False)

    size = db.relationship("GlobalSize")   # ← TOTO PŘIDEJ



# ---------------------------------------------------------
# GLOBAL SIZE
# ---------------------------------------------------------

class GlobalSize(db.Model):
    __tablename__ = "global_sizes"

    id = db.Column(db.Integer, primary_key=True)
    size = db.Column(db.String(50), unique=True, nullable=False)


# ---------------------------------------------------------
# EXTRA BUTTON
# ---------------------------------------------------------

class ExtraButton(db.Model):
    __tablename__ = "extra_buttons"

    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String(120), nullable=False)




# ---------------------------------------------------------
# PRODUCT EXTRA FIELD
# ---------------------------------------------------------

class ProductExtraField(db.Model):
    __tablename__ = "product_extra_fields"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id"), nullable=False)
    button_id = db.Column(db.Integer, db.ForeignKey("extra_buttons.id"), nullable=False)
    content = db.Column(db.Text, nullable=False, default="")
    button = db.relationship("ExtraButton")


# ---------------------------------------------------------
# PRODUCT GALLERY IMAGES
# ---------------------------------------------------------

class ProductImage(db.Model):
    __tablename__ = "product_images"

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    image_path = db.Column(db.String(255), nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)


# ---------------------------------------------------------
# CUSTOMER ACCOUNTS
# ---------------------------------------------------------

class CustomerUser(db.Model):
    __tablename__ = "customer_users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(100), nullable=False)
    last_name = db.Column(db.String(100), nullable=False)
    password_hash = db.Column(db.String(255), nullable=True)
    google_sub = db.Column(db.String(255), unique=True, nullable=True, index=True)
    is_active = db.Column(db.Boolean, nullable=False, default=True, server_default="1")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    @property
    def display_name(self):
        return f"{self.first_name} {self.last_name}".strip()


# ---------------------------------------------------------
# PRODUCT REVIEWS
# ---------------------------------------------------------

class ProductReview(db.Model):
    __tablename__ = "product_reviews"
    __table_args__ = (db.UniqueConstraint("product_id", "customer_id", name="uq_review_product_customer"),)

    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey("products.id", ondelete="CASCADE"), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer_users.id", ondelete="CASCADE"), nullable=False, index=True)
    rating = db.Column(db.Integer, nullable=False)
    content = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    customer = db.relationship("CustomerUser", backref=db.backref("reviews", cascade="all, delete-orphan"))


# ---------------------------------------------------------
# PAGE CONTENT
# ---------------------------------------------------------

class PageContent(db.Model):
    __bind_key__ = "content"
    __tablename__ = "page_content"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(120), unique=True, nullable=False)
    title = db.Column(db.String(255), nullable=False)
    body = db.Column(db.Text, nullable=False)



    # ---------------------------------------------------------
# ORDERS
# ---------------------------------------------------------

class Order(db.Model):
    __bind_key__ = "orders"
    __tablename__ = "orders"

    id = db.Column(db.Integer, primary_key=True)

    customer_name = db.Column(db.String(255))
    email = db.Column(db.String(255))
    phone = db.Column(db.String(50))

    billing_street = db.Column(db.String(255))
    billing_city = db.Column(db.String(255))
    billing_zip = db.Column(db.String(20))
    billing_country = db.Column(db.String(255))

    shipping_method = db.Column(db.String(50))  # PRAHA_OSOBNE / ZASILKOVNA_BALIKOVNA

    pickup_point_name = db.Column(db.String(255))
    pickup_street = db.Column(db.String(255))
    pickup_city = db.Column(db.String(255))
    pickup_zip = db.Column(db.String(20))

    delivery_price = db.Column(db.Integer)
    total_price = db.Column(db.Integer)

    status = db.Column(db.String(50), default="ČEKÁ NA PLATBU")
    tracking_code = db.Column(db.String(255))

    created_at = db.Column(db.DateTime, server_default=db.func.now())

    items = db.relationship("OrderItem", backref="order", cascade="all, delete-orphan")


class OrderItem(db.Model):
    __bind_key__ = "orders"
    __tablename__ = "order_items"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.Integer, db.ForeignKey("orders.id"))
    product_name = db.Column(db.String(255))
    size = db.Column(db.String(50))
    quantity = db.Column(db.Integer)
    price = db.Column(db.Integer)
