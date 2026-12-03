
from sqlalchemy.orm import Session

from backend.app.services.analytics import (
    get_financial_summary,
    get_category_spending,
    get_monthly_analysis,
    get_top_debit_transactions,
)

from backend.app.services.budget_planner import get_budget_overview

from backend.app.services.savings_recommendations import (
    generate_savings_recommendations,
)

from backend.app.services.anomaly_detection import run_anomaly_detection

from backend.app.services.final_forecasting import run_forecast


def get_summary_tool(db: Session) -> dict:
    """Retrieve the overall financial summary."""
    return get_financial_summary(db)


def get_category_spending_tool(db: Session) -> dict:
    """Retrieve spending grouped by category."""
    return get_category_spending(db)


def get_monthly_spending_tool(db: Session) -> dict:
    """Retrieve monthly spending analysis."""
    return get_monthly_analysis(db)


def get_top_transactions_tool(
    db: Session,
    limit: int = 10,
) -> dict:
    """Retrieve the largest debit transactions."""

    if not isinstance(limit, int) or isinstance(limit, bool):
        raise ValueError("Limit must be an integer.")

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    return get_top_debit_transactions(db, limit=limit)


def get_budget_tool(
    db: Session,
    year: int,
    month: int,
) -> dict:
    """Retrieve budget overview for a specified month."""

    if not isinstance(year, int) or isinstance(year, bool):
        raise ValueError("Year must be an integer.")

    if not isinstance(month, int) or isinstance(month, bool):
        raise ValueError("Month must be an integer.")

    if not 1 <= month <= 12:
        raise ValueError("Month must be between 1 and 12.")

    return get_budget_overview(db, year, month)


def get_savings_recommendations_tool(db: Session) -> dict:
    """Retrieve existing savings recommendations."""
    return generate_savings_recommendations(db)


def get_anomaly_detection_tool(
    db: Session,
    min_amount: float | None = None,
) -> dict:
    """Retrieve unusual transaction signals."""

    if min_amount is not None and min_amount < 0:
        raise ValueError("Minimum anomaly amount cannot be negative.")

    return run_anomaly_detection(db, min_amount=min_amount)


def get_forecast_tool(
    db: Session,
    horizon: int = 3,
) -> dict:
    """Retrieve historical spending forecasts."""

    if horizon not in (1, 3):
        raise ValueError("Forecast horizon must be 1 or 3.")

    return run_forecast(db, horizon=horizon)
