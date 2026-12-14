# def main():
#     print("Hello from fastmcp-demo-server!")
from fastmcp import FastMCP

import sqlite3
from pathlib import Path
from datetime import datetime
from fastmcp import FastMCP


# ============================================================
# 1. FASTMCP SERVER INITIALIZATION
# ============================================================

mcp = FastMCP("Expense-Tracking-MCP-Remote-Server")


# ============================================================
# 2. DATABASE CONFIGURATION
# ============================================================

DB_FOLDER = Path(
    r"C:\Users\Public\projects\FastMCP-Demo_Server\DB"
)

DB_PATH = DB_FOLDER / "Expenses_Tracking.db"


# ============================================================
# 3. DATABASE CONNECTION
# ============================================================

def get_db_connection():
    """
    Establish a connection to the SQLite database.

    Creates the DB folder automatically if it does not exist.
    Returns a SQLite connection with dictionary-style rows.
    """

    DB_FOLDER.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    return conn


# ============================================================
# 4. DATABASE INITIALIZATION
# ============================================================

def Init_DB():
    """
    Initialize the expense tracking database.

    PURPOSE:
    - Create the DB folder if missing.
    - Create the SQLite database if missing.
    - Check whether Expenses_Tracking table exists.
    - Create the table if it does not exist.
    - Preserve existing transaction records.

    TABLE: Expenses_Tracking

    COLUMNS:
    ID
    transaction date
    Transaction amount
    Transaction description
    Category
    Sub-category

    EXECUTION:
    Called automatically when the MCP server starts.
    """

    conn = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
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

        conn.commit()

        return {
            "status": "Success",
            "message": "Expenses_Tracking table initialized successfully.",
            "database_path": str(DB_PATH)
        }

    except sqlite3.Error as e:

        return {
            "status": "Failed",
            "message": str(e)
        }

    finally:

        if conn:
            conn.close()


# ============================================================
# 5. MCP TOOL: ADD EXPENSES
# ============================================================

@mcp.tool(
    name="add_expenses",
    description="""
    Add a new expense transaction to the SQLite Expenses_Tracking
    database.

    WHEN TO USE:
    - When the user wants to add, record, save, or register an expense.
    - When the user reports a purchase, bill payment, shopping,
      food, travel, or any other spending transaction.

    REQUIRED PARAMETERS:

    1. transaction_date:
       Transaction date in YYYY-MM-DD format.
       Example: 2026-12-14.

    2. transaction_amount:
       Transaction amount as a positive numeric value.
       Example: 1500.00.

    3. transaction_description:
       Description of the transaction.
       Example: Electricity Bill.

    4. category:
       Main expense category.
       Examples: Food, Utilities, Travel, Shopping, Healthcare.

    5. sub_category:
       Specific expense classification.
       Examples: Groceries, Electricity, Petrol, Medicines.

    AGENT INSTRUCTIONS:
    - Collect all five required parameters before calling this tool.
    - Ask the user for missing information.
    - Never invent dates or transaction amounts.
    - Validate the date format as YYYY-MM-DD.
    - Transaction amount must be greater than zero.
    - Do not invoke this tool for retrieving expenses.
    - Do not create duplicate transactions without user confirmation.

    EXPECTED OUTPUT:
    - status: Success or Failed.
    - message: Transaction creation status.
    - record_id: Unique transaction ID.
    - record_details: Complete inserted transaction details.

    After successful insertion, confirm the transaction to the user.
    """
)
def add_expenses(
    transaction_date: str,
    transaction_amount: float,
    transaction_description: str,
    category: str,
    sub_category: str
) -> dict:
    """
    Insert a new expense transaction into SQLite.
    """

    conn = None

    try:

        # Validate transaction date
        datetime.strptime(transaction_date, "%Y-%m-%d")

        # Validate amount
        if transaction_amount <= 0:
            return {
                "status": "Failed",
                "message": "Transaction amount must be greater than zero."
            }

        # Validate mandatory text fields
        if not category.strip():
            return {
                "status": "Failed",
                "message": "Category cannot be empty."
            }

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO Expenses_Tracking (

                "transaction date",
                "Transaction amount",
                "Transaction description",
                "Category",
                "Sub-category"

            )
            VALUES (?, ?, ?, ?, ?)
        """, (
            transaction_date,
            transaction_amount,
            transaction_description,
            category,
            sub_category
        ))

        record_id = cursor.lastrowid

        conn.commit()

        # Retrieve the inserted record
        cursor.execute("""
            SELECT *
            FROM Expenses_Tracking
            WHERE ID = ?
        """, (record_id,))

        record = dict(cursor.fetchone())

        return {
            "status": "Success",
            "message": "Expense transaction added successfully.",
            "record_id": record_id,
            "record_details": record
        }

    except ValueError:

        return {
            "status": "Failed",
            "message": "Invalid date format. Please use YYYY-MM-DD."
        }

    except sqlite3.Error as e:

        return {
            "status": "Failed",
            "message": str(e)
        }

    finally:

        if conn:
            conn.close()


# ============================================================
# 6. MCP TOOL: LIST OUT EXPENSES
# ============================================================

@mcp.tool(
    name="List_out_expenses",
    description="""
    Retrieve all expense transactions stored in the SQLite
    Expenses_Tracking database.

    WHEN TO USE:
    - When the user asks to list all expenses.
    - When the user wants to view all recorded transactions.
    - When the user wants to review their expense history.
    - When the user asks how many expense transactions exist.
    - When the user wants to see their recorded spending details.

    AGENT INSTRUCTIONS:
    - Always retrieve actual records from the database.
    - Never fabricate or assume transaction details.
    - Preserve all returned transaction fields.
    - Do not modify or delete any transaction.
    - If no records exist, inform the user accordingly.

    EXPECTED OUTPUT:
    - status: Success or Failed.
    - total_records: Total transactions retrieved.
    - expenses: List of all transaction records.

    PRESENTATION:
    Display the retrieved transactions in a structured table
    containing:
    ID, Transaction Date, Amount, Description,
    Category, and Sub-category.

    Display the total number of transactions.
    """
)
def List_out_expenses() -> dict:
    """
    Retrieve all expense transactions from SQLite.
    """

    conn = None

    try:

        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT *
            FROM Expenses_Tracking
            ORDER BY "transaction date" DESC, ID DESC
        """)

        rows = cursor.fetchall()

        expenses = [
            dict(row) for row in rows
        ]

        return {
            "status": "Success",
            "total_records": len(expenses),
            "expenses": expenses
        }

    except sqlite3.Error as e:

        return {
            "status": "Failed",
            "message": str(e)
        }

    finally:

        if conn:
            conn.close()


# ============================================================
# 6. MCP TOOL: UPDATE EXPENSES
# ============================================================

@mcp.tool(
    name="update_expenses",
    description="""
    Update the transaction amount of an existing expense record
    in the SQLite Expenses_Tracking database.

    WHEN TO USE:
    - When the user wants to correct an existing expense amount.
    - When the user wants to modify the amount of a recorded transaction.
    - When the user identifies an incorrect transaction amount.
    - When the user wants to replace a previously recorded amount
      with a new amount.

    REQUIRED INPUT PARAMETERS:

    1. transaction_id:
       Unique ID of the existing expense transaction.
       Example: 5.

    2. previous_amount:
       Existing transaction amount currently stored in the database.
       This is used to verify that the correct transaction is being updated.
       Example: 1500.00.

    3. new_amount:
       New transaction amount that should replace the previous amount.
       Must be greater than zero.
       Example: 2000.00.

    AGENT INSTRUCTIONS:
    - Collect all three required parameters before invoking this tool.
    - Never assume or invent transaction IDs or amounts.
    - If the user does not know the transaction ID or previous amount,
      first invoke List_out_expenses to retrieve the existing records.
    - Verify that the transaction ID exists.
    - Verify that the stored amount matches previous_amount.
    - Update only the Transaction amount column.
    - Do not modify the transaction date, description, category,
      or sub-category.
    - If the previous amount does not match, do not update the record.
    - Never update a different transaction as a substitute.

    EXPECTED OUTPUT:
    - status: Success or Failed.
    - message: Transaction update status.
    - record_id: Updated transaction ID.
    - previous_amount: Original transaction amount.
    - new_amount: Updated transaction amount.
    - record_details: Complete updated transaction details.

    After a successful update, confirm the changes to the user.
    """
)
def update_expenses(
    transaction_id: int,
    previous_amount: float,
    new_amount: float
) -> dict:
    """
    Update the amount of an existing expense transaction.

    Verifies both transaction ID and previous amount
    before updating the record.
    """

    conn = None

    try:

        # Validate new transaction amount
        if new_amount <= 0:
            return {
                "status": "Failed",
                "message": "New transaction amount must be greater than zero."
            }

        if previous_amount <= 0:
            return {
                "status": "Failed",
                "message": "Previous transaction amount must be greater than zero."
            }

        conn = get_db_connection()
        cursor = conn.cursor()

        # Verify transaction ID and previous amount
        cursor.execute("""
            SELECT *
            FROM Expenses_Tracking
            WHERE ID = ?
              AND "Transaction amount" = ?
        """, (transaction_id, previous_amount))

        existing_record = cursor.fetchone()

        if existing_record is None:

            # Check whether the transaction ID exists
            cursor.execute("""
                SELECT ID, "Transaction amount"
                FROM Expenses_Tracking
                WHERE ID = ?
            """, (transaction_id,))

            record = cursor.fetchone()

            if record is None:
                return {
                    "status": "Failed",
                    "message": f"Transaction ID {transaction_id} does not exist."
                }

            return {
                "status": "Failed",
                "message": "Previous amount does not match the stored transaction amount.",
                "record_id": transaction_id,
                "stored_amount": record["Transaction amount"],
                "provided_previous_amount": previous_amount
            }

        # Update transaction amount
        cursor.execute("""
            UPDATE Expenses_Tracking
            SET "Transaction amount" = ?
            WHERE ID = ?
              AND "Transaction amount" = ?
        """, (
            new_amount,
            transaction_id,
            previous_amount
        ))

        if cursor.rowcount != 1:
            conn.rollback()

            return {
                "status": "Failed",
                "message": "Transaction was not updated. Please verify the transaction details."
            }

        conn.commit()

        # Retrieve updated transaction details
        cursor.execute("""
            SELECT *
            FROM Expenses_Tracking
            WHERE ID = ?
        """, (transaction_id,))

        updated_record = dict(cursor.fetchone())

        return {
            "status": "Success",
            "message": "Expense transaction updated successfully.",
            "record_id": transaction_id,
            "previous_amount": previous_amount,
            "new_amount": new_amount,
            "record_details": updated_record
        }

    except sqlite3.Error as e:

        if conn:
            conn.rollback()

        return {
            "status": "Failed",
            "message": str(e)
        }

    finally:

        if conn:
            conn.close()



# ============================================================
# MCP TOOL: DELETE EXPENSES
# ============================================================

@mcp.tool(
    name="delete_expenses",
    description="""
    Delete an existing expense transaction from the SQLite
    Expenses_Tracking database.

    WHEN TO USE:
    - When the user explicitly requests deletion of an expense.
    - When the user wants to remove an incorrectly recorded transaction.
    - When the user wants to delete a specific expense using its ID.

    REQUIRED INPUT PARAMETERS:

    1. transaction_id:
       Unique ID of the expense transaction to be deleted.

    2. transaction_amount:
       Existing transaction amount stored in the database.
       This is used to verify that the correct transaction
       is being deleted.

    AGENT INSTRUCTIONS:
    - Only invoke this tool when the user explicitly requests
      deletion of an expense.
    - Collect both transaction_id and transaction_amount.
    - If the user does not know these details, first invoke
      List_out_expenses to retrieve the records.
    - Before deleting, clearly show the transaction details
      and ask the user for confirmation.
    - Never assume or invent transaction IDs or amounts.
    - Verify that both transaction ID and amount match.
    - Delete only the matching transaction.
    - Do not delete other transactions.
    - If the transaction does not exist, return an error.
    - If the amount does not match, reject the deletion.

    EXPECTED OUTPUT:
    - status: Success or Failed.
    - message: Deletion status.
    - record_id: Deleted transaction ID.
    - deleted_record_details: Details of the deleted transaction.

    After successful deletion, confirm the deletion to the user.
    """
)
def delete_expenses(
    transaction_id: int,
    transaction_amount: float
) -> dict:
    """
    Delete an expense transaction after validating
    transaction ID and transaction amount.
    """

    conn = None

    try:

        # Validate transaction amount
        if transaction_amount <= 0:
            return {
                "status": "Failed",
                "message": "Transaction amount must be greater than zero."
            }

        conn = get_db_connection()
        cursor = conn.cursor()

        # Step 1: Verify transaction ID and amount
        cursor.execute("""
            SELECT *
            FROM Expenses_Tracking
            WHERE ID = ?
              AND "Transaction amount" = ?
        """, (transaction_id, transaction_amount))

        existing_record = cursor.fetchone()

        if existing_record is None:

            # Check whether transaction ID exists
            cursor.execute("""
                SELECT ID, "Transaction amount"
                FROM Expenses_Tracking
                WHERE ID = ?
            """, (transaction_id,))

            record = cursor.fetchone()

            if record is None:
                return {
                    "status": "Failed",
                    "message": f"Transaction ID {transaction_id} does not exist."
                }

            return {
                "status": "Failed",
                "message": "Transaction amount does not match the stored amount.",
                "record_id": transaction_id,
                "stored_amount": record["Transaction amount"],
                "provided_amount": transaction_amount
            }

        # Preserve transaction details before deletion
        deleted_record = dict(existing_record)

        # Step 2: Delete the matching transaction
        cursor.execute("""
            DELETE FROM Expenses_Tracking
            WHERE ID = ?
              AND "Transaction amount" = ?
        """, (transaction_id, transaction_amount))

        if cursor.rowcount != 1:
            conn.rollback()

            return {
                "status": "Failed",
                "message": "Transaction could not be deleted."
            }

        conn.commit()

        # Step 3: Return deletion confirmation
        return {
            "status": "Success",
            "message": "Expense transaction deleted successfully.",
            "record_id": transaction_id,
            "deleted_record_details": deleted_record
        }

    except sqlite3.Error as e:

        if conn:
            conn.rollback()

        return {
            "status": "Failed",
            "message": str(e)
        }

    finally:

        if conn:
            conn.close()


# ============================================================
# 7. START MCP SERVER
# ============================================================

if __name__ == "__main__":

    print("\nInitializing Expense Tracking Database...")

    db_status = Init_DB()

    print(db_status)

    if db_status["status"] == "Success":

        print("\nExpense Tracking MCP Server Started!")

        mcp.run(transport="http", host="0.0.0.0", port=8000)

    else:

        print("\nDatabase initialization failed.")
        print("MCP Server startup cancelled.")


""" 
       TEST THE REMOTE MCP SERVER
       ===========================
    Terminal 1 – FastMCP Server
    Command : "uv run fastmcp run main.py --transport http --port 8000"


    Terminal 2 – MCP Inspector
    Command : "npx @modelcontextprotocol/inspector --server-url http://localhost:8000/mcp --transport http"

   """