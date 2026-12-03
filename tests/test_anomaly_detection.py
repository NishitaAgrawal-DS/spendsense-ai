
import pandas as pd
import pytest
from types import SimpleNamespace

from backend.app.services import anomaly_detection as detector


def make_transactions(amounts, category="Groceries"):
    return pd.DataFrame({
        "id": list(range(1, len(amounts) + 1)),
        "date": pd.date_range("2022-01-01", periods=len(amounts)),
        "description": [f"Transaction {i}" for i in range(len(amounts))],
        "category": [category] * len(amounts),
        "amount": amounts,
    })


def test_default_minimum_anomaly_amount(monkeypatch):
    monkeypatch.delenv("SPENDSENSE_MIN_ANOMALY_AMOUNT", raising=False)
    assert detector.get_min_anomaly_amount() == 10.0


def test_configurable_minimum_anomaly_amount(monkeypatch):
    monkeypatch.setenv("SPENDSENSE_MIN_ANOMALY_AMOUNT", "25.5")
    assert detector.get_min_anomaly_amount() == 25.5


def test_invalid_minimum_anomaly_amount(monkeypatch):
    monkeypatch.setenv("SPENDSENSE_MIN_ANOMALY_AMOUNT", "invalid")

    with pytest.raises(ValueError):
        detector.get_min_anomaly_amount()


@pytest.mark.parametrize(
    "amount, threshold, expected",
    [
        (100, 100, "low"),
        (150, 100, "medium"),
        (200, 100, "high"),
    ],
)
def test_severity_levels(amount, threshold, expected):
    assert detector.get_severity(amount, threshold) == expected


def test_large_transaction_detection_uses_minimum_threshold():
    # Many ordinary transactions plus one high transaction.
    df = make_transactions([20] * 19 + [500])

    results = detector.detect_large_transactions(df, min_amount=600)

    assert results == []


def test_large_transaction_detection_returns_severity():
    df = make_transactions([20] * 19 + [500])

    results = detector.detect_large_transactions(df, min_amount=10)

    assert len(results) == 1
    assert results[0]["transaction_id"] == 20
    assert results[0]["severity"] in {"low", "medium", "high"}
    assert results[0]["detection_method"] == "IQR"


def test_duplicate_detection_flags_matching_records():
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "date": pd.to_datetime([
            "2022-01-01",
            "2022-01-01",
            "2022-01-02",
        ]),
        "description": ["Coffee shop", "Coffee shop", "Groceries"],
        "category": ["Food", "Food", "Groceries"],
        "amount": [12.50, 12.50, 40.00],
    })

    results = detector.detect_duplicate_transactions(df)

    assert len(results) == 2
    assert {item["transaction_id"] for item in results} == {1, 2}
    assert all(item["severity"] == "review" for item in results)


def test_transaction_data_excludes_non_spending_categories(monkeypatch):
    transactions = [
        SimpleNamespace(
            id=1,
            transaction_date="2022-01-01",
            description="Grocery store",
            category="Groceries",
            debit_amount=50,
        ),
        SimpleNamespace(
            id=2,
            transaction_date="2022-01-02",
            description="Transfer",
            category="Account transfer",
            debit_amount=500,
        ),
        SimpleNamespace(
            id=3,
            transaction_date="2022-01-03",
            description="Investment",
            category="Investment",
            debit_amount=100,
        ),
    ]

    class FakeQuery:
        def filter(self, *args, **kwargs):
            return self

        def all(self):
            return transactions

    class FakeDB:
        def query(self, *args, **kwargs):
            return FakeQuery()

    df = detector.get_transaction_data(FakeDB())

    assert len(df) == 1
    assert df.iloc[0]["category"] == "Groceries"
    assert df.iloc[0]["amount"] == 50


def test_run_anomaly_detection_returns_expected_structure(monkeypatch):
    df = make_transactions([20] * 19 + [500])

    monkeypatch.setattr(detector, "get_transaction_data", lambda db: df)

    result = detector.run_anomaly_detection(db=None, min_amount=10)

    assert result["total_transactions_analyzed"] == 20
    assert result["minimum_anomaly_amount"] == 10
    assert "large_transaction_anomalies" in result
    assert "ml_anomalies" in result
    assert "duplicate_transactions" in result
    assert "data_warning" in result
