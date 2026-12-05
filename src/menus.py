import calendar
import sqlite3
from datetime import date
from tkinter import filedialog

import pandas as pd

from categories import (
    find_keyword,
    validate_keyword_target,
    validate_remove_target,
    validate_rename_target,
)
from database import (
    delete_transaction,
    get_spending_summary,
    get_transactions,
)
from services import (
    create_category,
    create_keyword,
    delete_category,
    delete_keyword,
    import_transactions,
    update_category,
)
from utils import truncate_text


def main_menu(rules, rules_path, db_path):
    while True:
        print("\n===== Bill Tracker =====\n")
        print("1. Import Transactions")
        print("2. View Transactions")
        print("3. Delete Transaction")
        print("4. Manage Categories")
        print("5. View Spending Summary")
        print("6. Exit\n")

        choice = input("Select an option: ")

        match choice:
            case "1":
                file_path = filedialog.askopenfilename(
                    title="Select Transactions CSV",
                    filetypes=[("CSV files", "*.csv")],
                )
                if file_path:
                    try:
                        inserted_count, duplicate_count = import_transactions(
                            db_path, file_path, rules, confirm_duplicate
                        )
                        print("\n===== Import Complete =====")
                        print(f"Transactions imported: {inserted_count}")
                        print(f"Duplicates skipped: {duplicate_count}")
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
                    print(
                        f"{'ID':<5}{'Date':<13}{'Description':<25}"
                        f"{'Amount':>10}   {'Category':<20}"
                    )
                    print("-" * 76)
                    for (
                        transaction_id,
                        date,
                        description,
                        amount,
                        category,
                    ) in rows:
                        description = truncate_text(description, 25)
                        category = truncate_text(category, 20)
                        print(
                            f"{transaction_id:<5}{date:<13}{description:<25}"
                            f"{amount:>10.2f}   {category:<20}"
                        )
                    print("-" * 76)

            case "3":
                while True:
                    try:
                        transaction_id = int(
                            input(
                                "Enter transaction ID to "
                                "delete (0 to cancel): "
                            )
                        )
                        if transaction_id < 0 or transaction_id > 2**63 - 1:
                            print(
                                "\nInvalid ID. Please enter a positive "
                                "integer."
                            )
                        elif transaction_id == 0:
                            break
                        else:
                            if confirm_action(
                                f"Are you sure you want to delete "
                                f"transaction '{transaction_id}'? (y/n): "
                            ):
                                if delete_transaction(db_path, transaction_id):
                                    print(
                                        f"Transaction '{transaction_id}' "
                                        "deleted successfully."
                                    )
                                else:
                                    print("Transaction not found.")
                            else:
                                print("Transaction deletion cancelled.")
                            break
                    except ValueError:
                        print("\nInvalid ID. Please enter a positive integer.")
                        continue

            case "4":
                category_menu(rules, rules_path, db_path)

            case "5":
                date_range = select_date_range()
                if date_range is None:
                    continue
                start_date, end_date = date_range
                spending_summary = get_spending_summary(
                    db_path, start_date, end_date
                )

                print("\n===== Spending Summary =====\n")

                if not spending_summary:
                    print(
                        "No spending data found for the selected date range."
                    )
                else:
                    print(f"{'Category':<20}{'Amount':>12}")
                    print("-" * 32)
                    total_spending = 0
                    for category, amount in spending_summary:
                        category = truncate_text(category, 20)
                        print(f"{category:<20}{f'${amount:.2f}':>12}")
                        total_spending += amount
                    print("-" * 32)
                    print(
                        f"\n{'Total Spending':<20}"
                        f"{f'${total_spending:.2f}':>12}"
                    )

            case "6":
                break

            case _:
                print("Invalid input. Please select options from 1 to 6.")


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
                try:
                    create_category(rules, rules_path, new_category)
                    print(f"Category '{new_category}' saved successfully.")
                except ValueError as error:
                    print(error)

            case "3":
                print("\n===== Existing Categories: =====")
                for category in rules:
                    print(category)

                category_name = input("\nEnter category to rename: ")
                try:
                    category_name = validate_rename_target(
                        rules, category_name
                    )
                except ValueError as error:
                    print(error)
                    continue

                while True:
                    new_category = input("Enter new category name: ")
                    try:
                        update_category(
                            rules,
                            rules_path,
                            db_path,
                            category_name,
                            new_category,
                        )
                        print("Category renamed successfully.")
                        break
                    except ValueError as error:
                        print(error)

                    if not confirm_action("Try another name? (y/n): "):
                        break

            case "4":
                print("\n===== Existing Categories: =====")
                for category in rules:
                    print(category)

                category_name = input("\nEnter category to remove: ")
                try:
                    category_name = validate_remove_target(
                        rules, category_name
                    )
                except ValueError as error:
                    print(error)
                    continue

                if confirm_action(
                    f"Are you sure you want to remove "
                    f"'{category_name}'? (y/n): "
                ):
                    delete_category(rules, rules_path, db_path, category_name)
                    print(f"Category '{category_name}' removed successfully.")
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

                category_name = input(
                    "\nEnter the category to add a new keyword: "
                )
                try:
                    validate_keyword_target(rules, category_name)
                except ValueError as error:
                    print(error)
                    continue

                while True:
                    new_keyword = input("Enter new keyword: ")

                    try:
                        create_keyword(
                            rules,
                            rules_path,
                            db_path,
                            category_name,
                            new_keyword,
                        )
                        print(f"Keyword '{new_keyword}' saved successfully.")
                        break
                    except ValueError as error:
                        print(error)
                        if not confirm_action("Try another keyword? (y/n): "):
                            break

            case "3":
                print("\n===== Existing Categories and Keywords: =====")
                for category, keywords in rules.items():
                    print(f"{category}: {', '.join(keywords)}")

                category_name = input(
                    "\nEnter the category to remove a keyword: "
                )
                try:
                    category_name = validate_keyword_target(
                        rules, category_name
                    )
                except ValueError as error:
                    print(error)
                    continue

                while True:
                    keyword_name = input("Enter keyword to remove: ")
                    try:
                        keyword_name = find_keyword(
                            rules, category_name, keyword_name
                        )
                    except ValueError as error:
                        print(error)
                        if not confirm_action("Try another keyword? (y/n): "):
                            break
                        continue

                    if confirm_action(
                        f"Are you sure you want to remove "
                        f"'{keyword_name}' from '{category_name}'? (y/n): "
                    ):
                        delete_keyword(
                            rules,
                            rules_path,
                            db_path,
                            category_name,
                            keyword_name,
                        )
                        print(
                            f"Keyword '{keyword_name}' removed successfully."
                        )
                    else:
                        print("Keyword removal cancelled.")
                    break

            case "4":
                break

            case _:
                print("Invalid input. Please select options from 1 to 4.")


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
                except (ValueError, OverflowError):
                    print(
                        "Invalid year or month. Please enter a valid year and "
                        "a month from 1 to 12."
                    )
                    continue

            case "3":
                try:
                    start_date = input("Enter start date (YYYY-MM-DD): ")
                    end_date = input("Enter end date (YYYY-MM-DD): ")
                    start_date = date.fromisoformat(start_date)
                    end_date = date.fromisoformat(end_date)
                    if start_date > end_date:
                        print(
                            "The start date cannot be later than the end date."
                        )
                        continue
                    return start_date.isoformat(), end_date.isoformat()
                except ValueError:
                    print(
                        "Invalid date. Please enter a valid date in "
                        "YYYY-MM-DD format."
                    )
                    continue

            case "4":
                return None

            case _:
                print("Invalid input. Please select options from 1 to 4.")


def confirm_duplicate(transaction):
    print(f"\nDuplicate transaction: {transaction}")
    return confirm_action("Duplicate found. Insert anyway? (y/n): ")


def confirm_action(prompt):
    while True:
        confirmation = input(prompt).strip().lower()

        if confirmation == "y":
            return True
        elif confirmation == "n":
            return False
        else:
            print("Invalid input. Please enter y or n.")
