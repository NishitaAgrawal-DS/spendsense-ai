
from backend.app.database import SessionLocal
from backend.app.services.forecasting import get_daily_spending


def main():
    db = SessionLocal()

    try:
        daily = get_daily_spending(db)

        weekly = daily.resample("W-SUN").sum()
        monthly = daily.resample("ME").sum()

        print("\n========== WEEKLY SPENDING ==========")
        print(weekly.head(15))

        print("\nWeekly observations:", len(weekly))
        print("Average weekly spending:", round(weekly.mean(), 2))
        print("Median weekly spending:", round(weekly.median(), 2))

        print("\n========== MONTHLY SPENDING ==========")
        print(monthly.head(15))

        print("\nMonthly observations:", len(monthly))
        print("Average monthly spending:", round(monthly.mean(), 2))
        print("Median monthly spending:", round(monthly.median(), 2))

        print("\n========== SPENDING DISTRIBUTION ==========")
        print("Daily median:", round(daily.median(), 2))
        print("Daily maximum:", round(daily.max(), 2))
        print("Zero-spending days:", int((daily == 0).sum()))
        print(
            "Percentage of zero-spending days:",
            round((daily == 0).mean() * 100, 2)
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()
