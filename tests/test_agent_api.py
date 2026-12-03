
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.services import agent_service


client = TestClient(app)


def test_agent_chat_success(monkeypatch):
    def mock_run_financial_agent(user_query, db):
        return {
            "status": "success",
            "user_query": user_query,
            "selected_tool": "get_category_spending",
            "tool_result": [
                {
                    "category": "Investment",
                    "total_debit": 128614.88,
                    "transaction_count": 151,
                }
            ],
            "response": "Investment has the highest overall debit.",
            "error": None,
        }

    monkeypatch.setattr(
        agent_service,
        "run_financial_agent",
        mock_run_financial_agent,
    )

    response = client.post(
        "/agent/chat",
        json={"query": "Which category has the highest spending?"},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "success"
    assert data["selected_tool"] == "get_category_spending"
    assert "Investment" in data["response"]
    assert "128614.88" in data["response"]
    assert "151 transactions" in data["response"]


def test_agent_chat_empty_query():
    response = client.post(
        "/agent/chat",
        json={"query": ""},
    )

    assert response.status_code == 422


def test_agent_chat_rejects_extra_fields():
    response = client.post(
        "/agent/chat",
        json={
            "query": "Show my spending",
            "extra_field": "test",
        },
    )

    assert response.status_code == 422
