from pathlib import Path
import json
import sqlite3
from tkinter import filedialog
from datetime import date
import calendar

import pandas as pd

def load_transactions(file_path):
    return pd.read_csv(file_path)

def validate_transactions(transactions):
    required = {"date", "description", "amount"}
    actual = set(transactions.columns)
    missing = required - actual

    if missing:
        raise ValueError(f"Missing required columns: {", ".join(sorted(missing))}")
    if transactions.empty:
        raise ValueError("CSV file contains no transactions.")


def clean_transactions(transactions):
    transactions["date"] = pd.to_datetime(transactions["date"], format="%Y-%m-%d", errors="coerce")
    if transactions["date"].isna().any():
        raise ValueError("Invalid transaction date")
    transactions["description"] = transactions["description"].str.strip()
    if transactions["description"].isna().any() or (transactions["description"] == "").any():
        raise ValueError("Invalid transaction description")
    transactions["amount"] = pd.to_numeric(transactions["amount"], errors="coerce")
    if (
        transactions["amount"].isna().any() 
        or transactions["amount"].isin([float("inf"), float("-inf")]).any()
    ):
        raise ValueError("Invalid transaction amount")
    return transactions

def load_category_rules(rules_path):
    with open(rules_path, "r", encoding="utf-8") as file:
        rules = json.load(file)
        return rules

def save_category_rules(rules_path, rules):
    temp_path = rules_path.with_suffix(".tmp")
    with open(temp_path, "w", encoding="utf-8") as file:
        json.dump(rules, file, indent=4)
    temp_path.replace(rules_path)

def categorize_transaction(description, rules):
    for category, keywords in rules.items():
        for keyword in keywords:
            if keyword.lower() in description.lower():
                return category

    return "Other"    

def main_menu(rules, rules_path, db_path):
    while True:
        print("\n===== Bill Tracker =====\n")
        print("1. Import Transactions")
        print("2. View Transactions")
        print("3. Manage Categories")
        print("4. View Spending Summary")
        print("5. Exit\n")

        choice = input("Select an option: ")

        match choice:
            case "1":
                file_path = filedialog.askopenfilename(
                    title="Select Transactions CSV",
                    filetypes=[("CSV files", "*.csv")]
                )
                if file_path:
                    try:
                        transactions = load_transactions(file_path)
                        validate_transactions(transactions)
                        transactions = clean_transactions(transactions)
                        transactions["category"] = transactions["description"].apply(categorize_transaction, args=(rules,))
                        transactions["date"] = transactions["date"].dt.strftime("%Y-%m-%d")
                        insert_transactions(db_path, transactions)
                    except pd.errors.ParserError as error:
                        print(f"Invalid CSV format: {error}")
                    except ValueError as error:
                        print(f"Import failed: {error}")
                    except OSError as error:
                        print(f"File error: {error}")
                    except sqlite3.Error as error:
                        print(f"Database error: {error}")
                else:
                    print("Import cancelled.")

            case "2":
                date_range = select_date_range()
                if date_range is None:
                    continue
                start_date, end_date = date_range
                rows = get_transactions(db_path, start_date, end_date)

                print("\n===== Transactions =====\n")

                if not rows:
                    print("No transactions found for the selected date range.")
                else:
                    print(f"{'ID':<5}{'Date':<13}{'Description':<25}{'Amount':>10}   {'Category':<20}")
                    print("-" * 76)
                    for transaction_id, date, description, amount, category in rows:
                        description = truncate_text(description, 25)
                        category = truncate_text(category, 20)
                        print(f"{transaction_id:<5}{date:<13}{description:<25}{amount:>10.2f}   {category:<20}")
                    print("-" * 76)

            case "3":
                category_menu(rules, rules_path, db_path)

            case "4":
                date_range = select_date_range()
                if date_range is None:
                    continue
                start_date, end_date = date_range
                spending_summary = get_spending_summary(db_path, start_date, end_date)

                print("\n===== Spending Summary =====\n")

                if not spending_summary:
                    print("No spending data found for the selected date range.")
                else:
                    print(f"{'Category':<20}{'Amount':>12}")
                    print("-" * 32)
                    total_spending = 0
                    for category, amount in spending_summary:
                        category = truncate_text(category, 20)
                        print(f"{category:<20}{f'${amount:.2f}':>12}")
                        total_spending += amount
                    print("-" * 32)
                    print(f"\n{'Total Spending':<20}{f'${total_spending:.2f}':>12}")

            case "5":
                break

            case _:
                print("Invalid input. Please select options from 1 to 5.")


def category_menu(rules, rules_path, db_path):
    while True:
        print("\n===== Manage Categories =====\n")
        print("1. View Categories")
        print("2. Add Category")
        print("3. Rename Category")
        print("4. Remove Category")
        print("5. Manage Keywords")
        print("6. Back\n")

        choice = input("Select an option: ")

        match choice:
            case "1":
                print("\n===== Existing Categories: =====")
                for category in rules:
                    print(category)

            case "2":
                print("\n===== Existing Categories: =====")
                for category in rules:
                    print(category)

                new_category = input("\nEnter new category name: ").strip()
                while new_category == "":
                    print("Category name cannot be empty. Try again.")
                    new_category = input("Enter new category name: ").strip()

                for category in rules:
                    if new_category.lower() == category.lower():
                        print(f"Category '{new_category}' already exists.")
                        break
                else:
                    rules[new_category] = []
                    save_category_rules(rules_path, rules)
                    print(f"Category '{new_category}' saved successfully.")
        
 
            case "3":
                print("\n===== Existing Categories: =====")
                for category in rules:
                    print(category)

                old_category = input("\nEnter category to rename: ").strip()
                for category in rules:
                    if old_category.lower() == category.lower():
                        old_category = category
                        break
                else:
                    print("Category not found.")
                    continue

                if old_category == "Other":
                    print("The 'Other' category cannot be renamed.")
                    continue
                else:
                    while True:
                        new_category = input("Enter new category name: ").strip()

                        if new_category == "":
                            print("Category name cannot be empty.")
                            continue

                        if new_category == old_category:
                            print(f"Category '{old_category}' already has that name. Try again.")
                            continue

                        for category in rules:
                            if new_category.lower() == category.lower() and category != old_category:
                                print(f"Category '{new_category}' already exists.")
                                break
                        else:
                            rules[new_category] = rules.pop(old_category)
                            save_and_sync_rules(rules_path, db_path, rules)
                            print("Category renamed successfully.")
                            break

                        retry = input("Try another name? (y/n): ").strip().lower()
                        if retry != "y":
                            break

            case "4":
                print("\n===== Existing Categories: =====")
                for category in rules:
                    print(category)

                remove_category = input("\nEnter category to remove: ").strip()
                for category in rules:
                    if remove_category.lower() == category.lower():
                        remove_category = category
                        break
                else:
                    print("Category not found.")
                    continue

                if remove_category == "Other":
                    print("The 'Other' category cannot be removed.")
                    continue

                confirmation = input(f"Are you sure you want to remove '{remove_category}'? (y/n): ").strip().lower()
                if confirmation == "y":
                    del rules[remove_category]
                    save_and_sync_rules(rules_path, db_path, rules)
                    print(f"Category '{remove_category}' removed successfully.")
                else:
                    print("Category removal cancelled.")

            case "5":
                keyword_menu(rules, rules_path, db_path)
            
            case "6":
                break

            case _:
                print("Invalid input. Please select options from 1 to 6.")

def keyword_menu(rules, rules_path, db_path):
    while True:
        print("\n===== Manage Keywords =====\n")      
        print("1. View Keywords") 
        print("2. Add Keyword")
        print("3. Remove Keyword")
        print("4. Back\n")

        choice = input("Select an option: ")

        match choice:
            case "1":
                print("\n===== Existing Categories and Keywords: =====")
                for category, keywords in rules.items():
                    print(f"{category}: {', '.join(keywords)}")

            case "2":
                print("\n===== Existing Categories and Keywords: =====")
                for category, keywords in rules.items():
                    print(f"{category}: {', '.join(keywords)}")

                keyword_category = input("\nEnter the category to add a new keyword: ").strip()
                for category in rules:
                    if keyword_category.lower() == category.lower():
                        keyword_category = category
                        break
                else:
                    print("Category not found.")
                    continue

                if keyword_category == "Other":
                    print("'Other' is the default category and cannot have keywords.")
                    continue
                
                new_keyword = input("Enter new keyword: ").strip()

                while new_keyword == "":
                    print("Keyword cannot be empty. Try again.")
                    new_keyword = input("Enter new keyword: ").strip()

                duplicate_found = False
                for category, keywords in rules.items():
                    for keyword in keywords:
                        if new_keyword.lower() == keyword.lower():
                            duplicate_found = True
                            print(f"Keyword '{new_keyword}' already exists.")
                            break
                    if duplicate_found:
                        break

                if not duplicate_found:
                    rules[keyword_category].append(new_keyword)
                    save_and_sync_rules(rules_path, db_path, rules)
                    print(f"Keyword '{new_keyword}' saved successfully.")
                          
            case "3":
                print("\n===== Existing Categories and Keywords: =====")
                for category, keywords in rules.items():
                    print(f"{category}: {', '.join(keywords)}")

                keyword_category = input("\nEnter the category to remove a keyword: ").strip()
                for category in rules:
                    if keyword_category.lower() == category.lower():
                        keyword_category = category
                        break
                else:
                    print("Category not found.")
                    continue

                if keyword_category == "Other":
                    print("'Other' is the default category and has no keywords to remove.")
                    continue

                remove_keyword = input("Enter keyword to remove: ").strip()
                for keyword in rules[keyword_category]:
                    if remove_keyword.lower() == keyword.lower():
                        remove_keyword = keyword
                        break
                else:
                    print("Keyword not found.")
                    continue

                confirmation = input(f"Are you sure you want to remove '{remove_keyword}'? (y/n): ").strip().lower()
                if confirmation == "y":
                    rules[keyword_category].remove(remove_keyword)
                    save_and_sync_rules(rules_path, db_path, rules)
                    print(f"Keyword '{remove_keyword}' removed successfully.")
                else:
                    print("Keyword removal cancelled.")
    
            case "4":
                break

            case _:
                print("Invalid input. Please select options from 1 to 4.")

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
                (start_date, end_date)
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
        transactions = transactions[["date", "description", "amount", "category"]]
        inserted_count = 0
        duplicate_count = 0
        for transaction in transactions.itertuples(index=False, name=None):
            duplicate = is_duplicate(transaction, existing_transactions)
            should_insert = True

            if duplicate:
                print(f"\nDuplicate transaction: {transaction}")
                while True:
                    confirmation = input("Duplicate found. Insert anyway? (y/n): ").strip().lower()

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
                    "INSERT INTO transactions(date, description, amount, category) VALUES(?, ?, ?, ?)",
                    transaction
                )
                existing_transactions.append((cursor.lastrowid, ) + transaction)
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
                    (new_category, transaction_id)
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
                (start_date, end_date)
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

def save_and_sync_rules(rules_path, db_path, rules):
    save_category_rules(rules_path, rules)
    recategorize_transactions(db_path, rules)

def select_date_range():
    while True:
        print("\n===== Select Date Range =====\n")
        print("1. All Time")
        print("2. Select Month and Year")
        print("3. Custom Date Range")
        print("4. Back")

        choice = input("\nSelect an option: ")
        
        match choice:
            case "1":
                return None, None

            case "2":
                try:
                    year = int(input("\nEnter year: "))
                    month = int(input("Enter month (1-12): "))
                    start_date = date(year, month, 1)
                    last_day = calendar.monthrange(year, month)[1]
                    end_date = date(year, month, last_day)
                    return start_date.isoformat(), end_date.isoformat()
                except ValueError:
                    print("Invalid year or month. Please enter a valid year and a month from 1 to 12.")
                    continue

            case "3":
                try:
                    start_date = input("Enter start date (YYYY-MM-DD): ")
                    end_date = input("Enter end date (YYYY-MM-DD): ")
                    start_date = date.fromisoformat(start_date)
                    end_date = date.fromisoformat(end_date)
                    if start_date > end_date:
                        print("The start date cannot be later than the end date.")
                        continue
                    return start_date.isoformat(), end_date.isoformat()
                except ValueError:
                    print("Invalid date. Please enter a valid date in YYYY-MM-DD format.")
                    continue
            
            case "4":
                return None

            case _:
                print("Invalid input. Please select options from 1 to 4.")

def truncate_text(text, max_length):
    if len(text) > max_length:
        return text[:max_length - 3] + "..."
    return text

def main():
    project_root = Path(__file__).resolve().parent.parent
    rules_path = project_root / "config" / "category_rules.json"
    db_path = project_root / "data" / "transactions.db"
    rules_path.parent.mkdir(parents=True, exist_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)
   
    if rules_path.exists():
        rules = load_category_rules(rules_path)
    else:
        rules = {"Shopping": ["amazon", "target"], 
                 "Bills": ["at&t", "comcast", "spotify"],
                 "Other": []}
        save_category_rules(rules_path, rules)
       
    create_database(db_path)
    recategorize_transactions(db_path, rules)
           
    main_menu(rules, rules_path, db_path)
 
if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        print(f"File error: {error}")
        print("Check that the required files and folders exist and are accessible.")
    except sqlite3.Error as error:
        print(f"Database error: {error}")
        print("Check that the database is accessible and not locked by another application.")
    except json.JSONDecodeError as error:
        print(f"Invalid JSON file: {error}")
        print("Check category_rules.json for invalid formatting.")