"""Flask application entry point and controller routes."""

from datetime import datetime, date, timedelta
from functools import wraps
from io import BytesIO, StringIO
import csv


from flask import Flask, abort, current_app, flash, redirect, render_template, request, session, url_for, send_file, make_response
from flask_session import Session
import psycopg2
from psycopg2 import sql
from sqlalchemy import extract, func, or_
from sqlalchemy.exc import OperationalError, SQLAlchemyError
from sqlalchemy.engine.url import make_url
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Flowable, SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.styles import ParagraphStyle

from config import Config
from models import Customer, Delivery, Order, Payment, Product, User, db, seed_defaults
from reportlab.lib.pagesizes import A4
## pdf slip

from reportlab.lib.units import mm
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, Spacer, Table, SimpleDocTemplate
from flask import send_file
from io import BytesIO
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

pdfmetrics.registerFont(
    TTFont(
        "Arial",
        r"C:\Windows\Fonts\arial.ttf"
    )
)

def table_style():
    return TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f766e")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [
            colors.white,
            colors.HexColor("#f8fafc")
        ]),
        ("VALIGN", (0, 0), (-1, -1), "TOP")
    ])
"""from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm

RECEIPT_WIDTH = 80 * mm
RECEIPT_HEIGHT = 250 * mm

class ReceiptLogo(Flowable):
  #  Small printable logo mark for receipt PDFs.

    def __init__(self, size=24):
        super().__init__()
        self.width = size
        self.height = size

    def draw(self):
        self.canv.setFillColor(colors.HexColor("#0f766e"))
        self.canv.circle(self.width / 2, self.height / 2, self.width / 2, stroke=0, fill=1)
        self.canv.setFillColor(colors.white)
        path = self.canv.beginPath()
        path.moveTo(self.width / 2, self.height * 0.82)
        path.curveTo(self.width * 0.25, self.height * 0.52, self.width * 0.28, self.height * 0.2, self.width / 2, self.height * 0.14)
        path.curveTo(self.width * 0.72, self.height * 0.2, self.width * 0.75, self.height * 0.52, self.width / 2, self.height * 0.82)
        self.canv.drawPath(path, stroke=0, fill=1) """


def create_app():
    """Create and configure the Flask app."""

    app = Flask(__name__)
    app.config.from_object(Config)
    initialize_database(app)
    Session(app)

    with app.app_context():
        try:
            db.create_all()
            seed_defaults()
        except (OperationalError, SQLAlchemyError, psycopg2.Error, OSError) as exc:
            raise SystemExit(database_startup_message(app.config["SQLALCHEMY_DATABASE_URI"], exc)) from None

    register_template_helpers(app)
    
    register_routes(app)
    return app


def initialize_database(app):
    """Validate and initialize SQLAlchemy with actionable startup errors."""

    database_url = app.config.get("SQLALCHEMY_DATABASE_URI")
    try:
        url = make_url(database_url)
        if not url.drivername.startswith("postgresql"):
            raise ValueError(f"Expected a PostgreSQL URI, got driver '{url.drivername}'.")
        if not url.database:
            raise ValueError("SQLALCHEMY_DATABASE_URI is missing the database name.")

        print(f"Using database: {url.render_as_string(hide_password=True)}")
        ensure_postgres_database(database_url)
        db.init_app(app)
    except (ImportError, ModuleNotFoundError) as exc:
        raise SystemExit(database_startup_message(database_url, exc)) from None
    except (ValueError, psycopg2.Error, SQLAlchemyError, OSError) as exc:
        raise SystemExit(database_startup_message(database_url, exc)) from None


def database_startup_message(database_url, exc):
    """Return a concise database setup diagnostic for startup failures."""

    try:
        rendered_url = make_url(database_url).render_as_string(hide_password=True)
    except Exception:
        rendered_url = str(database_url)

    return (
        "\nDatabase initialization failed.\n\n"
        f"Configured SQLALCHEMY_DATABASE_URI: {rendered_url}\n\n"
        "Check these settings in D:\\wcsp\\.env:\n\n"
        "DB_USER=postgres\n"
        "DB_PASSWORD=your_actual_postgres_password\n"
        "DB_HOST=localhost\n"
        "DB_PORT=5432\n"
        "DB_NAME=water_can_management\n\n"
        "If the PostgreSQL driver installation is corrupted, run:\n\n"
        "python -m pip uninstall -y psycopg psycopg2 psycopg2-binary\n"
        "python -m pip install --upgrade pip\n"
        "python -m pip install --force-reinstall psycopg2-binary Flask-SQLAlchemy SQLAlchemy\n\n"
        f"Original error: {exc}\n"
    )


def ensure_postgres_database(database_url):
    """Create the configured PostgreSQL database when it does not exist."""

    url = make_url(database_url)
    if not url.drivername.startswith("postgresql"):
        return

    database_name = url.database
    admin_database = "postgres"
    connection = None
    try:
        connection = psycopg2.connect(
            dbname=admin_database,
            user=url.username,
            password=url.password,
            host=url.host or "localhost",
            port=url.port or 5432,
            connect_timeout=app_connect_timeout(),
        )
        connection.autocommit = True
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1 FROM pg_database WHERE datname = %s", (database_name,))
            exists = cursor.fetchone()
            if not exists:
                cursor.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(database_name)))
                print(f'Created PostgreSQL database "{database_name}".')
    except psycopg2.Error as exc:
        raise
    finally:
        if connection is not None:
            connection.close()


def app_connect_timeout():
    """Return the PostgreSQL connect timeout used before Flask owns the app."""

    return Config.SQLALCHEMY_ENGINE_OPTIONS["connect_args"]["connect_timeout"]


def login_required(roles=None):
    """Protect views with optional role checks."""

    roles = roles or []

    def decorator(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user_id" not in session:
                flash("Please login to continue.", "warning")
                return redirect(url_for("login"))
            if roles and session.get("role") not in roles:
                abort(403)
            return view(*args, **kwargs)

        return wrapped

    return decorator


def register_template_helpers(app):
    """Register small helpers used by templates."""

    @app.context_processor
    def inject_globals():
        return {"company_name": app.config["COMPANY_NAME"], "current_year": datetime.utcnow().year}

    @app.template_filter("money")
    def money(value):
        return f"\u20b9{float(value or 0):,.2f}"


def dashboard_metrics():
    """Build metrics and chart-ready data for the dashboard."""

    today = date.today()
    month_labels = []
    revenue_values = []
    for month in range(1, 13):
        month_labels.append(date(today.year, month, 1).strftime("%b"))
        revenue = db.session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(
            extract("year", Payment.payment_date) == today.year,
            extract("month", Payment.payment_date) == month,
        ).scalar()
        revenue_values.append(float(revenue))

    status_counts = dict(db.session.query(Delivery.status, func.count(Delivery.id)).group_by(Delivery.status).all())
    payment_counts = dict(db.session.query(Payment.method, func.count(Payment.id)).group_by(Payment.method).all())
    order_counts = dict(db.session.query(Order.status, func.count(Order.id)).group_by(Order.status).all())

    return {
        "total_customers": Customer.query.count(),
        "total_orders": Order.query.count(),
        "total_products": Product.query.count(),
        "total_payments": Payment.query.count(),
        "total_deliveries": Delivery.query.count(),
        "today_income": db.session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.payment_date == today).scalar(),
        "today_deliveries": Delivery.query.filter(func.date(Delivery.delivery_time) == today).count(),
        "pending_deliveries": Delivery.query.filter(Delivery.status.in_(["Pending", "Out For Delivery"])).count(),
        "completed_deliveries": Delivery.query.filter_by(status="Delivered").count(),
        "recent_orders": Order.query.order_by(Order.created_at.desc()).limit(8).all(),
        "recent_payments": Payment.query.order_by(Payment.created_at.desc()).limit(8).all(),
        "recent_deliveries": Delivery.query.order_by(Delivery.delivery_time.desc()).limit(8).all(),
        "recent_customers": Customer.query.order_by(Customer.created_at.desc()).limit(8).all(),
        "today_customers": Customer.query.filter(func.date(Customer.created_at) == today).count(),
        "today_payments": Payment.query.filter(Payment.payment_date == today).count(),
        "daily_collection": db.session.query(func.coalesce(func.sum(Payment.amount), 0)).filter(Payment.payment_date == today).scalar(),
        "monthly_revenue": {"labels": month_labels, "values": revenue_values},
        "summary_stats": {
            "Customers": Customer.query.count(),
            "Orders": Order.query.count(),
            "Payments": Payment.query.count(),
            "Products": Product.query.count(),
            "Deliveries": Delivery.query.count(),
        },
        "delivery_stats": status_counts,
        "payment_stats": payment_counts,
        "order_stats": order_counts,
    }


def report_range(kind, start_arg=None, end_arg=None):
    """Return start and end dates for report filters."""

    today = date.today()
    if kind == "custom" and start_arg and end_arg:
        try:
            return date.fromisoformat(start_arg), date.fromisoformat(end_arg)
        except ValueError:
            return today, today
    if kind == "weekly":
        return today - timedelta(days=6), today
    if kind == "monthly":
        return today.replace(day=1), today
    if kind == "yearly":
        return today.replace(month=1, day=1), today
    return today, today

"""
def register_routes(app):
   
    @app.route("/", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = User.query.filter_by(username=request.form.get("username", "").strip()).first()
            if user and user.check_password(request.form.get("password", "")):
                if user.role not in ["Admin", "Staff"]:
                    flash("Access is limited to Admin and Staff users.", "danger")
                    return redirect(url_for("login"))
                if request.form.get("login_role") != user.role:
                    flash("Selected role does not match this account.", "danger")
                    return redirect(url_for("login"))
                session.clear()
                session["user_id"] = user.id
                session["username"] = user.username
                session["role"] = user.role
                session.permanent = bool(request.form.get("remember"))
                flash(f"Welcome back, {user.full_name}.", "success")
                return redirect(url_for("dashboard"))
            flash("Invalid username or password.", "danger")
     #return render_template("auth/login.html")
    return render_template(
    "auth/login.html",
    body_class="login-body"   
)
"""
def register_routes(app):

    @app.route("/", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            user = User.query.filter_by(
                username=request.form.get("username", "").strip()
            ).first()

            if user and user.check_password(request.form.get("password", "")):
                if user.role not in ["Admin", "Staff"]:
                    flash("Access is limited to Admin and Staff users.", "danger")
                    return redirect(url_for("login"))

                if request.form.get("login_role") != user.role:
                    flash("Selected role does not match this account.", "danger")
                    return redirect(url_for("login"))

                session.clear()
                session["user_id"] = user.id
                session["username"] = user.username
                session["role"] = user.role
                session.permanent = bool(request.form.get("remember"))

                flash(f"Welcome back, {user.full_name}.", "success")
                return redirect(url_for("dashboard"))

            flash("Invalid username or password.", "danger")

        return render_template(
            "auth/login.html",
            body_class="login-body"
        )

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been logged out.", "info")
        return redirect(url_for("login"))

    @app.route("/dashboard")
    @login_required()
    def dashboard():
        return render_template("admin/dashboard.html", metrics=dashboard_metrics())

    @app.route("/global-search")
    @login_required(["Admin"])
    def global_search():
        query = request.args.get("q", "").strip()
        customers = []
        orders = []
        payments = []
        if query:
            like = f"%{query}%"
            customers = Customer.query.filter(or_(Customer.name.ilike(like), Customer.phone.ilike(like), Customer.address.ilike(like))).limit(10).all()
            orders = Order.query.join(Customer).filter(or_(Customer.name.ilike(like), Order.status.ilike(like))).limit(10).all()
            payments = Payment.query.join(Customer).filter(or_(Customer.name.ilike(like), Payment.method.ilike(like))).limit(10).all()
        return render_template("admin/search.html", query=query, customers=customers, orders=orders, payments=payments)

    @app.route("/customers")
    @login_required(["Admin", "Staff"])
    def customers():
        query = request.args.get("q", "").strip()
        customers_query = Customer.query
        if query:
            like = f"%{query}%"
            customers_query = customers_query.filter(or_(Customer.name.ilike(like), Customer.phone.ilike(like), Customer.customer_type.ilike(like)))
        return render_template("customers/list.html", customers=customers_query.order_by(Customer.created_at.desc()).all(), query=query)

    @app.route("/customers/new", methods=["GET", "POST"])
    @login_required(["Admin", "Staff"])
    def customer_new():
        if request.method == "POST":
            customer = Customer(
                name=request.form["name"].strip(),
                phone=request.form["phone"].strip(),
                address=request.form["address"].strip(),
                customer_type=request.form["customer_type"],
            )
            db.session.add(customer)
            db.session.commit()
            flash("Customer registered successfully.", "success")
            return redirect(url_for("customers"))
        return render_template("customers/form.html", customer=None)

    @app.route("/customers/<int:customer_id>")
    @login_required(["Admin", "Staff"])
    def customer_detail(customer_id):
        customer = Customer.query.get_or_404(customer_id)
        return render_template("customers/detail.html", customer=customer)

    @app.route("/customers/<int:customer_id>/edit", methods=["GET", "POST"])
    @login_required(["Admin", "Staff"])
    def customer_edit(customer_id):
        customer = Customer.query.get_or_404(customer_id)
        if request.method == "POST":
            customer.name = request.form["name"].strip()
            customer.phone = request.form["phone"].strip()
            customer.address = request.form["address"].strip()
            customer.customer_type = request.form["customer_type"]
            db.session.commit()
            flash("Customer updated successfully.", "success")
            return redirect(url_for("customers"))
        return render_template("customers/form.html", customer=customer)

    @app.route("/customers/<int:customer_id>/delete", methods=["POST"])
    @login_required(["Admin"])
    def customer_delete(customer_id):
        db.session.delete(Customer.query.get_or_404(customer_id))
        db.session.commit()
        flash("Customer deleted successfully.", "success")
        return redirect(url_for("customers"))

    @app.route("/products")
    @login_required(["Admin"])
    def products():
        return render_template("products/list.html", products=Product.query.order_by(Product.id).all())

    @app.route("/products/new", methods=["GET", "POST"])
    @login_required(["Admin"])
    def product_new():
        if request.method == "POST":
            product = Product(
                name=request.form["name"].strip(),
                price=float(request.form["price"]),
                stock=int(request.form["stock"]),
                manufacturing_date=datetime.strptime(request.form["manufacturing_date"], "%Y-%m-%d").date(),
                description=request.form["description"].strip(),
                water_quality=request.form["water_quality"].strip(),
                availability=request.form["availability"],
                image=request.form.get("image") or "product-20l.svg",
            )
            db.session.add(product)
            db.session.commit()
            flash("Product created successfully.", "success")
            return redirect(url_for("products"))
        return render_template("products/form.html", product=None)

    @app.route("/products/<int:product_id>")
    @login_required(["Admin"])
    def product_detail(product_id):
        return render_template("products/detail.html", product=Product.query.get_or_404(product_id))

    @app.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
    @login_required(["Admin"])
    def product_edit(product_id):
        product = Product.query.get_or_404(product_id)
        if request.method == "POST":
            product.name = request.form["name"].strip()
            product.price = float(request.form["price"])
            product.stock = int(request.form["stock"])
            product.manufacturing_date = datetime.strptime(request.form["manufacturing_date"], "%Y-%m-%d").date()
            product.description = request.form["description"].strip()
            product.water_quality = request.form["water_quality"].strip()
            product.availability = request.form["availability"]
            product.image = request.form.get("image") or product.image
            db.session.commit()
            flash("Product updated successfully.", "success")
            return redirect(url_for("products"))
        return render_template("products/form.html", product=product)

    @app.route("/products/<int:product_id>/delete", methods=["POST"])
    @login_required(["Admin"])
    def product_delete(product_id):
        product = Product.query.get_or_404(product_id)
        if Order.query.filter_by(product_id=product.id).count():
            flash("Product has order history and cannot be deleted.", "warning")
            return redirect(url_for("products"))
        db.session.delete(product)
        db.session.commit()
        flash("Product deleted successfully.", "success")
        return redirect(url_for("products"))

    @app.route("/payments", methods=["GET", "POST"])
    @login_required(["Admin", "Staff"])
    def payments():
        if request.method == "POST":
            cans = int(request.form["number_of_cans"])
            payment = Payment(
                customer_id=int(request.form["customer_id"]),
                number_of_cans=cans,
                amount=cans * 40,
                method=request.form["method"],
                payment_date=datetime.strptime(request.form["payment_date"], "%Y-%m-%d").date(),
            )
            db.session.add(payment)
            product = Product.query.filter_by(name="20 Litre Water Can").first()
            db.session.add(Order(customer_id=payment.customer_id, product_id=product.id, quantity=cans, total_amount=cans * 40, status="Completed"))
            db.session.commit()
            flash("Payment saved successfully.", "success")
            return redirect(url_for("payments", saved="1"))
        query = request.args.get("q", "").strip()
        payment_query = Payment.query.join(Customer)
        if query:
            like = f"%{query}%"
            payment_query = payment_query.filter(or_(Customer.name.ilike(like), Payment.method.ilike(like)))
        return render_template("payments/list.html", payments=payment_query.order_by(Payment.created_at.desc()).all(), customers=Customer.query.order_by(Customer.name).all(), query=query, saved=request.args.get("saved"), today=date.today().isoformat())

    @app.route("/deliveries")
    @login_required(["Admin"])
    def deliveries():
        query = request.args.get("q", "").strip()
        status = request.args.get("status", "").strip()
        delivery_query = Delivery.query.join(Customer)
        if query:
            like = f"%{query}%"
            delivery_query = delivery_query.filter(or_(Customer.name.ilike(like), Customer.phone.ilike(like), Customer.address.ilike(like), Delivery.delivery_boy.ilike(like)))
        if status:
            delivery_query = delivery_query.filter(Delivery.status == status)
        return render_template("deliveries/list.html", deliveries=delivery_query.order_by(Delivery.delivery_time.desc()).all(), customers=Customer.query.order_by(Customer.name).all(), query=query, status=status)

    @app.route("/deliveries/new", methods=["POST"])
    @login_required(["Admin"])
    def delivery_new():
        delivery = Delivery(
            customer_id=int(request.form["customer_id"]),
            number_of_cans=int(request.form["number_of_cans"]),
            delivery_boy=request.form["delivery_boy"].strip(),
            delivery_time=datetime.strptime(request.form["delivery_time"], "%Y-%m-%dT%H:%M"),
            status=request.form["status"],
        )
        db.session.add(delivery)
        db.session.commit()
        flash("Delivery assigned successfully.", "success")
        return redirect(url_for("deliveries"))

    @app.route("/deliveries/<int:delivery_id>/status", methods=["POST"])
    @login_required(["Admin"])
    def delivery_status(delivery_id):
        delivery = Delivery.query.get_or_404(delivery_id)
        delivery.status = request.form["status"]
        db.session.commit()
        flash("Delivery status updated.", "success")
        return redirect(url_for("deliveries"))

    @app.route("/reports")
    @login_required(["Admin", "Staff"])
    def reports():
        kind = request.args.get("type", "daily")
        start, end = report_range(kind, request.args.get("start"), request.args.get("end"))
        payments = Payment.query.filter(Payment.payment_date.between(start, end)).order_by(Payment.payment_date.desc()).all()
        deliveries = Delivery.query.filter(func.date(Delivery.delivery_time).between(start, end)).order_by(Delivery.delivery_time.desc()).all()
        return render_template("reports/index.html", kind=kind, start=start, end=end, payments=payments, deliveries=deliveries)

    @app.route("/reports/export/<fmt>")
    @login_required(["Admin", "Staff"])
    def report_export(fmt):
        kind = request.args.get("type", "daily")
        start, end = report_range(kind, request.args.get("start"), request.args.get("end"))
        payments = Payment.query.filter(Payment.payment_date.between(start, end)).all()
        deliveries = Delivery.query.filter(func.date(Delivery.delivery_time).between(start, end)).all()
        if fmt == "csv":
            output = StringIO()
            writer = csv.writer(output)
            writer.writerow(["Customer", "Cans", "Amount", "Method", "Payment Date"])
            for payment in payments:
                writer.writerow([payment.customer.name, payment.number_of_cans, payment.amount, payment.method, payment.payment_date])
            response = make_response(output.getvalue())
            response.headers["Content-Disposition"] = f"attachment; filename={kind}-report.csv"
            response.headers["Content-Type"] = "text/csv"
            return response
        if fmt == "excel":
            output = StringIO()
            output.write("Customer\tCans\tAmount\tMethod\tPayment Date\n")
            for payment in payments:
                output.write(f"{payment.customer.name}\t{payment.number_of_cans}\t{payment.amount}\t{payment.method}\t{payment.payment_date}\n")
            response = make_response(output.getvalue())
            response.headers["Content-Disposition"] = f"attachment; filename={kind}-report.xls"
            response.headers["Content-Type"] = "application/vnd.ms-excel"
            return response
        return build_pdf(kind, start, end, payments, deliveries)

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(403)
    def access_denied(error):
        return render_template("errors/403.html"), 403

    @app.errorhandler(500)
    def server_error(error):
        db.session.rollback()
        return render_template("errors/500.html"), 500 
    
def receipt_table_style():
    return TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.4, colors.black),
        ("BACKGROUND", (0, 0), (-1, 0), colors.white),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.black),
        ("FONTNAME", (0, 0), (-1, -1), "Arial"),
        ("FONTSIZE", (0, 0), (-1, -1), 7),
        ("LEADING", (0, 0), (-1, -1), 8),
        ("ALIGN", (1, 0), (1, -1), "CENTER"),
        ("ALIGN", (2, 0), (2, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ])


def build_pdf(kind, start, end, payments, deliveries):
    """Build a black-and-white thermal receipt report PDF."""

    buffer = BytesIO()
    receipt_width = 80 * mm
    receipt_height = max(220 * mm, (90 + (len(payments) * 8) + (len(deliveries) * 7)) * mm)
    doc = SimpleDocTemplate(
        buffer,
        pagesize=(receipt_width, receipt_height),
        leftMargin=5 * mm,
        rightMargin=5 * mm,
        topMargin=6 * mm,
        bottomMargin=6 * mm,
    )

    styles = getSampleStyleSheet()
    center = ParagraphStyle(
        "ReceiptCenter",
        parent=styles["BodyText"],
        fontName="Arial",
        fontSize=8,
        leading=10,
        alignment=TA_CENTER,
        textColor=colors.black,
    )
    title = ParagraphStyle("ReceiptTitle", parent=center, fontSize=11, leading=13, spaceAfter=2)
    section = ParagraphStyle("ReceiptSection", parent=center, fontSize=8, leading=10, spaceBefore=4, spaceAfter=3)
    total_style = ParagraphStyle("ReceiptTotal", parent=center, alignment=TA_RIGHT, fontSize=9, leading=12)

    story = [
        Paragraph("AQUAPURE WATER CAN SUPPLY", title),
        Paragraph("Coimbatore", center),
        Paragraph("-" * 42, center),
        Paragraph(f"{kind.upper()} REPORT", section),
        Paragraph(f"Date: {datetime.now().strftime('%d %b %Y %I:%M %p')}", center),
        Paragraph(f"Period: {start} to {end}", center),
        Paragraph("-" * 42, center),
        Paragraph("PAYMENTS", section),
    ]

    payment_rows = [["Customer", "Qty", "Amount"]]
    total = 0.0
    total_cans = 0
    for payment in payments:
        amount = float(payment.amount)
        total += amount
        total_cans += payment.number_of_cans
        payment_rows.append([payment.customer.name[:20], payment.number_of_cans, f"\u20b9 {amount:,.2f}"])
    if not payments:
        payment_rows.append(["No payments", "", "\u20b9 0.00"])
    payment_rows.append(["TOTAL", total_cans, f"\u20b9 {total:,.2f}"])

    payment_table = Table(payment_rows, colWidths=[37 * mm, 11 * mm, 22 * mm], repeatRows=1)
    payment_table.setStyle(receipt_table_style())
    story.append(payment_table)
    story.append(Spacer(1, 5 * mm))
    story.append(Paragraph("DELIVERIES", section))

    delivery_rows = [["Customer", "Cans", "Status"]]
    for delivery in deliveries:
        delivery_rows.append([delivery.customer.name[:18], delivery.number_of_cans, delivery.status])
    if not deliveries:
        delivery_rows.append(["No deliveries", "", ""])

    delivery_table = Table(delivery_rows, colWidths=[34 * mm, 12 * mm, 24 * mm], repeatRows=1)
    delivery_table.setStyle(receipt_table_style())
    story.append(delivery_table)
    story.append(Paragraph("-" * 42, center))
    story.append(Paragraph(f"Grand Total: \u20b9 {total:,.2f}", total_style))
    story.append(Paragraph("Thank you", center))
    story.append(Paragraph("Generated by Water Can Supply Management System", center))

    doc.build(story)
    buffer.seek(0)
    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"{kind}-report.pdf",
        mimetype="application/pdf",
    )
app = create_app()


if __name__ == "__main__":
    print(app.url_map)
    app.run(debug=True)
