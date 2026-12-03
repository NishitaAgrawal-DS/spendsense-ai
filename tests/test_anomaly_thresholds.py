
import pandas as pd

from backend.app.services.anomaly_detection import (
    get_category_thresholds,
)


def test_zero_iqr_applies_percentage_tolerance():
    df = pd.DataFrame({
        "amount": [7.99, 7.99, 7.99, 7.99, 7.99]
    })

    stats = get_category_thresholds(df)

    assert stats["iqr"] == 0
    assert round(stats["threshold"], 2) == 9.99


def test_nonzero_iqr_keeps_original_threshold():
    df = pd.DataFrame({
        "amount": [10, 11, 12, 13, 20]
    })

    stats = get_category_thresholds(df)

    expected = stats["q3"] + (3 * stats["iqr"])

    assert stats["iqr"] > 0
    assert stats["threshold"] == expected



def test_large_transaction_exceeds_zero_iqr_threshold():
    # Historical transactions establish a zero-IQR threshold.
    history = pd.DataFrame({
        "amount": [7.99, 7.99, 7.99, 7.99, 7.99]
    })

    stats = get_category_thresholds(history)

    # A new transaction should exceed the historical threshold.
    new_amount = 18.00

    assert stats["iqr"] == 0
    assert new_amount > stats["threshold"]
