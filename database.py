"""
database.py
-----------
Everything related to SQLite lives here.
The rest of the app never writes SQL directly; it calls these functions.
"""

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

# The database file is stored next to this script, so it is always found
# no matter which folder you launch Streamlit from.
DB_PATH = Path(__file__).parent / "spendwise.db"

CATEGORIES = [
    "Food", "Travel", "Shopping", "Education",
    "Entertainment", "Bills", "Healthcare", "Other",
]
PAYMENT_METHODS = ["Cash", "UPI", "Card", "Other"]


def get_connection():
    """Open a connection to the SQLite database."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the expenses table if it does not exist yet."""
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id             INTEGER PRIMARY KEY AUTOINCREMENT,
                amount         REAL    NOT NULL CHECK (amount > 0),
                category       TEXT    NOT NULL,
                expense_date   TEXT    NOT NULL,
                description    TEXT    DEFAULT '',
                payment_method TEXT    NOT NULL
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_expense_date ON expenses (expense_date)"
        )
    # "with" commits automatically, but it does not close the connection.
    conn.close()


def validate_expense(amount, category, expense_date, description, payment_method):
    """Return a list of error messages. An empty list means the data is valid."""
    errors = []
    try:
        if amount is None or float(amount) <= 0:
            errors.append("Amount must be greater than 0.")
        elif float(amount) > 10_000_000:
            errors.append("Amount looks too large (maximum is ₹1,00,00,000).")
    except (TypeError, ValueError):
        errors.append("Amount must be a number.")

    if category not in CATEGORIES:
        errors.append("Please choose a valid category.")
    if payment_method not in PAYMENT_METHODS:
        errors.append("Please choose a valid payment method.")
    if not isinstance(expense_date, date):
        errors.append("Please choose a valid date.")
    elif expense_date > date.today():
        errors.append("Date cannot be in the future.")
    if description is not None and len(description) > 200:
        errors.append("Description must be 200 characters or fewer.")
    return errors


def add_expense(amount, category, expense_date, description, payment_method):
    """Insert one expense. Returns (success, message)."""
    errors = validate_expense(amount, category, expense_date, description, payment_method)
    if errors:
        return False, " ".join(errors)
    try:
        conn = get_connection()
        with conn:
            conn.execute(
                """
                INSERT INTO expenses (amount, category, expense_date, description, payment_method)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    round(float(amount), 2),
                    category,
                    expense_date.isoformat(),
                    (description or "").strip(),
                    payment_method,
                ),
            )
        conn.close()
        return True, "Expense saved successfully."
    except sqlite3.Error as e:
        return False, f"Database error: {e}"


def get_all_expenses():
    """Return every expense as a DataFrame (newest first)."""
    columns = ["id", "amount", "category", "expense_date", "description", "payment_method"]
    try:
        conn = get_connection()
        df = pd.read_sql_query(
            "SELECT * FROM expenses ORDER BY expense_date DESC, id DESC", conn
        )
        conn.close()
    except (sqlite3.Error, pd.errors.DatabaseError):
        return pd.DataFrame(columns=columns)

    if df.empty:
        return pd.DataFrame(columns=columns)
    df["expense_date"] = pd.to_datetime(df["expense_date"])
    return df


def update_expense(expense_id, amount, category, expense_date, description, payment_method):
    """Update an existing expense. Returns (success, message)."""
    errors = validate_expense(amount, category, expense_date, description, payment_method)
    if errors:
        return False, " ".join(errors)
    try:
        conn = get_connection()
        with conn:
            cursor = conn.execute(
                """
                UPDATE expenses
                SET amount = ?, category = ?, expense_date = ?,
                    description = ?, payment_method = ?
                WHERE id = ?
                """,
                (
                    round(float(amount), 2),
                    category,
                    expense_date.isoformat(),
                    (description or "").strip(),
                    payment_method,
                    int(expense_id),
                ),
            )
        changed = cursor.rowcount
        conn.close()
        if changed == 0:
            return False, "That expense no longer exists."
        return True, "Expense updated successfully."
    except sqlite3.Error as e:
        return False, f"Database error: {e}"


def delete_expense(expense_id):
    """Delete one expense by id. Returns (success, message)."""
    try:
        conn = get_connection()
        with conn:
            cursor = conn.execute("DELETE FROM expenses WHERE id = ?", (int(expense_id),))
        changed = cursor.rowcount
        conn.close()
        if changed == 0:
            return False, "That expense no longer exists."
        return True, "Expense deleted."
    except sqlite3.Error as e:
        return False, f"Database error: {e}"


def add_demo_data(count=60):
    """Insert random sample expenses spread over the last ~5 months."""
    samples = {
        "Food": ["Groceries", "Lunch at cafe", "Dinner with friends", "Snacks", "Tea and samosa"],
        "Travel": ["Auto fare", "Metro recharge", "Train ticket", "Petrol", "Cab ride"],
        "Shopping": ["T-shirt", "Shoes", "Headphones", "Home items", "Gift"],
        "Education": ["Online course", "Books", "Stationery", "Exam fee"],
        "Entertainment": ["Movie tickets", "OTT subscription", "Gaming", "Concert"],
        "Bills": ["Electricity bill", "Mobile recharge", "Internet bill", "Water bill"],
        "Healthcare": ["Medicines", "Doctor visit", "Lab test"],
        "Other": ["Donation", "Repair", "Miscellaneous"],
    }
    ranges = {
        "Food": (60, 900), "Travel": (30, 2500), "Shopping": (300, 6000),
        "Education": (200, 4000), "Entertainment": (100, 1500),
        "Bills": (200, 3000), "Healthcare": (100, 2500), "Other": (50, 1500),
    }
    weights = [30, 15, 12, 5, 10, 14, 6, 8]  # Food is most common, etc.

    today = date.today()
    rows = []
    for _ in range(count):
        category = random.choices(CATEGORIES, weights=weights)[0]
        low, high = ranges[category]
        rows.append((
            round(random.uniform(low, high), 2),
            category,
            (today - timedelta(days=random.randint(0, 150))).isoformat(),
            random.choice(samples[category]),
            random.choice(PAYMENT_METHODS),
        ))
    try:
        conn = get_connection()
        with conn:
            conn.executemany(
                """
                INSERT INTO expenses (amount, category, expense_date, description, payment_method)
                VALUES (?, ?, ?, ?, ?)
                """,
                rows,
            )
        conn.close()
        return True, f"Added {count} demo expenses."
    except sqlite3.Error as e:
        return False, f"Database error: {e}"


def clear_all_expenses():
    """Delete every expense (used by the Settings page). Returns (success, message)."""
    try:
        conn = get_connection()
        with conn:
            conn.execute("DELETE FROM expenses")
        conn.close()
        return True, "All expenses have been deleted."
    except sqlite3.Error as e:
        return False, f"Database error: {e}"
