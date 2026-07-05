from decimal import Decimal

from werkzeug.security import generate_password_hash

from app import app
from models import Customer, Product, User, db


with app.app_context():
    db.create_all()

    admin = User.query.filter_by(username="admin").first()

    if not admin:
        admin = User(
            username="admin",
            password_hash=generate_password_hash("admin123"),
            role="Admin",
        )
        db.session.add(admin)

    if Product.query.count() == 0:
        products = [
            Product(
                name="Laptop",
                sku="LAP-001",
                category="Electronics",
                price=Decimal("55000.00"),
                stock_quantity=15,
                minimum_stock_level=5,
            ),
            Product(
                name="Keyboard",
                sku="KEY-001",
                category="Accessories",
                price=Decimal("1200.00"),
                stock_quantity=30,
                minimum_stock_level=10,
            ),
            Product(
                name="Mouse",
                sku="MOU-001",
                category="Accessories",
                price=Decimal("700.00"),
                stock_quantity=25,
                minimum_stock_level=8,
            ),
            Product(
                name="Monitor",
                sku="MON-001",
                category="Electronics",
                price=Decimal("9000.00"),
                stock_quantity=8,
                minimum_stock_level=3,
            ),
            Product(
                name="USB Cable",
                sku="USB-001",
                category="Accessories",
                price=Decimal("250.00"),
                stock_quantity=50,
                minimum_stock_level=15,
            ),
        ]

        db.session.add_all(products)

    if Customer.query.count() == 0:
        customers = [
            Customer(name="Rahul Sharma", email="rahul@example.com", phone="9876543210"),
            Customer(name="Priya Mehta", email="priya@example.com", phone="9876543211"),
            Customer(name="Amit Jain", email="amit@example.com", phone="9876543212"),
        ]

        db.session.add_all(customers)

    db.session.commit()

    print("Seed data inserted successfully.")
    print("Login username: admin")
    print("Login password: admin123")