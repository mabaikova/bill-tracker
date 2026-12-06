import json
import sqlite3

from initialization import initialize_application
from menus import main_menu


def main():
    rules, rules_path, db_path = initialize_application()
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
