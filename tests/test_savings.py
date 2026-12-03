from collections import defaultdict

from backend.app.database import SessionLocal
from backend.app.models import Transaction

db = SessionLocal()

try:
    monthly_stats = defaultdict(
        lambda: {"transactions": 0, "debit": 0.0}
    )

    transactions = (
        db.query(Transaction)
        .filter(Transaction.debit_amount > 0)
        .all()
    )

    for transaction in transactions:
        date = transaction.transaction_date
        key = (date.year, date.month)

        monthly_stats[key]["transactions"] += 1
        monthly_stats[key]["debit"] += float(
            transaction.debit_amount or 0
        )

    print("MONTHLY TRANSACTION STATISTICS")
    print("-" * 65)

    for (year, month), stats in sorted(monthly_stats.items()):
        if year == 2022:
            print(
                f"{year}-{month:02d} | "
                f"Transactions: {stats['transactions']:4d} | "
                f"Debit: {stats['debit']:12.2f}"
            )

finally:
    db.close()
