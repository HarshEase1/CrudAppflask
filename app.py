import csv
import io
import os
import time
from decimal import Decimal, InvalidOperation
from functools import wraps

from dotenv import load_dotenv
from email_validator import EmailNotValidError, validate_email
from flask import (
    Flask,
    Response,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from sqlalchemy.exc import IntegrityError, OperationalError
from werkzeug.security import check_password_hash

from models import (
    Customer,
    InventoryTransaction,
    Product,
    SalesOrder,
    SalesOrderItem,
    User,
    db,
)
import re

load_dotenv()

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "dev-secret-key")

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "inventory_db")
MYSQL_USER = os.getenv("MYSQL_USER", "inventory_user")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "inventory_pass")

app.config[
    "SQLALCHEMY_DATABASE_URI"
] = f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"

app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)
SKU_PATTERN = re.compile(r"^[A-Z0-9]{2,10}-[0-9]{3,6}$")

def wait_for_database():
    retries = 30

    with app.app_context():
        for attempt in range(retries):
            try:
                db.create_all()
                print("Database connected and tables created.")
                return
            except OperationalError as error:
                print(f"Database not ready. Retrying {attempt + 1}/{retries}...")
                print(str(error))
                time.sleep(3)

        raise RuntimeError("Could not connect to MySQL database.")


wait_for_database()


def login_required(view_function):
    @wraps(view_function)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please login first.", "warning")
            return redirect(url_for("login"))

        return view_function(*args, **kwargs)

    return wrapper


def parse_positive_decimal(value, field_name):
    try:
        number = Decimal(value)
    except (InvalidOperation, TypeError):
        raise ValueError(f"{field_name} must be a valid number.")

    if number <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")

    return number


def parse_non_negative_int(value, field_name):
    try:
        number = int(value)
    except (ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid number.")

    if number < 0:
        raise ValueError(f"{field_name} cannot be negative.")

    return number


def parse_positive_int(value, field_name):
    try:
        number = int(value)
    except (ValueError, TypeError):
        raise ValueError(f"{field_name} must be a valid number.")

    if number <= 0:
        raise ValueError(f"{field_name} must be greater than zero.")

    return number


def validate_customer_email(email):
    try:
        validate_email(email, check_deliverability=False)
    except EmailNotValidError:
        raise ValueError("Please enter a valid email address.")


@app.route("/")
def index():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user_id"):
        return redirect(url_for("dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if not username or not password:
            flash("Username and password are required.", "danger")
            return redirect(url_for("login"))

        user = User.query.filter_by(username=username).first()

        if not user or not check_password_hash(user.password_hash, password):
            flash("Invalid username or password.", "danger")
            return redirect(url_for("login"))

        session["user_id"] = user.id
        session["username"] = user.username
        session["role"] = user.role

        flash("Login successful.", "success")
        return redirect(url_for("dashboard"))

    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    session.clear()
    flash("Logged out successfully.", "success")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    total_products = Product.query.count()
    total_customers = Customer.query.count()
    low_stock_products = Product.query.filter(
        Product.stock_quantity <= Product.minimum_stock_level
    ).count()
    total_sales_orders = SalesOrder.query.count()

    recent_orders = SalesOrder.query.order_by(SalesOrder.created_at.desc()).limit(5).all()
    low_stock_items = Product.query.filter(
        Product.stock_quantity <= Product.minimum_stock_level
    ).limit(5).all()

    return render_template(
        "dashboard.html",
        total_products=total_products,
        total_customers=total_customers,
        low_stock_products=low_stock_products,
        total_sales_orders=total_sales_orders,
        recent_orders=recent_orders,
        low_stock_items=low_stock_items,
    )


@app.route("/products")
@login_required
def products():
    search = request.args.get("search", "").strip()
    page = request.args.get("page", 1, type=int)
    per_page = 10

    query = Product.query

    if search:
        query = query.filter(
            db.or_(
                Product.name.ilike(f"%{search}%"),
                Product.sku.ilike(f"%{search}%"),
            )
        )

    pagination = query.order_by(Product.created_at.desc()).paginate(
        page=page,
        per_page=per_page,
        error_out=False,
    )

    return render_template(
        "products.html",
        products=pagination.items,
        pagination=pagination,
        search=search,
    )

def validate_sku_format(sku):
    if not SKU_PATTERN.match(sku):
        raise ValueError("Invalid SKU format. Use format like LAP-001, KEY-002, MOU-003.")
    
@app.route("/products/add", methods=["GET", "POST"])
@login_required
def add_product():
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            sku = request.form.get("sku", "").strip().upper()
            category = request.form.get("category", "").strip()
            price = parse_positive_decimal(request.form.get("price"), "Price")
            stock_quantity = parse_non_negative_int(
                request.form.get("stock_quantity"),
                "Stock quantity",
            )
            minimum_stock_level = parse_non_negative_int(
                request.form.get("minimum_stock_level"),
                "Minimum stock level",
            )

            if not name or not sku or not category:
                raise ValueError("Name, SKU, and category are required.")

            validate_sku_format(sku)
            existing_product = Product.query.filter_by(sku=sku).first()
            if existing_product:
                raise ValueError("SKU must be unique.")

            product = Product(
                name=name,
                sku=sku,
                category=category,
                price=price,
                stock_quantity=stock_quantity,
                minimum_stock_level=minimum_stock_level,
            )

            db.session.add(product)
            db.session.commit()

            flash("Product added successfully.", "success")
            return redirect(url_for("products"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

        except IntegrityError:
            db.session.rollback()
            flash("SKU must be unique.", "danger")

    return render_template("product_form.html", product=None)


@app.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@login_required
def edit_product(product_id):
    product = Product.query.get_or_404(product_id)

    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            sku = request.form.get("sku", "").strip()
            category = request.form.get("category", "").strip()
            price = parse_positive_decimal(request.form.get("price"), "Price")
            stock_quantity = parse_non_negative_int(
                request.form.get("stock_quantity"),
                "Stock quantity",
            )
            minimum_stock_level = parse_non_negative_int(
                request.form.get("minimum_stock_level"),
                "Minimum stock level",
            )

            if not name or not sku or not category:
                raise ValueError("Name, SKU, and category are required.")

            existing_product = Product.query.filter(
                Product.sku == sku,
                Product.id != product.id,
            ).first()

            if existing_product:
                raise ValueError("SKU must be unique.")

            product.name = name
            product.sku = sku
            product.category = category
            product.price = price
            product.stock_quantity = stock_quantity
            product.minimum_stock_level = minimum_stock_level

            db.session.commit()

            flash("Product updated successfully.", "success")
            return redirect(url_for("products"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

        except IntegrityError:
            db.session.rollback()
            flash("SKU must be unique.", "danger")

    return render_template("product_form.html", product=product)


@app.route("/products/<int:product_id>/delete", methods=["POST"])
@login_required
def delete_product(product_id):
    product = Product.query.get_or_404(product_id)

    try:
        db.session.delete(product)
        db.session.commit()
        flash("Product deleted successfully.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Cannot delete product because it is linked with sales orders.", "danger")

    return redirect(url_for("products"))


@app.route("/products/export")
@login_required
def export_products_csv():
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(
        [
            "ID",
            "Name",
            "SKU",
            "Category",
            "Price",
            "Stock Quantity",
            "Minimum Stock Level",
            "Created At",
        ]
    )

    products_list = Product.query.order_by(Product.created_at.desc()).all()

    for product in products_list:
        writer.writerow(
            [
                product.id,
                product.name,
                product.sku,
                product.category,
                product.price,
                product.stock_quantity,
                product.minimum_stock_level,
                product.created_at,
            ]
        )

    response = Response(output.getvalue(), mimetype="text/csv")
    response.headers["Content-Disposition"] = "attachment; filename=products.csv"

    return response


@app.route("/customers")
@login_required
def customers():
    customer_list = Customer.query.order_by(Customer.created_at.desc()).all()
    return render_template("customers.html", customers=customer_list)


@app.route("/customers/add", methods=["GET", "POST"])
@login_required
def add_customer():
    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()

            if not name or not email or not phone:
                raise ValueError("Name, email, and phone are required.")

            validate_customer_email(email)

            customer = Customer(name=name, email=email, phone=phone)

            db.session.add(customer)
            db.session.commit()

            flash("Customer added successfully.", "success")
            return redirect(url_for("customers"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

    return render_template("customer_form.html", customer=None)


@app.route("/customers/<int:customer_id>/edit", methods=["GET", "POST"])
@login_required
def edit_customer(customer_id):
    customer = Customer.query.get_or_404(customer_id)

    if request.method == "POST":
        try:
            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip()
            phone = request.form.get("phone", "").strip()

            if not name or not email or not phone:
                raise ValueError("Name, email, and phone are required.")

            validate_customer_email(email)

            customer.name = name
            customer.email = email
            customer.phone = phone

            db.session.commit()

            flash("Customer updated successfully.", "success")
            return redirect(url_for("customers"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

    return render_template("customer_form.html", customer=customer)


@app.route("/customers/<int:customer_id>/delete", methods=["POST"])
@login_required
def delete_customer(customer_id):
    customer = Customer.query.get_or_404(customer_id)

    try:
        db.session.delete(customer)
        db.session.commit()
        flash("Customer deleted successfully.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("Cannot delete customer because sales orders exist for this customer.", "danger")

    return redirect(url_for("customers"))


@app.route("/inventory", methods=["GET", "POST"])
@login_required
def inventory():
    products_list = Product.query.order_by(Product.name.asc()).all()

    if request.method == "POST":
        try:
            product_id = request.form.get("product_id", type=int)
            transaction_type = request.form.get("transaction_type", "").strip()
            quantity = parse_positive_int(request.form.get("quantity"), "Quantity")
            note = request.form.get("note", "").strip()

            product = Product.query.get(product_id)

            if not product:
                raise ValueError("Please select a valid product.")

            if transaction_type not in ["IN", "OUT"]:
                raise ValueError("Invalid transaction type.")

            if transaction_type == "OUT" and quantity > product.stock_quantity:
                raise ValueError("Stock out quantity cannot exceed available stock.")

            if transaction_type == "IN":
                product.stock_quantity += quantity
            else:
                product.stock_quantity -= quantity

            transaction = InventoryTransaction(
                product_id=product.id,
                transaction_type=transaction_type,
                quantity=quantity,
                note=note,
            )

            db.session.add(transaction)
            db.session.commit()

            flash("Inventory updated successfully.", "success")
            return redirect(url_for("inventory"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

    transactions = InventoryTransaction.query.order_by(
        InventoryTransaction.created_at.desc()
    ).limit(50).all()

    low_stock_items = Product.query.filter(
        Product.stock_quantity <= Product.minimum_stock_level
    ).all()

    return render_template(
        "inventory.html",
        products=products_list,
        transactions=transactions,
        low_stock_items=low_stock_items,
    )


@app.route("/sales-orders", methods=["GET", "POST"])
@login_required
def sales_orders():
    customers_list = Customer.query.order_by(Customer.name.asc()).all()
    products_list = Product.query.order_by(Product.name.asc()).all()

    if request.method == "POST":
        try:
            customer_id = request.form.get("customer_id", type=int)
            product_id = request.form.get("product_id", type=int)
            quantity = parse_positive_int(request.form.get("quantity"), "Quantity")

            customer = Customer.query.get(customer_id)
            product = Product.query.get(product_id)

            if not customer:
                raise ValueError("Please select a valid customer.")

            if not product:
                raise ValueError("Please select a valid product.")

            if quantity > product.stock_quantity:
                raise ValueError("Sales quantity cannot exceed available stock.")

            unit_price = product.price
            line_total = unit_price * quantity

            sales_order = SalesOrder(
                customer_id=customer.id,
                total_amount=line_total,
            )

            db.session.add(sales_order)
            db.session.flush()

            sales_order_item = SalesOrderItem(
                sales_order_id=sales_order.id,
                product_id=product.id,
                quantity=quantity,
                unit_price=unit_price,
                line_total=line_total,
            )

            product.stock_quantity -= quantity

            inventory_transaction = InventoryTransaction(
                product_id=product.id,
                transaction_type="SALE",
                quantity=quantity,
                note=f"Auto stock deduction for sales order #{sales_order.id}",
            )

            db.session.add(sales_order_item)
            db.session.add(inventory_transaction)
            db.session.commit()

            flash("Sales order created and stock deducted successfully.", "success")
            return redirect(url_for("sales_orders"))

        except ValueError as error:
            db.session.rollback()
            flash(str(error), "danger")

    orders = SalesOrder.query.order_by(SalesOrder.created_at.desc()).all()

    return render_template(
        "sales_orders.html",
        customers=customers_list,
        products=products_list,
        orders=orders,
    )


@app.errorhandler(404)
def page_not_found(error):
    return "Page not found", 404


@app.errorhandler(500)
def internal_server_error(error):
    db.session.rollback()
    return "Internal server error", 500


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5500, debug=True)