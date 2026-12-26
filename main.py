
import csv
import json
from pathlib import Path
from datetime import datetime
from collections import defaultdict
import matplotlib.pyplot as plt
import shutil


# ==========================================
# FILE CONFIGURATION
# ==========================================

BASE_DIR = Path(__file__).parent
TRANSACTION_FILE = BASE_DIR / "transactions.csv"
BUDGET_FILE = BASE_DIR / "budgets.json"

HEADERS = ["date", "description", "amount", "type", "category"]


# ==========================================
# INITIALIZE FILES
# ==========================================

def initialize_files():

    if not TRANSACTION_FILE.exists():
        with open(TRANSACTION_FILE, "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(HEADERS)

    if not BUDGET_FILE.exists():
        with open(BUDGET_FILE, "w") as file:
            json.dump({}, file, indent=4)


# ==========================================
# LOAD TRANSACTIONS
# ==========================================

def load_transactions():

    transactions = []

    if not TRANSACTION_FILE.exists():
        initialize_files()

    with open(TRANSACTION_FILE, "r", newline="") as file:
        reader = csv.DictReader(file)

        for row in reader:
            try:
                row["amount"] = float(row["amount"])
                transactions.append(row)
            except (ValueError, KeyError, TypeError):
                continue

    return transactions


# ==========================================
# ADD TRANSACTION
# ==========================================

def add_transaction():

    print("\n--- ADD TRANSACTION ---")

    date = input("Enter date (YYYY-MM-DD): ")

    try:
        datetime.strptime(date, "%Y-%m-%d")
    except ValueError:
        print("Invalid date format!")
        return

    description = input("Enter description: ")

    try:
        amount = float(input("Enter amount: "))

        if amount <= 0:
            print("Amount must be greater than zero.")
            return

    except ValueError:
        print("Please enter a valid amount.")
        return

    transaction_type = input("Enter type (income/expense): ").lower()

    if transaction_type not in ["income", "expense"]:
        print("Invalid transaction type!")
        return

    category = input("Enter category: ").strip()

    if not description.strip() or not category:
        print("Description and category cannot be empty.")
        return

    with open(TRANSACTION_FILE, "a", newline="") as file:
        writer = csv.writer(file, lineterminator="\n")

        writer.writerow([
            date,
            description,
            amount,
            transaction_type,
            category
        ])

    print("\nTransaction added successfully!")


# ==========================================
# VIEW TRANSACTIONS
# ==========================================

def view_transactions():

    transactions = load_transactions()

    print("\n--- ALL TRANSACTIONS ---")

    if not transactions:
        print("No transactions found.")
        return

    for index, item in enumerate(transactions, start=1):

        print(
            f"{index}. {item['date']} | "
            f"{item['description']} | "
            f"₹{item['amount']:.2f} | "
            f"{item['type']} | "
            f"{item['category']}"
        )


# ==========================================
# DELETE TRANSACTION
# ==========================================

def delete_transaction():

    transactions = load_transactions()

    if not transactions:
        print("No transactions available.")
        return

    view_transactions()

    try:
        choice = int(input("\nEnter transaction number to delete: "))

        if choice < 1 or choice > len(transactions):
            print("Invalid transaction number.")
            return

    except ValueError:
        print("Please enter a valid number.")
        return

    deleted = transactions.pop(choice - 1)

    with open(TRANSACTION_FILE, "w", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=HEADERS)
        writer.writeheader()
        writer.writerows(transactions)

    print(f"\nDeleted: {deleted['description']}")


# ==========================================
# FINANCIAL SUMMARY
# ==========================================

def financial_summary():

    transactions = load_transactions()

    income = sum(
        item["amount"]
        for item in transactions
        if item["type"] == "income"
    )

    expenses = sum(
        item["amount"]
        for item in transactions
        if item["type"] == "expense"
    )

    balance = income - expenses

    print("\n--- FINANCIAL SUMMARY ---")
    print(f"Total Income   : ₹{income:.2f}")
    print(f"Total Expenses : ₹{expenses:.2f}")
    print(f"Remaining Balance: ₹{balance:.2f}")


# ==========================================
# CATEGORY ANALYSIS
# ==========================================

def category_analysis():

    transactions = load_transactions()

    category_totals = defaultdict(float)

    for item in transactions:

        if item["type"] == "expense":
            category_totals[item["category"]] += item["amount"]

    print("\n--- CATEGORY ANALYSIS ---")

    if not category_totals:
        print("No expense data available.")
        return

    for category, amount in sorted(
        category_totals.items(),
        key=lambda item: item[1],
        reverse=True
    ):

        print(f"{category}: ₹{amount:.2f}")

    highest_category = max(
        category_totals,
        key=category_totals.get
    )

    print(f"\nHighest Spending Category: {highest_category}")


# ==========================================
# MONTHLY REPORT
# ==========================================

def monthly_report():

    month = input("Enter month (YYYY-MM): ")

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Invalid month format!")
        return

    transactions = load_transactions()

    income = 0
    expenses = 0

    for item in transactions:

        if item["date"].startswith(month):

            if item["type"] == "income":
                income += item["amount"]

            elif item["type"] == "expense":
                expenses += item["amount"]

    print(f"\n--- MONTHLY REPORT: {month} ---")
    print(f"Income   : ₹{income:.2f}")
    print(f"Expenses : ₹{expenses:.2f}")
    print(f"Balance  : ₹{income - expenses:.2f}")


# ==========================================
# LOAD BUDGETS
# ==========================================

def load_budgets():

    try:
        with open(BUDGET_FILE, "r") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


# ==========================================
# SET MONTHLY BUDGET
# ==========================================

def set_budget():

    month = input("Enter month (YYYY-MM): ")

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Invalid month format!")
        return

    category = input("Enter category: ").strip()

    if not category:
        print("Category cannot be empty.")
        return

    try:
        budget = float(input("Enter monthly budget: "))

        if budget <= 0:
            print("Budget must be greater than zero.")
            return

    except ValueError:
        print("Please enter a valid amount.")
        return

    budgets = load_budgets()

    if month not in budgets:
        budgets[month] = {}

    budgets[month][category] = budget

    with open(BUDGET_FILE, "w") as file:
        json.dump(budgets, file, indent=4)

    print("\nBudget saved successfully!")


# ==========================================
# BUDGET MONITORING
# ==========================================

def budget_analysis():

    month = input("Enter month (YYYY-MM): ")

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Invalid month format!")
        return

    budgets = load_budgets()

    if month not in budgets or not budgets[month]:
        print("No budgets set for this month.")
        return

    transactions = load_transactions()

    spending = defaultdict(float)

    for item in transactions:

        if (
            item["date"].startswith(month)
            and item["type"] == "expense"
        ):
            spending[item["category"]] += item["amount"]

    print(f"\n--- BUDGET MONITORING: {month} ---")

    for category, budget in budgets[month].items():

        spent = spending[category]
        remaining = budget - spent

        print(f"\nCategory: {category}")
        print(f"Budget  : ₹{budget:.2f}")
        print(f"Spent   : ₹{spent:.2f}")
        print(f"Remaining: ₹{remaining:.2f}")

        if remaining < 0:
            print("WARNING: Budget exceeded!")

        elif remaining == 0:
            print("Budget fully used.")

        else:
            print("Within budget.")


# ==========================================
# UNUSUAL EXPENSE DETECTION
# ==========================================

def detect_unusual_expenses():

    transactions = load_transactions()

    expenses = [
        item for item in transactions
        if item["type"] == "expense"
    ]

    print("\n--- UNUSUAL EXPENSE DETECTION ---")

    if len(expenses) < 2:
        print("Not enough expense data to detect unusual spending.")
        return

    average = sum(
        item["amount"] for item in expenses
    ) / len(expenses)

    threshold = average * 1.5

    unusual = [
        item for item in expenses
        if item["amount"] > threshold
    ]

    print(f"Average Expense: ₹{average:.2f}")
    print(f"Detection Threshold: ₹{threshold:.2f}")

    if not unusual:
        print("\nNo unusual expenses detected.")
        return

    print("\nUnusual Expenses Found:")

    for item in unusual:

        print(
            f"{item['date']} | "
            f"{item['description']} | "
            f"₹{item['amount']:.2f} | "
            f"{item['category']}"
        )


# ==========================================
# SPENDING CHART
# ==========================================

def spending_chart():

    transactions = load_transactions()

    category_totals = defaultdict(float)

    for item in transactions:

        if item["type"] == "expense":
            category_totals[item["category"]] += item["amount"]

    if not category_totals:
        print("No expense data available.")
        return

    categories = list(category_totals.keys())
    amounts = list(category_totals.values())

    plt.figure(figsize=(9, 7))

    plt.pie(
        amounts,
        labels=categories,
        autopct="%1.1f%%",
        startangle=90
    )

    plt.title("Personal Spending Distribution")
    plt.axis("equal")
    plt.show()


def monthly_comparison_chart():

    transactions = load_transactions()

    month = input("Enter month (YYYY-MM): ")

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Invalid month format!")
        return

    income = 0
    expenses = 0

    for item in transactions:

        if item["date"].startswith(month):

            if item["type"] == "income":
                income += item["amount"]

            elif item["type"] == "expense":
                expenses += item["amount"]

    if income == 0 and expenses == 0:
        print("No transactions found for this month.")
        return

    categories = ["Income", "Expenses"]
    amounts = [income, expenses]

    plt.figure(figsize=(8, 5))

    plt.bar(categories, amounts)

    plt.title(f"Income vs Expenses - {month}")
    plt.ylabel("Amount (₹)")
    plt.xlabel("Financial Category")

    plt.grid(axis="y", linestyle="--", alpha=0.5)

    plt.show()



def savings_analysis():

    transactions = load_transactions()

    income = sum(
        item["amount"]
        for item in transactions
        if item["type"] == "income"
    )

    expenses = sum(
        item["amount"]
        for item in transactions
        if item["type"] == "expense"
    )

    savings = income - expenses

    print("\n========== SAVINGS ANALYSIS ==========")

    print(f"Total Income   : ₹{income:.2f}")
    print(f"Total Expenses : ₹{expenses:.2f}")
    print(f"Total Savings  : ₹{savings:.2f}")

    if income == 0:
        print("Savings rate cannot be calculated because income is zero.")
        return

    savings_rate = (savings / income) * 100

    print(f"Savings Rate   : {savings_rate:.2f}%")

    if savings < 0:
        print("Financial Insight: Your expenses exceed your income.")

    elif savings_rate >= 30:
        print("Financial Insight: Excellent! You have a strong savings rate.")

    elif savings_rate >= 15:
        print("Financial Insight: Good! You are maintaining savings.")

    elif savings_rate > 0:
        print("Financial Insight: You are saving, but try to improve it.")

    else:
        print("Financial Insight: You have used all your income.")


    
def spending_insights():

    transactions = load_transactions()

    category_totals = defaultdict(float)

    expenses = []

    for item in transactions:

        if item["type"] == "expense":
            category_totals[item["category"]] += item["amount"]
            expenses.append(item["amount"])

    print("\n========== SPENDING INSIGHTS ==========")

    if not expenses:
        print("No expense data available.")
        return

    highest = max(category_totals, key=category_totals.get)
    lowest = min(category_totals, key=category_totals.get)

    total_expenses = sum(expenses)
    average_expense = total_expenses / len(expenses)

    highest_share = (
        category_totals[highest] / total_expenses
    ) * 100

    print(f"Total Expenses: ₹{total_expenses:.2f}")
    print(f"Average Expense: ₹{average_expense:.2f}")

    print(f"\nHighest Spending Category: {highest}")
    print(f"Amount: ₹{category_totals[highest]:.2f}")

    print(f"\nLowest Spending Category: {lowest}")
    print(f"Amount: ₹{category_totals[lowest]:.2f}")

    print(
        f"\n{highest} accounts for "
        f"{highest_share:.2f}% of your expenses."
    )

    if highest_share > 50:
        print("Insight: More than half your spending is in one category.")
    else:
        print("Insight: Your spending is distributed across categories.")


    
def smart_recommendations():

    transactions = load_transactions()

    category_totals = defaultdict(float)

    expenses = [
        item for item in transactions
        if item["type"] == "expense"
    ]

    total_expenses = sum(
        item["amount"] for item in expenses
    )

    print("\n========== SMART RECOMMENDATIONS ==========")

    if total_expenses == 0:
        print("No expense data available.")
        return

    print("\nSpending Recommendations:")

    found = False

    for item in expenses:
        category_totals[item["category"]] += item["amount"]

    for category, amount in category_totals.items():

        percentage = (amount / total_expenses) * 100

        if percentage > 30:
            print(
                f"- Review your {category} spending. "
                f"It accounts for {percentage:.2f}% of expenses."
            )
            found = True

    average = total_expenses / len(expenses)

    for item in expenses:

        if item["amount"] > average * 1.5:
            print(
                f"- Review the expense '{item['description']}' "
                f"of ₹{item['amount']:.2f}."
            )
            found = True

    if not found:
        print("Your spending looks reasonably distributed.")

    print("\nTotal Expenses: ₹{:.2f}".format(total_expenses))



def monthly_spending_trends():

    transactions = load_transactions()

    monthly_expenses = defaultdict(float)

    for item in transactions:

        if item["type"] == "expense":

            month = item["date"][:7]

            monthly_expenses[month] += item["amount"]

    print("\n========== MONTHLY SPENDING TRENDS ==========")

    if not monthly_expenses:
        print("No expense data available.")
        return

    months = sorted(monthly_expenses.keys())

    for month in months:
        print(
            f"{month}: ₹{monthly_expenses[month]:.2f}"
        )

    highest_month = max(
        monthly_expenses,
        key=monthly_expenses.get
    )

    lowest_month = min(
        monthly_expenses,
        key=monthly_expenses.get
    )

    print(f"\nHighest Spending Month: {highest_month}")
    print(f"Amount: ₹{monthly_expenses[highest_month]:.2f}")

    print(f"\nLowest Spending Month: {lowest_month}")
    print(f"Amount: ₹{monthly_expenses[lowest_month]:.2f}")

    plt.figure(figsize=(9, 5))

    plt.bar(
        months,
        [monthly_expenses[month] for month in months]
    )

    plt.title("Monthly Spending Trends")
    plt.xlabel("Month")
    plt.ylabel("Expenses (₹)")
    plt.xticks(rotation=45)
    plt.tight_layout()
    plt.show()



def financial_health_score():

    transactions = load_transactions()
    budgets = load_budgets()

    income = sum(
        item["amount"] for item in transactions
        if item["type"] == "income"
    )

    expenses = sum(
        item["amount"] for item in transactions
        if item["type"] == "expense"
    )

    print("\n========== FINANCIAL HEALTH SCORE ==========")

    if income <= 0:
        print("Cannot calculate score without income data.")
        return

    savings_rate = ((income - expenses) / income) * 100

    # Savings score: maximum 40 points
    savings_score = max(0, min(40, savings_rate / 30 * 40))

    # Budget score: maximum 40 points
    budget_score = 40

    current_month = datetime.now().strftime("%Y-%m")
    current_budgets = budgets.get(current_month, {})

    if current_budgets:

        spending = defaultdict(float)

        for item in transactions:

            if (
                item["date"].startswith(current_month)
                and item["type"] == "expense"
            ):
                spending[item["category"]] += item["amount"]

        exceeded = sum(
            1 for category, budget in current_budgets.items()
            if spending[category] > budget
        )

        budget_score = 40 * (
            1 - exceeded / len(current_budgets)
        )

    # Spending distribution score: maximum 20 points
    category_totals = defaultdict(float)

    for item in transactions:

        if item["type"] == "expense":
            category_totals[item["category"]] += item["amount"]

    if category_totals and expenses > 0:

        largest_share = max(category_totals.values()) / expenses

        distribution_score = max(
            0,
            20 * (1 - largest_share)
        )

    else:
        distribution_score = 0

    total_score = round(
        savings_score + budget_score + distribution_score
    )

    print(f"Savings Score: {savings_score:.1f}/40")
    print(f"Budget Score: {budget_score:.1f}/40")
    print(f"Distribution Score: {distribution_score:.1f}/20")

    print("\nFinancial Health Score:", total_score, "/100")

    if total_score >= 80:
        print("Excellent financial health!")
    elif total_score >= 60:
        print("Good financial health.")
    elif total_score >= 40:
        print("Moderate financial health. Improvement is possible.")
    else:
        print("Needs attention. Review your financial habits.")


    
def export_financial_report():

    transactions = load_transactions()

    income = sum(
        item["amount"] for item in transactions
        if item["type"] == "income"
    )

    expenses = sum(
        item["amount"] for item in transactions
        if item["type"] == "expense"
    )

    savings = income - expenses

    category_totals = defaultdict(float)

    for item in transactions:
        if item["type"] == "expense":
            category_totals[item["category"]] += item["amount"]

    report_file = BASE_DIR / "financial_report.csv"

    with open(report_file, "w", newline="", encoding="utf-8") as file:

        writer = csv.writer(file)

        writer.writerow(["PERSONAL SPENDING INTELLIGENCE REPORT"])
        writer.writerow(["Generated On", datetime.now().strftime("%Y-%m-%d %H:%M:%S")])
        writer.writerow([])
        writer.writerow(["Financial Summary"])
        writer.writerow(["Total Income", income])
        writer.writerow(["Total Expenses", expenses])
        writer.writerow(["Savings", savings])
        writer.writerow([])
        writer.writerow(["Category", "Total Expenses"])

        for category, amount in category_totals.items():
            writer.writerow([category, amount])

    print("\nFinancial report exported successfully!")
    print("File location:", report_file)


def search_transactions():

    transactions = load_transactions()

    keyword = input(
        "Enter description or category to search: "
    ).strip().lower()

    if not keyword:
        print("Please enter a search keyword.")
        return

    results = []

    for item in transactions:

        if (
            keyword in item["description"].lower()
            or keyword in item["category"].lower()
        ):
            results.append(item)

    print("\n========== SEARCH RESULTS ==========")

    if not results:
        print("No matching transactions found.")
        return

    for index, item in enumerate(results, start=1):

        print(
            f"{index}. {item['date']} | "
            f"{item['description']} | "
            f"₹{item['amount']:.2f} | "
            f"{item['type']} | "
            f"{item['category']}"
        )

    print(f"\nTotal matching transactions: {len(results)}")



def filter_transactions_by_date():

    transactions = load_transactions()

    print("\n========== DATE RANGE FILTER ==========")

    start_date = input("Enter start date (YYYY-MM-DD): ")
    end_date = input("Enter end date (YYYY-MM-DD): ")

    try:
        start = datetime.strptime(start_date, "%Y-%m-%d").date()
        end = datetime.strptime(end_date, "%Y-%m-%d").date()

        if start > end:
            print("Start date cannot be after end date.")
            return

    except ValueError:
        print("Invalid date format!")
        return

    results = []

    for item in transactions:

        transaction_date = datetime.strptime(
            item["date"], "%Y-%m-%d"
        ).date()

        if start <= transaction_date <= end:
            results.append(item)

    if not results:
        print("No transactions found in this date range.")
        return

    print("\n--- FILTERED TRANSACTIONS ---")

    for index, item in enumerate(results, start=1):

        print(
            f"{index}. {item['date']} | "
            f"{item['description']} | "
            f"₹{item['amount']:.2f} | "
            f"{item['type']} | "
            f"{item['category']}"
        )

    print(f"\nTotal transactions found: {len(results)}")



def filter_transactions_by_amount():

    transactions = load_transactions()

    print("\n========== AMOUNT RANGE FILTER ==========")

    try:
        minimum = float(input("Enter minimum amount: ₹"))
        maximum = float(input("Enter maximum amount: ₹"))

        if minimum < 0 or maximum < minimum:
            print("Invalid amount range.")
            return

    except ValueError:
        print("Please enter valid amounts.")
        return

    results = []

    for item in transactions:

        if minimum <= item["amount"] <= maximum:
            results.append(item)

    if not results:
        print("No transactions found in this amount range.")
        return

    print("\n--- FILTERED TRANSACTIONS ---")

    for index, item in enumerate(results, start=1):

        print(
            f"{index}. {item['date']} | "
            f"{item['description']} | "
            f"₹{item['amount']:.2f} | "
            f"{item['type']} | "
            f"{item['category']}"
        )

    print(f"\nTotal transactions found: {len(results)}")



def filter_by_transaction_type():

    transactions = load_transactions()

    print("\n========== TRANSACTION TYPE FILTER ==========")
    print("1. Income")
    print("2. Expenses")

    choice = input("Choose transaction type: ")

    if choice == "1":
        selected_type = "income"

    elif choice == "2":
        selected_type = "expense"

    else:
        print("Invalid choice!")
        return

    results = [
        item for item in transactions
        if item["type"] == selected_type
    ]

    if not results:
        print("No matching transactions found.")
        return

    total = sum(item["amount"] for item in results)

    print(f"\n--- {selected_type.upper()} TRANSACTIONS ---")

    for index, item in enumerate(results, start=1):

        print(
            f"{index}. {item['date']} | "
            f"{item['description']} | "
            f"₹{item['amount']:.2f} | "
            f"{item['category']}"
        )

    print(f"\nNumber of transactions: {len(results)}")
    print(f"Total {selected_type}: ₹{total:.2f}")


def sort_transactions():

    transactions = load_transactions()

    print("\n========== SORT TRANSACTIONS ==========")
    print("1. Highest Amount First")
    print("2. Lowest Amount First")
    print("3. Newest Transaction First")
    print("4. Oldest Transaction First")

    choice = input("Choose sorting method: ")

    if choice == "1":
        transactions.sort(
            key=lambda item: item["amount"],
            reverse=True
        )

    elif choice == "2":
        transactions.sort(
            key=lambda item: item["amount"]
        )

    elif choice == "3":
        transactions.sort(
            key=lambda item: item["date"],
            reverse=True
        )

    elif choice == "4":
        transactions.sort(
            key=lambda item: item["date"]
        )

    else:
        print("Invalid choice!")
        return

    print("\n--- SORTED TRANSACTIONS ---")

    for index, item in enumerate(transactions, start=1):

        print(
            f"{index}. {item['date']} | "
            f"{item['description']} | "
            f"₹{item['amount']:.2f} | "
            f"{item['type']} | "
            f"{item['category']}"
        )


    
def edit_transaction():

    transactions = load_transactions()

    if not transactions:
        print("No transactions available to edit.")
        return

    print("\n========== EDIT TRANSACTIONS ==========")

    for index, item in enumerate(transactions, start=1):
        print(
            f"{index}. {item['date']} | "
            f"{item['description']} | "
            f"₹{item['amount']:.2f} | "
            f"{item['type']} | "
            f"{item['category']}"
        )

    try:
        choice = int(input("\nEnter transaction number to edit: "))

        if choice < 1 or choice > len(transactions):
            print("Invalid transaction number!")
            return

    except ValueError:
        print("Please enter a valid number!")
        return

    transaction = transactions[choice - 1]

    print("\nPress Enter to keep the existing value.")

    new_date = input(
        f"Date ({transaction['date']}): "
    ).strip()

    if new_date:
        try:
            datetime.strptime(new_date, "%Y-%m-%d")
            transaction["date"] = new_date
        except ValueError:
            print("Invalid date format! Use YYYY-MM-DD.")
            return

    new_description = input(
        f"Description ({transaction['description']}): "
    ).strip()

    if new_description:
        transaction["description"] = new_description

    new_amount = input(
        f"Amount ({transaction['amount']}): "
    ).strip()

    if new_amount:
        try:
            amount = float(new_amount)

            if amount <= 0:
                print("Amount must be positive!")
                return

            transaction["amount"] = amount

        except ValueError:
            print("Invalid amount!")
            return

    new_type = input(
        f"Type ({transaction['type']}) [income/expense]: "
    ).strip().lower()

    if new_type:
        if new_type not in ["income", "expense"]:
            print("Invalid transaction type!")
            return

        transaction["type"] = new_type

    new_category = input(
        f"Category ({transaction['category']}): "
    ).strip()

    if new_category:
        transaction["category"] = new_category

    fieldnames = [
        "date", "description", "amount", "type", "category"
    ]

    with open(TRANSACTION_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            lineterminator="\n"
        )

        writer.writeheader()
        writer.writerows(transactions)

    print("\nTransaction updated successfully!")



def delete_all_transactions():

    transactions = load_transactions()

    if not transactions:
        print("\nNo transactions available.")
        return

    print("\n========== DELETE ALL TRANSACTIONS ==========")
    print(f"Total transactions: {len(transactions)}")

    confirmation = input(
        "Are you sure you want to delete ALL transactions? (yes/no): "
    ).strip().lower()

    if confirmation == "yes":

        fieldnames = [
            "date", "description", "amount", "type", "category"
        ]

        with open(TRANSACTION_FILE, "w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=fieldnames,
                lineterminator="\n"
            )
            writer.writeheader()

        print("\nAll transactions deleted successfully!")

    else:
        print("\nDeletion cancelled. Your data is safe.")

    
def backup_transactions():

    if not TRANSACTION_FILE.exists():
        print("Transaction file not found!")
        return

    backup_file = BASE_DIR / "transactions_backup.csv"

    shutil.copy2(TRANSACTION_FILE, backup_file)

    print("\nBackup created successfully!")
    print(f"Backup location: {backup_file}")


def restore_transactions():

    backup_file = BASE_DIR / "transactions_backup.csv"

    if not backup_file.exists():
        print("\nNo backup file found!")
        return

    confirmation = input(
        "Restoring will replace your current transactions. Continue? (yes/no): "
    ).strip().lower()

    if confirmation == "yes":

        shutil.copy2(backup_file, TRANSACTION_FILE)

        print("\nTransactions restored successfully!")

    else:
        print("\nRestore cancelled. Your current data is safe.")


    
def backup_transactions():

    if not TRANSACTION_FILE.exists():
        print("Transaction file not found!")
        return

    backup_file = BASE_DIR / "transactions_backup.csv"

    shutil.copy2(TRANSACTION_FILE, backup_file)

    print("\nBackup created successfully!")
    print(f"Backup location: {backup_file}")


def restore_transactions():

    backup_file = BASE_DIR / "transactions_backup.csv"

    if not backup_file.exists():
        print("\nNo backup file found!")
        return

    confirmation = input(
        "Restoring will replace your current transactions. Continue? (yes/no): "
    ).strip().lower()

    if confirmation == "yes":

        shutil.copy2(backup_file, TRANSACTION_FILE)

        print("\nTransactions restored successfully!")

    else:
        print("\nRestore cancelled. Your current data is safe.")

    
def validate_transactions():

    print("\n========== DATA VALIDATION ==========")

    if not TRANSACTION_FILE.exists():
        print("Transaction file not found!")
        return

    valid_count = 0
    invalid_count = 0

    with open(TRANSACTION_FILE, "r", newline="", encoding="utf-8") as file:

        reader = csv.DictReader(file)

        required_fields = [
            "date", "description", "amount", "type", "category"
        ]

        if not reader.fieldnames or not all(
            field in reader.fieldnames for field in required_fields
        ):
            print("Invalid CSV structure or missing columns!")
            return

        for row_number, row in enumerate(reader, start=2):

            errors = []

            try:
                datetime.strptime(row["date"], "%Y-%m-%d")
            except (ValueError, TypeError):
                errors.append("Invalid date")

            if not row["description"].strip():
                errors.append("Missing description")

            try:
                amount = float(row["amount"])

                if amount <= 0:
                    errors.append("Amount must be positive")

            except (ValueError, TypeError):
                errors.append("Invalid amount")

            if row["type"].strip().lower() not in ["income", "expense"]:
                errors.append("Invalid transaction type")

            if not row["category"].strip():
                errors.append("Missing category")

            if errors:
                invalid_count += 1
                print(f"\nRow {row_number}:")
                for error in errors:
                    print(f"- {error}")
            else:
                valid_count += 1

    print("\n========== VALIDATION SUMMARY ==========")
    print(f"Valid transactions: {valid_count}")
    print(f"Invalid transactions: {invalid_count}")

    if invalid_count == 0:
        print("All transactions passed validation!")

    
def detect_duplicate_transactions():

    transactions = load_transactions()

    print("\n========== DUPLICATE TRANSACTION DETECTION ==========")

    if not transactions:
        print("No transactions available.")
        return

    seen = set()
    duplicates = []

    for index, item in enumerate(transactions, start=1):

        key = (
            item["date"].strip(),
            item["description"].strip().lower(),
            float(item["amount"]),
            item["type"].strip().lower(),
            item["category"].strip().lower()
        )

        if key in seen:
            duplicates.append((index, item))
        else:
            seen.add(key)

    if duplicates:

        print("\nPossible duplicate transactions found:")

        for index, item in duplicates:
            print(
                f"{index}. {item['date']} | "
                f"{item['description']} | "
                f"₹{item['amount']:.2f} | "
                f"{item['type']} | "
                f"{item['category']}"
            )

        print(f"\nDuplicate records found: {len(duplicates)}")

    else:
        print("\nNo duplicate transactions found!")


    
def budget_comparison_chart():

    transactions = load_transactions()

    print("\n========== BUDGET VS ACTUAL SPENDING ==========")

    month = input("Enter month (YYYY-MM): ").strip()

    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Invalid month format!")
        return

    monthly_budgets = budgets.get(month, {})

    if not monthly_budgets:
        print("No budgets found for this month!")
        return

    actual_spending = defaultdict(float)

    for item in transactions:

        if item["date"][:7] == month and item["type"] == "expense":
            actual_spending[item["category"]] += float(item["amount"])

    categories = list(monthly_budgets.keys())

    budget_values = [
        float(monthly_budgets[category])
        for category in categories
    ]

    actual_values = [
        actual_spending.get(category, 0)
        for category in categories
    ]

    print("\n--- BUDGET COMPARISON ---")

    for category in categories:

        budget = float(monthly_budgets[category])
        actual = actual_spending.get(category, 0)

        print(f"\nCategory: {category}")
        print(f"Budget: ₹{budget:.2f}")
        print(f"Actual Spending: ₹{actual:.2f}")

        if actual > budget:
            print(f"Status: OVER BUDGET by ₹{actual - budget:.2f}")
        else:
            print(f"Status: WITHIN BUDGET")
            print(f"Remaining: ₹{budget - actual:.2f}")

    x = range(len(categories))
    width = 0.35

    plt.figure(figsize=(10, 5))

    plt.bar(
        [i - width / 2 for i in x],
        budget_values,
        width,
        label="Budget"
    )

    plt.bar(
        [i + width / 2 for i in x],
        actual_values,
        width,
        label="Actual Spending"
    )

    plt.xticks(list(x), categories)
    plt.ylabel("Amount (₹)")
    plt.title(f"Budget vs Actual Spending - {month}")
    plt.legend()
    plt.tight_layout()
    plt.show()


















# ==========================================
# MAIN MENU
# ==========================================

def main():

    initialize_files()

    while True:

        print("\n")
        print("=" * 48)
        print("       PERSONAL SPENDING INTELLIGENCE")
        print("=" * 48)

        print("1. Add Transaction")
        print("2. View Transactions")
        print("3. Delete Transaction")
        print("4. Financial Summary")
        print("5. Category Analysis")
        print("6. Monthly Report")
        print("7. Set Monthly Budget")
        print("8. Budget Monitoring")
        print("9. Detect Unusual Expenses")
        print("10. Exit")
        print("11. View Spending Chart")
        print("12. Monthly Income vs Expenses Chart")
        print("13. Savings Analysis")
        print("14. Intelligent Spending Insights")
        print("15. Smart Spending Recommendations")
        print("16. Monthly Spending Trends")
        print("17. Financial Health Score")
        print("18. Export Financial Report")
        print("19. Search Transactions")
        print("20. Filter Transactions by Date")
        print("21. Filter Transactions by Amount")
        print("22. Filter by Transaction Type")
        print("23. Sort Transactions")
        print("24. Edit Transaction")
        print("25. Delete All Transactions")
        print("26. Backup Transactions")
        print("27. Restore Transactions")
        print("28. Validate Transaction Data")
        print("29. Detect Duplicate Transactions")
        print("30. Budget vs Actual Spending Chart")
        print("=" * 48)

        choice = input("Enter your choice: ").strip()

        if choice == "1":
            add_transaction()

        elif choice == "2":
            view_transactions()

        elif choice == "3":
            delete_transaction()

        elif choice == "4":
            financial_summary()

        elif choice == "5":
            category_analysis()

        elif choice == "6":
            monthly_report()

        elif choice == "7":
            set_budget()

        elif choice == "8":
            budget_analysis()

        elif choice == "9":
            detect_unusual_expenses()

        elif choice == "10":
            print("Thank you for using the system!")
            break

        elif choice == "11":
            spending_chart()
        elif choice == "12":
            monthly_comparison_chart()
        elif choice == "13":
            savings_analysis()
        elif choice == "14":
            spending_insights()
        elif choice == "15":
            smart_recommendations()
        elif choice == "16":
            monthly_spending_trends()
        elif choice == "17":
            financial_health_score()
        elif choice == "18":
            export_financial_report()
        elif choice == "19":
            search_transactions()
        elif choice == "20":
            filter_transactions_by_date()
        elif choice == "21":
            filter_transactions_by_amount()
        elif choice == "22":
            filter_by_transaction_type()
        elif choice == "23":
            sort_transactions()
        elif choice == "24":
            edit_transaction()
        elif choice == "25":
            delete_all_transactions()
        elif choice == "26":
            backup_transactions()

        elif choice == "27":
            restore_transactions()
        elif choice == "28":
            validate_transactions()
        elif choice == "29":
            detect_duplicate_transactions()
        elif choice == "30":
            budget_comparison_chart()
        
        else:
            print("Invalid choice! Please try again.")


# ==========================================
# PROGRAM START
# ==========================================

if __name__ == "__main__":
    main()
