
from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def test_home_endpoint():
    response = client.get("/")

    assert response.status_code == 200
    assert response.json()["status"] == "running"


def test_summary_endpoint():
    response = client.get("/summary")

    assert response.status_code == 200

    data = response.json()

    assert "total_transactions" in data
    assert "total_debits" in data
    assert "total_credits" in data
    assert "net_cash_flow" in data


def test_categories_endpoint():
    response = client.get("/categories")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_monthly_endpoint():
    response = client.get("/monthly-spending")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_top_transactions_endpoint():
    response = client.get("/top-transactions?limit=5")

    assert response.status_code == 200
    assert len(response.json()) <= 5


def test_invalid_transaction_limit():
    response = client.get("/top-transactions?limit=200")

    assert response.status_code == 400

def test_anomalies_endpoint(monkeypatch):
    from backend.app import main

    mock_result = {
        "total_transactions_analyzed": 100,
        "minimum_anomaly_amount": 10.0,
        "large_transaction_anomalies": [],
        "ml_anomalies": [],
        "duplicate_transactions": [],
        "data_warning": "Anomalies require manual review."
    }

    def mock_anomaly_detection(db, min_amount=None):
        return mock_result

    monkeypatch.setattr(
        main,
        "run_anomaly_detection",
        mock_anomaly_detection
    )

    response = client.get("/anomalies")

    assert response.status_code == 200

    data = response.json()

    assert data["total_transactions_analyzed"] == 100
    assert data["minimum_anomaly_amount"] == 10.0
    assert "large_transaction_anomalies" in data
    assert "ml_anomalies" in data
    assert "duplicate_transactions" in data


def test_anomalies_endpoint_custom_threshold(monkeypatch):
    from backend.app import main

    captured = {}

    def mock_anomaly_detection(db, min_amount=None):
        captured["min_amount"] = min_amount
        return {
            "total_transactions_analyzed": 100,
            "minimum_anomaly_amount": min_amount,
            "large_transaction_anomalies": [],
            "ml_anomalies": [],
            "duplicate_transactions": [],
            "data_warning": "Manual review required."
        }

    monkeypatch.setattr(
        main,
        "run_anomaly_detection",
        mock_anomaly_detection
    )

    response = client.get("/anomalies?min_amount=25")

    assert response.status_code == 200
    assert captured["min_amount"] == 25.0
    assert response.json()["minimum_anomaly_amount"] == 25.0


def test_anomalies_endpoint_rejects_negative_threshold():
    response = client.get("/anomalies?min_amount=-5")

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Minimum anomaly amount cannot be negative"
    )
    

def test_savings_recommendations_endpoint(monkeypatch):
    from backend.app import main

    mock_result = {
        "status": "success",
        "analysis_period": {
            "previous_three_months": [
                (2022, 6), (2022, 7), (2022, 8)
            ],
            "recent_three_months": [
                (2022, 9), (2022, 10), (2022, 11)
            ],
        },
        "recommendation_count": 1,
        "estimated_monthly_savings": 20.0,
        "recommendations": [
            {
                "category": "Groceries",
                "recommendation_type": "increased_spending",
                "priority": "high",
                "previous_monthly_average": 100.0,
                "recent_monthly_average": 200.0,
                "increase_percentage": 100.0,
                "potential_monthly_savings": 20.0,
                "reason": "Spending increased by 100%.",
                "suggestion": "Review grocery spending.",
                "confidence": "normal",
            }
        ],
        "disclaimer": "Illustrative savings estimate.",
        "data_quality": {
            "coverage_warning": False,
            "confidence": "normal",
        },
    }

    def mock_savings_recommendations(db):
        return mock_result

    monkeypatch.setattr(
        main,
        "generate_savings_recommendations",
        mock_savings_recommendations,
    )

    response = client.get("/savings-recommendations")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "success"
    assert data["recommendation_count"] == 1
    assert data["estimated_monthly_savings"] == 20.0
    assert data["recommendations"][0]["category"] == "Groceries"
    assert data["recommendations"][0]["increase_percentage"] == 100.0
    assert "data_quality" in data


def test_savings_recommendations_insufficient_data(monkeypatch):
    from backend.app import main

    mock_result = {
        "status": "insufficient_data",
        "message": "At least six complete months of transaction history are required.",
        "recommendations": [],
    }

    def mock_savings_recommendations(db):
        return mock_result

    monkeypatch.setattr(
        main,
        "generate_savings_recommendations",
        mock_savings_recommendations,
    )

    response = client.get("/savings-recommendations")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "insufficient_data"
    assert data["recommendations"] == []


def test_savings_recommendations_handles_value_error(monkeypatch):
    from backend.app import main

    def mock_savings_recommendations(db):
        raise ValueError("Invalid savings recommendation parameters")

    monkeypatch.setattr(
        main,
        "generate_savings_recommendations",
        mock_savings_recommendations,
    )

    response = client.get("/savings-recommendations")

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Invalid savings recommendation parameters"
    )
