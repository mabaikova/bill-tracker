from pathlib import Path

from categories import (
    load_category_rules,
    save_category_rules,
)
from database import (
    create_database,
    recategorize_transactions,
)


def initialize_application():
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

    return rules, rules_path, db_path
