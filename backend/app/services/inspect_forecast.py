from backend.app.database import SessionLocal
from backend.app.services.monthly_forecasting import get_monthly_spending

def main():
    db = SessionLocal()

    try:
        monthly = get_monthly_spending(db)

        print("\nLAST 18 MONTHS OF ACTUAL SPENDING")
        print(monthly.tail(18).to_string())

        print("\nSUMMARY STATISTICS")
        print(monthly.describe())

        print("\nRECENT MONTHLY AVERAGE")
        print("3-month average:", round(monthly.tail(3).mean(), 2))
        print("6-month average:", round(monthly.tail(6).mean(), 2))
        print("12-month average:", round(monthly.tail(12).mean(), 2))

    finally:
        db.close()


if __name__ == "__main__":
    main()