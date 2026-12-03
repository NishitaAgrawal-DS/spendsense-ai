# This file connects Streamlit to the FastAPI endpoints
import requests

API_BASE_URL = "http://127.0.0.1:8000"


def get_api_data(endpoint):
    """Fetch data from the SpendSense FastAPI backend."""

    url = f"{API_BASE_URL}/{endpoint.lstrip('/')}"

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Could not connect to SpendSense API: {exc}"
        ) from exc


def get_summary():
    return get_api_data("/summary")


def get_categories():
    return get_api_data("/categories")


def get_monthly_spending():
    return get_api_data("/monthly-spending")


def get_top_transactions():
    return get_api_data("/top-transactions?limit=10")


def get_transactions(
    search=None,
    category=None,
    transaction_type="all",
    start_date=None,
    end_date=None,
    page=1,
    page_size=20
):
    """Fetch filtered and paginated transaction history."""

    params = {
        "transaction_type": transaction_type,
        "page": page,
        "page_size": page_size
    }

    if search:
        params["search"] = search

    if category and category != "All Categories":
        params["category"] = category

    if start_date:
        params["start_date"] = str(start_date)

    if end_date:
        params["end_date"] = str(end_date)

    try:
        response = requests.get(
            f"{API_BASE_URL}/transactions",
            params=params,
            timeout=30
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Could not fetch transactions: {exc}"
        ) from exc


def ask_ai_assistant(query):
    """Send a financial question to the SpendSense AI agent."""

    try:
        response = requests.post(
            f"{API_BASE_URL}/agent/chat",
            json={"query": query},
            timeout=180
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Unable to get an AI response: {exc}"
        ) from exc


def save_budget(category, monthly_limit, year, month):
    """Create or update a monthly category budget."""

    try:
        response = requests.post(
            f"{API_BASE_URL}/budgets",
            json={
                "category": category,
                "monthly_limit": monthly_limit,
                "year": year,
                "month": month
            },
            timeout=15
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Unable to save budget: {exc}"
        ) from exc

def get_budget_overview(year, month):
    """Retrieve budget overview for a selected month."""

    try:
        response = requests.get(
            f"{API_BASE_URL}/budgets/{year}/{month}",
            timeout=15
        )

        response.raise_for_status()
        return response.json()

    except requests.exceptions.RequestException as exc:
        raise RuntimeError(
            f"Unable to retrieve budget: {exc}"
        ) from exc

def delete_budget(category, year, month):
    response = requests.delete(
        f"{API_BASE_URL}/budgets/{year}/{month}/{category}"
    )
    response.raise_for_status()
    return response.json()