# Inventory & Order Management System

A Flask-based Inventory and Order Management web application built with Python, Flask, MySQL, SQLAlchemy, Bootstrap, Docker, and Docker Compose.

The system manages products, customers, stock movement, and basic sales orders with automatic stock deduction.

---

## Project Features

### Authentication

- Admin login
- Password hashing using Werkzeug
- Session-based authentication
- Logout functionality
- Role field support for users such as Admin or Staff

### Dashboard

The dashboard shows:

- Total products
- Total customers
- Low stock products
- Total sales orders
- Recent sales orders
- Low stock alerts

### Product Management

Admin can:

- Add products
- View product list
- Edit products
- Delete products
- Search products by name or SKU
- Export products as CSV
- View low stock status
- Use pagination on product listing

Product fields:

- Product name
- SKU
- Category
- Price
- Stock quantity
- Minimum stock level

### Customer Management

Admin can:

- Add customers
- View customers
- Edit customers
- Delete customers

Customer fields:

- Customer name
- Email
- Phone

### Inventory Management

Admin can:

- Add stock using Stock In
- Reduce stock using Stock Out
- View stock adjustment history
- See low stock alerts
- Prevent stock out if quantity exceeds available stock

### Sales Order Management

Admin can:

- Create sales orders
- Select customer
- Select product
- Enter quantity
- Auto-deduct stock after order creation
- Prevent order if stock is unavailable
- View sales order list

---

## Technology Stack

- Python 3.11
- Flask
- Flask-SQLAlchemy
- MySQL 8
- PyMySQL
- HTML
- CSS
- Bootstrap 5
- Docker
- Docker Compose
- Gunicorn
- python-dotenv
- Werkzeug password hashing
- email-validator

---

## Project Structure

```txt
inventory-order-system/
│
├── app.py
├── models.py
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── .env.example
├── seed.py
├── README.md
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── products.html
│   ├── product_form.html
│   ├── customers.html
│   ├── customer_form.html
│   ├── inventory.html
│   └── sales_orders.html
│
└── screenshots/
```

---

## Database Tables

The application uses the following MySQL tables.

### users

Stores login information.

Fields:

- id
- username
- password_hash
- role
- created_at

### products

Stores product inventory information.

Fields:

- id
- name
- sku
- category
- price
- stock_quantity
- minimum_stock_level
- created_at

### customers

Stores customer details.

Fields:

- id
- name
- email
- phone
- created_at

### inventory_transactions

Stores stock movement history.

Fields:

- id
- product_id
- transaction_type
- quantity
- note
- created_at

Transaction types:

- IN
- OUT
- SALE

### sales_orders

Stores sales order header information.

Fields:

- id
- customer_id
- total_amount
- created_at

### sales_order_items

Stores sales order product line items.

Fields:

- id
- sales_order_id
- product_id
- quantity
- unit_price
- line_total

---

## Validation Rules

The application includes basic validation:

- Required fields cannot be blank
- Email must be valid
- Product price must be greater than zero
- Stock quantity cannot be negative
- Minimum stock level cannot be negative
- SKU must be unique
- SKU must follow a fixed format like `LAP-001`, `KEY-002`, `MOU-003`
- Stock out quantity cannot exceed available stock
- Sales order quantity cannot exceed available stock

---

## Environment Setup

This project uses environment variables through a `.env` file.

Do not commit your real `.env` file to GitHub.

Create a `.env` file from `.env.example`:

```bash
cp .env.example .env
```

Your `.env` should look like this for Docker:

```env
FLASK_ENV=development
SECRET_KEY=change-this-secret-key

MYSQL_HOST=db
MYSQL_PORT=3306
MYSQL_DATABASE=inventory_db
MYSQL_USER=inventory_user
MYSQL_PASSWORD=inventory_pass
MYSQL_ROOT_PASSWORD=root_pass
```

### Generate a secure Flask secret key

You can generate a new secret key using Python:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Copy the generated value and replace `SECRET_KEY` in `.env`.

Example:

```env
SECRET_KEY=your-generated-secret-key-here
```

---

## Running the Project with Docker

Make sure Docker Desktop is running.

From the project root directory, run:

```bash
docker compose up --build
```

The Flask application will run inside Docker using Gunicorn.

The app will be available at:

```txt
http://localhost:5500
```

The application uses host port `5500` because port `5000` may conflict with Apple AirPlay on macOS.

Internally, the Flask container still runs on port `5000`.

Docker port mapping:

```txt
localhost:5500 -> container:5000
```

---

## Seeding Initial Data

After the containers are running, open a new terminal and run:

```bash
docker compose exec web python seed.py
```

This will create:

- Admin user
- Sample products
- Sample customers

Default login credentials:

```txt
Username: admin
Password: admin123
```

---

## Accessing the Application

Open the browser:

```txt
http://localhost:5500
```

Login using:

```txt
Username: admin
Password: admin123
```

After login, you will be redirected to the dashboard.

---

## Useful Docker Commands

### Start containers

```bash
docker compose up --build
```

### Start containers in background

```bash
docker compose up -d --build
```

### Stop containers

```bash
docker compose down
```

### Check running containers

```bash
docker compose ps
```

### View Flask app logs

```bash
docker compose logs -f web
```

### View MySQL logs

```bash
docker compose logs -f db
```

### Run seed file

```bash
docker compose exec web python seed.py
```

### Open MySQL shell

```bash
docker compose exec db mysql -u inventory_user -p
```

Password:

```txt
inventory_pass
```

Then inside MySQL:

```sql
USE inventory_db;
SHOW TABLES;
```

---

## Local Development Setup Without Docker Flask

You can also run Flask locally using Pipenv while MySQL runs inside Docker.

For local Flask development, update `.env` like this:

```env
FLASK_ENV=development
SECRET_KEY=change-this-secret-key

MYSQL_HOST=127.0.0.1
MYSQL_PORT=3307
MYSQL_DATABASE=inventory_db
MYSQL_USER=inventory_user
MYSQL_PASSWORD=inventory_pass
MYSQL_ROOT_PASSWORD=root_pass
```

Start only MySQL:

```bash
docker compose up -d db
```

Run Flask locally:

```bash
pipenv shell
python app.py
```

Local app URL:

```txt
http://localhost:5500
```

Important:

Use this for Docker Flask:

```env
MYSQL_HOST=db
MYSQL_PORT=3306
```

Use this for local Pipenv Flask:

```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3307
```

---

## Product SKU Format

SKU should be unique and should follow this format:

```txt
PREFIX-001
```

Examples:

```txt
LAP-001
KEY-002
MOU-003
USB-004
```

Rules:

- Prefix must be uppercase letters or numbers
- Prefix length should be 2 to 10 characters
- A hyphen is required
- Number part should be 3 to 6 digits
- SKU must be unique

---

## CSV Export

The product list page has an Export CSV button.

It exports product data with:

- ID
- Name
- SKU
- Category
- Price
- Stock quantity
- Minimum stock level
- Created date

---

## Screenshots

Add screenshots in the `screenshots/` folder.

Suggested screenshots:

```txt
screenshots/login.png
screenshots/dashboard.png
screenshots/products.png
screenshots/add-product.png
screenshots/customers.png
screenshots/inventory.png
screenshots/sales-orders.png
```

Example README screenshot section:

```md
### Login Page

![Login](screenshots/login.png)

### Dashboard

![Dashboard](screenshots/dashboard.png)

### Products

![Products](screenshots/products.png)

### Inventory

![Inventory](screenshots/inventory.png)

### Sales Orders

![Sales Orders](screenshots/sales-orders.png)
```

---

## GitHub Submission Checklist

Before submitting, make sure the repository includes:

```txt
app.py
models.py
seed.py
requirements.txt
Dockerfile
docker-compose.yml
.env.example
README.md
templates/
screenshots/
.gitignore
```

Do not push:

```txt
.env
__pycache__/
*.pyc
.DS_Store
```

Recommended `.gitignore`:

```gitignore
.env
__pycache__/
*.pyc
.venv/
Pipfile.lock
.DS_Store
```

---

## Final Run Steps for Evaluator

The evaluator can run the project using:

```bash
cp .env.example .env
docker compose up --build
```

Then in another terminal:

```bash
docker compose exec web python seed.py
```

Open:

```txt
http://localhost:5500
```

Login:

```txt
Username: admin
Password: admin123
```

---

## Notes

- The application is Dockerized using Docker Compose.
- MySQL data is persisted using a Docker volume.
- Database tables are created automatically using SQLAlchemy.
- Seed data can be inserted using `seed.py`.
- Passwords are stored securely using hashing.
- Sales orders automatically deduct stock.
- Orders are blocked if stock is unavailable.
- Inventory transactions are recorded for stock changes.
