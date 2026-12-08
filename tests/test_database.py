import pandas as pd
import pytest

from database import (
    create_database,
    delete_transaction,
    get_spending_summary,
    get_transactions,
    insert_transactions,
    recategorize_transactions,
)


@pytest.fixture
def test_db(tmp_path):
    db_path = tmp_path / "test_transactions.db"
    create_database(db_path)
    return db_path


@pytest.fixture
def sample_transactions():
    return pd.DataFrame(
        {
            "date": ["2026-12-01"],
            "description": ["Amazon purchase"],
            "amount": [-25.50],
            "category": ["Shopping"],
        }
    )


@pytest.fixture
def multiple_transactions():
    return pd.DataFrame(
        {
            "date": ["2026-12-01", "2026-12-05", "2026-12-10"],
            "description": ["Amazon", "Spotify", "Target"],
            "amount": [-25.50, -15.00, -40.00],
            "category": ["Shopping", "Bills", "Shopping"],
        }
    )


def test_get_empty_transactions(test_db):
    result = get_transactions(test_db)

    assert result == []


def test_insert_transactions(test_db, sample_transactions):
    inserted_count, duplicate_count = insert_transactions(
        test_db, sample_transactions, lambda _: False
    )

    assert inserted_count == 1
    assert duplicate_count == 0

    rows = get_transactions(test_db)

    assert len(rows) == 1
    assert rows[0] == (1, "2026-12-01", "Amazon purchase", -25.50, "Shopping")


def test_skip_duplicate_transactions(test_db, sample_transactions):
    insert_transactions(test_db, sample_transactions, lambda _: False)

    inserted_count, duplicate_count = insert_transactions(
        test_db, sample_transactions, lambda _: False
    )

    assert inserted_count == 0
    assert duplicate_count == 1
    assert len(get_transactions(test_db)) == 1


def test_allow_duplicate_transactions(test_db, sample_transactions):
    insert_transactions(test_db, sample_transactions, lambda _: False)

    inserted_count, duplicate_count = insert_transactions(
        test_db, sample_transactions, lambda _: True
    )

    assert inserted_count == 1
    assert duplicate_count == 0
    assert len(get_transactions(test_db)) == 2


def test_skip_duplicates_in_same_import(test_db, sample_transactions):
    transactions = pd.concat(
        [sample_transactions, sample_transactions],
        ignore_index=True,
    )

    inserted_count, duplicate_count = insert_transactions(
        test_db, transactions, lambda _: False
    )

    assert inserted_count == 1
    assert duplicate_count == 1
    assert len(get_transactions(test_db)) == 1


def test_delete_transaction(test_db, sample_transactions):
    insert_transactions(test_db, sample_transactions, lambda _: False)

    result = delete_transaction(test_db, 1)

    assert result is True
    assert get_transactions(test_db) == []


def test_delete_nonexistent_transaction(test_db):
    result = delete_transaction(test_db, 1)

    assert result is False


def test_filter_transactions_by_date(test_db, multiple_transactions):
    insert_transactions(test_db, multiple_transactions, lambda _: False)

    rows = get_transactions(test_db, "2026-12-01", "2026-12-05")

    assert len(rows) == 2
    assert {row[1] for row in rows} == {"2026-12-01", "2026-12-05"}


def test_filter_by_start_date(test_db, multiple_transactions):
    insert_transactions(test_db, multiple_transactions, lambda _: False)

    rows = get_transactions(test_db, start_date="2026-12-02")

    assert len(rows) == 2
    assert {row[1] for row in rows} == {"2026-12-05", "2026-12-10"}


def test_filter_by_end_date(test_db, multiple_transactions):
    insert_transactions(test_db, multiple_transactions, lambda _: False)

    rows = get_transactions(test_db, end_date="2026-12-06")

    assert len(rows) == 2
    assert {row[1] for row in rows} == {"2026-12-01", "2026-12-05"}


def test_filter_no_matching_dates(test_db, multiple_transactions):
    insert_transactions(test_db, multiple_transactions, lambda _: False)

    rows = get_transactions(test_db, "2026-12-15", "2026-12-20")

    assert len(rows) == 0


def test_spending_summary(test_db, multiple_transactions):
    insert_transactions(test_db, multiple_transactions, lambda _: False)

    result = get_spending_summary(test_db)

    assert result == [
        ("Shopping", 65.50),
        ("Bills", 15.00),
    ]


def test_empty_spending_summary(test_db):
    result = get_spending_summary(test_db)

    assert result == []


def test_spending_summary_excludes_income(test_db, multiple_transactions):
    multiple_transactions.loc[3] = [
        "2026-12-05",
        "Paycheck",
        1500.00,
        "Income",
    ]

    insert_transactions(test_db, multiple_transactions, lambda _: False)

    result = get_spending_summary(test_db)

    assert result == [
        ("Shopping", 65.50),
        ("Bills", 15.00),
    ]


def test_spending_summary_date_range(test_db, multiple_transactions):
    insert_transactions(test_db, multiple_transactions, lambda _: False)

    result = get_spending_summary(
        test_db, start_date="2026-12-01", end_date="2026-12-05"
    )

    assert result == [
        ("Shopping", 25.50),
        ("Bills", 15.00),
    ]


def test_spending_summary_start_date(test_db, multiple_transactions):
    insert_transactions(test_db, multiple_transactions, lambda _: False)

    result = get_spending_summary(test_db, start_date="2026-12-05")

    assert result == [
        ("Shopping", 40.00),
        ("Bills", 15.00),
    ]


def test_spending_summary_end_date(test_db, multiple_transactions):
    insert_transactions(test_db, multiple_transactions, lambda _: False)

    result = get_spending_summary(test_db, end_date="2026-12-05")

    assert result == [
        ("Shopping", 25.50),
        ("Bills", 15.00),
    ]


def test_recategorize_transactions(test_db, sample_transactions):
    insert_transactions(test_db, sample_transactions, lambda _: False)

    rules = {
        "Bills": ["amazon"],
        "Other": [],
    }

    recategorize_transactions(test_db, rules)

    rows = get_transactions(test_db)

    assert len(rows) == 1
    assert rows[0][4] == "Bills"


def test_recategorize_unmatched_transaction(test_db, sample_transactions):
    insert_transactions(test_db, sample_transactions, lambda _: False)

    rules = {
        "Other": [],
    }

    recategorize_transactions(test_db, rules)

    rows = get_transactions(test_db)

    assert len(rows) == 1
    assert rows[0][4] == "Other"
