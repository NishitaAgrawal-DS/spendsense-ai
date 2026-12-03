
from backend.app.database import SessionLocal

from backend.app.services.analytics import (
    get_financial_summary,
    get_category_spending,
    get_monthly_analysis,
    get_top_debit_transactions
)


def run_analytics():

    db = SessionLocal()

    try:
        print("\n========== FINANCIAL SUMMARY ==========")

        summary = get_financial_summary(db)

        for key, value in summary.items():
            print(f"{key}: {value}")

        print("\n========== CATEGORY ANALYSIS ==========")

        categories = get_category_spending(db)

        for item in categories:
            print(item)

        print("\n========== MONTHLY ANALYSIS ==========")

        monthly = get_monthly_analysis(db)

        for item in monthly:
            print(item)

        print("\n========== TOP 10 DEBIT TRANSACTIONS ==========")

        top_transactions = get_top_debit_transactions(db)

        for item in top_transactions:
            print(item)

    finally:
        db.close()


if __name__ == "__main__":
    run_analytics()
