
from sqlalchemy import func, desc
from datetime import date, datetime, timedelta
from sqlalchemy import func, desc, or_
from backend.app.models import Transaction
from datetime import date, timedelta

def get_financial_summary(db):
    """Calculate overall transaction totals."""

    result = db.query(
        func.count(Transaction.id),
        func.coalesce(func.sum(Transaction.debit_amount), 0),
        func.coalesce(func.sum(Transaction.credit_amount), 0)
    ).one()

    total_transactions = result[0]
    total_debits = float(result[1])
    total_credits = float(result[2])

    return {
        "total_transactions": total_transactions,
        "total_debits": round(total_debits, 2),
        "total_credits": round(total_credits, 2),
        "net_cash_flow": round(
            total_credits - total_debits, 2
        )
    }


def get_category_spending(db):
    """Calculate debit totals grouped by category."""

    results = (
        db.query(
            Transaction.category,
            func.sum(Transaction.debit_amount).label("total_debit"),
            func.count(Transaction.id).label("transaction_count")
        )
        .filter(Transaction.debit_amount > 0)
        .group_by(Transaction.category)
        .order_by(desc("total_debit"))
        .all()
    )

    return [
        {
            "category": category or "Unknown",
            "total_debit": round(float(total_debit or 0), 2),
            "transaction_count": transaction_count
        }
        for category, total_debit, transaction_count in results
    ]


def get_monthly_analysis(db):
    """Calculate monthly debit, credit and net cash flow."""

    results = (
        db.query(
            Transaction.year,
            Transaction.month,
            func.sum(Transaction.debit_amount).label("total_debit"),
            func.sum(Transaction.credit_amount).label("total_credit"),
            func.count(Transaction.id).label("transaction_count")
        )
        .group_by(
            Transaction.year,
            Transaction.month
        )
        .order_by(
            Transaction.year,
            Transaction.month
        )
        .all()
    )

    monthly_data = []

    for year, month, debit, credit, count in results:
        debit = float(debit or 0)
        credit = float(credit or 0)

        monthly_data.append({
            "year": year,
            "month": month,
            "month_label": f"{year}-{month:02d}",
            "total_debits": round(debit, 2),
            "total_credits": round(credit, 2),
            "net_cash_flow": round(credit - debit, 2),
            "transaction_count": count
        })

    return monthly_data


def get_top_debit_transactions(db, limit=10):
    """Return the highest-value debit transactions."""

    results = (
        db.query(Transaction)
        .filter(Transaction.debit_amount > 0)
        .order_by(desc(Transaction.debit_amount))
        .limit(limit)
        .all()
    )

    return [
        {
            "transaction_number": transaction.transaction_number,
            "date": transaction.transaction_date.isoformat(),
            "description": transaction.description,
            "category": transaction.category or "Unknown",
            "debit_amount": round(
                float(transaction.debit_amount), 2
            )
        }
        for transaction in results
    ]


def get_transaction_history(
    db,
    search=None,
    category=None,
    transaction_type="all",
    start_date=None,
    end_date=None,
    page=1,
    page_size=20
):
    """Return filtered and paginated transaction history."""

    query = db.query(Transaction)

    # Search by description or transaction number
    if search and search.strip():
        search_term = f"%{search.strip()}%"

        query = query.filter(
            or_(
                Transaction.description.ilike(search_term),
                Transaction.transaction_number.ilike(search_term)
            )
        )

    # Filter by category
    if category and category.strip() and category.lower() != "all":
        query = query.filter(
            Transaction.category == category
        )

    # Filter by transaction type
    if transaction_type == "debit":
        query = query.filter(Transaction.debit_amount > 0)

    elif transaction_type == "credit":
        query = query.filter(Transaction.credit_amount > 0)

    elif transaction_type != "all":
        raise ValueError(
            "Transaction type must be all, debit or credit."
        )

    # Filter by date
    if start_date:
        query = query.filter(
            Transaction.transaction_date >= start_date
        )

    if end_date:
        end_exclusive = end_date + timedelta(days=1)

        query = query.filter(
            Transaction.transaction_date < end_exclusive
        )

    # Count matching records
    total_records = query.count()

    # Calculate matching debit and credit totals
    total_debits, total_credits = query.with_entities(
        func.coalesce(func.sum(Transaction.debit_amount), 0),
        func.coalesce(func.sum(Transaction.credit_amount), 0)
    ).one()

    # Calculate pagination
    total_pages = (
        (total_records + page_size - 1) // page_size
        if total_records > 0 else 0
    )

    # Fetch transactions for the requested page
    transactions = (
        query
        .order_by(
            Transaction.transaction_date.desc(),
            Transaction.id.desc()
        )
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "total_records": total_records,
        "page": page,
        "page_size": page_size,
        "total_pages": total_pages,
        "total_debits": round(float(total_debits), 2),
        "total_credits": round(float(total_credits), 2),
        "transactions": [
            {
                "id": transaction.id,
                "transaction_number": transaction.transaction_number,
                "date": transaction.transaction_date.isoformat(),
                "description": transaction.description,
                "category": transaction.category or "Unknown",
                "transaction_type": transaction.transaction_type,
                "debit_amount": round(
                    float(transaction.debit_amount or 0), 2
                ),
                "credit_amount": round(
                    float(transaction.credit_amount or 0), 2
                ),
                "balance": (
                    round(float(transaction.balance), 2)
                    if transaction.balance is not None
                    else None
                )
            }
            for transaction in transactions
        ]
    }

