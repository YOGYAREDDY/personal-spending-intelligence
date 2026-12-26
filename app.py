
from flask import Flask, render_template, request, redirect, url_for, flash
import main
import csv
from datetime import datetime
from io import BytesIO
from collections import defaultdict

from flask import send_file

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

app = Flask(__name__)
app.secret_key = "spending-intelligence"


@app.route("/")
def home():

    transactions = main.load_transactions()

    # Financial calculations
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

    # Search and filter values
    search_query = request.args.get("search", "").strip().lower()
    type_filter = request.args.get("type", "").strip().lower()
    category_filter = request.args.get("category", "").strip()
    date_from = request.args.get("date_from", "").strip()
    date_to = request.args.get("date_to", "").strip()

    # Preserve original CSV row indexes
    display_transactions = [
        {**item, "row_index": index}
        for index, item in enumerate(transactions)
    ]

    # Newest transactions first
    display_transactions.reverse()

    # Search by description or category
    if search_query:
        display_transactions = [
            item for item in display_transactions
            if search_query in item["description"].lower()
            or search_query in item["category"].lower()
        ]

    # Filter by transaction type
    if type_filter in ["income", "expense"]:
        display_transactions = [
            item for item in display_transactions
            if item["type"].lower() == type_filter
        ]

    # Filter by category
    if category_filter:
        display_transactions = [
            item for item in display_transactions
            if item["category"].lower() == category_filter.lower()
        ]

    # Filter by starting date
    if date_from:
        display_transactions = [
            item for item in display_transactions
            if item["date"] >= date_from
        ]

    # Filter by ending date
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

    # 1. Expense breakdown by category
    category_expenses = defaultdict(float)

    for item in transactions:
        if item["type"] == "expense":
            category_expenses[item["category"]] += item["amount"]

    expense_labels = list(category_expenses.keys())
    expense_values = list(category_expenses.values())

    # 2. Monthly income and expenses for the last 6 months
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
        monthly_expense_values=monthly_expense_values
    )


@app.route("/add", methods=["POST"])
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

    with open(main.TRANSACTION_FILE, "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([
            date,
            description,
            amount,
            transaction_type,
            category
        ])

    flash("Transaction added successfully!")
    return redirect(url_for("home"))


@app.route("/delete/<int:index>", methods=["POST"])
def delete(index):

    with open(main.TRANSACTION_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)
        headers = reader.fieldnames
        transactions = list(reader)

    if headers is None or index < 0 or index >= len(transactions):
        flash("Transaction not found.")
        return redirect(url_for("home"))

    transactions.pop(index)

    with open(main.TRANSACTION_FILE, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=headers)
        writer.writeheader()
        writer.writerows(transactions)

    flash("Transaction deleted successfully!")
    return redirect(url_for("home"))


@app.route("/edit/<int:index>", methods=["GET", "POST"])
def edit(index):

    with open(main.TRANSACTION_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)
        headers = reader.fieldnames
        transactions = list(reader)

    if headers is None or index < 0 or index >= len(transactions):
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
            "amount": str(amount),
            "type": transaction_type,
            "category": category
        })

        with open(main.TRANSACTION_FILE, "w", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=headers)
            writer.writeheader()
            writer.writerows(transactions)

        flash("Transaction updated successfully!")
        return redirect(url_for("home"))

    return render_template(
        "edit.html",
        transaction=transaction,
        index=index
    )


@app.route("/monthly-report")
def monthly_report():

    transactions = main.load_transactions()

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


@app.route("/download-report")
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

    transactions = main.load_transactions()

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


if __name__ == "__main__":
    app.run(debug=True)
