
import os
import csv
import json
import sqlite3
import secrets
import shutil

from pathlib import Path
from datetime import datetime
from io import BytesIO
from collections import defaultdict
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, flash, session
)

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from flask import send_file

import main

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle
)


# ==========================================
# APP CONFIGURATION
# ==========================================

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = (
    os.environ.get("COOKIE_SECURE", "false").lower() == "true"
)

BASE_DIR = Path(__file__).parent
DATABASE = BASE_DIR / "users.db"
USER_DATA_DIR = BASE_DIR / "user_data"

HEADERS = ["date", "description", "amount", "type", "category"]


# ==========================================
# DATABASE
# ==========================================

def get_db():
    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row
    return connection


def initialize_database():

    with get_db() as connection:

        connection.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                password TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)

    USER_DATA_DIR.mkdir(exist_ok=True)


initialize_database()


# ==========================================
# USER DATA STORAGE
# ==========================================

def get_user_folder(user_id):

    folder = USER_DATA_DIR / str(user_id)
    folder.mkdir(parents=True, exist_ok=True)

    return folder


def get_user_transaction_file(user_id):

    return get_user_folder(user_id) / "transactions.csv"


def get_user_budget_file(user_id):

    return get_user_folder(user_id) / "budgets.json"


def initialize_user_files(user_id, first_user=False):

    folder = get_user_folder(user_id)

    transaction_file = folder / "transactions.csv"
    budget_file = folder / "budgets.json"

    if first_user:

        # Copy existing transactions without deleting originals.
        original_transactions = Path(main.TRANSACTION_FILE)

        if original_transactions.exists():
            shutil.copy2(original_transactions, transaction_file)

        # Copy existing budgets without deleting originals.
        original_budgets = Path(main.BUDGET_FILE)

        if original_budgets.exists():
            shutil.copy2(original_budgets, budget_file)

    if not transaction_file.exists():

        with open(transaction_file, "w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(HEADERS)

    if not budget_file.exists():

        with open(budget_file, "w", encoding="utf-8") as file:
            json.dump({}, file, indent=4)


def load_user_transactions(user_id):

    transaction_file = get_user_transaction_file(user_id)

    transactions = []

    with open(transaction_file, "r", newline="", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        for item in reader:

            try:
                item["amount"] = float(item["amount"])
                transactions.append(item)

            except (ValueError, TypeError, KeyError):
                continue

    return transactions


def save_user_transactions(user_id, transactions):

    transaction_file = get_user_transaction_file(user_id)

    with open(transaction_file, "w", newline="", encoding="utf-8") as file:

        writer = csv.DictWriter(file, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(transactions)


# ==========================================
# AUTHENTICATION
# ==========================================

def login_required(function):

    @wraps(function)
    def decorated_function(*args, **kwargs):

        if "user_id" not in session:
            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return decorated_function


@app.before_request
def protect_pages():

    public_endpoints = {
        "login",
        "signup",
        "static"
    }

    if request.endpoint is None:
        return

    if request.endpoint not in public_endpoints:
        if "user_id" not in session:
            return redirect(url_for("login"))


@app.route("/signup", methods=["GET", "POST"])
def signup():

    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if len(username) < 3:
            flash("Username must contain at least 3 characters.")
            return redirect(url_for("signup"))

        if len(username) > 30:
            flash("Username must not exceed 30 characters.")
            return redirect(url_for("signup"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("signup"))

        with get_db() as connection:

            existing_user = connection.execute(
                "SELECT id FROM users WHERE username = ?",
                (username,)
            ).fetchone()

            if existing_user:
                flash("Username already exists. Please choose another.")
                return redirect(url_for("signup"))

            user_count = connection.execute(
                "SELECT COUNT(*) FROM users"
            ).fetchone()[0]

            password_hash = generate_password_hash(password)

            cursor = connection.execute(
                """
                INSERT INTO users (username, password, created_at)
                VALUES (?, ?, ?)
                """,
                (
                    username,
                    password_hash,
                    datetime.now().isoformat()
                )
            )

            user_id = cursor.lastrowid

        # The first account inherits the existing financial records.
        initialize_user_files(
            user_id,
            first_user=(user_count == 0)
        )

        session.clear()
        session["user_id"] = user_id
        session["username"] = username

        flash("Account created successfully!")
        return redirect(url_for("home"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():

    if "user_id" in session:
        return redirect(url_for("home"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        with get_db() as connection:

            user = connection.execute(
                "SELECT * FROM users WHERE username = ?",
                (username,)
            ).fetchone()

        if user and check_password_hash(user["password"], password):

            session.clear()
            session["user_id"] = user["id"]
            session["username"] = user["username"]

            return redirect(url_for("home"))

        flash("Invalid username or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():

    session.clear()
    flash("You have been logged out.")

    return redirect(url_for("login"))


# ==========================================
# DASHBOARD
# ==========================================

@app.route("/")
@login_required
def home():

    user_id = session["user_id"]
    transactions = load_user_transactions(user_id)

    income = sum(
        item["amount"] for item in transactions
        if item["type"] == "income"
    )

    expenses = sum(
        item["amount"] for item in transactions
        if item["type"] == "expense"
    )

    balance = income - expenses

    savings_rate = (
        (balance / income) * 100 if income > 0 else 0
    )

    search_query = request.args.get("search", "").strip().lower()
    type_filter = request.args.get("type", "").strip().lower()
    category_filter = request.args.get("category", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    display_transactions = [
        {**item, "row_index": index}
        for index, item in enumerate(transactions)
    ]

    display_transactions.reverse()

    if search_query:

        display_transactions = [
            item for item in display_transactions
            if search_query in item["description"].lower()
            or search_query in item["category"].lower()
        ]

    if type_filter in ["income", "expense"]:

        display_transactions = [
            item for item in display_transactions
            if item["type"].lower() == type_filter
        ]

    if category_filter:

        display_transactions = [
            item for item in display_transactions
            if item["category"].lower() == category_filter.lower()
        ]

    if date_from:

        display_transactions = [
            item for item in display_transactions
            if item["date"] >= date_from
        ]

    if date_to:

        display_transactions = [
            item for item in display_transactions
            if item["date"] <= date_to
        ]

    categories = [
        "Food", "Shopping", "Transport", "Bills",
        "Entertainment", "Education", "Health",
        "Income", "Other"
    ]

    category_expenses = defaultdict(float)

    for item in transactions:

        if item["type"] == "expense":
            category_expenses[item["category"]] += item["amount"]

    expense_labels = list(category_expenses.keys())
    expense_values = list(category_expenses.values())

    monthly_data = defaultdict(
        lambda: {"income": 0, "expenses": 0}
    )

    for item in transactions:

        month = item["date"][:7]

        if item["type"] == "income":
            monthly_data[month]["income"] += item["amount"]

        elif item["type"] == "expense":
            monthly_data[month]["expenses"] += item["amount"]

    current = datetime.now()
    month_labels = []

    for i in range(5, -1, -1):

        year = current.year
        month = current.month - i

        while month <= 0:
            month += 12
            year -= 1

        month_labels.append(f"{year}-{month:02d}")

    monthly_income_values = [
        monthly_data[month]["income"] for month in month_labels
    ]

    monthly_expense_values = [
        monthly_data[month]["expenses"] for month in month_labels
    ]

    return render_template(
        "index.html",
        income=income,
        expenses=expenses,
        balance=balance,
        savings_rate=savings_rate,
        transactions=display_transactions,
        search_query=search_query,
        type_filter=type_filter,
        category_filter=category_filter,
        date_from=date_from,
        date_to=date_to,
        categories=categories,
        expense_labels=expense_labels,
        expense_values=expense_values,
        month_labels=month_labels,
        monthly_income_values=monthly_income_values,
        monthly_expense_values=monthly_expense_values,
        username=session.get("username")
    )


# ==========================================
# ADD TRANSACTION
# ==========================================

@app.route("/add", methods=["POST"])
@login_required
def add():

    date = request.form.get("date", "").strip()
    description = request.form.get("description", "").strip()
    amount = request.form.get("amount", "").strip()
    transaction_type = request.form.get("type", "").strip()
    category = request.form.get("category", "").strip()

    try:

        datetime.strptime(date, "%Y-%m-%d")
        amount = float(amount)

        if amount <= 0:
            raise ValueError

        if transaction_type not in ["income", "expense"]:
            raise ValueError

        if not description or not category:
            raise ValueError

    except ValueError:

        flash("Please enter valid transaction details.")
        return redirect(url_for("home"))

    transactions = load_user_transactions(session["user_id"])

    transactions.append({
        "date": date,
        "description": description,
        "amount": amount,
        "type": transaction_type,
        "category": category
    })

    save_user_transactions(session["user_id"], transactions)

    flash("Transaction added successfully!")

    return redirect(url_for("home"))


# ==========================================
# DELETE TRANSACTION
# ==========================================

@app.route("/delete/<int:index>", methods=["POST"])
@login_required
def delete(index):

    user_id = session["user_id"]
    transactions = load_user_transactions(user_id)

    if index < 0 or index >= len(transactions):

        flash("Transaction not found.")
        return redirect(url_for("home"))

    transactions.pop(index)

    save_user_transactions(user_id, transactions)

    flash("Transaction deleted successfully!")

    return redirect(url_for("home"))


# ==========================================
# EDIT TRANSACTION
# ==========================================

@app.route("/edit/<int:index>", methods=["GET", "POST"])
@login_required
def edit(index):

    user_id = session["user_id"]
    transactions = load_user_transactions(user_id)

    if index < 0 or index >= len(transactions):

        flash("Transaction not found.")
        return redirect(url_for("home"))

    transaction = transactions[index]

    if request.method == "POST":

        date = request.form.get("date", "").strip()
        description = request.form.get("description", "").strip()
        amount = request.form.get("amount", "").strip()
        transaction_type = request.form.get("type", "").strip()
        category = request.form.get("category", "").strip()

        try:

            datetime.strptime(date, "%Y-%m-%d")
            amount = float(amount)

            if amount <= 0:
                raise ValueError

            if transaction_type not in ["income", "expense"]:
                raise ValueError

            if not description or not category:
                raise ValueError

        except ValueError:

            flash("Please enter valid transaction details.")
            return redirect(url_for("edit", index=index))

        transaction.update({
            "date": date,
            "description": description,
            "amount": amount,
            "type": transaction_type,
            "category": category
        })

        save_user_transactions(user_id, transactions)

        flash("Transaction updated successfully!")

        return redirect(url_for("home"))

    return render_template(
        "edit.html",
        transaction=transaction,
        index=index
    )


# ==========================================
# MONTHLY REPORT
# ==========================================

@app.route("/monthly-report")
@login_required
def monthly_report():

    transactions = load_user_transactions(session["user_id"])

    selected_month = request.args.get(
        "month",
        datetime.now().strftime("%Y-%m")
    )

    try:
        datetime.strptime(selected_month, "%Y-%m")

    except ValueError:

        flash("Please select a valid month.")
        return redirect(url_for("home"))

    monthly_transactions = [
        item for item in transactions
        if item["date"].startswith(selected_month)
    ]

    monthly_income = sum(
        item["amount"] for item in monthly_transactions
        if item["type"] == "income"
    )

    monthly_expenses = sum(
        item["amount"] for item in monthly_transactions
        if item["type"] == "expense"
    )

    monthly_savings = monthly_income - monthly_expenses

    savings_rate = (
        (monthly_savings / monthly_income) * 100
        if monthly_income > 0 else 0
    )

    return render_template(
        "monthly_report.html",
        transactions=monthly_transactions[::-1],
        selected_month=selected_month,
        monthly_income=monthly_income,
        monthly_expenses=monthly_expenses,
        monthly_savings=monthly_savings,
        savings_rate=savings_rate
    )


# ==========================================
# DOWNLOAD PDF REPORT
# ==========================================

@app.route("/download-report")
@login_required
def download_report():

    selected_month = request.args.get(
        "month",
        datetime.now().strftime("%Y-%m")
    )

    try:
        datetime.strptime(selected_month, "%Y-%m")

    except ValueError:

        flash("Please select a valid month.")
        return redirect(url_for("monthly_report"))

    transactions = load_user_transactions(session["user_id"])

    monthly_transactions = [
        item for item in transactions
        if item["date"].startswith(selected_month)
    ]

    monthly_income = sum(
        item["amount"] for item in monthly_transactions
        if item["type"] == "income"
    )

    monthly_expenses = sum(
        item["amount"] for item in monthly_transactions
        if item["type"] == "expense"
    )

    monthly_savings = monthly_income - monthly_expenses

    savings_rate = (
        (monthly_savings / monthly_income) * 100
        if monthly_income > 0 else 0
    )

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4)
    )

    styles = getSampleStyleSheet()
    content = []

    content.append(
        Paragraph(
            "Personal Spending Intelligence",
            styles["Title"]
        )
    )

    content.append(
        Paragraph(
            f"Monthly Financial Report - {selected_month}",
            styles["Heading2"]
        )
    )

    content.append(Spacer(1, 20))

    summary_data = [
        ["Financial Summary", "Amount"],
        ["Total Income", f"Rs. {monthly_income:.2f}"],
        ["Total Expenses", f"Rs. {monthly_expenses:.2f}"],
        ["Monthly Savings", f"Rs. {monthly_savings:.2f}"],
        ["Savings Rate", f"{savings_rate:.1f}%"]
    ]

    summary_table = Table(summary_data)

    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 8),
    ]))

    content.append(summary_table)
    content.append(Spacer(1, 25))

    content.append(
        Paragraph("Transaction Details", styles["Heading2"])
    )

    transaction_data = [
        ["Date", "Description", "Category", "Type", "Amount"]
    ]

    for item in monthly_transactions:

        transaction_data.append([
            item["date"],
            item["description"],
            item["category"],
            item["type"].capitalize(),
            f"Rs. {item['amount']:.2f}"
        ])

    if not monthly_transactions:

        transaction_data.append([
            "-", "No transactions found", "-", "-", "-"
        ])

    transaction_table = Table(
        transaction_data,
        repeatRows=1
    )

    transaction_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.navy),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("PADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    content.append(transaction_table)

    document.build(content)

    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"monthly_report_{selected_month}.pdf",
        mimetype="application/pdf"
    )


# ==========================================
# RUN APPLICATION
# ==========================================

if __name__ == "__main__":
    app.run(debug=True)
