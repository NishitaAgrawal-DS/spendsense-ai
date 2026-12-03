
from backend.app.database import SessionLocal
from backend.app.services.forecasting import (
    get_daily_spending,
    evaluate_forecasting_model,
    forecast_spending
)


def main():
    db = SessionLocal()

    try:
        daily = get_daily_spending(db)

        print("\n========== DAILY SPENDING DATA ==========")
        print(daily.head(10))
        print("\nTotal calendar days:", len(daily))
        print("Total historical spending:", round(daily.sum(), 2))

        print("\n========== MODEL EVALUATION ==========")
        evaluation = evaluate_forecasting_model(db)

        for key, value in evaluation.items():
            print(f"{key}: {value}")

        print("\n========== 7-DAY FORECAST ==========")
        forecast = forecast_spending(db, days=7)

        for item in forecast["forecast"]:
            print(item)

        print(
            "\nTotal predicted spending:",
            forecast["total_predicted_spending"]
        )

    finally:
        db.close()


if __name__ == "__main__":
    main()
