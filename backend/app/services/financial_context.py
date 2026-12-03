
from datetime import datetime
from calendar import monthrange

from sqlalchemy.orm import Session

from backend.app.models import Transaction, Budget
from backend.app.services.forecasting import get_daily_spending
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


def get_dataset_coverage(db: Session) -> dict:
    """Return the earliest and latest transaction dates."""

    earliest = (
        db.query(Transaction.transaction_date)
        .order_by(Transaction.transaction_date.asc())
        .first()
    )

    latest = (
        db.query(Transaction.transaction_date)
        .order_by(Transaction.transaction_date.desc())
        .first()
    )

    if not earliest or not latest:
        return {
            "available": False,
            "start_date": None,
            "end_date": None,
        }

    return {
        "available": True,
        "start_date": earliest[0].date().isoformat(),
        "end_date": latest[0].date().isoformat(),
    }


def build_financial_context(
    db: Session,
    year: int = None,
    month: int = None,
) -> dict:
    """
    Build structured financial context using existing
    SpendSense AI analytics services.
    """

    now = datetime.now()

    coverage = get_dataset_coverage(db)

    if not coverage["available"]:
        raise ValueError("No transaction data available.")

    latest_date = datetime.fromisoformat(coverage["end_date"])
    coverage_start = datetime.fromisoformat(coverage["start_date"])
    coverage_end = datetime.fromisoformat(coverage["end_date"])

    # Select the latest complete historical month by default.
    if year is None and month is None:

        year = latest_date.year
        month = latest_date.month

        last_day = monthrange(year, month)[1]

        if latest_date.day < last_day:
            month -= 1

            if month == 0:
                month = 12
                year -= 1

    elif year is None or month is None:
        raise ValueError(
            "Provide both year and month, or neither."
        )

    if year < 2000 or year > 2100:
        raise ValueError("Invalid year.")

    if month < 1 or month > 12:
        raise ValueError("Month must be between 1 and 12.")

    context = {
        "generated_at": now.isoformat(),
        "requested_period": {
            "year": year,
            "month": month,
        },
        "currency": "UNVERIFIED",
        "dataset_coverage": coverage,
        "financial_summary": None,
        "category_spending": [],
        "monthly_analysis": [],
        "top_transactions": [],
        "budget_overview": None,
        "savings_recommendations": None,
        "anomaly_analysis": None,
        "forecast": None,
        "data_warnings": [],
    }

    # 1. Overall financial summary
    context["financial_summary"] = get_financial_summary(db)
    context["category_spending"] = get_category_spending(db)
    # 2. Consumption spending breakdown
    daily_spending = get_daily_spending(db)

    context["consumption_spending"] = {
        "included_debit_amount": round(
            daily_spending.attrs["included_debit_amount"], 2
        ),
        "excluded_debit_amount": round(
            daily_spending.attrs["excluded_debit_amount"], 2
        ),
        "excluded_categories": [
            "account transfer",
            "investment",
            "savings",
        ],
    }

    # 3. Monthly spending trends
    context["monthly_analysis"] = get_monthly_analysis(db)

    # 4. Highest-value transactions
    context["top_transactions"] = get_top_debit_transactions(
        db,
        limit=10,
    )

    # 5. Budget overview

    period_start = datetime(year, month, 1)

    if month == 12:
        period_end = datetime(year + 1, 1, 1)
    else:
        period_end = datetime(year, month + 1, 1)

    has_full_coverage = (
        coverage_start <= period_start
        and coverage_end >= period_end
    )

    budget_exists = db.query(Budget.id).filter(
        Budget.year == year,
        Budget.month == month,
    ).first()

    if not has_full_coverage:
        context["budget_overview"] = {
            "status": "outside_dataset_coverage",
            "message": (
                "Complete transaction coverage is unavailable "
                "for the requested budget period."
            ),
        }

    elif not budget_exists:
        context["budget_overview"] = {
            "status": "no_budget_defined",
            "message": "No budget has been defined for this period.",
        }

    else:
        context["budget_overview"] = get_budget_overview(
            db,
            year,
            month,
        )

    # 6. Savings recommendations
    try:
        context["savings_recommendations"] = (
            generate_savings_recommendations(db)
        )

        savings_data = context["savings_recommendations"]

        if savings_data.get("data_quality", {}).get(
            "coverage_warning"
        ):
            context["data_warnings"].append(
                "Transaction coverage has declined significantly. "
                "Savings recommendations have low confidence."
            )

    except ValueError as exc:
        context["data_warnings"].append(
            f"Savings analysis unavailable: {exc}"
        )

    # 7. Anomaly analysis
    try:
        context["anomaly_analysis"] = run_anomaly_detection(db)

        context["data_warnings"].append(
            "Detected anomalies and possible duplicates require "
            "manual review. They are not confirmed fraud."
        )

    except ValueError as exc:
        context["data_warnings"].append(
            f"Anomaly analysis unavailable: {exc}"
        )

    # 8. Spending forecast
    try:
        context["forecast"] = run_forecast(db, horizon=3)

        context["data_warnings"].append(
            "Forecasts are based on historical demonstration data "
            "and should not be interpreted as current predictions."
        )

    except ValueError as exc:
        context["data_warnings"].append(
            f"Forecast unavailable: {exc}"
        )

    # 9. Global dataset limitations
    context["data_warnings"].append(
        "The dataset currency has not been verified. "
        "All monetary amounts are expressed in unspecified "
        "dataset currency units."
    )

    return context
