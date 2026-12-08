import pytest

from categories import categorize_transaction


@pytest.fixture
def rules():
    return {
        "Shopping": ["amazon"],
        "Bills": ["spotify"],
        "Other": [],
    }


def test_categorize_matching_keyword(rules):
    result = categorize_transaction("Amazon purchase", rules)

    assert result == "Shopping"


def test_categorize_unmatched_keyword(rules):
    result = categorize_transaction("Unknown purchase", rules)

    assert result == "Other"


def test_categorize_case_insensitive(rules):
    result = categorize_transaction("AMAZON PURCHASE", rules)

    assert result == "Shopping"


def test_categorize_second_category(rules):
    result = categorize_transaction("Spotify subscription", rules)

    assert result == "Bills"
