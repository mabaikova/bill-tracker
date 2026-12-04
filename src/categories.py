import json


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
