import calendar
import sqlite3
from datetime import date
from tkinter import filedialog

import pandas as pd

from categories import (
    categorize_transaction,
    save_category_rules,
)
from database import (
    delete_transaction,
    get_spending_summary,
    get_transactions,
    insert_transactions,
    recategorize_transactions,
)
from transactions import (
    clean_transactions,
    load_transactions,
    validate_transactions,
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
                        transactions = load_transactions(file_path)
                        validate_transactions(transactions)
                        transactions = clean_transactions(transactions)
                        transactions["category"] = transactions[
                            "description"
                        ].apply(categorize_transaction, args=(rules,))
                        transactions["date"] = transactions[
                            "date"
                        ].dt.strftime("%Y-%m-%d")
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
                            confirmation = (
                                input(
                                    f"Are you sure you want to delete "
                                    "transaction "
                                    f"'{transaction_id}'? (y/n): "
                                )
                                .strip()
                                .lower()
                            )
                            if confirmation == "y":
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
                        new_category = input(
                            "Enter new category name: "
                        ).strip()

                        if new_category == "":
                            print("Category name cannot be empty.")
                            continue

                        if new_category == old_category:
                            print(
                                f"Category '{old_category}' already has that "
                                "name. Try again."
                            )
                            continue

                        for category in rules:
                            if (
                                new_category.lower() == category.lower()
                                and category != old_category
                            ):
                                print(
                                    f"Category '{new_category}' already "
                                    "exists."
                                )
                                break
                        else:
                            rules[new_category] = rules.pop(old_category)
                            save_and_sync_rules(rules_path, db_path, rules)
                            print("Category renamed successfully.")
                            break

                        retry = (
                            input("Try another name? (y/n): ").strip().lower()
                        )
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

                confirmation = (
                    input(
                        f"Are you sure you want to remove "
                        f"'{remove_category}'? (y/n): "
                    )
                    .strip()
                    .lower()
                )
                if confirmation == "y":
                    del rules[remove_category]
                    save_and_sync_rules(rules_path, db_path, rules)
                    print(
                        f"Category '{remove_category}' removed successfully."
                    )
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

                keyword_category = input(
                    "\nEnter the category to add a new keyword: "
                ).strip()
                for category in rules:
                    if keyword_category.lower() == category.lower():
                        keyword_category = category
                        break
                else:
                    print("Category not found.")
                    continue

                if keyword_category == "Other":
                    print(
                        "'Other' is the default category and cannot have "
                        "keywords."
                    )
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

                keyword_category = input(
                    "\nEnter the category to remove a keyword: "
                ).strip()
                for category in rules:
                    if keyword_category.lower() == category.lower():
                        keyword_category = category
                        break
                else:
                    print("Category not found.")
                    continue

                if keyword_category == "Other":
                    print(
                        "'Other' is the default category and has no keywords "
                        "to remove."
                    )
                    continue

                remove_keyword = input("Enter keyword to remove: ").strip()
                for keyword in rules[keyword_category]:
                    if remove_keyword.lower() == keyword.lower():
                        remove_keyword = keyword
                        break
                else:
                    print("Keyword not found.")
                    continue

                confirmation = (
                    input(
                        f"Are you sure you want to remove '{remove_keyword}'? "
                        "(y/n): "
                    )
                    .strip()
                    .lower()
                )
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
