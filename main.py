import os
import sqlite3
import tempfile
from datetime import datetime

from fastmcp import FastMCP


mcp = FastMCP("Expense-Tracking-MCP-Remote-Server")


# ============================================================
# DATABASE
# ============================================================

# The temp folder is writable on hosted servers, but NOT permanent.
DB_DIR = os.getenv("DB_DIR") or os.path.join(tempfile.gettempdir(), "expense_db")
os.makedirs(DB_DIR, exist_ok=True)
DB_PATH = os.path.join(DB_DIR, "expenses.db")


def get_db_connection():
    """Open a SQLite connection that returns dictionary-style rows."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Create the expense table if it does not exist."""
    conn = get_db_connection()
    try:
        with conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS Expenses_Tracking (
                    ID INTEGER PRIMARY KEY AUTOINCREMENT,
                    "transaction date" TEXT NOT NULL,
                    "Transaction amount" REAL NOT NULL
                        CHECK ("Transaction amount" > 0),
                    "Transaction description" TEXT,
                    "Category" TEXT NOT NULL,
                    "Sub-category" TEXT
                )
            """)
    finally:
        conn.close()


# Runs on import, so it also works with `fastmcp run` and hosted deployments.
init_db()


def failed(message, **extra):
    return {"status": "Failed", "message": message, **extra}


def fetch_record(conn, transaction_id):
    row = conn.execute(
        "SELECT * FROM Expenses_Tracking WHERE ID = ?", (transaction_id,)
    ).fetchone()
    return dict(row) if row else None


# ============================================================
# TOOLS
# ============================================================

@mcp.tool(
    name="add_expenses",
    description="""
    Add a new expense transaction.
    Use when the user wants to record a purchase, bill or other spending.
    Requires: transaction_date (YYYY-MM-DD), transaction_amount (> 0),
    transaction_description, category (e.g. Food, Travel, Utilities)
    and sub_category (e.g. Groceries, Train, Electricity).
    Ask for missing information. Never invent dates or amounts.
    Do not create duplicates without user confirmation.
    """
)
def add_expenses(
    transaction_date: str,
    transaction_amount: float,
    transaction_description: str,
    category: str,
    sub_category: str
) -> dict:
    try:
        datetime.strptime(transaction_date, "%Y-%m-%d")
    except ValueError:
        return failed("Invalid date format. Please use YYYY-MM-DD.")

    if transaction_amount <= 0:
        return failed("Transaction amount must be greater than zero.")
    if not category.strip():
        return failed("Category cannot be empty.")

    conn = None
    try:
        conn = get_db_connection()
        with conn:
            cursor = conn.execute("""
                INSERT INTO Expenses_Tracking (
                    "transaction date", "Transaction amount",
                    "Transaction description", "Category", "Sub-category"
                ) VALUES (?, ?, ?, ?, ?)
            """, (transaction_date, transaction_amount,
                  transaction_description, category, sub_category))
        return {
            "status": "Success",
            "message": "Expense transaction added successfully.",
            "record_id": cursor.lastrowid,
            "record_details": fetch_record(conn, cursor.lastrowid)
        }
    except sqlite3.Error as e:
        return failed(str(e))
    finally:
        if conn:
            conn.close()


@mcp.tool(
    name="List_out_expenses",
    description="""
    Retrieve all expense transactions.
    Use when the user wants to list, review or count expenses.
    Never fabricate records. Show results as a table with ID, Date,
    Amount, Description, Category and Sub-category, plus the total count.
    """
)
def List_out_expenses() -> dict:
    conn = None
    try:
        conn = get_db_connection()
        rows = conn.execute("""
            SELECT * FROM Expenses_Tracking
            ORDER BY "transaction date" DESC, ID DESC
        """).fetchall()
        return {
            "status": "Success",
            "total_records": len(rows),
            "expenses": [dict(row) for row in rows]
        }
    except sqlite3.Error as e:
        return failed(str(e))
    finally:
        if conn:
            conn.close()


@mcp.tool(
    name="update_expenses",
    description="""
    Update only the amount of an existing expense.
    Requires: transaction_id, previous_amount (must match the stored
    amount) and new_amount (> 0). If the ID or previous amount is
    unknown, call List_out_expenses first. Never assume values.
    """
)
def update_expenses(
    transaction_id: int,
    previous_amount: float,
    new_amount: float
) -> dict:
    if previous_amount <= 0 or new_amount <= 0:
        return failed("Amounts must be greater than zero.")

    conn = None
    try:
        conn = get_db_connection()
        with conn:
            cursor = conn.execute("""
                UPDATE Expenses_Tracking SET "Transaction amount" = ?
                WHERE ID = ? AND "Transaction amount" = ?
            """, (new_amount, transaction_id, previous_amount))

        record = fetch_record(conn, transaction_id)
        if record is None:
            return failed(f"Transaction ID {transaction_id} does not exist.")
        if cursor.rowcount != 1:
            return failed(
                "Previous amount does not match the stored amount.",
                record_id=transaction_id,
                stored_amount=record["Transaction amount"]
            )
        return {
            "status": "Success",
            "message": "Expense transaction updated successfully.",
            "record_id": transaction_id,
            "previous_amount": previous_amount,
            "new_amount": new_amount,
            "record_details": record
        }
    except sqlite3.Error as e:
        return failed(str(e))
    finally:
        if conn:
            conn.close()


@mcp.tool(
    name="delete_expenses",
    description="""
    Delete one expense, only when the user explicitly asks.
    Requires: transaction_id and transaction_amount (must match).
    If unknown, call List_out_expenses first. Show the record and get
    the user's confirmation before deleting.
    """
)
def delete_expenses(transaction_id: int, transaction_amount: float) -> dict:
    conn = None
    try:
        conn = get_db_connection()
        record = fetch_record(conn, transaction_id)
        if record is None:
            return failed(f"Transaction ID {transaction_id} does not exist.")

        with conn:
            cursor = conn.execute("""
                DELETE FROM Expenses_Tracking
                WHERE ID = ? AND "Transaction amount" = ?
            """, (transaction_id, transaction_amount))

        if cursor.rowcount != 1:
            return failed(
                "Transaction amount does not match the stored amount.",
                record_id=transaction_id,
                stored_amount=record["Transaction amount"]
            )
        return {
            "status": "Success",
            "message": "Expense transaction deleted successfully.",
            "record_id": transaction_id,
            "deleted_record_details": record
        }
    except sqlite3.Error as e:
        return failed(str(e))
    finally:
        if conn:
            conn.close()


# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":
    mcp.run(transport="http", host="0.0.0.0", port=8000)
