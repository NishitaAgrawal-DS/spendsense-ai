
from collections import defaultdict
from calendar import monthrange
from datetime import datetime

from sqlalchemy.orm import Session

from backend.app.models import Transaction


EXCLUDED_CATEGORIES = {
    "account transfer",
    "investment",
    "savings",
    "income",
    "supplementary income",
}
SAVINGS_REDUCTION_RATE = 0.10
SPENDING_INCREASE_THRESHOLD = 15
HIGH_SPENDING_THRESHOLD = 50

def get_category_monthly_spending(db: Session):
    """Retrieve eligible debit transactions grouped by month and category."""

    transactions = (
        db.query(Transaction)
        .filter(
            Transaction.debit_amount > 0,
            Transaction.category.isnot(None),
        )
        .all()
    )

    monthly_spending = defaultdict(float)
    latest_date = None

    for transaction in transactions:
        category = transaction.category.strip()

        if not category:
            continue

        if category.lower() in EXCLUDED_CATEGORIES:
            continue

        transaction_date = transaction.transaction_date

        if latest_date is None or transaction_date > latest_date:
            latest_date = transaction_date

        key = (
            transaction_date.year,
            transaction_date.month,
            category,
        )

        monthly_spending[key] += float(transaction.debit_amount or 0)

    return monthly_spending, latest_date


def get_complete_months(latest_date, coverage_end=None):
    if latest_date is None:
        return []

    reference_date = coverage_end or latest_date

    year = reference_date.year
    month = reference_date.month

    last_day = monthrange(year, month)[1]

    # Exclude the latest month if coverage is incomplete.
    if reference_date.day < last_day:
        month -= 1
        if month == 0:
            month = 12
            year -= 1

    months = []

    for _ in range(6):
        months.append((year, month))

        month -= 1
        if month == 0:
            month = 12
            year -= 1

    return list(reversed(months))


def check_data_quality(db: Session, recent_months, previous_months):
    """Check whether recent transaction activity has declined sharply."""

    transactions = (
        db.query(Transaction)
        .filter(
            Transaction.debit_amount > 0,
            Transaction.category.isnot(None),
        )
        .all()
    )

    monthly_counts = defaultdict(int)

    for transaction in transactions:
        category = transaction.category.strip()

        if not category or category.lower() in EXCLUDED_CATEGORIES:
            continue

        date = transaction.transaction_date
        monthly_counts[(date.year, date.month)] += 1

    previous_average = sum(
        monthly_counts.get(month, 0)
        for month in previous_months
    ) / len(previous_months)

    recent_average = sum(
        monthly_counts.get(month, 0)
        for month in recent_months
    ) / len(recent_months)

    decline_percentage = (
        (previous_average - recent_average) / previous_average * 100
        if previous_average > 0
        else 0
    )

    return {
        "previous_average_monthly_transactions": round(
            previous_average, 2
        ),
        "recent_average_monthly_transactions": round(
            recent_average, 2
        ),
        "transaction_volume_decline_percentage": round(
            decline_percentage, 2
        ),
        "coverage_warning": decline_percentage >= 50,
        "confidence": (
            "low" if decline_percentage >= 50 else "normal"
        ),
        "message": (
            "Recent transaction volume has declined significantly. "
            "Recommendations should be interpreted cautiously."
            if decline_percentage >= 50
            else "No major transaction-volume decline detected."
        ),
    }


def generate_savings_recommendations(
    db: Session,
    coverage_end=None,
):
    """Generate explainable savings recommendations from spending history."""

    monthly_spending, latest_date = get_category_monthly_spending(db)

# The latest transaction date is the available coverage date
# until a separate dataset-level coverage date is provided.
    months = get_complete_months(
    latest_date,
    coverage_end=coverage_end,
)

    if len(months) < 6:
        return {
            "status": "insufficient_data",
            "message": "At least six complete months of transaction history are required.",
            "recommendations": [],
        }

    previous_months = months[:3]
    recent_months = months[3:]

    data_quality = check_data_quality(
    db,
    recent_months,
    previous_months,
    )
    
    categories = {
        category
        for _, _, category in monthly_spending
    }

    recommendations = []

    for category in categories:
        previous_total = sum(
            monthly_spending.get((year, month, category), 0)
            for year, month in previous_months
        )

        recent_total = sum(
            monthly_spending.get((year, month, category), 0)
            for year, month in recent_months
        )

        previous_average = previous_total / 3
        recent_average = recent_total / 3

        if recent_average <= 0:
            continue

        increase_percentage = (
            (recent_average - previous_average)
            / previous_average * 100
            if previous_average > 0
            else None
        )

        potential_savings = recent_average * SAVINGS_REDUCTION_RATE

        if (
        increase_percentage is not None
        and increase_percentage >= SPENDING_INCREASE_THRESHOLD
        ):
            recommendations.append({
                "category": category,
                "recommendation_type": "increased_spending",
                "priority": "high" if increase_percentage >= 30 else "medium",
                "previous_monthly_average": round(previous_average, 2),
                "recent_monthly_average": round(recent_average, 2),
                "increase_percentage": round(increase_percentage, 2),
                "potential_monthly_savings": round(potential_savings, 2),
                "reason": (
                    f"Spending in {category} increased by "
                    f"{increase_percentage:.1f}% compared with "
                    "the previous three-month period."
                ),
                "suggestion": (
                    "Review recent transactions in this category "
                    "and explore a 10% reduction."
                ),
            })

        elif previous_average == 0 and recent_average > 0:
            recommendations.append({
                "category": category,
                "recommendation_type": "new_spending",
                "priority": "medium",
                "previous_monthly_average": 0,
                "recent_monthly_average": round(recent_average, 2),
                "increase_percentage": None,
                "potential_monthly_savings": round(potential_savings, 2),
                "reason": (
                    f"Spending in {category} appeared in the latest "
                    "three-month period but not in the preceding period."
                ),
                "suggestion": (
                    "Review these transactions to determine whether "
                    "the spending is recurring or avoidable."
                ),
            })
    
    
    # Identify consistently high-spending categories.
    # Require spending in at least two of the latest three months.

    for category in categories:
        recent_values = [
            monthly_spending.get((year, month, category), 0)
            for year, month in recent_months
        ]

        active_months = sum(value > 0 for value in recent_values)
        recent_average = sum(recent_values) / 3

        already_recommended = any(
            item["category"] == category
            for item in recommendations
        )

        if (
            active_months >= 2
            and recent_average >= HIGH_SPENDING_THRESHOLD
            and not already_recommended
        ):
            potential_savings = recent_average * SAVINGS_REDUCTION_RATE

            recommendations.append({
                "category": category,
                "recommendation_type": "consistently_high_spending",
                "priority": "medium",
                "previous_monthly_average": round(
                    sum(
                        monthly_spending.get(
                            (year, month, category), 0
                        )
                        for year, month in previous_months
                    ) / 3,
                    2,
                ),
                "recent_monthly_average": round(
                    recent_average, 2
                ),
                "increase_percentage": None,
                "potential_monthly_savings": round(
                    potential_savings, 2
                ),
                "reason": (
                f"{category} had spending in {active_months} of the latest three complete months."
                ),
                "suggestion": (
                "Review recurring and discretionary transactions "
                "to identify possible reductions."
                )
            })

    
    for recommendation in recommendations:
        recommendation["confidence"] = (
            "low" if data_quality["coverage_warning"]
            else "normal"
        )
    total_potential_savings = sum(
        item["potential_monthly_savings"]
        for item in recommendations
    )

    return {
        "status": "success",
        "analysis_period": {
            "previous_three_months": previous_months,
            "recent_three_months": recent_months,
        },
        "recommendation_count": len(recommendations),
        "estimated_monthly_savings": round(
            total_potential_savings, 2
        ),
        "recommendations": recommendations,
        "disclaimer": (
        "Savings figures are illustrative estimates based on "
        "a 10% reduction scenario, not guaranteed savings."
    ),
        "data_quality": data_quality,
    }
