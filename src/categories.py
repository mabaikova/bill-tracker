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


def add_category(rules, new_category):
    new_category = new_category.strip()
    if new_category == "":
        raise ValueError("Category name cannot be empty.")
    for category in rules:
        if new_category.lower() == category.lower():
            raise ValueError(f"Category '{new_category}' already exists.")
    rules[new_category] = []


def find_category(rules, category_name):
    category_name = category_name.strip()

    for category in rules:
        if category_name.lower() == category.lower():
            return category

    raise ValueError("Category not found.")


def validate_rename_target(rules, old_category):
    old_category = find_category(rules, old_category)

    if old_category == "Other":
        raise ValueError("The 'Other' category cannot be renamed.")

    return old_category


def rename_category(rules, old_category, new_category):
    old_category = validate_rename_target(rules, old_category)
    new_category = new_category.strip()

    if new_category == "":
        raise ValueError("Category name cannot be empty.")

    if new_category == old_category:
        raise ValueError(
            f"Category '{old_category}' already has that name. Try again."
        )

    for category in rules:
        if (
            new_category.lower() == category.lower()
            and category != old_category
        ):
            raise ValueError(f"Category '{new_category}' already exists.")

    rules[new_category] = rules.pop(old_category)


def validate_remove_target(rules, category_name):
    category_name = find_category(rules, category_name)

    if category_name == "Other":
        raise ValueError("The 'Other' category cannot be removed.")

    return category_name


def remove_category(rules, category_name):
    category_name = validate_remove_target(rules, category_name)
    del rules[category_name]


def validate_keyword_target(rules, category_name):
    category_name = find_category(rules, category_name)

    if category_name == "Other":
        raise ValueError(
            "'Other' is the default category and cannot have keywords."
        )

    return category_name


def add_keyword(rules, category_name, new_keyword):
    category_name = validate_keyword_target(rules, category_name)

    new_keyword = new_keyword.strip()

    if new_keyword == "":
        raise ValueError("Keyword cannot be empty.")

    for keywords in rules.values():
        for keyword in keywords:
            if new_keyword.lower() == keyword.lower():
                raise ValueError(f"Keyword '{new_keyword}' already exists.")

    rules[category_name].append(new_keyword)


def find_keyword(rules, category_name, keyword_name):
    keyword_name = keyword_name.strip()

    for keyword in rules[category_name]:
        if keyword_name.lower() == keyword.lower():
            return keyword

    raise ValueError("Keyword not found.")


def remove_keyword(rules, category_name, keyword_name):
    category_name = validate_keyword_target(rules, category_name)
    keyword_name = find_keyword(rules, category_name, keyword_name)
    rules[category_name].remove(keyword_name)
