import pytest

from backend.app.services.anomaly_detection import normalize_merchant_name


@pytest.mark.parametrize(
    "description, expected",
    [
        ("AMAZON UK PRIME AM", "AMAZON PRIME"),
        ("AMAZON.CO.UK*PR1TB", "AMAZON PRIME"),
        ("Amazon Prime", "AMAZON PRIME"),
        ("Amazon UK Marketplace", "AMAZON"),
        ("AMZN Mktp UK", "AMAZON"),
        ("AUDIBLE UK", "AUDIBLE"),
        ("BARCLAYS UK MTGES", "BARCLAYS MORTGAGE"),
        ("VIRGIN MEDIA PYMTS", "VIRGIN MEDIA"),
    ],
)
def test_normalize_merchant_name(description, expected):
    assert normalize_merchant_name(description) == expected