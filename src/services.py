from categories import (
    add_category,
    add_keyword,
    categorize_transaction,
    remove_category,
    remove_keyword,
    rename_category,
    save_category_rules,
)
from database import (
    insert_transactions,
    recategorize_transactions,
)
from transactions import (
    clean_transactions,
    load_transactions,
    validate_transactions,
)


def import_transactions(db_path, file_path, rules, confirm_duplicate):
    transactions = load_transactions(file_path)
    validate_transactions(transactions)
    transactions = clean_transactions(transactions)
    transactions["category"] = transactions["description"].apply(
        categorize_transaction, args=(rules,)
    )
    transactions["date"] = transactions["date"].dt.strftime("%Y-%m-%d")
    return insert_transactions(db_path, transactions, confirm_duplicate)


def create_category(rules, rules_path, new_category):
    add_category(rules, new_category)
    save_category_rules(rules_path, rules)


def update_category(rules, rules_path, db_path, old_category, new_category):
    rename_category(rules, old_category, new_category)
    save_category_rules(rules_path, rules)
    recategorize_transactions(db_path, rules)


def delete_category(rules, rules_path, db_path, category_name):
    remove_category(rules, category_name)
    save_category_rules(rules_path, rules)
    recategorize_transactions(db_path, rules)


def create_keyword(rules, rules_path, db_path, category_name, new_keyword):
    add_keyword(rules, category_name, new_keyword)
    save_category_rules(rules_path, rules)
    recategorize_transactions(db_path, rules)


def delete_keyword(rules, rules_path, db_path, category_name, keyword_name):
    remove_keyword(rules, category_name, keyword_name)
    save_category_rules(rules_path, rules)
    recategorize_transactions(db_path, rules)
