import sqlite3

from categories import categorize_transaction


def create_database(db_path):
    connection = sqlite3.connect(db_path)
    try:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS transactions(
                id INTEGER PRIMARY KEY,
                date TEXT,
                description TEXT,
                amount  REAL,
                category TEXT
            )
            """
        )
        connection.commit()
    finally:
        connection.close()


def get_transactions(db_path, start_date=None, end_date=None):
    connection = sqlite3.connect(db_path)
    try:
        if start_date is not None and end_date is not None:
            cursor = connection.execute(
                "SELECT * FROM transactions WHERE date BETWEEN ? AND ?",
                (start_date, end_date),
            )
        else:
            cursor = connection.execute("SELECT * FROM transactions")
        return cursor.fetchall()
    finally:
        connection.close()


def is_duplicate(transaction, existing_transactions):
    for existing_transaction in existing_transactions:
        if (
            transaction[0] == existing_transaction[1]
            and transaction[1] == existing_transaction[2]
            and transaction[2] == existing_transaction[3]
        ):
            return True

    return False


def insert_transactions(db_path, transactions):
    connection = sqlite3.connect(db_path)
    try:
        existing_transactions = get_transactions(db_path)
        transactions = transactions[
            ["date", "description", "amount", "category"]
        ]
        inserted_count = 0
        duplicate_count = 0
        for transaction in transactions.itertuples(index=False, name=None):
            duplicate = is_duplicate(transaction, existing_transactions)
            should_insert = True

            if duplicate:
                print(f"\nDuplicate transaction: {transaction}")
                while True:
                    confirmation = (
                        input("Duplicate found. Insert anyway? (y/n): ")
                        .strip()
                        .lower()
                    )

                    if confirmation == "y":
                        break
                    elif confirmation == "n":
                        should_insert = False
                        duplicate_count += 1
                        break
                    else:
                        print("Invalid input. Try again.")

            if should_insert:
                cursor = connection.execute(
                    "INSERT INTO "
                    "transactions(date, description, amount, category) "
                    "VALUES(?, ?, ?, ?)",
                    transaction,
                )
                existing_transactions.append((cursor.lastrowid,) + transaction)
                inserted_count += 1

        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()

    print("\n===== Import Complete =====")
    print(f"Transactions imported: {inserted_count}")
    print(f"Duplicates skipped: {duplicate_count}")


def recategorize_transactions(db_path, rules):
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.execute(
            "SELECT id, description, category FROM transactions"
        )
        rows = cursor.fetchall()
        for transaction_id, description, old_category in rows:
            new_category = categorize_transaction(description, rules)
            if new_category != old_category:
                connection.execute(
                    "UPDATE transactions SET category = ? WHERE id = ?",
                    (new_category, transaction_id),
                )
        connection.commit()
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()


def get_spending_summary(db_path, start_date=None, end_date=None):
    connection = sqlite3.connect(db_path)
    try:
        if start_date is not None and end_date is not None:
            cursor = connection.execute(
                """
                SELECT category, -SUM(amount) AS total_amount
                FROM transactions
                WHERE amount < 0 AND date BETWEEN ? AND ?
                GROUP BY category
                ORDER BY total_amount DESC
                """,
                (start_date, end_date),
            )
        else:
            cursor = connection.execute(
                """
                SELECT category, -SUM(amount) AS total_amount
                FROM transactions
                WHERE amount < 0
                GROUP BY category
                ORDER BY total_amount DESC
                """
            )
        return cursor.fetchall()
    finally:
        connection.close()


def delete_transaction(db_path, transaction_id):
    connection = sqlite3.connect(db_path)
    try:
        cursor = connection.execute(
            "DELETE FROM transactions WHERE id = ?",
            (transaction_id,),
        )
        connection.commit()
        return cursor.rowcount > 0
    except BaseException:
        connection.rollback()
        raise
    finally:
        connection.close()
