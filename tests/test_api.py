import pandas as pd
import pytest
from fastapi.testclient import TestClient

import api
from categories import save_category_rules
from database import create_database, insert_transactions


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test_transactions.db"
    rules_path = tmp_path / "test_rules.json"

    rules = {
        "Shopping": ["amazon"],
        "Bills": ["spotify"],
        "Income": ["payroll"],
        "Other": [],
    }

    create_database(db_path)
    save_category_rules(rules_path, rules)

    monkeypatch.setattr(
        api,
        "initialize_application",
        lambda: (rules, rules_path, db_path),
    )

    with TestClient(api.app) as test_client:
        yield test_client


@pytest.fixture
def populated_client(client):
    transactions = pd.DataFrame(
        {
            "date": ["2026-12-01", "2026-12-05", "2026-12-10"],
            "description": ["Amazon", "Spotify", "Target"],
            "amount": [-25.50, -15.00, -40.00],
            "category": ["Shopping", "Bills", "Shopping"],
        }
    )

    insert_transactions(api.app.state.db_path, transactions, lambda _: False)

    return client


@pytest.fixture
def sample_csv():
    return (
        b"date,description,amount\n"
        b"2026-12-01,Amazon,-25.50\n"
        b"2026-12-05,Spotify,-15.00\n"
    )


def test_health_endpoint(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {"message": "Bill Tracker API is running"}


def test_get_empty_transactions(client):
    response = client.get("/transactions")

    assert response.status_code == 200
    assert response.json() == []


def test_get_transactions(populated_client):
    response = populated_client.get("/transactions")

    assert response.status_code == 200

    transactions = response.json()

    assert len(transactions) == 3
    assert transactions[0] == {
        "id": 1,
        "date": "2026-12-01",
        "description": "Amazon",
        "amount": -25.50,
        "category": "Shopping",
    }


def test_get_transactions_date_range(populated_client):
    response = populated_client.get(
        "/transactions",
        params={
            "start_date": "2026-12-01",
            "end_date": "2026-12-05",
        },
    )

    assert response.status_code == 200

    transactions = response.json()

    assert len(transactions) == 2
    assert {row["date"] for row in transactions} == {
        "2026-12-01",
        "2026-12-05",
    }


def test_get_transactions_start_date(populated_client):
    response = populated_client.get(
        "/transactions",
        params={"start_date": "2026-12-05"},
    )

    assert response.status_code == 200

    transactions = response.json()

    assert len(transactions) == 2
    assert {row["date"] for row in transactions} == {
        "2026-12-05",
        "2026-12-10",
    }


def test_get_transactions_end_date(populated_client):
    response = populated_client.get(
        "/transactions",
        params={"end_date": "2026-12-05"},
    )

    assert response.status_code == 200

    transactions = response.json()

    assert len(transactions) == 2
    assert {row["date"] for row in transactions} == {
        "2026-12-01",
        "2026-12-05",
    }


def test_get_transactions_invalid_date(client):
    response = client.get(
        "/transactions",
        params={"start_date": "invalid-date"},
    )

    assert response.status_code == 422


def test_get_transactions_invalid_date_range(client):
    response = client.get(
        "/transactions",
        params={
            "start_date": "2026-12-10",
            "end_date": "2026-12-01",
        },
    )

    assert response.status_code == 400


def test_delete_transaction_endpoint(populated_client):
    response = populated_client.delete("/transactions/1")

    assert response.status_code == 200
    assert response.json() == {"message": "Transaction removed successfully."}

    response = populated_client.get("/transactions")

    assert response.status_code == 200

    transactions = response.json()

    assert len(transactions) == 2
    assert {row["id"] for row in transactions} == {2, 3}


def test_delete_nonexistent_transaction(populated_client):
    response = populated_client.delete("/transactions/999")

    assert response.status_code == 404

    response = populated_client.get("/transactions")

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_delete_invalid_transaction_id(populated_client):
    response = populated_client.delete("/transactions/0")

    assert response.status_code == 400

    response = populated_client.get("/transactions")

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_delete_noninteger_transaction_id(populated_client):
    response = populated_client.delete("/transactions/abc")

    assert response.status_code == 422

    response = populated_client.get("/transactions")

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_import_transactions(client, sample_csv):
    response = client.post(
        "/transactions/import",
        files={"file": ("transactions.csv", sample_csv, "text/csv")},
    )

    assert response.status_code == 201

    result = response.json()

    assert result["inserted_count"] == 2
    assert result["duplicate_count"] == 0

    response = client.get("/transactions")

    assert response.status_code == 200

    transactions = response.json()

    assert len(transactions) == 2
    assert {row["description"]: row["category"] for row in transactions} == {
        "Amazon": "Shopping",
        "Spotify": "Bills",
    }


def test_import_skip_duplicates(client, sample_csv):
    client.post(
        "/transactions/import",
        files={"file": ("transactions.csv", sample_csv, "text/csv")},
    )

    response = client.post(
        "/transactions/import",
        params={"allow_duplicates": False},
        files={"file": ("transactions.csv", sample_csv, "text/csv")},
    )

    assert response.status_code == 201

    result = response.json()

    assert result["inserted_count"] == 0
    assert result["duplicate_count"] == 2

    response = client.get("/transactions")

    assert response.status_code == 200
    assert len(response.json()) == 2


def test_import_allow_duplicates(client, sample_csv):
    client.post(
        "/transactions/import",
        files={"file": ("transactions.csv", sample_csv, "text/csv")},
    )

    response = client.post(
        "/transactions/import",
        params={"allow_duplicates": True},
        files={"file": ("transactions.csv", sample_csv, "text/csv")},
    )

    assert response.status_code == 201

    result = response.json()

    assert result["inserted_count"] == 2
    assert result["duplicate_count"] == 0

    response = client.get("/transactions")

    assert response.status_code == 200
    assert len(response.json()) == 4


def test_import_invalid_file_type(client, sample_csv):
    response = client.post(
        "/transactions/import",
        files={"file": ("transactions.txt", sample_csv, "text/plain")},
    )

    assert response.status_code == 400

    response = client.get("/transactions")

    assert response.status_code == 200
    assert response.json() == []


def test_import_missing_columns(client):
    invalid_csv = b"date,description\n2026-12-01,Amazon\n"

    response = client.post(
        "/transactions/import",
        files={"file": ("transactions.csv", invalid_csv, "text/csv")},
    )

    assert response.status_code == 400

    response = client.get("/transactions")

    assert response.status_code == 200
    assert response.json() == []


def test_import_invalid_amount(client):
    invalid_csv = b"date,description,amount\n2026-12-01,Amazon,abc\n"

    response = client.post(
        "/transactions/import",
        files={"file": ("transactions.csv", invalid_csv, "text/csv")},
    )

    assert response.status_code == 400

    response = client.get("/transactions")

    assert response.status_code == 200
    assert response.json() == []


def test_get_categories(client):
    response = client.get("/categories")

    assert response.status_code == 200
    assert response.json() == {
        "Shopping": ["amazon"],
        "Bills": ["spotify"],
        "Income": ["payroll"],
        "Other": [],
    }


def test_create_category(client):
    response = client.post(
        "/categories",
        json={"name": "Entertainment"},
    )

    assert response.status_code == 201

    response = client.get("/categories")

    assert response.status_code == 200
    assert response.json()["Entertainment"] == []


def test_create_duplicate_category(client):
    response = client.post(
        "/categories",
        json={"name": "shopping"},
    )

    assert response.status_code == 400

    response = client.get("/categories")

    assert response.status_code == 200
    assert len(response.json()) == 4


def test_rename_category(populated_client):
    response = populated_client.patch(
        "/categories/Shopping",
        json={"name": "Purchases"},
    )

    assert response.status_code == 200

    response = populated_client.get("/categories")

    assert response.status_code == 200

    categories = response.json()

    assert "Shopping" not in categories
    assert categories["Purchases"] == ["amazon"]

    response = populated_client.get("/transactions")

    assert response.status_code == 200

    assert {
        row["description"]: row["category"] for row in response.json()
    } == {
        "Amazon": "Purchases",
        "Spotify": "Bills",
        "Target": "Other",
    }


def test_rename_nonexistent_category(populated_client):
    response = populated_client.patch(
        "/categories/Nonexistent",
        json={"name": "Purchases"},
    )

    assert response.status_code == 400

    response = populated_client.get("/categories")

    assert response.status_code == 200

    categories = response.json()

    assert len(categories) == 4
    assert "Purchases" not in categories


def test_delete_category(populated_client):
    response = populated_client.delete("/categories/Shopping")

    assert response.status_code == 200

    response = populated_client.get("/categories")

    assert response.status_code == 200
    assert "Shopping" not in response.json()
    assert len(response.json()) == 3

    response = populated_client.get("/transactions")

    assert response.status_code == 200
    assert {
        row["description"]: row["category"] for row in response.json()
    } == {
        "Amazon": "Other",
        "Spotify": "Bills",
        "Target": "Other",
    }


def test_delete_nonexistent_category(client):
    response = client.delete("/categories/Nonexistent")

    assert response.status_code == 400

    response = client.get("/categories")

    assert response.status_code == 200
    assert len(response.json()) == 4


def test_delete_reserved_category(client):
    response = client.delete("/categories/Other")

    assert response.status_code == 400

    response = client.get("/categories")

    assert response.status_code == 200
    assert "Other" in response.json()
    assert len(response.json()) == 4


def test_create_keyword(populated_client):
    response = populated_client.post(
        "/categories/Shopping/keywords",
        json={"name": "target"},
    )

    assert response.status_code == 201

    response = populated_client.get("/categories")

    assert response.status_code == 200
    assert "target" in response.json()["Shopping"]

    response = populated_client.get("/transactions")

    assert response.status_code == 200
    assert {
        row["description"]: row["category"] for row in response.json()
    } == {
        "Amazon": "Shopping",
        "Spotify": "Bills",
        "Target": "Shopping",
    }


def test_create_duplicate_keyword(client):
    response = client.post(
        "/categories/Shopping/keywords",
        json={"name": "amazon"},
    )

    assert response.status_code == 400

    response = client.get("/categories")

    assert response.status_code == 200
    assert response.json()["Shopping"] == ["amazon"]


def test_create_keyword_in_other(client):
    response = client.post(
        "/categories/Other/keywords",
        json={"name": "walmart"},
    )

    assert response.status_code == 400

    response = client.get("/categories")

    assert response.status_code == 200
    assert response.json()["Other"] == []


def test_create_keyword_in_nonexistent_category(client):
    response = client.post(
        "/categories/Nonexistent/keywords",
        json={"name": "walmart"},
    )

    assert response.status_code == 400

    response = client.get("/categories")

    assert response.status_code == 200
    assert len(response.json()) == 4
    assert "Nonexistent" not in response.json()


def test_delete_keyword(populated_client):
    response = populated_client.delete("/categories/Shopping/keywords/amazon")

    assert response.status_code == 200

    response = populated_client.get("/categories")

    assert response.status_code == 200
    assert response.json()["Shopping"] == []

    response = populated_client.get("/transactions")

    assert response.status_code == 200
    assert {
        row["description"]: row["category"] for row in response.json()
    } == {
        "Amazon": "Other",
        "Spotify": "Bills",
        "Target": "Other",
    }


def test_delete_nonexistent_keyword(client):
    response = client.delete("/categories/Shopping/keywords/walmart")

    assert response.status_code == 400

    response = client.get("/categories")

    assert response.status_code == 200
    assert response.json()["Shopping"] == ["amazon"]


def test_delete_keyword_in_nonexistent_category(client):
    response = client.delete("/categories/Nonexistent/keywords/amazon")

    assert response.status_code == 400

    response = client.get("/categories")

    assert response.status_code == 200
    assert "Nonexistent" not in response.json()
    assert response.json()["Shopping"] == ["amazon"]


def test_empty_spending_summary(client):
    response = client.get("/spending-summary")

    assert response.status_code == 200
    assert response.json() == []


def test_spending_summary(populated_client):
    response = populated_client.get("/spending-summary")

    assert response.status_code == 200
    assert response.json() == [
        {"category": "Shopping", "total_amount": 65.50},
        {"category": "Bills", "total_amount": 15.00},
    ]


def test_spending_summary_date_range(populated_client):
    response = populated_client.get(
        "/spending-summary",
        params={
            "start_date": "2026-12-01",
            "end_date": "2026-12-05",
        },
    )

    assert response.status_code == 200
    assert response.json() == [
        {"category": "Shopping", "total_amount": 25.50},
        {"category": "Bills", "total_amount": 15.00},
    ]


def test_spending_summary_start_date(populated_client):
    response = populated_client.get(
        "/spending-summary",
        params={
            "start_date": "2026-12-05",
        },
    )

    assert response.status_code == 200
    assert response.json() == [
        {"category": "Shopping", "total_amount": 40.00},
        {"category": "Bills", "total_amount": 15.00},
    ]


def test_spending_summary_end_date(populated_client):
    response = populated_client.get(
        "/spending-summary",
        params={
            "end_date": "2026-12-05",
        },
    )

    assert response.status_code == 200
    assert response.json() == [
        {"category": "Shopping", "total_amount": 25.50},
        {"category": "Bills", "total_amount": 15.00},
    ]


def test_spending_summary_invalid_date(client):
    response = client.get(
        "/spending-summary",
        params={"start_date": "invalid-date"},
    )

    assert response.status_code == 422


def test_spending_summary_invalid_date_range(client):
    response = client.get(
        "/spending-summary",
        params={
            "start_date": "2026-12-10",
            "end_date": "2026-12-01",
        },
    )

    assert response.status_code == 400
