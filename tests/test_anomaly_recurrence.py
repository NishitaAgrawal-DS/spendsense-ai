
import pandas as pd

from backend.app.services.anomaly_detection import (
    detect_recurring_transactions,
)


def test_detects_annual_subscription():
    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "date": [
            "2019-09-01",
            "2020-09-01",
            "2021-09-01",
            "2022-09-01",
        ],
        "description": ["Amazon Prime"] * 4,
        "merchant_normalized": ["AMAZON PRIME"] * 4,
        "category": ["Shopping"] * 4,
        "amount": [79.00, 79.00, 79.00, 79.00],
    })

    results = detect_recurring_transactions(df)

    assert len(results) == 1
    assert results[0]["recurrence_type"] == "annual"
    assert results[0]["confidence"] == "high"
    assert results[0]["recurring_payment_type"] == "subscription"


def test_existing_monthly_recurrence_still_works():
    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "date": [
            "2022-01-01",
            "2022-02-01",
            "2022-03-01",
            "2022-04-01",
        ],
        "description": ["Audible"] * 4,
        "merchant_normalized": ["AUDIBLE"] * 4,
        "category": ["Subscriptions"] * 4,
        "amount": [7.99, 7.99, 7.99, 7.99],
    })

    results = detect_recurring_transactions(df)

    assert len(results) == 1
    assert results[0]["recurrence_type"] == "monthly"


def test_irregular_payments_are_not_annual():
    df = pd.DataFrame({
        "id": [1, 2, 3, 4],
        "date": [
            "2019-01-01",
            "2019-04-01",
            "2020-02-01",
            "2022-06-01",
        ],
        "description": ["Unknown Merchant"] * 4,
        "merchant_normalized": ["UNKNOWN MERCHANT"] * 4,
        "category": ["Shopping"] * 4,
        "amount": [50.00, 52.00, 48.00, 51.00],
    })

    results = detect_recurring_transactions(df)

    assert results == []
