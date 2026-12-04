import pandas as pd


def load_transactions(file_path):
    return pd.read_csv(file_path)


def validate_transactions(transactions):
    required = {"date", "description", "amount"}
    actual = set(transactions.columns)
    missing = required - actual

    if missing:
        raise ValueError(
            f"Missing required columns: {', '.join(sorted(missing))}"
        )
    if transactions.empty:
        raise ValueError("CSV file contains no transactions.")


def clean_transactions(transactions):
    transactions["date"] = pd.to_datetime(
        transactions["date"], format="%Y-%m-%d", errors="coerce"
    )
    if transactions["date"].isna().any():
        raise ValueError("Invalid transaction date")
    transactions["description"] = transactions["description"].str.strip()
    if (
        transactions["description"].isna().any()
        or (transactions["description"] == "").any()
    ):
        raise ValueError("Invalid transaction description")
    transactions["amount"] = pd.to_numeric(
        transactions["amount"], errors="coerce"
    )
    if (
        transactions["amount"].isna().any()
        or transactions["amount"].isin([float("inf"), float("-inf")]).any()
    ):
        raise ValueError("Invalid transaction amount")
    return transactions
