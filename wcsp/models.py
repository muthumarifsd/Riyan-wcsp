"""SQLAlchemy models and reusable data helpers."""

from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class User(db.Model):
    """System user with role-based authorization."""

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


class Customer(db.Model):
    """Customer master record."""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, index=True)
    phone = db.Column(db.String(20), nullable=False)
    address = db.Column(db.Text, nullable=False)
    customer_type = db.Column(db.String(30), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    payments = db.relationship("Payment", backref="customer", cascade="all, delete-orphan")
    deliveries = db.relationship("Delivery", backref="customer", cascade="all, delete-orphan")
    orders = db.relationship("Order", backref="customer", cascade="all, delete-orphan")


class Product(db.Model):
    """Water product catalog item."""

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    price = db.Column(db.Numeric(10, 2), nullable=False)
    stock = db.Column(db.Integer, nullable=False, default=0)
    manufacturing_date = db.Column(db.Date, nullable=False)
    description = db.Column(db.Text, nullable=False)
    water_quality = db.Column(db.String(120), nullable=False)
    availability = db.Column(db.String(30), nullable=False, default="Available")
    image = db.Column(db.String(120), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Order(db.Model):
    """Customer order used for dashboard and reporting."""

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey("product.id"), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    total_amount = db.Column(db.Numeric(10, 2), nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Pending")
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    product = db.relationship("Product")


class Payment(db.Model):
    """Payment transaction linked to a customer."""

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    number_of_cans = db.Column(db.Integer, nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    method = db.Column(db.String(40), nullable=False)
    payment_date = db.Column(db.Date, nullable=False, index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Delivery(db.Model):
    """Delivery assignment and status workflow."""

    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customer.id"), nullable=False)
    number_of_cans = db.Column(db.Integer, nullable=False)
    delivery_boy = db.Column(db.String(120), nullable=False)
    delivery_time = db.Column(db.DateTime, nullable=False, index=True)
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


def seed_defaults():
    """Create default roles, products, and starter operational data."""

    users = [
        ("admin", "admin123", "Admin", "System Administrator"),
        ("staff", "staff123", "Staff", "Front Office Staff"),
        ("delivery", "delivery123", "Delivery", "Delivery Executive"),
    ]
    for username, password, role, full_name in users:
        if not User.query.filter_by(username=username).first():
            user = User(username=username, role=role, full_name=full_name)
            user.set_password(password)
            db.session.add(user)

    products = [
        ("1 Litre Bottle", 15, 420, "2026-06-01", "Pure drinking water bottle for events and daily use.", "RO + UV purified", "product-1l.svg"),
        ("2 Litre Bottle", 25, 260, "2026-06-02", "Family-size bottle with tamper-proof seal.", "Mineral balanced", "product-2l.svg"),
        ("5 Litre Can", 80, 140, "2026-06-03", "Compact can for homes and offices.", "TDS controlled", "product-5l.svg"),
        ("20 Litre Water Can", 40, 520, "2026-06-04", "Reusable bulk water can for regular supply routes.", "Triple filtered", "product-20l.svg"),
    ]
    for name, price, stock, mfg, description, quality, image in products:
        if not Product.query.filter_by(name=name).first():
            db.session.add(
                Product(
                    name=name,
                    price=price,
                    stock=stock,
                    manufacturing_date=datetime.strptime(mfg, "%Y-%m-%d").date(),
                    description=description,
                    water_quality=quality,
                    image=image,
                    availability="Available" if stock else "Unavailable",
                )
            )

    db.session.flush()
    if not Customer.query.first():
        customers = [
            Customer(name="Green Leaf Hotel", phone="9876543210", address="MG Road, Bengaluru", customer_type="Hotel"),
            Customer(name="TechNest Office", phone="9876501234", address="Whitefield, Bengaluru", customer_type="Office"),
            Customer(name="Ananya Home", phone="9988776655", address="Indiranagar, Bengaluru", customer_type="Home"),
        ]
        db.session.add_all(customers)
        db.session.flush()
        product = Product.query.filter_by(name="20 Litre Water Can").first()
        for idx, customer in enumerate(customers, start=1):
            db.session.add(Order(customer_id=customer.id, product_id=product.id, quantity=idx * 2, total_amount=idx * 80, status="Completed"))
            db.session.add(Payment(customer_id=customer.id, number_of_cans=idx * 2, amount=idx * 80, method="Cash", payment_date=datetime.utcnow().date()))
            db.session.add(Delivery(customer_id=customer.id, number_of_cans=idx * 2, delivery_boy="Ravi Kumar", delivery_time=datetime.utcnow(), status="Delivered" if idx < 3 else "Pending"))

    db.session.commit()
