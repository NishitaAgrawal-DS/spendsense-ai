
import pandas as pd

from backend.app.database import SessionLocal
from backend.app.models import Transaction

def main():
    db = SessionLocal()

    try:
        # Inspect June 2020
        print("\n========== JUNE 2020 TRANSACTIONS ==========")

        june_2020 = (
            db.query(Transaction)
            .filter(
                Transaction.transaction_date >= "2020-06-01",
                Transaction.transaction_date < "2020-07-01",
                Transaction.debit_amount > 0
            )
            .order_by(Transaction.debit_amount.desc())
            .all()
        )

        for transaction in june_2020[:15]:
            print({
                "date": transaction.transaction_date,
                "description": transaction.description,
                "category": transaction.category,
                "debit": transaction.debit_amount,
                "balance": transaction.balance
            })

        print("\nJune 2020 debit transactions:", len(june_2020))

        # Inspect December 2022
        print("\n========== DECEMBER 2022 TRANSACTIONS ==========")

        december_2022 = (
            db.query(Transaction)
            .filter(
                Transaction.transaction_date >= "2022-12-01",
                Transaction.transaction_date < "2023-01-01",
                Transaction.debit_amount > 0
            )
            .order_by(Transaction.debit_amount.desc())
            .all()
        )

        for transaction in december_2022:
            print({
                "date": transaction.transaction_date,
                "description": transaction.description,
                "category": transaction.category,
                "debit": transaction.debit_amount
            })

        # Inspect largest debit transactions overall
        print("\n========== TOP 15 DEBIT TRANSACTIONS ==========")

        largest = (
            db.query(Transaction)
            .filter(Transaction.debit_amount > 0)
            .order_by(Transaction.debit_amount.desc())
            .limit(15)
            .all()
        )

        for transaction in largest:
            print({
                "date": transaction.transaction_date,
                "description": transaction.description,
                "category": transaction.category,
                "debit": transaction.debit_amount
            })

    finally:
        db.close()

if __name__ == "__main__":
    main()