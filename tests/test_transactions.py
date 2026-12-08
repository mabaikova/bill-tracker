import pandas as pd
import pytest

from transactions import clean_transactions, validate_transactions


@pytest.fixture
def valid_transactions():
    return pd.DataFrame(
        {
            "date": ["2026-12-01"],
            "description": ["Amazon purchase"],
            "amount": [-25.00],
        }
    )


def test_validate_valid_transactions(valid_transactions):
    validate_transactions(valid_transactions)


def test_validate_missing_columns(valid_transactions):
    transactions = valid_transactions.drop(columns=["amount"])

    with pytest.raises(ValueError):
        validate_transactions(transactions)


def test_validate_empty_transactions(valid_transactions):
    transactions = valid_transactions.iloc[:0]

    with pytest.raises(ValueError):
        validate_transactions(transactions)


def test_clean_description(valid_transactions):
    valid_transactions.loc[0, "description"] = "  Amazon  "

    result = clean_transactions(valid_transactions)

    assert result.loc[0, "description"] == "Amazon"


def test_clean_invalid_date(valid_transactions):
    valid_transactions.loc[0, "date"] = "invalid date"

    with pytest.raises(ValueError):
        clean_transactions(valid_transactions)


def test_clean_invalid_amount(valid_transactions):
    valid_transactions["amount"] = "abc"

    with pytest.raises(ValueError):
        clean_transactions(valid_transactions)


def test_clean_empty_description(valid_transactions):
    valid_transactions.loc[0, "description"] = "  "

    with pytest.raises(ValueError):
        clean_transactions(valid_transactions)
