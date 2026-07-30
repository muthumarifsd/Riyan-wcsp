# Water Can Supply Management System

Production-ready Flask, PostgreSQL, SQLAlchemy, Bootstrap 5 dashboard for water can supply operations.

## Features

- Session-based login with Admin, Staff, and Delivery roles.
- Role-based dashboard, customer, product, payment, delivery, report, and search modules.
- PostgreSQL persistence through SQLAlchemy ORM.
- Responsive Bootstrap 5 UI with Font Awesome, Chart.js, AOS, and SweetAlert2.
- PDF, CSV, and Excel-compatible report exports.
- Auto payment calculation: `Amount = Number Of Cans * Rs. 40`.
- Error pages, flash messages, loading animation, validation, and seeded sample data.

## Default Login

| Role | Username | Password |
| --- | --- | --- |
| Admin | `admin` | `admin123` |
| Staff | `staff` | `staff123` |
| Delivery | `delivery` | `delivery123` |

## Project Structure

```text
app.py
config.py
models.py
requirements.txt
templates/
static/
  css/
  js/
  images/
  uploads/
```

## PostgreSQL and pgAdmin 4 Setup

1. Open pgAdmin 4 and connect to your local PostgreSQL server.
2. Create a database named `water_can_management`, or let the app create it automatically on first run.
3. Create a `.env` file in the project folder and enter your real PostgreSQL password:

```powershell
Copy-Item .env.example .env
```

Then edit `.env`:

```text
DB_USER=postgres
DB_PASSWORD=your_actual_postgres_password
DB_HOST=localhost
DB_PORT=5432
DB_NAME=water_can_management
```

4. The app creates the database when it is missing, then creates tables and inserts seed data automatically on first run.

Useful SQL if you prefer Query Tool setup:

```sql
CREATE DATABASE water_can_management;
```

## Run Locally

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:FLASK_APP="app.py"
$env:FLASK_DEBUG="1"
flask run
```

Open `http://127.0.0.1:5000`.

## Notes

- Configure `SECRET_KEY` before deploying.
- Configure `DATABASE_URL` for production PostgreSQL credentials.
- Static product images are stored locally in `static/images`.
- Report exports are available from `/reports`.
