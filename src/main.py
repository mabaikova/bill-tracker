import json
import sqlite3
from pathlib import Path

from categories import (
    load_category_rules,
    save_category_rules,
)
from database import (
    create_database,
    recategorize_transactions,
)
from menus import main_menu


def main():
    project_root = Path(__file__).resolve().parent.parent
    rules_path = project_root / "config" / "category_rules.json"
    db_path = project_root / "data" / "transactions.db"
    rules_path.parent.mkdir(parents=True, exist_ok=True)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    if rules_path.exists():
        rules = load_category_rules(rules_path)
    else:
        rules = {
            "Income": ["payroll"],
            "Bills": ["at&t", "comcast", "spotify"],
            "Shopping": ["amazon", "target"],
            "Other": [],
        }
        save_category_rules(rules_path, rules)

    create_database(db_path)
    recategorize_transactions(db_path, rules)

    main_menu(rules, rules_path, db_path)


if __name__ == "__main__":
    try:
        main()
    except OSError as error:
        print(f"File error: {error}")
        print(
            "Check that the required files and folders exist and are "
            "accessible."
        )
    except sqlite3.Error as error:
        print(f"Database error: {error}")
        print(
            "Check that the database is accessible and not locked by another "
            "application."
        )
    except json.JSONDecodeError as error:
        print(f"Invalid JSON file: {error}")
        print("Check category_rules.json for invalid formatting.")
