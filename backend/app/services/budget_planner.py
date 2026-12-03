
import math
from datetime import datetime

from sqlalchemy import func
from sqlalchemy.orm import Session

from backend.app.models import Budget, Transaction


def validate_budget(category, monthly_limit, year, month):
    """Validate budget input."""

    if not category or not category.strip():
        raise ValueError("Category cannot be empty")

    if not math.isfinite(monthly_limit) or monthly_limit <= 0:
        raise ValueError("Monthly budget must be a positive number")

    if year < 2000 or year > 2100:
        raise ValueError("Invalid budget year")

    if month < 1 or month > 12:
        raise ValueError("Month must be between 1 and 12")


def set_budget(
    db: Session,
    category: str,
    monthly_limit: float,
    year: int,
    month: int
):
    """Create or update a category budget for a month."""

    validate_budget(category, monthly_limit, year, month)

    category = category.strip().title()

    budget = db.query(Budget).filter(
        Budget.category == category,
        Budget.year == year,
        Budget.month == month
    ).first()

    if budget:
        budget.monthly_limit = monthly_limit
    else:
        budget = Budget(
            category=category,
            monthly_limit=monthly_limit,
            year=year,
            month=month
        )
        db.add(budget)

    db.commit()
    db.refresh(budget)

    return {
        "id": budget.id,
        "category": budget.category,
        "monthly_limit": budget.monthly_limit,
        "year": budget.year,
        "month": budget.month
    }


def get_budget_overview(
    db: Session,
    year: int,
    month: int
):
    """Compare monthly budgets with actual category spending."""

    if year < 2000 or year > 2100:
        raise ValueError("Invalid budget year")

    if month < 1 or month > 12:
        raise ValueError("Month must be between 1 and 12")

    start_date = datetime(year, month, 1)

    if month == 12:
        end_date = datetime(year + 1, 1, 1)
    else:
        end_date = datetime(year, month + 1, 1)

    budgets = db.query(Budget).filter(
        Budget.year == year,
        Budget.month == month
    ).all()

    spending_rows = db.query(
        Transaction.category,
        func.sum(Transaction.debit_amount).label("actual_spending")
    ).filter(
        Transaction.transaction_date >= start_date,
        Transaction.transaction_date < end_date,
        Transaction.debit_amount > 0,
        Transaction.category.isnot(None),
        ~func.lower(Transaction.category).in_([
            "account transfer",
            "investment",
            "savings",
            "income",
            "supplementary income"
        ])
    ).group_by(
        Transaction.category
    ).all()

    spending = {
        category.strip().title(): float(amount or 0)
        for category, amount in spending_rows
    }

    results = []

    total_budget = 0.0
    total_spending = 0.0

    for budget in budgets:
        actual = spending.get(budget.category, 0.0)
        remaining = budget.monthly_limit - actual

        utilization = (
            (actual / budget.monthly_limit) * 100
            if budget.monthly_limit > 0 else 0
        )

        if actual > budget.monthly_limit:
            status = "over_budget"
        elif utilization >= 80:
            status = "near_limit"
        else:
            status = "within_budget"

        results.append({
            "category": budget.category,
            "monthly_limit": budget.monthly_limit,
            "actual_spending": round(actual, 2),
            "remaining_budget": round(remaining, 2),
            "utilization_percentage": round(utilization, 2),
            "status": status
        })

        total_budget += budget.monthly_limit
        total_spending += actual

    return {
        "year": year,
        "month": month,
        "total_budget": round(total_budget, 2),
        "total_spending": round(total_spending, 2),
        "remaining_budget": round(total_budget - total_spending, 2),
        "categories": results
    }


def delete_budget(
    db: Session,
    category: str,
    year: int,
    month: int
):
    """Delete a category budget for a specific month."""

    if not category or not category.strip():
        raise ValueError("Category cannot be empty")

    if year < 2000 or year > 2100:
        raise ValueError("Invalid budget year")

    if month < 1 or month > 12:
        raise ValueError("Month must be between 1 and 12")

    category = category.strip().title()

    budget = db.query(Budget).filter(
        Budget.category == category,
        Budget.year == year,
        Budget.month == month
    ).first()

    if not budget:
        raise ValueError("Budget not found")

    db.delete(budget)
    db.commit()

    return {
        "message": "Budget deleted successfully",
        "category": category,
        "year": year,
        "month": month
    }
