
import pandas as pd

from backend.app.services.anomaly_detection import (
    detect_repeated_payment_bursts,
)


def test_detects_repeated_payments_within_seven_days():
    df = pd.DataFrame({
        "id": [1, 2, 3],
        "date": [
            "2022-01-01",
            "2022-01-04",
            "2022-01-20",
        ],
        "description": [
            "Barclays Mortgage",
            "Barclays Mortgage",
            "Barclays Mortgage",
        ],
        "merchant_normalized": [
            "BARCLAYS MORTGAGE",
            "BARCLAYS MORTGAGE",
            "BARCLAYS MORTGAGE",
        ],
        "category": ["Bills", "Bills", "Bills"],
        "amount": [981.71, 981.71, 981.71],
    })

    results = detect_repeated_payment_bursts(df)

    assert len(results) == 2
    assert {item["transaction_id"] for item in results} == {1, 2}
    assert all(
        item["detection_method"] == "PaymentBurstRule"
        for item in results
    )


def test_does_not_flag_payments_more_than_seven_days_apart():
    df = pd.DataFrame({
        "id": [1, 2],
        "date": ["2022-01-01", "2022-01-15"],
        "description": ["Barclays Mortgage"] * 2,
        "merchant_normalized": ["BARCLAYS MORTGAGE"] * 2,
        "category": ["Bills"] * 2,
        "amount": [981.71, 981.71],
    })

    results = detect_repeated_payment_bursts(df)

    assert results == []


def test_does_not_flag_same_date_transactions():
    df = pd.DataFrame({
        "id": [1, 2],
        "date": ["2022-01-01", "2022-01-01"],
        "description": ["Barclays Mortgage"] * 2,
        "merchant_normalized": ["BARCLAYS MORTGAGE"] * 2,
        "category": ["Bills"] * 2,
        "amount": [981.71, 981.71],
    })

    results = detect_repeated_payment_bursts(df)

    assert results == []


def test_does_not_mix_different_merchants():
    df = pd.DataFrame({
        "id": [1, 2],
        "date": ["2022-01-01", "2022-01-03"],
        "description": ["Barclays Mortgage", "Virgin Media"],
        "merchant_normalized": [
            "BARCLAYS MORTGAGE",
            "VIRGIN MEDIA",
        ],
        "category": ["Bills", "Bills"],
        "amount": [981.71, 27.99],
    })

    results = detect_repeated_payment_bursts(df)

    assert results == []
